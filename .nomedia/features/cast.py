# DLNA 投屏功能模块
# 局域网 SSDP 真实发现 + AVTransport 控制（SetAVTransportURI / Play / Stop）
# 说明：原来的设备列表是写死的假数据，这里改为真实发现；局域网内没有 DLNA 设备时如实返回空列表。

import re
import time
import socket
import threading
import urllib.request
from urllib.parse import urljoin

_SSDP_ADDR = '239.255.255.250'
_SSDP_PORT = 1900
_AVT = 'urn:schemas-upnp-org:service:AVTransport:1'
_CACHE_TTL = 60
_CACHE = {'time': 0.0, 'devices': []}
_LOCK = threading.Lock()
_LAST_DEVICE = {'device': None}


def _discover(timeout=3.0):
    """M-SEARCH 组播发现 MediaRenderer 设备，返回 {location: ip}"""
    msg = ('M-SEARCH * HTTP/1.1\r\n'
           'HOST: %s:%d\r\n'
           'MAN: "ssdp:discover"\r\n'
           'MX: 2\r\n'
           'ST: urn:schemas-upnp-org:device:MediaRenderer:1\r\n\r\n') % (_SSDP_ADDR, _SSDP_PORT)
    locations = {}
    sock = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        except Exception:
            pass
        sock.settimeout(0.6)
        sock.sendto(msg.encode('utf-8'), (_SSDP_ADDR, _SSDP_PORT))
        end = time.time() + timeout
        while time.time() < end:
            try:
                data, addr = sock.recvfrom(65535)
            except socket.timeout:
                continue
            except Exception:
                break
            text = data.decode('utf-8', 'replace')
            m = re.search(r'LOCATION:\s*(\S+)', text, re.I)
            if m:
                locations[m.group(1).strip()] = addr[0]
    except Exception as e:
        print('[投屏] SSDP 发现失败: %s' % e)
    finally:
        if sock is not None:
            try:
                sock.close()
            except Exception:
                pass
    return locations


def _describe(location, timeout=2.0):
    """拉取设备描述 XML，取出名称与 AVTransport 控制地址"""
    req = urllib.request.Request(location, headers={'User-Agent': 'FXL/3.1.5 UPnP/1.0'})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        xml = resp.read().decode('utf-8', 'replace')
    name = ''
    m = re.search(r'<friendlyName>(.*?)</friendlyName>', xml, re.S | re.I)
    if m:
        name = re.sub(r'\s+', ' ', m.group(1)).strip()
    control = ''
    for sm in re.finditer(r'<service>(.*?)</service>', xml, re.S | re.I):
        block = sm.group(1)
        if 'AVTransport' not in block:
            continue
        cm = re.search(r'<controlURL>(.*?)</controlURL>', block, re.S | re.I)
        if cm:
            control = cm.group(1).strip()
            break
    if control and not control.lower().startswith('http'):
        control = urljoin(location, control)
    return {'name': name or location, 'location': location, 'control_url': control}


def _soap(control_url, action, args, timeout=8.0):
    body = ('<?xml version="1.0" encoding="utf-8"?>'
            '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
            '<u:%s xmlns:u="%s">%s</u:%s>'
            '</s:Body></s:Envelope>') % (action, _AVT, args, action)
    req = urllib.request.Request(control_url, data=body.encode('utf-8'), method='POST')
    req.add_header('Content-Type', 'text/xml; charset="utf-8"')
    req.add_header('SOAPACTION', '"%s#%s"' % (_AVT, action))
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode('utf-8', 'replace')


