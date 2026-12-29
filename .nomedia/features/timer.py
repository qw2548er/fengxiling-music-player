# 定时器/时钟功能模块
# 睡眠定时器、时钟、倒计时

import json
import os

def init(app):
    """初始化定时器功能"""
    app.routes.append(('GET', '/api/timer/settings', get_timer_settings))
    app.routes.append(('POST', '/api/timer/settings/save', save_timer_settings))

def get_timer_settings(app):
    """获取定时器设置"""
    try:
        settings_file = os.path.join(app.config.get('DATA_DIR', './data'), 'timer_settings.json')
        if os.path.exists(settings_file):
            with open(settings_file, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception:
        pass
    
    return {
        'sleep_timer': 0,  # 0=关闭, 30=30分钟, 60=60分钟
        'clock_style': 'digital',  # digital/analog
        'alarm_time': ''
    }

def save_timer_settings(app, data):
    """保存定时器设置"""
    try:
        settings_file = os.path.join(app.config.get('DATA_DIR', './data'), 'timer_settings.json')
        os.makedirs(os.path.dirname(settings_file), exist_ok=True)
        
        with open(settings_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        return {'success': True, 'message': '设置保存成功'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def get_css():
    return '''
/* 定时器/时钟 */
.timer-page {
  padding: 24px;
}
.clock-display {
  text-align: center;
  margin-bottom: 32px;
}
.clock-time {
  font-size: 64px;
  font-weight: 300;
  font-family: 'DIN', monospace;
  letter-spacing: -2px;
}
.clock-date {
  font-size: 14px;
  opacity: 0.7;
  margin-top: 8px;
}
.timer-section {
  background: rgba(255,255,255,0.05);
  border-radius: 16px;
  padding: 20px;
  margin-bottom: 16px;
}
.timer-section-title {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 16px;
}
.sleep-timer-options {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}
.sleep-timer-option {
  padding: 16px;
  border-radius: 12px;
  background: rgba(255,255,255,0.05);
  border: none;
  color: #fff;
  cursor: pointer;
  text-align: center;
  transition: all 0.3s;
}
.sleep-timer-option.active {
  background: var(--accent);
}
.sleep-timer-option-label {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 4px;
}
.sleep-timer-option-desc {
  font-size: 11px;
  opacity: 0.7;
}
.timer-progress {
  height: 8px;
  background: rgba(255,255,255,0.1);
  border-radius: 4px;
  overflow: hidden;
  margin-top: 16px;
}
.timer-progress-bar {
  height: 100%;
  background: var(--accent);
  transition: width 1s linear;
}
.timer-countdown {
  text-align: center;
  font-size: 24px;
  font-weight: 600;
  margin-top: 16px;
}
'''

def get_js():
    return '''
// 定时器/时钟功能
var sleepTimerInterval = null;
var sleepTimerEnd = 0;

function updateClock() {
  var now = new Date();
  var hours = String(now.getHours()).padStart(2, '0');
  var minutes = String(now.getMinutes()).padStart(2, '0');
  var seconds = String(now.getSeconds()).padStart(2, '0');
  
  var timeEl = document.getElementById('clock-time');
  if (timeEl) {
    timeEl.textContent = hours + ':' + minutes + ':' + seconds;
  }
  
  var dateEl = document.getElementById('clock-date');
  if (dateEl) {
    dateEl.textContent = now.toLocaleDateString('zh-CN', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      weekday: 'long'
    });
  }
}

function startSleepTimer(minutes) {
  if (sleepTimerInterval) {
    clearInterval(sleepTimerInterval);
    sleepTimerInterval = null;
  }
  
  if (minutes === 0) {
    // 关闭睡眠定时器
    document.getElementById('timer-countdown').textContent = '';
    document.getElementById('timer-progress-bar').style.width = '0%';
    showToast('睡眠定时器已关闭');
    return;
  }
  
  sleepTimerEnd = Date.now() + minutes * 60 * 1000;
  
  sleepTimerInterval = setInterval(() => {
    var remaining = sleepTimerEnd - Date.now();
    if (remaining <= 0) {
      clearInterval(sleepTimerInterval);
      sleepTimerInterval = null;
      // 自动暂停播放
      showToast('睡眠时间到，自动暂停播放');
      var vid = document.getElementById('ov-player');
      if (vid) vid.pause();
      return;
    }
    
    var total = minutes * 60 * 1000;
    var progress = ((total - remaining) / total) * 100;
    
    var progressBar = document.getElementById('timer-progress-bar');
    if (progressBar) {
      progressBar.style.width = progress + '%';
    }
    
    var countdown = document.getElementById('timer-countdown');
    if (countdown) {
      var mins = Math.floor(remaining / 60000);
      var secs = Math.floor((remaining % 60000) / 1000);
      countdown.textContent = mins + ':' + String(secs).padStart(2, '0');
    }
  }, 1000);
  
  showToast('睡眠定时器已设置: ' + minutes + '分钟');
}

function initTimerPage() {
  updateClock();
  setInterval(updateClock, 1000);
  
  // 绑定睡眠定时器选项
  document.querySelectorAll('.sleep-timer-option').forEach(option => {
    option.addEventListener('click', () => {
      document.querySelectorAll('.sleep-timer-option').forEach(o => o.classList.remove('active'));
      option.classList.add('active');
      startSleepTimer(parseInt(option.dataset.minutes));
    });
  });
}
'''

def get_html():
    """返回定时器/时钟页面的HTML"""
    return '''
<!-- 定时器/时钟页面 -->
<div class="page" id="p-timer">
  <div class="page-header" style="padding:16px;">
    <h2 style="font-size:20px;font-weight:600;">时钟与定时器</h2>
  </div>
  <div class="timer-page" style="padding:0 16px 16px;">
    <div class="clock-display" style="text-align:center;margin-bottom:32px;">
      <div class="clock-time" id="clock-time" style="font-size:64px;font-weight:300;font-family:'DIN',monospace;letter-spacing:-2px;">00:00:00</div>
      <div class="clock-date" id="clock-date" style="font-size:14px;opacity:0.7;margin-top:8px;"></div>
    </div>
    <div class="timer-section" style="background:rgba(255,255,255,0.05);border-radius:16px;padding:20px;margin-bottom:16px;">
      <div class="timer-section-title" style="font-size:16px;font-weight:600;margin-bottom:16px;">睡眠定时器</div>
      <div class="sleep-timer-options" style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;">
        <button class="sleep-timer-option" data-minutes="0" style="padding:16px;border-radius:12px;background:rgba(255,255,255,0.05);border:none;color:#fff;cursor:pointer;text-align:center;">
          <div class="sleep-timer-option-label" style="font-size:14px;font-weight:600;margin-bottom:4px;">关闭</div>
          <div class="sleep-timer-option-desc" style="font-size:11px;opacity:0.7;">不自动暂停</div>
        </button>
        <button class="sleep-timer-option active" data-minutes="30" style="padding:16px;border-radius:12px;background:#c792ea;border:none;color:#fff;cursor:pointer;text-align:center;">
          <div class="sleep-timer-option-label" style="font-size:14px;font-weight:600;margin-bottom:4px;">30分钟</div>
          <div class="sleep-timer-option-desc" style="font-size:11px;opacity:0.7;">半小时后暂停</div>
        </button>
        <button class="sleep-timer-option" data-minutes="60" style="padding:16px;border-radius:12px;background:rgba(255,255,255,0.05);border:none;color:#fff;cursor:pointer;text-align:center;">
          <div class="sleep-timer-option-label" style="font-size:14px;font-weight:600;margin-bottom:4px;">60分钟</div>
          <div class="sleep-timer-option-desc" style="font-size:11px;opacity:0.7;">一小时后暂停</div>
        </button>
      </div>
      <div class="timer-countdown" id="timer-countdown" style="text-align:center;font-size:24px;font-weight:600;margin-top:16px;"></div>
      <div class="timer-progress" style="height:8px;background:rgba(255,255,255,0.1);border-radius:4px;overflow:hidden;margin-top:16px;">
        <div class="timer-progress-bar" id="timer-progress-bar" style="height:100%;background:#c792ea;transition:width 1s linear;width:0%;"></div>
      </div>
    </div>
  </div>
</div>
'''
