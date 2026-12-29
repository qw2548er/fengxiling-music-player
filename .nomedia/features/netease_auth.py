# -*- coding: utf-8 -*-
"""网易云音乐账号（官方接口）：设置页登录 / 扫码登录 / Cookie 登录 / 歌曲地址解析。"""
import os
import json
import time
import urllib.request
import urllib.parse
import urllib.error

_last_app = None
_UA = ('Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 '
       '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36')


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_opener_no_redirect = urllib.request.build_opener(_NoRedirect)


def init(app):
    global _last_app
    _last_app = app
    app.routes.append(('GET', '/api/netease/status', status))
    app.routes.append(('GET', '/api/netease/qr_start', qr_start))
    app.routes.append(('GET', '/api/netease/qr_poll', qr_poll))
    app.routes.append(('POST', '/api/netease/cookie_login', cookie_login))
    app.routes.append(('POST', '/api/netease/logout', logout))
    # 提前创建数据目录
    try:
        _data_dir(app)
    except Exception:
        pass


def _data_dir(app=None):
    a = app or _last_app
    d = None
    try:
        d = a.config.get('DATA_DIR')
    except Exception:
        d = None
    if not d:
        here = os.path.dirname(os.path.abspath(__file__))
        base = os.path.dirname(os.path.dirname(here))
        d = os.path.join(base, 'data')
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return d


def _auth_file(app=None):
    return os.path.join(_data_dir(app), 'netease_auth.json')


def _load_cookie(app=None):
    try:
        with open(_auth_file(app), 'r', encoding='utf-8') as f:
            d = json.load(f)
        return (d.get('cookie') or '').strip()
    except Exception:
        return ''


def _save_cookie(cookie, nickname='', user_id='', app=None):
    try:
        with open(_auth_file(app), 'w', encoding='utf-8') as f:
            json.dump({
                'cookie': cookie,
                'nickname': nickname,
                'userId': user_id,
                'updatedAt': int(time.time() * 1000),
            }, f, ensure_ascii=False)
        return True
    except Exception:
        return False


def get_cookie_header():
    """供 search_music 等读取已保存的 Cookie。"""
    return _load_cookie(None)


def _http_get(url, cookie=None, timeout=10, allow_redirect=True):
    headers = {
        'User-Agent': _UA,
        'Referer': 'https://music.163.com/',
        'Accept': 'application/json, text/plain, */*',
    }
    if cookie:
        headers['Cookie'] = cookie
    req = urllib.request.Request(url, headers=headers)
    try:
        if allow_redirect:
            resp = urllib.request.urlopen(req, timeout=timeout)
        else:
            resp = _opener_no_redirect.open(req, timeout=timeout)
        return getattr(resp, 'status', 200), resp.headers, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, b''


def _json_or_empty(b):
    try:
        return json.loads(b.decode('utf-8', 'replace'))
    except Exception:
        return {}


def _parse_set_cookie_headers(headers):
    out = {}
    try:
        vals = headers.get_all('Set-Cookie') or []
    except Exception:
        vals = []
    for v in vals:
        try:
            pair = v.split(';', 1)[0]
            if '=' in pair:
                k, val = pair.split('=', 1)
                out[k.strip()] = val.strip()
        except Exception:
            pass
    return out


def _merge_cookie(old, new_pairs):
    pairs = {}
    for seg in (old or '').split(';'):
        seg = seg.strip()
        if '=' in seg:
            k, v = seg.split('=', 1)
            pairs[k.strip()] = v.strip()
    for k, v in (new_pairs or {}).items():
        pairs[k] = v
    return '; '.join('%s=%s' % (k, v) for k, v in pairs.items() if k)


def _has_login_cookie(cookie):
    c = cookie or ''
    return ('MUSIC_U=' in c) or ('__csrf=' in c)


def status(app=None):
    cookie = _load_cookie(app)
    if not cookie or not _has_login_cookie(cookie):
        return {'loggedIn': False}
    nickname = ''
    user_id = ''
    avatar = ''
    try:
        for api in ('https://music.163.com/api/nuser/account/get',
                    'https://music.163.com/api/w/nuser/account/get'):
            st, h, b = _http_get(api, cookie, timeout=8, allow_redirect=True)
            d = _json_or_empty(b)
            prof = d.get('profile') or {}
            acct = d.get('account') or {}
            if prof or acct:
                nickname = prof.get('nickname') or acct.get('nickname') or nickname
                user_id = str(prof.get('userId') or acct.get('id') or user_id)
                avatar = prof.get('avatarUrl') or ''
                if nickname or user_id:
                    break
            if d.get('code') == 301:
                # 登录态失效
                return {'loggedIn': False}
    except Exception:
        pass
    return {
        'loggedIn': True,
        'nickname': nickname or '网易云用户',
        'userId': user_id,
        'avatar': avatar,
    }