def _escape(s):
    return (str(s or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            .replace('"', '&quot;'))


def init(app):
    """初始化 DLNA 投屏"""
    app.routes.append(('GET', '/api/cast/devices', get_cast_devices))
    app.routes.append(('POST', '/api/cast/start', start_cast))
    app.routes.append(('POST', '/api/cast/stop', stop_cast))


def get_cast_devices(app, force=None):
    """真实发现局域网 DLNA 设备（60 秒缓存；force=1 强制刷新）"""
    now = time.time()
    with _LOCK:
        cached = _CACHE['devices']
        fresh = (now - _CACHE['time']) < _CACHE_TTL
    if cached and fresh and str(force or '') != '1':
        return {'devices': cached, 'cached': True, 'count': len(cached)}
    locations = _discover()
    devices = []
    for loc in locations:
        try:
            info = _describe(loc)
        except Exception as e:
            print('[投屏] 读取设备描述失败 %s: %s' % (loc, e))
            continue
        if not info.get('control_url'):
            continue
        info['id'] = info['control_url']
        info['type'] = 'tv'
        devices.append(info)
    with _LOCK:
        _CACHE['devices'] = devices
        _CACHE['time'] = now
    print('[投屏] 发现 %d 台设备' % len(devices))
    return {'devices': devices, 'cached': False, 'count': len(devices)}


def start_cast(app, data=None):
    """把当前视频推到设备上播放"""
    if not isinstance(data, dict):
        return {'success': False, 'error': '参数格式错误'}
    device = data.get('device') if isinstance(data.get('device'), dict) else None
    control = (device or {}).get('control_url') or data.get('control_url') or ''
    url = str(data.get('url') or '').strip()
    title = str(data.get('title') or '在线影视')
    if not control:
        return {'success': False, 'error': '缺少设备的控制地址'}
    if not url.startswith(('http://', 'https://')):
        return {'success': False, 'error': '当前视频地址不是 http/https，无法投屏（请先播放一个具体剧集）'}
    meta = ('&lt;DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" '
            'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/"&gt;'
            '&lt;item id="0" parentID="-1" restricted="1"&gt;'
            '&lt;dc:title&gt;%s&lt;/dc:title&gt;'
            '&lt;upnp:class&gt;object.item.videoItem&lt;/upnp:class&gt;'
            '&lt;res&gt;%s&lt;/res&gt;'
            '&lt;/item&gt;&lt;/DIDL-Lite&gt;') % (_escape(title), _escape(url))
    try:
        _soap(control, 'SetAVTransportURI',
              '<InstanceID>0</InstanceID><CurrentURI>%s</CurrentURI>'
              '<CurrentURIMetaData>%s</CurrentURIMetaData>' % (_escape(url), meta))
        _soap(control, 'Play', '<InstanceID>0</InstanceID><Speed>1</Speed>')
    except Exception as e:
        print('[投屏] 投屏失败: %s' % e)
        return {'success': False, 'error': '投屏失败：%s' % e}
    _LAST_DEVICE['device'] = device
    return {'success': True, 'message': '已投屏到 %s' % ((device or {}).get('name') or '设备')}


def stop_cast(app, data=None):
    """停止投屏"""
    device = None
    if isinstance(data, dict):
        device = data.get('device') if isinstance(data.get('device'), dict) else None
    device = device or _LAST_DEVICE.get('device')
    control = (device or {}).get('control_url') or ''
    if not control:
        return {'success': False, 'error': '没有正在投屏的设备'}
    try:
        _soap(control, 'Stop', '<InstanceID>0</InstanceID>')
    except Exception as e:
        print('[投屏] 停止失败: %s' % e)
        return {'success': False, 'error': '停止失败：%s' % e}
    _LAST_DEVICE['device'] = None
    return {'success': True, 'message': '已停止投屏'}


def get_css():
    return '''
/* DLNA投屏 */
.cast-modal {
  position: fixed;
  top: 0; left: 0; width: 100%; height: 100%;
  background: rgba(0,0,0,0.8);
  display: none;
  align-items: center;
  justify-content: center;
  z-index: 100000;
}
.cast-modal.active { display: flex; }
.cast-content {
  background: var(--bg-card, #1c1c1e);
  border-radius: 16px;
  padding: 24px;
  width: 90%;
  max-width: 400px;
}
.cast-title { font-size: 18px; font-weight: 600; margin-bottom: 16px; text-align: center; }
.cast-device-list { display: flex; flex-direction: column; gap: 10px; max-height: 50vh; overflow-y: auto; }
.cast-device-item {
  display: flex; align-items: center; gap: 12px; padding: 14px;
  background: rgba(255,255,255,0.05); border-radius: 12px; cursor: pointer;
}
.cast-device-item:hover { background: rgba(255,255,255,0.12); }
.cast-device-icon {
  width: 38px; height: 38px; border-radius: 8px; background: var(--accent, #e2af6b);
  display: flex; align-items: center; justify-content: center; color: #fff; flex: 0 0 auto;
}
.cast-device-name { flex: 1; font-size: 14px; word-break: break-all; }
.cast-empty { text-align: center; opacity: .6; font-size: 13px; padding: 18px 6px; line-height: 1.7; }
'''

def get_html():
    return '''
<div class="cast-modal" id="cast-modal">
  <div class="cast-content">
    <div class="cast-title">投屏到设备</div>
    <div class="cast-device-list" id="cast-device-list">
      <div class="cast-empty">正在搜索局域网设备…</div>
    </div>
    <div class="cast-empty" id="cast-hint" style="display:none"></div>
    <button onclick="closeCastDevices()" style="margin-top:16px;width:100%;padding:10px;border-radius:10px;border:none;background:rgba(255,255,255,.08);color:inherit;cursor:pointer">关闭</button>
  </div>
</div>
'''


def get_js():
    return '''
// ====================== DLNA 投屏（真实发现） ======================
var castState = { device: null, casting: false, timer: null };

function castToast(msg) {
  if (typeof danmuToast === 'function') { danmuToast(msg); return; }
  var el = document.createElement('div');
  el.className = 'video-ext-toast';
  el.textContent = msg;
  document.body.appendChild(el);
  setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 1800);
}

function castEnsureToolbar() {
  var header = document.querySelector('.danmu-player-header');
  if (!header) return null;
  var tools = document.getElementById('danmu-player-tools');
  if (!tools) {
    tools = document.createElement('div');
    tools.id = 'danmu-player-tools';
    tools.className = 'video-ext-tools';
    header.appendChild(tools);
  }
  return tools;
}

function castToolbar() {
  var tools = castEnsureToolbar();
  if (!tools || document.getElementById('cast-btn')) return;
  var btn = document.createElement('button');
  btn.id = 'cast-btn';
  btn.className = 'video-ext-btn';
  btn.innerHTML = '<i class="fa-solid fa-tv"></i>投屏';
  btn.onclick = function (e) { if (e) e.stopPropagation(); showCastDevices(); };
  tools.appendChild(btn);
}

function updateCastButton() {
  var btn = document.getElementById('cast-btn');
  if (!btn) return;
  if (castState.casting) {
    btn.classList.add('active');
    btn.innerHTML = '<i class="fa-solid fa-tv"></i>投屏中';
  } else {
    btn.classList.remove('active');
    btn.innerHTML = '<i class="fa-solid fa-tv"></i>投屏';
  }
}

function showCastDevices() {
  var modal = document.getElementById('cast-modal');
  if (!modal) { castToast('投屏窗口未加载'); return; }
  modal.classList.add('active');
  loadCastDevices();
}

function closeCastDevices() {
  var modal = document.getElementById('cast-modal');
  if (modal) modal.classList.remove('active');
}

function loadCastDevices() {
  var list = document.getElementById('cast-device-list');
  if (list) list.innerHTML = '<div class="cast-empty">正在搜索局域网设备…</div>';
  var hint = document.getElementById('cast-hint');
  if (hint) { hint.style.display = 'none'; hint.textContent = ''; }
  fetch('/api/cast/devices')
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var devices = (d && d.devices) ? d.devices : [];
      if (!list) return;
      if (devices.length === 0) {
        list.innerHTML = '<div class="cast-empty">没有发现投屏设备。<br>请确认电视与手机在同一 Wi-Fi，' +
          '并在电视上打开「无线投屏 / DLNA / 多屏互动」。</div>';
        return;
      }
      list.innerHTML = devices.map(function (dv, i) {
        return '<div class="cast-device-item" data-index="' + i + '">' +
          '<div class="cast-device-icon"><i class="fa-solid fa-tv"></i></div>' +
          '<div class="cast-device-name">' + (dv.name || dv.location || '未知设备') + '</div>' +
          '<i class="fa-solid fa-play" style="opacity:.5"></i></div>';
      }).join('');
      window.__castDevices = devices;
      var items = list.querySelectorAll('.cast-device-item');
      for (var k = 0; k < items.length; k++) {
        items[k].addEventListener('click', function () {
          var idx = parseInt(this.getAttribute('data-index'), 10);
          startCast((window.__castDevices || [])[idx]);
        });
      }
    })
    .catch(function (e) {
      if (list) list.innerHTML = '<div class="cast-empty">搜索失败：' + e + '</div>';
    });
}

function startCast(device) {
  if (!device) return;
  var vid = document.getElementById('ov-player');
  var url = (vid && vid.src) ? vid.src : '';
  var titleEl = document.getElementById('ov-title');
  var title = titleEl ? (titleEl.textContent || '').trim() : '在线影视';
  if (!url) { castToast('请先播放一个具体剧集'); return; }
  var hint = document.getElementById('cast-hint');
  if (hint) { hint.style.display = 'block'; hint.textContent = '正在投屏…'; }
  fetch('/api/cast/start', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ device: device, url: url, title: title })
  })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      if (d && d.success) {
        castState.casting = true;
        castState.device = device;
        updateCastButton();
        closeCastDevices();
        castToast(d.message || '投屏已开始');
      } else {
        if (hint) hint.textContent = (d && d.error) || '投屏失败';
        castToast((d && d.error) || '投屏失败');
      }
    })
    .catch(function (e) { castToast('投屏失败：' + e); });
  if (!castState.timer) {
    castState.timer = setInterval(function () {
      var btn = document.getElementById('cast-btn');
      if (!btn) castToolbar();
    }, 2000);
  }
}

function stopCast() {
  fetch('/api/cast/stop', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ device: castState.device })
  })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      castState.casting = false;
      updateCastButton();
      castToast((d && d.message) || (d && d.error) || '已停止投屏');
    })
    .catch(function () { castState.casting = false; updateCastButton(); });
}

function castInit() {
  castToolbar();
}
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', castInit);
} else {
  castInit();
}
setTimeout(castInit, 1200);
setTimeout(castInit, 3000);
'''
