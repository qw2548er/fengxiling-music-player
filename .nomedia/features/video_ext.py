# 在线影视增强模块
# 播放器工具条：下载按钮（直链 mp4 可下，m3u8 给出明确提示）

def init(app):
    """本模块只注入前端，不需要额外路由"""
    return None


def get_css():
    return '''
/* 在线影视增强：分类页卡片 + 工具条 */
.danmu-cat-page-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(118px, 1fr));
  gap: 12px;
}
.danmu-cat-card { cursor: pointer; }
.danmu-cat-cover {
  width: 100%;
  padding-top: 140%;
  border-radius: 10px;
  background-color: rgba(255,255,255,.06);
  background-size: cover;
  background-position: center;
}
.danmu-cat-title { font-size: 13px; margin-top: 6px; line-height: 1.35; }
.danmu-cat-meta { font-size: 11px; opacity: .55; margin-top: 2px; }
'''


def get_js():
    return '''
// ====================== 在线影视增强：视频下载 ======================
function videoExtToast(msg) {
  if (typeof danmuToast === 'function') { danmuToast(msg); return; }
  var el = document.createElement('div');
  el.className = 'video-ext-toast';
  el.textContent = msg;
  document.body.appendChild(el);
  setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 1800);
}

function downloadCurrentVideo() {
  var vid = document.getElementById('ov-player');
  var url = (vid && vid.src) ? vid.src : '';
  if (!url) { videoExtToast('还没有正在播放的视频'); return; }
  if (url.indexOf('blob:') === 0) {
    videoExtToast('当前是分片播放（m3u8），暂不支持下载，请换用 mp4 直链的源');
    return;
  }
  var pure = url.split('?')[0].toLowerCase();
  if (pure.indexOf('.m3u8') !== -1) {
    videoExtToast('m3u8 是分片流，暂不支持直接下载，请换用 mp4 直链的源');
    return;
  }
  var titleEl = document.getElementById('ov-title');
  var title = titleEl ? (titleEl.textContent || '').trim() : '视频';
  var epEl = document.getElementById('danmu-current-episode');
  var ep = epEl ? (epEl.textContent || '').trim() : '';
  var name = title + (ep ? '_' + ep : '');
  videoExtToast('已开始下载：' + name);
  window.location.href = '/api/download_video?url=' + encodeURIComponent(url) + '&name=' + encodeURIComponent(name);
}

function videoExtToolbar() {
  var header = document.querySelector('.danmu-player-header');
  var tools = document.getElementById('danmu-player-tools');
  if (!header) return;
  if (!tools) {
    tools = document.createElement('div');
    tools.id = 'danmu-player-tools';
    tools.className = 'video-ext-tools';
    header.appendChild(tools);
  }
  if (!document.getElementById('video-download-btn')) {
    var btn = document.createElement('button');
    btn.id = 'video-download-btn';
    btn.className = 'video-ext-btn';
    btn.innerHTML = '<i class="fa-solid fa-download"></i>下载';
    btn.onclick = function (e) { if (e) e.stopPropagation(); downloadCurrentVideo(); };
    tools.appendChild(btn);
  }
}

// ====================== 在线影视：电视剧 / 短剧 分类页 ======================
function videoExtCatGrid(kind) {
  return document.getElementById(kind === 'short' ? 'danmu-short-grid' : 'danmu-tv-grid');
}

function loadCategoryPage(kind, force) {
  var grid = videoExtCatGrid(kind);
  if (!grid) return;
  if (!force && grid.dataset.loaded === '1') return;
  if (!force && grid.dataset.loading === '1') return;
  grid.dataset.loading = '1';
  var keyword = kind === 'short' ? '短剧' : '电视剧';
  var url = '/api/search_video?keyword=' + encodeURIComponent(keyword) + '&limit=20';
  if (kind === 'short') url += '&include_short=1';
  fetch(url)
    .then(function (r) { return r.json(); })
    .then(function (d) {
      delete grid.dataset.loading;
      var videos = (d && d.videos) ? d.videos : [];
      if (!videos.length) {
        grid.innerHTML = '<div class="cast-empty">没有搜到内容，可能是采集源暂时不可用。</div>';
        return;
      }
      grid.innerHTML = videos.map(function (v) {
        return '<div class="danmu-cat-card" data-vid="' + v.id + '">' +
          '<div class="danmu-cat-cover"' + (v.cover ? ' style="background-image:url(' + v.cover + ')"' : '') + '></div>' +
          '<div class="danmu-cat-title">' + (v.title || '') + '</div>' +
          '<div class="danmu-cat-meta">' + (v.year || '') + ' ' + (v.author || '') + '</div>' +
          '</div>';
      }).join('');
      grid.dataset.loaded = '1';
      var cards = grid.querySelectorAll('.danmu-cat-card');
      for (var i = 0; i < cards.length; i++) {
        cards[i].addEventListener('click', (function (item) {
          return function () {
            if (typeof playOnlineVideo === 'function') playOnlineVideo(item);
          };
        })(videos[i]));
      }
    })
    .catch(function (e) {
      delete grid.dataset.loading;
      grid.innerHTML = '<div class="cast-empty">加载失败：' + e + '</div>';
    });
}

function videoExtCatWatch() {
  setInterval(function () {
    var tv = document.getElementById('danmu-tv-page');
    if (tv && tv.offsetParent !== null) loadCategoryPage('tv');
    var sp = document.getElementById('danmu-short-page');
    if (sp && sp.offsetParent !== null) loadCategoryPage('short');
  }, 1500);
}

setTimeout(videoExtCatWatch, 2000);

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', videoExtToolbar);
} else {
  videoExtToolbar();
}
setTimeout(videoExtToolbar, 1200);
setTimeout(videoExtToolbar, 3000);
'''
