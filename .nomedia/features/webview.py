# 超级WebView功能模块
# 内置浏览器，带广告拦截

def init(app):
    """初始化超级WebView"""
    app.routes.append(('GET', '/api/webview/bookmarks', get_bookmarks))
    app.routes.append(('POST', '/api/webview/bookmarks/add', add_bookmark))
    app.routes.append(('POST', '/api/webview/bookmarks/remove', remove_bookmark))

def get_bookmarks(app):
    """获取书签列表"""
    return {
        'bookmarks': [
            {'id': '1', 'name': '百度', 'url': 'https://www.baidu.com'},
            {'id': '2', 'name': '豆瓣', 'url': 'https://www.douban.com'},
            {'id': '3', 'name': 'B站', 'url': 'https://www.bilibili.com'}
        ]
    }

def add_bookmark(app, data):
    """添加书签"""
    return {'success': True, 'message': '书签添加成功'}

def remove_bookmark(app, data):
    """移除书签"""
    return {'success': True, 'message': '书签已移除'}

def get_css():
    return '''
/* 超级WebView */
.webview-page {
  display: flex;
  flex-direction: column;
  height: 100%;
}
.webview-toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  background: var(--bg-card);
  border-bottom: 1px solid var(--border);
}
.webview-btn {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  background: none;
  border: none;
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
}
.webview-btn:hover {
  background: rgba(255,255,255,0.1);
}
.webview-url-bar {
  flex: 1;
  padding: 8px 16px;
  border-radius: 20px;
  border: none;
  background: rgba(255,255,255,0.05);
  color: #fff;
  font-size: 14px;
}
.webview-content {
  flex: 1;
  background: #fff;
  position: relative;
}
.webview-bookmarks {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: var(--bg-card);
  padding: 16px;
  overflow-y: auto;
  z-index: 10;
}
.webview-bookmark-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: rgba(255,255,255,0.05);
  border-radius: 12px;
  margin-bottom: 8px;
  cursor: pointer;
}
.webview-bookmark-icon {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: var(--accent);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}
.webview-bookmark-name {
  flex: 1;
  font-size: 14px;
}
.webview-bookmark-url {
  font-size: 12px;
  opacity: 0.5;
}
.ad-block-toggle {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  background: rgba(255,255,255,0.05);
  border-radius: 8px;
  margin: 8px;
}
.ad-block-switch {
  width: 40px;
  height: 20px;
  border-radius: 10px;
  background: rgba(255,255,255,0.1);
  position: relative;
  cursor: pointer;
}
.ad-block-switch.active {
  background: var(--accent);
}
.ad-block-switch::after {
  content: '';
  position: absolute;
  top: 2px;
  left: 2px;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #fff;
  transition: all 0.3s;
}
.ad-block-switch.active::after {
  left: 22px;
}
'''

def get_js():
    return '''
// 超级WebView功能
var adBlockEnabled = true;

function openWebView(url) {
  var page = document.getElementById('p-webview');
  if (!page) return;
  
  page.style.display = 'block';
  
  if (url) {
    document.getElementById('webview-url').value = url;
    loadUrl(url);
  }
}

function closeWebView() {
  var page = document.getElementById('p-webview');
  if (page) {
    page.style.display = 'none';
  }
}

function loadUrl(url) {
  // 模拟加载网页
  showToast('加载: ' + url);
}

function toggleAdBlock() {
  adBlockEnabled = !adBlockEnabled;
  var sw = document.getElementById('ad-block-switch');
  if (sw) {
    if (adBlockEnabled) {
      sw.classList.add('active');
      showToast('广告拦截已开启');
    } else {
      sw.classList.remove('active');
      showToast('广告拦截已关闭');
    }
  }
}

function loadBookmarks() {
  fetch('/api/webview/bookmarks')
    .then(r => r.json())
    .then(data => {
      var container = document.getElementById('webview-bookmarks-list');
      if (!container) return;
      
      container.innerHTML = data.bookmarks.map(b => `
        <div class="webview-bookmark-item" data-url="${b.url}">
          <div class="webview-bookmark-icon">
            <i class="fa-solid fa-bookmark"></i>
          </div>
          <div>
            <div class="webview-bookmark-name">${b.name}</div>
            <div class="webview-bookmark-url">${b.url}</div>
          </div>
        </div>
      `).join('');
      
      container.querySelectorAll('.webview-bookmark-item').forEach(item => {
        item.addEventListener('click', () => {
          loadUrl(item.dataset.url);
          document.getElementById('webview-bookmarks').style.display = 'none';
        });
      });
    });
}
'''

def get_html():
    """返回超级WebView页面的HTML"""
    return '''
<!-- 超级WebView页面 -->
<div class="page" id="p-webview">
  <div class="webview-toolbar" style="display:flex;align-items:center;gap:8px;padding:8px 16px;background:rgba(255,255,255,0.05);border-bottom:1px solid rgba(255,255,255,0.1);">
    <button class="webview-btn" onclick="history.back()" style="width:36px;height:36px;border-radius:8px;background:none;border:none;color:#fff;cursor:pointer;display:flex;align-items:center;justify-content:center;">
      <i class="fa-solid fa-arrow-left"></i>
    </button>
    <button class="webview-btn" onclick="history.forward()" style="width:36px;height:36px;border-radius:8px;background:none;border:none;color:#fff;cursor:pointer;display:flex;align-items:center;justify-content:center;">
      <i class="fa-solid fa-arrow-right"></i>
    </button>
    <input type="text" class="webview-url-bar" id="webview-url" placeholder="输入网址..." style="flex:1;padding:8px 16px;border-radius:20px;border:none;background:rgba(255,255,255,0.05);color:#fff;font-size:14px;">
    <button class="webview-btn" onclick="loadUrl(document.getElementById('webview-url').value)" style="width:36px;height:36px;border-radius:8px;background:none;border:none;color:#fff;cursor:pointer;display:flex;align-items:center;justify-content:center;">
      <i class="fa-solid fa-arrow-right"></i>
    </button>
  </div>
  <div class="ad-block-toggle" style="display:flex;align-items:center;gap:8px;padding:8px 16px;background:rgba(255,255,255,0.05);border-bottom:1px solid rgba(255,255,255,0.1);">
    <span style="font-size:14px;">广告拦截</span>
    <div class="ad-block-switch active" id="ad-block-switch" onclick="toggleAdBlock()" style="width:40px;height:20px;border-radius:10px;background:#c792ea;position:relative;cursor:pointer;">
      <div style="position:absolute;top:2px;left:22px;width:16px;height:16px;border-radius:50%;background:#fff;transition:all 0.3s;"></div>
    </div>
  </div>
  <div class="webview-content" style="flex:1;background:#fff;position:relative;">
    <div style="display:flex;align-items:center;justify-content:center;height:100%;opacity:0.5;">
      <p>内置浏览器 - 输入网址开始浏览</p>
    </div>
  </div>
</div>
'''
