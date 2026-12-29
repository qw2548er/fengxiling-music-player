# 缓存管理功能模块
# 清理缓存、查看缓存大小

import os

def init(app):
    """初始化缓存管理"""
    app.routes.append(('GET', '/api/cache/info', get_cache_info))
    app.routes.append(('POST', '/api/cache/clear', clear_cache))

def get_cache_info(app):
    """获取缓存信息"""
    cache_dirs = [
        './cache',
        './temp',
        './downloads/temp',
        './memory_lib/temp'
    ]
    
    total_size = 0
    cache_items = []
    
    for dir_path in cache_dirs:
        if os.path.exists(dir_path):
            dir_size = get_dir_size(dir_path)
            total_size += dir_size
            cache_items.append({
                'name': dir_path,
                'size': dir_size,
                'size_mb': round(dir_size / 1024 / 1024, 2)
            })
    
    return {
        'total_size': total_size,
        'total_size_mb': round(total_size / 1024 / 1024, 2),
        'items': cache_items
    }

def clear_cache(app):
    """清理缓存"""
    cache_dirs = [
        './cache',
        './temp',
        './downloads/temp'
    ]
    
    cleared = 0
    for dir_path in cache_dirs:
        if os.path.exists(dir_path):
            for filename in os.listdir(dir_path):
                file_path = os.path.join(dir_path, filename)
                try:
                    if os.path.isfile(file_path):
                        size = os.path.getsize(file_path)
                        os.remove(file_path)
                        cleared += size
                except Exception:
                    pass
    
    return {
        'success': True,
        'message': f'已清理 {round(cleared / 1024 / 1024, 2)} MB 缓存'
    }

def get_dir_size(path):
    """获取目录大小"""
    total = 0
    try:
        for entry in os.scandir(path):
            if entry.is_file():
                total += entry.stat().st_size
            elif entry.is_dir():
                total += get_dir_size(entry.path)
    except Exception:
        pass
    return total

def get_css():
    return '''
/* 缓存管理 */
.cache-page {
  padding: 24px;
}
.cache-summary {
  background: linear-gradient(135deg, #667eea, #764ba2);
  border-radius: 16px;
  padding: 32px;
  text-align: center;
  margin-bottom: 24px;
}
.cache-summary-size {
  font-size: 48px;
  font-weight: 700;
  color: #fff;
}
.cache-summary-label {
  font-size: 14px;
  color: rgba(255,255,255,0.8);
  margin-top: 8px;
}
.cache-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: rgba(255,255,255,0.05);
  border-radius: 12px;
  margin-bottom: 8px;
}
.cache-item-icon {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  background: rgba(255,255,255,0.1);
  display: flex;
  align-items: center;
  justify-content: center;
}
.cache-item-info {
  flex: 1;
}
.cache-item-name {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 4px;
}
.cache-item-size {
  font-size: 12px;
  opacity: 0.7;
}
.clear-cache-btn {
  width: 100%;
  padding: 16px;
  border-radius: 12px;
  border: none;
  background: #ff4444;
  color: #fff;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  margin-top: 24px;
  transition: all 0.3s;
}
.clear-cache-btn:hover {
  background: #ff6666;
}
.clear-cache-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
'''

def get_js():
    return '''
// 缓存管理功能
function loadCacheInfo() {
  fetch('/api/cache/info')
    .then(r => r.json())
    .then(data => {
      var sizeEl = document.getElementById('cache-total-size');
      if (sizeEl) {
        sizeEl.textContent = data.total_size_mb + ' MB';
      }
      
      var listEl = document.getElementById('cache-items-list');
      if (listEl) {
        listEl.innerHTML = data.items.map(item => `
          <div class="cache-item">
            <div class="cache-item-icon">
              <i class="fa-solid fa-folder-open"></i>
            </div>
            <div class="cache-item-info">
              <div class="cache-item-name">${item.name}</div>
              <div class="cache-item-size">${item.size_mb} MB</div>
            </div>
          </div>
        `).join('');
      }
    });
}

function clearCache() {
  var btn = document.getElementById('clear-cache-btn');
  if (btn) {
    btn.disabled = true;
    btn.textContent = '清理中...';
  }
  
  fetch('/api/cache/clear', {method: 'POST'})
    .then(r => r.json())
    .then(data => {
      if (data.success) {
        showToast(data.message);
        loadCacheInfo();
      }
      if (btn) {
        btn.disabled = false;
        btn.textContent = '清理缓存';
      }
    });
}
'''

def get_html():
    """返回缓存管理页面的HTML"""
    return '''
<!-- 缓存管理页面 -->
<div class="page" id="p-cache">
  <div class="page-header" style="padding:16px;">
    <h2 style="font-size:20px;font-weight:600;">缓存管理</h2>
  </div>
  <div class="cache-page" style="padding:0 16px 16px;">
    <div class="cache-summary" style="background:linear-gradient(135deg,#667eea,#764ba2);border-radius:16px;padding:32px;text-align:center;margin-bottom:24px;">
      <div class="cache-summary-size" id="cache-total-size" style="font-size:48px;font-weight:700;color:#fff;">0 MB</div>
      <div class="cache-summary-label" style="font-size:14px;color:rgba(255,255,255,0.8);margin-top:8px;">总缓存大小</div>
    </div>
    <div id="cache-items-list">
      <div style="text-align:center;padding:20px;opacity:.5;">
        <p>正在加载缓存信息...</p>
      </div>
    </div>
    <button class="clear-cache-btn" id="clear-cache-btn" onclick="clearCache()" style="width:100%;padding:16px;border-radius:12px;border:none;background:#ff4444;color:#fff;font-size:16px;font-weight:600;cursor:pointer;margin-top:24px;">
      清理缓存
    </button>
  </div>
</div>
'''
