# 弹幕系统功能模块
# 视频播放时显示弹幕：后端真实存取 + 前端滚动渲染（不再使用假数据）

import os
import json
import time
import threading

_LOCK = threading.Lock()
_MAX_PER_VIDEO = 500
_MAX_LEN = 60


def _data_file(app):
    try:
        data_dir = (getattr(app, 'config', {}) or {}).get('DATA_DIR')
    except Exception:
        data_dir = None
    if not data_dir:
        data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
    try:
        os.makedirs(data_dir, exist_ok=True)
    except Exception:
        pass
    return os.path.join(data_dir, 'danmaku.json')


def _load(app):
    path = _data_file(app)
    if not os.path.exists(path):
        return {}
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save(app, data):
    path = _data_file(app)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


def init(app):
    """初始化弹幕系统"""
    app.routes.append(('GET', '/api/danmaku', get_danmaku))
    app.routes.append(('POST', '/api/danmaku/add', add_danmaku))


def get_danmaku(app, video_id=None):
    """获取某个视频的弹幕（按时间升序）"""
    key = (video_id or '').strip()
    if not key:
        return {'video_id': '', 'danmakus': [], 'total': 0}
    with _LOCK:
        data = _load(app)
    items = data.get(key) or []
    items = sorted(items, key=lambda x: x.get('time', 0))
    return {'video_id': key, 'danmakus': items, 'total': len(items)}


def add_danmaku(app, data=None):
    """新增一条弹幕并持久化到 data/danmaku.json"""
    if not isinstance(data, dict):
        return {'success': False, 'error': '参数格式错误'}
    key = str(data.get('video_id') or '').strip()
    text = str(data.get('text') or '').strip()
    if not key or not text:
        return {'success': False, 'error': '缺少 video_id 或 text'}
    if len(text) > _MAX_LEN:
        text = text[:_MAX_LEN]
    try:
        t = float(data.get('time') or 0)
    except (TypeError, ValueError):
        t = 0.0
    color = str(data.get('color') or '#ffffff')
    mode = str(data.get('mode') or 'scroll')
    item = {'time': round(max(0.0, t), 2), 'text': text, 'color': color, 'mode': mode, 'ts': int(time.time())}
    with _LOCK:
        store = _load(app)
        lst = store.get(key) or []
        lst.append(item)
        if len(lst) > _MAX_PER_VIDEO:
            lst = lst[-_MAX_PER_VIDEO:]
        store[key] = lst
        _save(app, store)
    return {'success': True, 'danmaku': item, 'total': len(lst)}


def get_css():
    return '''
/* 弹幕系统：滚动弹幕层 + 播放器工具条 */
.danmu-layer {
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  height: 72%;
  overflow: hidden;
  pointer-events: none;
  z-index: 6;
}
.danmu-item {
  position: absolute;
  left: 100%;
  white-space: nowrap;
  font-size: 15px;
  font-weight: 600;
  text-shadow: 0 1px 3px rgba(0,0,0,.95);
  will-change: transform;
}
.video-ext-tools {
  display: flex;
  align-items: center;
  gap: 8px;
}
.video-ext-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 5px 10px;
  font-size: 12px;
  border-radius: 999px;
  border: 1px solid rgba(255,255,255,.18);
  background: rgba(255,255,255,.06);
  color: var(--text-primary, #eee);
  cursor: pointer;
}
.video-ext-btn.active {
  border-color: var(--accent, #e2af6b);
  color: var(--accent, #e2af6b);
}
.video-ext-toast {
  position: fixed;
  left: 50%;
  bottom: 96px;
  transform: translateX(-50%);
  background: rgba(0,0,0,.82);
  color: #fff;
  font-size: 13px;
  padding: 8px 16px;
  border-radius: 999px;
  z-index: 99999;
  pointer-events: none;
}
'''


