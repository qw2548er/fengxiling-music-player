# 下载管理功能模块
# 下载视频/音乐到本地

import json
import os

def init(app):
    """初始化下载管理"""
    app.routes.append(('GET', '/api/downloads', get_downloads))
    app.routes.append(('POST', '/api/downloads/add', add_download))
    app.routes.append(('POST', '/api/downloads/remove', remove_download))
    app.routes.append(('POST', '/api/downloads/update', update_download))

def get_downloads(app):
    """获取下载列表"""
    try:
        download_file = os.path.join(app.config.get('DATA_DIR', './data'), 'downloads.json')
        if os.path.exists(download_file):
            with open(download_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    except Exception:
        return []

def add_download(app, data):
    """添加下载任务"""
    try:
        download_file = os.path.join(app.config.get('DATA_DIR', './data'), 'downloads.json')
        os.makedirs(os.path.dirname(download_file), exist_ok=True)
        
        downloads = []
        if os.path.exists(download_file):
            with open(download_file, 'r', encoding='utf-8') as f:
                downloads = json.load(f)
        
        downloads.insert(0, {
            'id': data.get('id', ''),
            'title': data.get('title', ''),
            'url': data.get('url', ''),
            'cover': data.get('cover', ''),
            'type': data.get('type', 'video'),
            'progress': 0,
            'status': 'pending',  # pending/downloading/paused/completed/failed
            'speed': 0,
            'size': 0,
            'time': data.get('time', 0)
        })
        
        with open(download_file, 'w', encoding='utf-8') as f:
            json.dump(downloads, f, ensure_ascii=False, indent=2)
        
        return {'success': True, 'message': '添加下载成功'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def remove_download(app, data):
    """移除下载任务"""
    try:
        download_file = os.path.join(app.config.get('DATA_DIR', './data'), 'downloads.json')
        if not os.path.exists(download_file):
            return {'success': True}
        
        with open(download_file, 'r', encoding='utf-8') as f:
            downloads = json.load(f)
        
        item_id = data.get('id', '')
        downloads = [d for d in downloads if d.get('id') != item_id]
        
        with open(download_file, 'w', encoding='utf-8') as f:
            json.dump(downloads, f, ensure_ascii=False, indent=2)
        
        return {'success': True, 'message': '已移除下载'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def update_download(app, data):
    """更新下载状态"""
    try:
        download_file = os.path.join(app.config.get('DATA_DIR', './data'), 'downloads.json')
        if not os.path.exists(download_file):
            return {'success': False}
        
        with open(download_file, 'r', encoding='utf-8') as f:
            downloads = json.load(f)
        
        item_id = data.get('id', '')
        for d in downloads:
            if d.get('id') == item_id:
                if 'progress' in data:
                    d['progress'] = data['progress']
                if 'status' in data:
                    d['status'] = data['status']
                if 'speed' in data:
                    d['speed'] = data['speed']
                break
        
        with open(download_file, 'w', encoding='utf-8') as f:
            json.dump(downloads, f, ensure_ascii=False, indent=2)
        
        return {'success': True}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def get_css():
    return '''
/* 下载管理 */
.download-page {
  padding: 16px;
}
.download-item {
  display: flex;
  gap: 12px;
  padding: 12px;
  background: rgba(255,255,255,0.05);
  border-radius: 12px;
  margin-bottom: 8px;
}
.download-cover {
  width: 60px;
  height: 80px;
  border-radius: 8px;
  object-fit: cover;
  background: linear-gradient(135deg, #667eea, #764ba2);
  flex-shrink: 0;
}
.download-info {
  flex: 1;
  min-width: 0;
}
.download-title {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.download-progress {
  height: 6px;
  background: rgba(255,255,255,0.1);
  border-radius: 3px;
  overflow: hidden;
  margin: 8px 0;
}
.download-progress-bar {
  height: 100%;
  background: var(--accent);
  transition: width 0.3s;
}
.download-status {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  opacity: 0.7;
}
.download-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}
.download-action-btn {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: rgba(255,255,255,0.1);
  border: none;
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}
'''

def get_js():
    return '''
// 下载管理功能
function loadDownloads() {
  fetch('/api/downloads')
    .then(r => r.json())
    .then(downloads => {
      var container = document.getElementById('download-list');
      if (!container) return;
      
      if (!downloads || downloads.length === 0) {
        container.innerHTML = '<div style="text-align:center;padding:60px;opacity:.5"><p>暂无下载任务</p></div>';
        return;
      }
      
      container.innerHTML = downloads.map(d => `
        <div class="download-item" data-id="${d.id}">
          <img class="download-cover" src="${d.cover || ''}" onerror="this.style.display='none'">
          <div class="download-info">
            <div class="download-title">${d.title}</div>
            <div class="download-progress">
              <div class="download-progress-bar" style="width:${d.progress || 0}%"></div>
            </div>
            <div class="download-status">
              <span>${d.status || 'pending'}</span>
              <span>${d.progress || 0}%</span>
            </div>
          </div>
          <div class="download-actions">
            <button class="download-action-btn" onclick="pauseDownload('${d.id}')">
              <i class="fa-solid fa-pause"></i>
            </button>
            <button class="download-action-btn" onclick="removeDownload('${d.id}')">
              <i class="fa-solid fa-trash"></i>
            </button>
          </div>
        </div>
      `).join('');
    });
}

function addDownload(video) {
  fetch('/api/downloads/add', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      id: video.id,
      title: video.title,
      url: video.url,
      cover: video.cover,
      type: 'video',
      time: Date.now()
    })
  })
  .then(r => r.json())
  .then(d => {
    if (d.success) {
      showToast('已添加下载');
    }
  });
}

function pauseDownload(id) {
  showToast('暂停下载');
}

function removeDownload(id) {
  fetch('/api/downloads/remove', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({id: id})
  })
  .then(r => r.json())
  .then(d => {
    if (d.success) {
      showToast('已移除');
      loadDownloads();
    }
  });
}
'''

def get_html():
    """返回下载管理页面的HTML"""
    return '''
<!-- 下载管理页面 -->
<div class="page" id="p-downloads">
  <div class="page-header" style="padding:16px;display:flex;justify-content:space-between;align-items:center;">
    <h2 style="font-size:20px;font-weight:600;">下载管理</h2>
    <button class="gbtn" onclick="loadDownloads()">
      <i class="fa-solid fa-refresh"></i> 刷新
    </button>
  </div>
  <div class="download-page" style="padding:0 16px 16px;">
    <div id="download-list">
      <div style="text-align:center;padding:60px;opacity:.5;">
        <i class="fa-solid fa-download" style="font-size:48px;margin-bottom:16px;display:block;opacity:0.3;"></i>
        <p>暂无下载任务</p>
      </div>
    </div>
  </div>
</div>
'''