def qr_start(app=None):
    try:
        st, h, b = _http_get('https://music.163.com/api/login/qrcode/unikey?type=1',
                             timeout=10, allow_redirect=True)
        d = _json_or_empty(b)
        key = d.get('unikey') or ''
        if not key:
            return {'error': '获取二维码失败，请检查网络'}
        login_url = 'https://music.163.com/login?codekey=' + urllib.parse.quote(key)
        qr_img = ('https://api.qrserver.com/v1/create-qr-code/?size=220x220&data='
                  + urllib.parse.quote(login_url, safe=''))
        return {'key': key, 'url': login_url, 'qr': qr_img}
    except Exception as e:
        return {'error': str(e)}


def qr_poll(app=None, key=''):
    if not key:
        return {'error': '缺少 key', 'code': 400}
    try:
        api = ('https://music.163.com/api/login/qrcode/client/login?key='
               + urllib.parse.quote(key) + '&type=1')
        st, h, b = _http_get(api, timeout=10, allow_redirect=True)
        d = _json_or_empty(b)
        code = d.get('code')
        # 803 成功：从响应头或响应体收集 Cookie
        cookie_pairs = _parse_set_cookie_headers(h)
        body_cookie = d.get('cookie') or ''
        if body_cookie:
            for seg in str(body_cookie).split(';'):
                seg = seg.strip()
                if '=' in seg:
                    k, v = seg.split('=', 1)
                    cookie_pairs[k.strip()] = v.strip()
        if code == 803 or (_has_login_cookie(_merge_cookie('', cookie_pairs))):
            old = _load_cookie(app)
            merged = _merge_cookie(old, cookie_pairs)
            if _has_login_cookie(merged):
                s = status(app)
                _save_cookie(merged, s.get('nickname', ''), s.get('userId', ''), app)
                return {'code': 803, 'message': '登录成功', 'loggedIn': True,
                        'nickname': s.get('nickname', '')}
        return {'code': code if code is not None else 0,
                'message': d.get('message', ''), 'loggedIn': False}
    except Exception as e:
        return {'error': str(e), 'loggedIn': False}


def cookie_login(app=None, data=None):
    try:
        data = data or {}
        if 'cookie' not in data and isinstance(data.get('data'), dict):
            data = data.get('data') or {}
        raw = (data.get('cookie') or '').strip()
        if not raw:
            return {'error': '请粘贴包含 MUSIC_U 的 Cookie'}
        pairs = {}
        for seg in raw.split(';'):
            seg = seg.strip()
            if '=' in seg:
                k, v = seg.split('=', 1)
                pairs[k.strip()] = v.strip()
        cookie = _merge_cookie('', pairs)
        if not _has_login_cookie(cookie):
            return {'error': 'Cookie 里没有找到 MUSIC_U'}
        _save_cookie(cookie, '', '', app)
        s = status(app)
        _save_cookie(cookie, s.get('nickname', ''), s.get('userId', ''), app)
        s['saved'] = True
        return s
    except Exception as e:
        return {'error': str(e)}


def logout(app=None):
    try:
        fp = _auth_file(app)
        if os.path.exists(fp):
            os.remove(fp)
        return {'ok': True, 'loggedIn': False}
    except Exception as e:
        return {'error': str(e)}


def resolve_url(app=None, song_id=''):
    """解析网易云歌曲播放地址：优先官方接口（带登录 Cookie），失败再回退 outer/url。"""
    song_id = str(song_id or '').strip()
    if not song_id:
        return {'error': '缺少歌曲 ID'}
    cookie = _load_cookie(app)
    trial_url = ''
    # 1) 官方增强接口（带登录态时更可能拿到完整音质）
    apis = [
        'https://music.163.com/api/song/enhance/player/url/v1?ids=%5B{id}%5D&level=exhigh&encodeType=mp3',
        'https://music.163.com/api/song/enhance/player/url?id={id}&ids=%5B{id}%5D&br=320000',
    ]
    for tmpl in apis:
        try:
            api = tmpl.format(id=urllib.parse.quote(song_id))
            st, h, b = _http_get(api, cookie, timeout=10, allow_redirect=True)
            d = _json_or_empty(b)
            for it in (d.get('data') or []):
                if str(it.get('id')) != song_id:
                    continue
                if it.get('freeTrialInfo') and it.get('url'):
                    trial_url = it.get('url')
                if it.get('url') and not it.get('freeTrialInfo'):
                    return {'url': it['url'], 'level': it.get('level') or '',
                            'trial': False, 'reason': ''}
        except Exception:
            pass
    # 2) outer/url 302 跳转
    try:
        st, h, b = _http_get(
            'https://music.163.com/song/media/outer/url?id=%s.mp3' % urllib.parse.quote(song_id),
            cookie, timeout=10, allow_redirect=False)
        loc = h.get('Location') or h.get('location') or ''
        if loc and ('music.126.net' in loc or 'music.163.com' in loc or 'nos.netease' in loc):
            if '404' in loc or 'error' in loc:
                pass
            else:
                return {'url': loc, 'level': 'standard', 'trial': False, 'reason': ''}
    except Exception:
        pass
    if trial_url:
        return {'url': trial_url, 'level': 'trial', 'trial': True, 'reason': 'trial'}
    return {'error': '无法获取播放地址（可能受版权/会员/登录限制）'}


