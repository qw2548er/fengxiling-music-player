# 直播功能模块
# 在线直播

def init(app):
    """初始化直播功能"""
    app.routes.append(('GET', '/api/live/channels', get_live_channels))
    app.routes.append(('GET', '/api/live/categories', get_live_categories))

def get_live_channels(app, category='all'):
    """获取直播频道列表"""
    channels = [
        {'id': 'cctv1', 'name': 'CCTV-1 综合', 'cover': '', 'url': '', 'category': '央视'},
        {'id': 'cctv5', 'name': 'CCTV-5 体育', 'cover': '', 'url': '', 'category': '央视'},
        {'id': 'hunan', 'name': '湖南卫视', 'cover': '', 'url': '', 'category': '卫视'},
        {'id': 'zhejiang', 'name': '浙江卫视', 'cover': '', 'url': '', 'category': '卫视'},
    ]
    
    if category != 'all':
        channels = [c for c in channels if c['category'] == category]
    
    return {'channels': channels}

def get_live_categories(app):
    """获取直播分类"""
    return {
        'categories': [
            {'id': 'all', 'name': '全部'},
            {'id': '央视', 'name': '央视'},
            {'id': '卫视', 'name': '卫视'},
            {'id': '地方', 'name': '地方台'},
            {'id': '港澳台', 'name': '港澳台'},
            {'id': '海外', 'name': '海外'}
        ]
    }

def get_css():
    return '''
/* 直播功能 */
.live-page {
  padding: 16px;
}
.live-category-tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
  overflow-x: auto;
  padding-bottom: 8px;
}
.live-category-tab {
  padding: 6px 16px;
  border-radius: 20px;
  background: rgba(255,255,255,0.05);
  border: none;
  color: #fff;
  cursor: pointer;
  white-space: nowrap;
  font-size: 13px;
  transition: all 0.3s;
}
.live-category-tab.active {
  background: var(--accent);
}
.live-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: 12px;
}
.live-card {
  background: rgba(255,255,255,0.05);
  border-radius: 12px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s;
}
.live-card:hover {
  transform: translateY(-4px);
  background: rgba(255,255,255,0.1);
}
.live-cover {
  width: 100%;
  aspect-ratio: 16/9;
  background: linear-gradient(135deg, #667eea, #764ba2);
  position: relative;
}
.live-badge {
  position: absolute;
  top: 8px;
  right: 8px;
  padding: 2px 8px;
  background: #ff4444;
  border-radius: 4px;
  font-size: 10px;
  font-weight: 600;
  color: #fff;
}
.live-info {
  padding: 8px;
}
.live-name {
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
'''

def get_js():
    return '''
// 直播功能
function loadLiveCategories() {
  fetch('/api/live/categories')
    .then(r => r.json())
    .then(data => {
      var tabs = document.getElementById('live-category-tabs');
      if (!tabs) return;
      
      tabs.innerHTML = data.categories.map(c => `
        <button class="live-category-tab ${c.id === 'all' ? 'active' : ''}" data-id="${c.id}">
          ${c.name}
        </button>
      `).join('');
      
      tabs.querySelectorAll('.live-category-tab').forEach(tab => {
        tab.addEventListener('click', () => {
          tabs.querySelectorAll('.live-category-tab').forEach(t => t.classList.remove('active'));
          tab.classList.add('active');
          loadLiveChannels(tab.dataset.id);
        });
      });
    });
}

function loadLiveChannels(category) {
  fetch('/api/live/channels?category=' + (category || 'all'))
    .then(r => r.json())
    .then(data => {
      var grid = document.getElementById('live-grid');
      if (!grid) return;
      
      grid.innerHTML = data.channels.map(c => `
        <div class="live-card" data-id="${c.id}">
          <div class="live-cover">
            <div class="live-badge">直播</div>
          </div>
          <div class="live-info">
            <div class="live-name">${c.name}</div>
          </div>
        </div>
      `).join('');
      
      grid.querySelectorAll('.live-card').forEach(card => {
        card.addEventListener('click', () => {
          playLive(card.dataset.id);
        });
      });
    });
}

function playLive(channelId) {
  showToast('正在播放: ' + channelId);
}
'''

def get_html():
    """返回直播页面的HTML"""
    return '''
<!-- 直播页面 -->
<div class="page" id="p-live">
  <div class="page-header" style="padding:16px;">
    <h2 style="font-size:20px;font-weight:600;">电视直播</h2>
  </div>
  <div class="live-page" style="padding:0 16px 16px;">
    <div class="live-category-tabs" id="live-category-tabs" style="display:flex;gap:8px;margin-bottom:16px;overflow-x:auto;padding-bottom:8px;">
      <button class="live-category-tab active" data-id="all">全部</button>
    </div>
    <div class="live-grid" id="live-grid" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:12px;">
      <div style="grid-column:1/-1;text-align:center;padding:60px;opacity:.5;">
        <i class="fa-solid fa-tv" style="font-size:48px;margin-bottom:16px;display:block;opacity:0.3;"></i>
        <p>正在加载直播频道...</p>
      </div>
    </div>
  </div>
</div>
'''