def get_js():
    return '''
// ====================== 弹幕系统（真实渲染） ======================
var danmuState = { enabled: true, key: '', list: [], lastIndex: 0, lastTime: 0, layer: null, timer: null };

function danmuToast(msg) {
  var el = document.createElement('div');
  el.className = 'video-ext-toast';
  el.textContent = msg;
  document.body.appendChild(el);
  setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 1800);
}

function danmuVideoKey() {
  var titleEl = document.getElementById('ov-title');
  var title = titleEl ? (titleEl.textContent || '').trim() : '';
  if (!title || title.indexOf('欢迎使用') === 0) return '';
  var epEl = document.getElementById('danmu-current-episode');
  var ep = epEl ? (epEl.textContent || '').trim() : '';
  return title + '|' + ep;
}

function danmuEnsureLayer() {
  var vid = document.getElementById('ov-player');
  if (!vid || !vid.parentElement) return null;
  var parent = vid.parentElement;
  try {
    if (window.getComputedStyle(parent).position === 'static') parent.style.position = 'relative';
  } catch (e) {}
  var layer = document.getElementById('danmu-layer');
  if (!layer) {
    layer = document.createElement('div');
    layer.id = 'danmu-layer';
    layer.className = 'danmu-layer';
    parent.appendChild(layer);
  }
  danmuState.layer = layer;
  if (layer.style.display === 'none') layer.style.display = 'block';
  return layer;
}

function danmuLoad() {
  var key = danmuVideoKey();
  danmuEnsureLayer();
  if (!key) {
    danmuState.key = '';
    danmuState.list = [];
    if (danmuState.layer) danmuState.layer.innerHTML = '';
    return;
  }
  danmuState.key = key;
  fetch('/api/danmaku?video_id=' + encodeURIComponent(key))
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var list = (d && d.danmakus) ? d.danmakus : [];
      list.sort(function (a, b) { return (a.time || 0) - (b.time || 0); });
      danmuState.list = list;
      danmuState.lastIndex = 0;
      danmuState.lastTime = 0;
      if (danmuState.layer) danmuState.layer.innerHTML = '';
      danmuToast('已加载 ' + list.length + ' 条弹幕');
    })
    .catch(function () {
      danmuState.list = [];
    });
}

function danmuSpawn(item, mine) {
  var layer = danmuState.layer || danmuEnsureLayer();
  if (!layer || !item) return;
  var el = document.createElement('div');
  el.className = 'danmu-item';
  el.textContent = item.text || '';
  el.style.color = item.color || '#ffffff';
  if (mine) el.style.fontWeight = '700';
  el.style.top = (4 + Math.random() * 62) + '%';
  layer.appendChild(el);
  var width = layer.clientWidth || 600;
  var dur = 8 + Math.random() * 4;
  el.style.transition = 'transform ' + dur + 's linear';
  requestAnimationFrame(function () {
    el.style.transform = 'translateX(-' + (width + el.offsetWidth + 30) + 'px)';
  });
  setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, (dur + 0.5) * 1000);
}

function danmuTick() {
  var vid = document.getElementById('ov-player');
  if (!vid || !danmuState.enabled || !danmuState.layer) return;
  var t = vid.currentTime || 0;
  if (t + 0.5 < danmuState.lastTime) {
    danmuState.lastIndex = 0;
    danmuState.lastTime = 0;
    danmuState.layer.innerHTML = '';
  }
  danmuState.lastTime = t;
  var list = danmuState.list;
  while (danmuState.lastIndex < list.length && (list[danmuState.lastIndex].time || 0) <= t) {
    danmuSpawn(list[danmuState.lastIndex], false);
    danmuState.lastIndex++;
  }
}

function danmuToggle() {
  danmuState.enabled = !danmuState.enabled;
  var layer = danmuState.layer;
  if (layer) layer.style.display = danmuState.enabled ? 'block' : 'none';
  var btn = document.getElementById('danmu-toggle-btn');
  if (btn) {
    if (danmuState.enabled) btn.classList.add('active');
    else btn.classList.remove('active');
  }
  danmuToast(danmuState.enabled ? '弹幕已开启' : '弹幕已关闭');
}

function danmuSend() {
  var input = document.querySelector('.danmu-danmu-input');
  if (!input) return;
  var text = (input.value || '').trim();
  if (!text) { danmuToast('请输入弹幕内容'); return; }
  var key = danmuState.key || danmuVideoKey();
  if (!key) { danmuToast('请先打开一部影片'); return; }
  var vid = document.getElementById('ov-player');
  var payload = {
    video_id: key,
    text: text,
    time: vid ? (vid.currentTime || 0) : 0,
    color: '#ffffff',
    mode: 'scroll'
  };
  fetch('/api/danmaku/add', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      if (d && d.success) {
        input.value = '';
        var cnt = document.querySelector('.danmu-danmu-count');
        if (cnt) cnt.textContent = '0/50';
        var item = d.danmaku || payload;
        danmuState.list.push(item);
        danmuState.list.sort(function (a, b) { return (a.time || 0) - (b.time || 0); });
        danmuState.lastIndex = 0;
        danmuState.lastTime = 0;
        danmuSpawn(item, true);
        danmuToast('弹幕已发送（第 ' + (d.total || danmuState.list.length) + ' 条）');
      } else {
        danmuToast('发送失败：' + ((d && d.error) || '未知错误'));
      }
    })
    .catch(function () { danmuToast('发送失败，请检查服务是否在运行'); });
}

function danmuPlayerToolbar() {
  var header = document.querySelector('.danmu-player-header');
  if (!header || document.getElementById('danmu-player-tools')) return;
  var tools = document.createElement('div');
  tools.id = 'danmu-player-tools';
  tools.className = 'video-ext-tools';
  var btn = document.createElement('button');
  btn.id = 'danmu-toggle-btn';
  btn.className = 'video-ext-btn active';
  btn.innerHTML = '<i class="fa-solid fa-closed-captioning"></i>弹幕';
  btn.onclick = function (e) { if (e) e.stopPropagation(); danmuToggle(); };
  tools.appendChild(btn);
  header.appendChild(tools);
}

function danmuInit() {
  danmuPlayerToolbar();
  danmuEnsureLayer();

  var sendBtn = document.querySelector('.danmu-send-btn');
  if (sendBtn && !sendBtn.dataset.bound) {
    sendBtn.dataset.bound = '1';
    sendBtn.addEventListener('click', function (e) { e.stopPropagation(); danmuSend(); });
  }
  var input = document.querySelector('.danmu-danmu-input');
  if (input && !input.dataset.bound) {
    input.dataset.bound = '1';
    input.addEventListener('keydown', function (e) { if (e.key === 'Enter') danmuSend(); });
    input.addEventListener('input', function () {
      var cnt = document.querySelector('.danmu-danmu-count');
      if (cnt) cnt.textContent = this.value.length + '/50';
    });
  }

  var vid = document.getElementById('ov-player');
  if (vid && !vid.dataset.danmuBound) {
    vid.dataset.danmuBound = '1';
    vid.addEventListener('play', function () {
      danmuEnsureLayer();
      var k = danmuVideoKey();
      if (k && k !== danmuState.key) danmuLoad();
    });
    vid.addEventListener('loadedmetadata', function () { danmuEnsureLayer(); });
  }

  if (!danmuState.timer) danmuState.timer = setInterval(danmuTick, 200);
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', danmuInit);
} else {
  danmuInit();
}
setTimeout(danmuInit, 1200);
setTimeout(danmuInit, 3000);
'''