# ==================== 前端界面（设置页） ====================

def get_css():
    return '''
/* 网易云账号卡片 */
#fxlNetCard{height:auto!important;flex:0 0 auto!important;border-radius:18px!important;}
#fxlNetCard>h2{padding:14px 18px!important;margin:0!important;font-size:15px!important;font-weight:700!important;display:flex!important;align-items:center!important;gap:8px!important;border-bottom:1px solid rgba(255,255,255,.08)!important;}
#fxlNetBody{padding:14px 18px 18px 18px!important;}
#fxlNetBody .fxl-net-row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:10px;}
#fxlNetBody input{flex:1;min-width:180px;background:rgba(255,255,255,.06);border:1px solid var(--border);border-radius:10px;color:var(--text);padding:9px 12px;font-size:13px;outline:none;}
#fxlNetBody button{background:rgba(255,255,255,.08);border:1px solid var(--border);border-radius:10px;color:var(--text);padding:9px 14px;font-size:13px;cursor:pointer;}
#fxlNetBody button.primary{background:linear-gradient(135deg,var(--accent),#a855f7);border:none;color:#fff;font-weight:600;}
#fxlNetBody button.danger{background:rgba(255,107,107,.12);border-color:rgba(255,107,107,.4);color:#ff6b6b;}
#fxlNetQrMask{position:fixed;left:0;top:0;right:0;bottom:0;background:rgba(0,0,0,.65);z-index:100001;display:none;align-items:center;justify-content:center;}
#fxlNetQrMask .box{width:min(88vw,320px);background:rgba(22,18,40,.97);border:1px solid var(--border);border-radius:18px;padding:18px;text-align:center;color:var(--text);box-shadow:0 16px 44px rgba(0,0,0,.5);}
#fxlNetQrMask img{width:200px;height:200px;background:#fff;border-radius:12px;padding:8px;margin:10px auto;display:block;}
#fxlNetQrMask .tip{font-size:12px;opacity:.7;margin-top:6px;line-height:1.5;word-break:break-all;}
'''


