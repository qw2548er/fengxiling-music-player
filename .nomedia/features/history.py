# 观看历史功能模块
# 记录用户的观看历史

import json
import os

def init(app):
    """初始化观看历史功能"""
    app.routes.append(('GET', '/api/history', get_history))
    app.routes.append(('POST', '/api/history/save', save_history))
    app.routes.append(('POST', '/api/history/clear', clear_history))

def get_history(app):
    """获取观看历史

    【修补】返回结构统一为 {success, records, total, exists}
    （播放加固模块 playback_guard 读取 d.records 做本地/远端合并；
      旧版直接返回数组，导致合并逻辑永远拿不到远端记录）。
    空文件、内容损坏都不再抛异常，按"没有记录"处理。
    """
    try:
        history_file = os.path.join(app.config.get('DATA_DIR', './data'), 'watch_history.json')
        records = []
        exists = os.path.exists(history_file)
        if exists:
            try:
                with open(history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if isinstance(data, list):
                    records = data
                elif isinstance(data, dict) and isinstance(data.get('records'), list):
                    records = data.get('records') or []
            except Exception:
                # 文件为空或被截断：当作没有记录，不影响页面
                records = []
        return {'success': True, 'records': records, 'total': len(records), 'exists': exists}
    except Exception as e:
        return {'success': False, 'records': [], 'total': 0, 'exists': False, 'error': str(e)}

def save_history(app, data):
    """保存观看记录"""
    try:
        history_file = os.path.join(app.config.get('DATA_DIR', './data'), 'watch_history.json')
        os.makedirs(os.path.dirname(history_file), exist_ok=True)
        
        history = []
        if os.path.exists(history_file):
            try:
                with open(history_file, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                if isinstance(loaded, list):
                    history = loaded
                elif isinstance(loaded, dict) and isinstance(loaded.get('records'), list):
                    history = loaded.get('records') or []
            except Exception:
                # 【修补】空文件/损坏文件不再让整次保存失败，直接当空库重建
                history = []
        
        # 移除已存在的相同记录
        item_id = data.get('id', '')
        history = [h for h in history if h.get('id') != item_id]
        
        # 添加新记录到最前面
        history.insert(0, {
            'id': item_id,
            'title': data.get('title', ''),
            'cover': data.get('cover', ''),
            'episode': data.get('episode', '第1集'),
            'progress': data.get('progress', 0),
            'duration': data.get('duration', 0),
            'type': data.get('type', 'video'),
            'time': data.get('time', 0),
            'url': data.get('url', '')
        })
        
        # 最多保留100条
        history = history[:100]
        
        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
        
        return {'success': True}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def clear_history(app):
    """清空观看历史"""
    try:
        history_file = os.path.join(app.config.get('DATA_DIR', './data'), 'watch_history.json')
        if os.path.exists(history_file):
            os.remove(history_file)
        return {'success': True}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def get_css():
    return '''
/* 观看历史 */
.history-page {
  padding: 16px;
}
.history-item {
  display: flex;
  gap: 12px;
  padding: 12px;
  background: rgba(255,255,255,0.05);
  border-radius: 12px;
  margin-bottom: 8px;
  cursor: pointer;
  transition: all 0.3s;
}
.history-item:hover {
  background: rgba(255,255,255,0.1);
}
.history-cover {
  width: 80px;
  height: 110px;
  border-radius: 8px;
  object-fit: cover;
  background: linear-gradient(135deg, #667eea, #764ba2);
  flex-shrink: 0;
}
.history-info {
  flex: 1;
  min-width: 0;
}
.history-title {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.history-episode {
  font-size: 12px;
  color: var(--accent);
  margin-bottom: 8px;
}
.history-progress {
  height: 4px;
  background: rgba(255,255,255,0.1);
  border-radius: 2px;
  overflow: hidden;
}
.history-progress-bar {
  height: 100%;
  background: var(--accent);
  transition: width 0.3s;
}
.history-time {
  font-size: 11px;
  opacity: 0.5;
  margin-top: 4px;
}
'''

def get_js():
    return '''
// 观看历史功能
// 【修补】改名，避免与页面里真正的本地记录函数同名而互相覆盖（后者只发服务器、不写本地）
function fxlSaveHistoryToServer(video, episode, progress) {
  fetch('/api/history/save', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      id: video.id,
      title: video.title,
      cover: video.cover,
      episode: video.episode || '第1集',
      progress: video.progress || 0,
      duration: video.duration || 0,
      type: 'video',
      time: Date.now()
    })
  });
}

function loadHistory() {
  fetch('/api/history')
    .then(r => r.json())
    .then(resp => {
      var container = document.getElementById('history-list');
      if (!container) return;
      // 【修补】兼容两种返回：数组（旧）与 {success, records, total, exists}（新）
      var history = Array.isArray(resp) ? resp : ((resp && resp.records) || []);
      
      if (!history || history.length === 0) {
        container.innerHTML = '<div style="text-align:center;padding:60px;opacity:.5"><p>暂无观看历史</p></div>';
        return;
      }
      
      container.innerHTML = history.map(h => `
        <div class="history-item" data-id="${h.id}">
          <img class="history-cover" src="${h.cover || ''}" onerror="this.style.display='none'">
          <div class="history-info">
            <div class="history-title">${h.title}</div>
            <div class="history-episode">${h.episode}</div>
            <div class="history-progress">
              <div class="history-progress-bar" style="width:${h.progress || 0}%"></div>
            </div>
            <div class="history-time">${new Date(h.time).toLocaleString()}</div>
          </div>
        </div>
      `).join('');
    });
}
'''

def get_html():
    """返回观看历史页面的HTML"""
    return '''
<!-- 观看历史页面 -->
<div class="page" id="p-history">
  <div class="page-header" style="padding:16px;display:flex;justify-content:space-between;align-items:center;">
    <h2 style="font-size:20px;font-weight:600;">观看历史</h2>
    <button class="gbtn" onclick="clearAllHistory()">
      <i class="fa-solid fa-trash"></i> 清空
    </button>
  </div>
  <div class="history-page" style="padding:0 16px 16px;">
    <div id="history-list">
      <div style="text-align:center;padding:60px;opacity:.5;">
        <i class="fa-solid fa-history" style="font-size:48px;margin-bottom:16px;display:block;opacity:0.3;"></i>
        <p>暂无观看历史</p>
      </div>
    </div>
  </div>
</div>
'''
