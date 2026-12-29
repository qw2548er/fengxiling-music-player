# 视频源设置持久化加固模块
# 解决：超时时间/并发数/启用的源/AI 找出来的源被重置回初始状态。
# 做法：改动自动落盘、只合并不退全、后端配置丢失时用浏览器备份自动恢复。

def init(app):
    """只注入前端，不需要额外路由"""
    return None


def get_css():
    return '''
.video-settings-hint { font-size: 11px; opacity: .6; margin-top: 6px; }
.video-settings-hint.error { color: #ff6b6b; opacity: .9; }
'''


def get_js():
    return '''
// ====================== 视频源设置持久化加固 ======================
var FXL_SETTINGS_MIRROR = 'fxl_video_settings_backup';
var fxlSettingsSnap = null;
var fxlAutoSaveTimer = null;
var fxlSaving = false;

function fxlSettingsSnapshot() {
  try { return JSON.stringify(videoSettings); } catch (e) { return null; }
}

function fxlMirrorWrite() {
  try { localStorage.setItem(FXL_SETTINGS_MIRROR, JSON.stringify(videoSettings)); } catch (e) {}
}

function fxlMirrorRead() {
  try {
    var raw = localStorage.getItem(FXL_SETTINGS_MIRROR);
    return raw ? JSON.parse(raw) : null;
  } catch (e) { return null; }
}

function fxlHint(msg, isError) {
  var el = document.getElementById('videoSettingsHint');
  if (!el) return;
  el.textContent = msg;
  if (isError) el.classList.add('error');
  else el.classList.remove('error');
}

function fxlApplySettings(s) {
  if (!s) return;
  videoSettings.sources = (Array.isArray(s.sources) && s.sources.length > 0)
    ? s.sources : JSON.parse(JSON.stringify(defaultVideoSources));
  if (s.timeout) videoSettings.timeout = s.timeout;
  if (s.concurrency) videoSettings.concurrency = s.concurrency;
  if (s.pageSize) videoSettings.pageSize = s.pageSize;
}

// 覆盖原实现：读取时不再静默退回默认值，且后端配置丢失时用浏览器备份自动恢复
function loadVideoSettings() {
  return fetch('/api/video/settings', { cache: 'no-store' })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var mirror = fxlMirrorRead();
      if (d && d.success && d.settings) {
        if (!d.exists && mirror) {
          // 后端配置文件不见了（比如重新解压了一份），用浏览器里的备份恢复并回写
          fxlApplySettings(mirror);
          renderVideoSourcesList();
          updateVideoSettingsUI();
          fxlSettingsSnap = null;
          saveVideoSettings(true);
          fxlHint('已用浏览器备份恢复上次的设置并回写到 data/video_settings.json');
        } else {
          fxlApplySettings(d.settings);
          renderVideoSourcesList();
          updateVideoSettingsUI();
          fxlSettingsSnap = fxlSettingsSnapshot();
          fxlHint(d.savedAt ? ('上次保存：' + d.savedAt) : '尚未保存过，当前是默认设置');
        }
      } else {
        fxlApplySettings(mirror);
        renderVideoSourcesList();
        updateVideoSettingsUI();
        fxlSettingsSnap = fxlSettingsSnapshot();
      }
    })
    .catch(function () {
      fxlApplySettings(fxlMirrorRead());
      renderVideoSourcesList();
      updateVideoSettingsUI();
      fxlSettingsSnap = fxlSettingsSnapshot();
      fxlHint('后端没连上，先用浏览器备份显示', true);
    });
}

// 覆盖原实现：silent=true 时不弹窗（自动保存用），并写浏览器备份
function saveVideoSettings(silent) {
  if (typeof silent !== 'boolean') silent = false;
  if (fxlSaving) return Promise.resolve();
  fxlSaving = true;
  fxlMirrorWrite();
  var payload = {
    sources: videoSettings.sources,
    timeout: videoSettings.timeout,
    concurrency: videoSettings.concurrency,
    pageSize: videoSettings.pageSize
  };
  return fetch('/api/video/settings', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      fxlSaving = false;
      if (d && d.success) {
        fxlSettingsSnap = fxlSettingsSnapshot();
        var when = d.savedAt ? ('，' + d.savedAt) : '';
        if (d.ignoredEmptySources) {
          fxlHint('本次提交的源列表是空的，已保留原有设置' + when);
        } else {
          fxlHint('设置已自动保存' + when + '（data/video_settings.json）');
        }
        if (!silent) alert('视频源设置已保存，搜索将按此设置执行！');
      } else {
        fxlHint('保存失败：' + ((d && d.error) || '未知错误'), true);
        if (!silent) alert('保存失败：' + ((d && d.error) || '未知错误'));
      }
    })
    .catch(function (e) {
      fxlSaving = false;
      fxlHint('保存失败：' + e, true);
      if (!silent) alert('保存失败：' + e);
    });
}

function fxlAutoSave() {
  clearTimeout(fxlAutoSaveTimer);
  fxlAutoSaveTimer = setTimeout(function () { saveVideoSettings(true); }, 500);
}

// 任何改动（滑块、勾选框、AI 找源加进来的新源）都会自动落盘
setInterval(function () {
  if (typeof videoSettings === 'undefined') return;
  var s = fxlSettingsSnapshot();
  if (s === null) return;
  if (fxlSettingsSnap === null) { fxlSettingsSnap = s; return; }
  if (s !== fxlSettingsSnap) fxlAutoSave();
}, 2000);

// 打开「我的」页面时重新从后端拉一次，保证看到的就是存下来的
setInterval(function () {
  var my = document.getElementById('danmu-my-page');
  if (!my) return;
  var visible = (my.style.display !== 'none');
  if (visible && my.getAttribute('data-fxl-loaded') !== '1') {
    my.setAttribute('data-fxl-loaded', '1');
    loadVideoSettings();
  } else if (!visible) {
    my.removeAttribute('data-fxl-loaded');
  }
}, 1200);
'''
