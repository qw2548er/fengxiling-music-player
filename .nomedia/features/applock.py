# 应用锁功能模块
# 打开应用时需要密码/指纹

import json
import os

def init(app):
    """初始化应用锁"""
    app.routes.append(('GET', '/api/applock/status', get_applock_status))
    app.routes.append(('POST', '/api/applock/enable', enable_applock))
    app.routes.append(('POST', '/api/applock/disable', disable_applock))
    app.routes.append(('POST', '/api/applock/verify', verify_applock))

def get_applock_status(app):
    """获取应用锁状态"""
    try:
        lock_file = os.path.join(app.config.get('DATA_DIR', './data'), 'applock.json')
        if os.path.exists(lock_file):
            with open(lock_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return {'enabled': data.get('enabled', False), 'type': data.get('type', 'password')}
    except Exception:
        pass
    return {'enabled': False}

def enable_applock(app, data):
    """启用应用锁"""
    try:
        lock_file = os.path.join(app.config.get('DATA_DIR', './data'), 'applock.json')
        os.makedirs(os.path.dirname(lock_file), exist_ok=True)
        
        with open(lock_file, 'w', encoding='utf-8') as f:
            json.dump({
                'enabled': True,
                'type': data.get('type', 'password'),
                'password': data.get('password', '')
            }, f)
        
        return {'success': True, 'message': '应用锁已启用'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def disable_applock(app):
    """禁用应用锁"""
    try:
        lock_file = os.path.join(app.config.get('DATA_DIR', './data'), 'applock.json')
        if os.path.exists(lock_file):
            os.remove(lock_file)
        return {'success': True, 'message': '应用锁已禁用'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def verify_applock(app, data):
    """验证密码"""
    try:
        lock_file = os.path.join(app.config.get('DATA_DIR', './data'), 'applock.json')
        if not os.path.exists(lock_file):
            return {'success': True}
        
        with open(lock_file, 'r', encoding='utf-8') as f:
            lock_data = json.load(f)
        
        if data.get('password') == lock_data.get('password'):
            return {'success': True, 'message': '验证成功'}
        else:
            return {'success': False, 'message': '密码错误'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def get_css():
    return '''
/* 应用锁 */
.applock-modal {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: var(--bg);
  z-index: 2000;
  display: none;
  align-items: center;
  justify-content: center;
  flex-direction: column;
}
.applock-modal.active {
  display: flex;
}
.applock-icon {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  background: var(--accent);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 32px;
  color: #fff;
  margin-bottom: 24px;
}
.applock-title {
  font-size: 18px;
  font-weight: 600;
  margin-bottom: 32px;
}
.applock-password {
  display: flex;
  gap: 12px;
  margin-bottom: 32px;
}
.applock-dot {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  border: 2px solid rgba(255,255,255,0.3);
}
.applock-dot.filled {
  background: var(--accent);
  border-color: var(--accent);
}
.applock-keypad {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  width: 280px;
}
.applock-key {
  padding: 20px;
  border-radius: 50%;
  background: rgba(255,255,255,0.05);
  border: none;
  color: #fff;
  font-size: 24px;
  cursor: pointer;
  transition: all 0.3s;
}
.applock-key:hover {
  background: rgba(255,255,255,0.1);
}
.applock-key.action {
  background: none;
  font-size: 16px;
}
'''

def get_js():
    return '''
// 应用锁功能
var applockPassword = '';
var applockStep = 1; // 1=设置, 2=验证

function checkApplock() {
  fetch('/api/applock/status')
    .then(r => r.json())
    .then(data => {
      if (data.enabled) {
        showApplockModal();
      }
    });
}

function showApplockModal() {
  var modal = document.getElementById('applock-modal');
  if (modal) {
    modal.classList.add('active');
  }
}

function hideApplockModal() {
  var modal = document.getElementById('applock-modal');
  if (modal) {
    modal.classList.remove('active');
  }
}

function inputApplockKey(num) {
  applockPassword += num;
  updateApplockDots();
  
  if (applockPassword.length >= 4) {
    verifyApplockPassword();
  }
}

function updateApplockDots() {
  var dots = document.querySelectorAll('.applock-dot');
  dots.forEach((dot, i) => {
    if (i < applockPassword.length) {
      dot.classList.add('filled');
    } else {
      dot.classList.remove('filled');
    }
  });
}

function verifyApplockPassword() {
  fetch('/api/applock/verify', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({password: applockPassword})
  })
  .then(r => r.json())
  .then(data => {
    if (data.success) {
      hideApplockModal();
    } else {
      showToast('密码错误');
      applockPassword = '';
      updateApplockDots();
    }
  });
}

function clearApplockPassword() {
  applockPassword = '';
  updateApplockDots();
}
'''

def get_html():
    """返回应用锁弹窗的HTML"""
    return '''
<!-- 应用锁弹窗 -->
<div class="applock-modal" id="applock-modal" style="position:fixed;top:0;left:0;width:100%;height:100%;background:var(--bg,#1a1a2e);z-index:2000;display:none;align-items:center;justify-content:center;flex-direction:column;">
  <div class="applock-icon" style="width:80px;height:80px;border-radius:50%;background:#c792ea;display:flex;align-items:center;justify-content:center;font-size:32px;color:#fff;margin-bottom:24px;">
    <i class="fa-solid fa-lock"></i>
  </div>
  <div class="applock-title" style="font-size:18px;font-weight:600;margin-bottom:32px;">输入应用锁密码</div>
  <div class="applock-password" style="display:flex;gap:12px;margin-bottom:32px;">
    <div class="applock-dot" style="width:16px;height:16px;border-radius:50%;border:2px solid rgba(255,255,255,0.3);"></div>
    <div class="applock-dot" style="width:16px;height:16px;border-radius:50%;border:2px solid rgba(255,255,255,0.3);"></div>
    <div class="applock-dot" style="width:16px;height:16px;border-radius:50%;border:2px solid rgba(255,255,255,0.3);"></div>
    <div class="applock-dot" style="width:16px;height:16px;border-radius:50%;border:2px solid rgba(255,255,255,0.3);"></div>
  </div>
  <div class="applock-keypad" style="display:grid;grid-template-columns:repeat(3,1fr);gap:16px;width:280px;">
    <button class="applock-key" onclick="inputApplockKey('1')" style="padding:20px;border-radius:50%;background:rgba(255,255,255,0.05);border:none;color:#fff;font-size:24px;cursor:pointer;">1</button>
    <button class="applock-key" onclick="inputApplockKey('2')" style="padding:20px;border-radius:50%;background:rgba(255,255,255,0.05);border:none;color:#fff;font-size:24px;cursor:pointer;">2</button>
    <button class="applock-key" onclick="inputApplockKey('3')" style="padding:20px;border-radius:50%;background:rgba(255,255,255,0.05);border:none;color:#fff;font-size:24px;cursor:pointer;">3</button>
    <button class="applock-key" onclick="inputApplockKey('4')" style="padding:20px;border-radius:50%;background:rgba(255,255,255,0.05);border:none;color:#fff;font-size:24px;cursor:pointer;">4</button>
    <button class="applock-key" onclick="inputApplockKey('5')" style="padding:20px;border-radius:50%;background:rgba(255,255,255,0.05);border:none;color:#fff;font-size:24px;cursor:pointer;">5</button>
    <button class="applock-key" onclick="inputApplockKey('6')" style="padding:20px;border-radius:50%;background:rgba(255,255,255,0.05);border:none;color:#fff;font-size:24px;cursor:pointer;">6</button>
    <button class="applock-key" onclick="inputApplockKey('7')" style="padding:20px;border-radius:50%;background:rgba(255,255,255,0.05);border:none;color:#fff;font-size:24px;cursor:pointer;">7</button>
    <button class="applock-key" onclick="inputApplockKey('8')" style="padding:20px;border-radius:50%;background:rgba(255,255,255,0.05);border:none;color:#fff;font-size:24px;cursor:pointer;">8</button>
    <button class="applock-key" onclick="inputApplockKey('9')" style="padding:20px;border-radius:50%;background:rgba(255,255,255,0.05);border:none;color:#fff;font-size:24px;cursor:pointer;">9</button>
    <div style="width:32px;height:32px;"></div>
    <button class="applock-key" onclick="inputApplockKey('0')" style="padding:20px;border-radius:50%;background:rgba(255,255,255,0.05);border:none;color:#fff;font-size:24px;cursor:pointer;">0</button>
    <button class="applock-key action" onclick="clearApplockPassword()" style="padding:20px;border-radius:50%;background:none;border:none;color:#fff;font-size:16px;cursor:pointer;">
      <i class="fa-solid fa-delete-left"></i>
    </button>
  </div>
</div>
'''
