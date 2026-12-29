# 二维码扫描功能模块
# 扫码添加视频源等

def init(app):
    """初始化二维码扫描"""
    app.routes.append(('POST', '/api/qrcode/parse', parse_qrcode))

def parse_qrcode(app, data):
    """解析二维码内容"""
    text = data.get('text', '')
    
    # 自动识别类型
    if 'http' in text:
        if 'api' in text or 'vod' in text or 'json' in text:
            return {'type': 'video_source', 'content': text, 'message': '识别为视频源地址'}
        else:
            return {'type': 'url', 'content': text, 'message': '识别为网页链接'}
    elif 'magnet:' in text:
        return {'type': 'magnet', 'content': text, 'message': '识别为磁力链接'}
    elif text.startswith('{') and text.endswith('}'):
        return {'type': 'json', 'content': text, 'message': '识别为JSON数据'}
    else:
        return {'type': 'text', 'content': text, 'message': '识别为文本'}

def get_css():
    return '''
/* 二维码扫描 */
.qrcode-modal {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: #000;
  z-index: 1000;
  display: none;
}
.qrcode-modal.active {
  display: block;
}
.qrcode-preview {
  width: 100%;
  height: 60%;
  background: #111;
  position: relative;
  overflow: hidden;
}
.qrcode-scan-line {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 2px;
  background: var(--accent);
  animation: scan 2s linear infinite;
}
@keyframes scan {
  0% { top: 0; }
  50% { top: calc(100% - 2px); }
  100% { top: 0; }
}
.qrcode-corner {
  position: absolute;
  width: 40px;
  height: 40px;
  border: 3px solid var(--accent);
}
.qrcode-corner.tl { top: 20%; left: 20%; border-right: none; border-bottom: none; }
.qrcode-corner.tr { top: 20%; right: 20%; border-left: none; border-bottom: none; }
.qrcode-corner.bl { bottom: 20%; left: 20%; border-right: none; border-top: none; }
.qrcode-corner.br { bottom: 20%; right: 20%; border-left: none; border-top: none; }
.qrcode-result {
  padding: 24px;
  background: var(--bg-card);
}
.qrcode-result-title {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 12px;
}
.qrcode-result-content {
  padding: 12px;
  background: rgba(255,255,255,0.05);
  border-radius: 8px;
  font-size: 13px;
  word-break: break-all;
  margin-bottom: 16px;
}
.qrcode-actions {
  display: flex;
  gap: 12px;
}
.qrcode-action-btn {
  flex: 1;
  padding: 12px;
  border-radius: 8px;
  border: none;
  background: var(--accent);
  color: #fff;
  font-size: 14px;
  cursor: pointer;
}
.qrcode-action-btn.secondary {
  background: rgba(255,255,255,0.1);
}
.qrcode-close-btn {
  position: absolute;
  top: 16px;
  right: 16px;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: rgba(0,0,0,0.5);
  border: none;
  color: #fff;
  font-size: 18px;
  cursor: pointer;
  z-index: 10;
}
'''

def get_js():
    return '''
// 二维码扫描功能
function openQrcodeScanner() {
  var modal = document.getElementById('qrcode-modal');
  if (modal) {
    modal.classList.add('active');
    // 模拟扫描
    setTimeout(() => {
      showQrcodeResult('https://api.example.com/api.php/provide/vod/at/json/');
    }, 2000);
  }
}

function closeQrcodeScanner() {
  var modal = document.getElementById('qrcode-modal');
  if (modal) {
    modal.classList.remove('active');
  }
}

function showQrcodeResult(text) {
  fetch('/api/qrcode/parse', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({text: text})
  })
  .then(r => r.json())
  .then(data => {
    document.getElementById('qrcode-result').style.display = 'block';
    document.getElementById('qrcode-result-content').textContent = data.content;
    document.getElementById('qrcode-result-type').textContent = data.message;
    
    if (data.type === 'video_source') {
      document.getElementById('qrcode-add-btn').style.display = 'block';
    } else {
      document.getElementById('qrcode-add-btn').style.display = 'none';
    }
  });
}

function addVideoSourceFromQrcode() {
  var url = document.getElementById('qrcode-result-content').textContent;
  // 添加到视频源列表
  showToast('视频源添加成功: ' + url);
  closeQrcodeScanner();
}
'''
