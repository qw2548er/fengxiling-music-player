# 收藏功能模块
# 管理用户的收藏（电影、音乐、视频等）

import json
import os

def init(app):
    """初始化收藏功能"""
    app.routes.append(('GET', '/api/favorites', get_favorites))
    app.routes.append(('POST', '/api/favorites/add', add_favorite))
    app.routes.append(('POST', '/api/favorites/remove', remove_favorite))
    app.routes.append(('GET', '/api/favorites/check', check_favorite))

def get_favorites(app):
    """获取所有收藏"""
    try:
        fav_file = os.path.join(app.config.get('DATA_DIR', './data'), 'favorites.json')
        if os.path.exists(fav_file):
            with open(fav_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    except Exception as e:
        return []

def add_favorite(app, data):
    """添加收藏"""
    try:
        fav_file = os.path.join(app.config.get('DATA_DIR', './data'), 'favorites.json')
        os.makedirs(os.path.dirname(fav_file), exist_ok=True)
        
        favorites = []
        if os.path.exists(fav_file):
            with open(fav_file, 'r', encoding='utf-8') as f:
                favorites = json.load(f)
        
        # 检查是否已存在
        item_id = data.get('id', '')
        for fav in favorites:
            if fav.get('id') == item_id:
                return {'success': True, 'message': '已收藏'}
        
        # 添加新收藏
        favorites.append({
            'id': item_id,
            'title': data.get('title', ''),
            'cover': data.get('cover', ''),
            'type': data.get('type', 'video'),  # video/music/movie
            'rating': data.get('rating', ''),
            'year': data.get('year', ''),
            'time': data.get('time', 0),
            'url': data.get('url', '')
        })
        
        with open(fav_file, 'w', encoding='utf-8') as f:
            json.dump(favorites, f, ensure_ascii=False, indent=2)
        
        return {'success': True, 'message': '收藏成功'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def remove_favorite(app, data):
    """移除收藏"""
    try:
        fav_file = os.path.join(app.config.get('DATA_DIR', './data'), 'favorites.json')
        if not os.path.exists(fav_file):
            return {'success': True}
        
        with open(fav_file, 'r', encoding='utf-8') as f:
            favorites = json.load(f)
        
        item_id = data.get('id', '')
        favorites = [f for f in favorites if f.get('id') != item_id]
        
        with open(fav_file, 'w', encoding='utf-8') as f:
            json.dump(favorites, f, ensure_ascii=False, indent=2)
        
        return {'success': True, 'message': '已取消收藏'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def check_favorite(app, item_id):
    """检查是否已收藏"""
    try:
        fav_file = os.path.join(app.config.get('DATA_DIR', './data'), 'favorites.json')
        if not os.path.exists(fav_file):
            return {'favorited': False}
        
        with open(fav_file, 'r', encoding='utf-8') as f:
            favorites = json.load(f)
        
        for fav in favorites:
            if fav.get('id') == item_id:
                return {'favorited': True}
        
        return {'favorited': False}
    except Exception:
        return {'favorited': False}

def get_css():
    """返回收藏功能的CSS"""
    return '''
/* 收藏功能 */
.favorite-btn {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: rgba(0,0,0,0.6);
  border: none;
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  transition: all 0.3s;
  z-index: 10;
}
.favorite-btn:hover {
  background: rgba(255,100,100,0.8);
  transform: scale(1.1);
}
.favorite-btn.favorited {
  color: #ff4444;
}
.favorites-page {
  padding: 16px;
}
.favorites-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 12px;
}
'''

def get_js():
    """返回收藏功能的JS"""
    return '''
// 收藏功能
function toggleFavorite(id, title, cover, type) {
  fetch('/api/favorites/check?item_id=' + id)
    .then(r => r.json())
    .then(data => {
      if (data.favorited) {
        // 取消收藏
        fetch('/api/favorites/remove', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({id: id})
        })
        .then(r => r.json())
        .then(d => {
          if (d.success) {
            showToast('已取消收藏');
            updateFavoriteButton(id, false);
          }
        });
      } else {
        // 添加收藏
        fetch('/api/favorites/add', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            id: id,
            title: title,
            cover: cover,
            type: type || 'video'
          })
        })
        .then(r => r.json())
        .then(d => {
          if (d.success) {
            showToast('收藏成功');
            updateFavoriteButton(id, true);
          }
        });
      }
    });
}

function updateFavoriteButton(id, favorited) {
  var btn = document.querySelector('[data-fav-id="' + id + '"]');
  if (btn) {
    if (favorited) {
      btn.classList.add('favorited');
      btn.innerHTML = '<i class="fa-solid fa-heart"></i>';
    } else {
      btn.classList.remove('favorited');
      btn.innerHTML = '<i class="fa-regular fa-heart"></i>';
    }
  }
}

function showToast(msg) {
  var toast = document.createElement('div');
  toast.style.cssText = 'position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);background:rgba(0,0,0,0.8);color:#fff;padding:12px 24px;border-radius:8px;z-index:9999;pointer-events:none;';
  toast.textContent = msg;
  document.body.appendChild(toast);
  setTimeout(() => toast.remove(), 2000);
}

// 【修补】收藏页渲染：原来 loadFavorites 只有调用、没有定义，
// 点「刷新」或进入收藏页时没有任何反应。这里补上真实拉取与渲染。
function loadFavorites() {
  fetch('/api/favorites', { cache: 'no-store' })
    .then(function (r) { return r.json(); })
    .then(function (resp) {
      var list = Array.isArray(resp) ? resp : ((resp && resp.records) || []);
      var box = document.getElementById('favorites-list');
      if (!box) return;
      if (!list || !list.length) {
        box.innerHTML = '<div style="grid-column:1/-1;text-align:center;padding:60px;opacity:.5">' +
          '<i class="fa-solid fa-heart" style="font-size:48px;margin-bottom:16px;display:block;opacity:0.3;"></i>' +
          '<p>暂无收藏内容</p>' +
          '<p style="font-size:12px;margin-top:8px;opacity:0.7;">点击视频右上角的爱心按钮收藏</p></div>';
        return;
      }
      // 用 DOM 构建卡片，避免字符串拼接里的引号/转义问题
      box.innerHTML = '';
      list.forEach(function (f) {
        var card = document.createElement('div');
        card.className = 'fav-card';
        card.style.cssText = 'background:rgba(255,255,255,.05);border-radius:12px;overflow:hidden;cursor:pointer';
        var cov = document.createElement('div');
        cov.className = 'fav-cover';
        cov.style.cssText = 'height:110px;display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,#667eea,#764ba2)';
        if (f.cover) {
          var im = document.createElement('img');
          im.src = f.cover;
          im.style.cssText = 'width:100%;height:100%;object-fit:cover';
          im.onerror = function () { this.style.display = 'none'; };
          cov.appendChild(im);
        } else {
          var ic = document.createElement('i');
          ic.className = 'fa-solid fa-film';
          ic.style.cssText = 'font-size:34px;opacity:.35';
          cov.appendChild(ic);
        }
        var body = document.createElement('div');
        body.style.cssText = 'padding:8px 10px';
        var tt = document.createElement('div');
        tt.style.cssText = 'font-size:13px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis';
        tt.textContent = f.title || '';
        var meta = document.createElement('div');
        meta.style.cssText = 'font-size:11px;opacity:.55;margin-top:4px';
        meta.textContent = (f.type || 'video') + (f.year ? (' · ' + f.year) : '');
        var btn = document.createElement('button');
        btn.className = 'gbtn';
        btn.style.cssText = 'margin-top:6px;font-size:11px;padding:3px 8px';
        btn.textContent = '取消收藏';
        btn.onclick = function () { removeFavoriteById(f.id || ''); };
        body.appendChild(tt); body.appendChild(meta); body.appendChild(btn);
        card.appendChild(cov); card.appendChild(body);
        box.appendChild(card);
      });
    })
    .catch(function () {});
}

// 【修补】取消收藏后刷新列表
function removeFavoriteById(id) {
  fetch('/api/favorites/remove', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({id: id})
  })
  .then(function (r) { return r.json(); })
  .then(function (d) {
    if (d && d.success) { showToast('已取消收藏'); loadFavorites(); }
    else { showToast('操作失败'); }
  })
  .catch(function () { showToast('操作失败'); });
}

// 进入收藏页时自动加载一次
(function () {
  try {
    document.addEventListener('click', function (ev) {
      var t = ev.target;
      while (t && t !== document.body) {
        if (t.getAttribute && t.getAttribute('data-p') === 'favorites') { setTimeout(loadFavorites, 60); return; }
        t = t.parentNode;
      }
    }, true);
  } catch (e) {}
})();
'''

def get_html():
    """返回收藏页面的HTML"""
    return '''
<!-- 收藏页面 -->
<div class="page" id="p-favorites">
  <div class="page-header" style="padding:16px;display:flex;justify-content:space-between;align-items:center;">
    <h2 style="font-size:20px;font-weight:600;">我的收藏</h2>
    <button class="gbtn" onclick="loadFavorites()">
      <i class="fa-solid fa-refresh"></i> 刷新
    </button>
  </div>
  <div class="favorites-page" style="padding:0 16px 16px;">
    <div class="favorites-grid" id="favorites-list" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:12px;">
      <div style="grid-column:1/-1;text-align:center;padding:60px;opacity:.5;">
        <i class="fa-solid fa-heart" style="font-size:48px;margin-bottom:16px;display:block;opacity:0.3;"></i>
        <p>暂无收藏内容</p>
        <p style="font-size:12px;margin-top:8px;opacity:0.7;">点击视频右上角的爱心按钮收藏</p>
      </div>
    </div>
  </div>
</div>
'''