def get_js():
    return r'''
(function(){
  function el(id){return document.getElementById(id);}
  function toast(msg){
    if(window.fxlToast){window.fxlToast(msg);return;}
    try{alert(msg);}catch(e){}
  }
  function esc(s){var d=document.createElement('div');d.textContent=s==null?'':String(s);return d.innerHTML;}
  var qrTimer=null;
  function stopQr(){if(qrTimer){clearInterval(qrTimer);qrTimer=null;}}
  function closeQr(){stopQr();var m=el('fxlNetQrMask');if(m)m.style.display='none';}
  function openQr(d){
    stopQr();
    var m=el('fxlNetQrMask');
    if(!m){
      m=document.createElement('div');m.id='fxlNetQrMask';
      m.addEventListener('click',function(e){if(e.target===m)closeQr();});
      document.body.appendChild(m);
    }
    m.innerHTML='<div class="box"><div style="font-size:15px;font-weight:700">网易云音乐扫码登录</div>'
      +'<img id="fxlNetQrImg" src="'+esc(d.qr||'')+'" alt="二维码" onerror="this.style.display=\'none\'">'
      +'<div class="tip" id="fxlNetQrTip">请用网易云音乐 App 扫描二维码</div>'
      +'<div class="tip" style="user-select:all">'+esc(d.url||'')+'</div>'
      +'<div style="margin-top:10px"><button class="gbtn" onclick="document.getElementById(\'fxlNetQrMask\').style.display=\'none\'">关闭</button></div></div>';
    m.style.display='flex';
    function poll(){
      fetch('/api/netease/qr_poll?key='+encodeURIComponent(d.key||'')).then(function(r){return r.json();}).then(function(res){
        if(!res||res.error){return;}
        var tip=el('fxlNetQrTip');
        if(res.loggedIn||res.code===803){
          stopQr();closeQr();toast('网易云登录成功'+(res.nickname?'：'+res.nickname:''));
          fxlNetRefresh();
        }else if(res.code===800){
          stopQr();if(tip)tip.textContent='二维码已过期，请关闭后重新获取';
        }else if(res.code===802){
          if(tip)tip.textContent='已扫码，请在手机上确认登录';
        }else if(res.code===801){
          if(tip)tip.textContent='请用网易云音乐 App 扫描二维码';
        }
      }).catch(function(){});
    }
    poll();
    qrTimer=setInterval(poll,2000);
  }
  window.fxlNetQr=function(){
    fetch('/api/netease/qr_start').then(function(r){return r.json();}).then(function(d){
      if(!d||d.error){toast('二维码获取失败：'+(d&&d.error||''));return;}
      openQr(d);
    }).catch(function(e){toast('二维码获取失败：'+e.message);});
  };
  window.fxlNetLogout=function(){
    if(!confirm('退出网易云账号登录？'))return;
    fetch('/api/netease/logout',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})
      .then(function(r){return r.json();}).then(function(){toast('已退出网易云登录');fxlNetRefresh();});
  };
  window.fxlNetToggleCookie=function(){
    var b=el('fxlNetCookieBox');if(b)b.style.display=(b.style.display==='none'?'flex':'none');
  };
  window.fxlNetSaveCookie=function(){
    var inp=el('fxlNetCookieInput');
    var v=inp?inp.value.trim():'';
    if(!v){toast('请输入 Cookie');return;}
    fetch('/api/netease/cookie_login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({data:{cookie:v}})})
      .then(function(r){return r.json();}).then(function(d){
        if(d&&d.error){toast('登录失败：'+d.error);return;}
        toast('Cookie 已保存'+(d.nickname?'：'+d.nickname:''));
        fxlNetRefresh();
      }).catch(function(e){toast('登录失败：'+e.message);});
  };
  window.fxlNetRefresh=function(){
    var body=el('fxlNetBody');if(!body)return;
    fetch('/api/netease/status').then(function(r){return r.json();}).then(function(s){
      s=s||{};
      if(s.loggedIn){
        body.innerHTML='<div style="font-size:14px">✅ 已登录：<b>'+esc(s.nickname||'网易云用户')+'</b>'
          +(s.userId?'<span style="opacity:.5;font-size:12px">（UID '+esc(s.userId)+'）</span>':'')
          +'</div><div style="font-size:12px;opacity:.6;margin-top:6px">在线音乐的会员/受限歌曲会使用这个账号的权益解析播放地址。</div>'
          +'<div class="fxl-net-row"><button class="primary" onclick="fxlNetQr()">重新扫码</button>'
          +'<button class="danger" onclick="fxlNetLogout()">退出登录</button></div>';
      }else{
        body.innerHTML='<div style="font-size:13px;opacity:.75">未登录 · 使用网易云官方接口登录，会员权益随账号生效</div>'
          +'<div class="fxl-net-row"><button class="primary" onclick="fxlNetQr()">扫码登录</button>'
          +'<button onclick="fxlNetToggleCookie()">Cookie 登录</button></div>'
          +'<div id="fxlNetCookieBox" style="display:none;gap:8px;margin-top:10px;flex-wrap:wrap">'
          +'<input id="fxlNetCookieInput" type="password" placeholder="粘贴包含 MUSIC_U= 的 Cookie">'
          +'<button class="primary" onclick="fxlNetSaveCookie()">保存</button></div>';
      }
    }).catch(function(){});
  };
  function ensureCard(){
    if(el('fxlNetCard'))return;
    var cont=document.querySelector('#p-settings > div:first-of-type');
    if(!cont)return;
    var d=document.createElement('div');
    d.className='glass';d.id='fxlNetCard';
    d.innerHTML='<h2><i class="fa-solid fa-cloud"></i> 在线音乐 · 网易云账号</h2><div id="fxlNetBody"><div style="opacity:.6;font-size:13px">加载中…</div></div>';
    cont.appendChild(d);
    fxlNetRefresh();
  }
  window.addEventListener('DOMContentLoaded', function(){ setTimeout(ensureCard, 500); });
  window.addEventListener('load', function(){ setTimeout(ensureCard, 800); });
  setTimeout(ensureCard, 1500);
})();
'''
