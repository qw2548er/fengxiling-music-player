# -*- coding: utf-8 -*-
"""网易云音乐账号（官方接口）：设置页登录 / 扫码登录 / Cookie 登录 / 歌曲地址解析。"""
import os
import json
import time
import urllib.request
import urllib.parse
import urllib.error
import base64
import random
import string
import threading

_last_app = None
_UA = ('Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 '
       '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36')


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_opener_no_redirect = urllib.request.build_opener(_NoRedirect)



# ==================== NetEase weapi 加密（AES-128-CBC + RSA） ====================
_IV = b'0102030405060708'
_PRESET_KEY = b'0CoJUm6Qyw8W8jud'
_BASE62 = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
_MODULUS = ('00e0b509f6259df8642dbc35662901477df22677ec152b5ff68ace615bb7b725152b3ab17a876aea8a5aa76d2e417629ec4ee341f56135fccf695280104e0312ecbda92557c93870114af6c9d05c4f7f0c3685b7a46bee255932575cce10b424d813cfe4875d3e82047b97ddef52741d546b8e289dc6935b3ece0462db0a22b8e7')


def _gmul(a, b):
    p = 0
    for _ in range(8):
        if b & 1:
            p ^= a
        hi = a & 0x80
        a = (a << 1) & 0xff
        if hi:
            a ^= 0x1b
        b >>= 1
    return p


def _make_sbox():
    sbox = [0] * 256
    for x in range(256):
        inv = 0
        if x:
            for y in range(1, 256):
                if _gmul(x, y) == 1:
                    inv = y
                    break
        sbox[x] = (inv ^ ((inv << 1) | (inv >> 7)) ^ ((inv << 2) | (inv >> 6))
                   ^ ((inv << 3) | (inv >> 5)) ^ ((inv << 4) | (inv >> 4)) ^ 0x63) & 0xff
    return sbox


_SBOX = _make_sbox()


def _expand_key(key):
    rcon = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36]
    w = list(key)
    for i in range(4, 44):
        temp = w[(i - 1) * 4:(i - 1) * 4 + 4]
        if i % 4 == 0:
            temp = temp[1:] + temp[:1]
            temp = [_SBOX[b] for b in temp]
            temp[0] ^= rcon[i // 4 - 1]
        prev = w[(i - 4) * 4:(i - 4) * 4 + 4]
        w.extend([prev[j] ^ temp[j] for j in range(4)])
    return [w[r * 16:(r + 1) * 16] for r in range(11)]


def _encrypt_block(state, rks):
    def sub(s):
        return [_SBOX[b] for b in s]

    def shift(s):
        out = s[:]
        for row in range(1, 4):
            for col in range(4):
                out[col * 4 + row] = s[((col + row) % 4) * 4 + row]
        return out

    def mix(s):
        out = [0] * 16
        for c in range(4):
            a = s[c * 4:c * 4 + 4]
            out[c * 4] = _gmul(a[0], 2) ^ _gmul(a[1], 3) ^ a[2] ^ a[3]
            out[c * 4 + 1] = a[0] ^ _gmul(a[1], 2) ^ _gmul(a[2], 3) ^ a[3]
            out[c * 4 + 2] = a[0] ^ a[1] ^ _gmul(a[2], 2) ^ _gmul(a[3], 3)
            out[c * 4 + 3] = _gmul(a[0], 3) ^ a[1] ^ a[2] ^ _gmul(a[3], 2)
        return out

    s = [b ^ k for b, k in zip(state, rks[0])]
    for r in range(1, 10):
        s = sub(s)
        s = shift(s)
        s = mix(s)
        s = [x ^ k for x, k in zip(s, rks[r])]
    s = sub(s)
    s = shift(s)
    s = [x ^ k for x, k in zip(s, rks[10])]
    return bytes(s)


def _aes_cbc_encrypt_text(text, key):
    data = text.encode('utf-8')
    pad = 16 - len(data) % 16
    data += bytes([pad]) * pad
    rks = _expand_key(key)
    out = b''
    prev = _IV
    for i in range(0, len(data), 16):
        blk = bytes(a ^ b for a, b in zip(data[i:i + 16], prev))
        enc = _encrypt_block(blk, rks)
        out += enc
        prev = enc
    return base64.b64encode(out).decode('ascii')


def _rsa_encrypt(secret):
    n = int(_MODULUS, 16)
    m = int(secret.encode('ascii').hex(), 16)
    return format(pow(m, 0x10001, n), 'x').zfill(256)


def _weapi_data(data):
    text = json.dumps(data, separators=(',', ':'))
    secret = ''.join(random.choice(_BASE62) for _ in range(16))
    params = _aes_cbc_encrypt_text(_aes_cbc_encrypt_text(text, _PRESET_KEY), secret.encode('ascii'))
    enc_sec = _rsa_encrypt(secret[::-1])
    return 'params=' + urllib.parse.quote(params) + '&encSecKey=' + enc_sec


def _weapi_post(path, data, cookie='', timeout=10):
    body = _weapi_data(data).encode('ascii')
    headers = {
        'User-Agent': _UA,
        'Referer': 'https://music.163.com/',
        'Origin': 'https://music.163.com',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept': 'application/json, text/plain, */*',
    }
    ck = 'os=pc; appver=2.9.7'
    if cookie:
        ck = ck + '; ' + cookie
    headers['Cookie'] = ck
    req = urllib.request.Request('https://music.163.com' + path, data=body, headers=headers)
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
        return getattr(resp, 'status', 200), resp.headers, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


_COOKIE_ATTRS = {'max-age', 'path', 'expires', 'domain', 'httponly', 'secure', 'samesite',
                 'version', 'comment', 'priority'}


def _clean_cookie_pairs(raw):
    out = {}
    if not raw:
        return out
    for seg in str(raw).split(';'):
        seg = seg.strip()
        if '=' not in seg:
            continue
        k, v = seg.split('=', 1)
        k = k.strip()
        v = v.strip()
        if not k or k.lower() in _COOKIE_ATTRS:
            continue
        if any(c in k for c in ' \t\r\n,'):
            continue
        out[k] = v
    return out


def _profile_with(cookie):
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
    except Exception:
        pass
    return nickname, user_id, avatar


def init(app):
    global _last_app
    _last_app = app
    app.routes.append(('GET', '/api/netease/status', status))
    app.routes.append(('GET', '/api/netease/qr_start', qr_start))
    app.routes.append(('GET', '/api/netease/qr_poll', qr_poll))
    app.routes.append(('POST', '/api/netease/cookie_login', cookie_login))
    app.routes.append(('POST', '/api/netease/logout', logout))
    app.routes.append(('GET', '/api/netease/keepalive', keepalive))
    app.routes.append(('GET', '/api/netease/lyric', lyric))
    app.routes.append(('POST', '/api/netease/keepalive', keepalive))
    # 提前创建数据目录
    try:
        _data_dir(app)
    except Exception:
        pass
    try:
        t = threading.Thread(target=_keepalive_loop, daemon=True)
        t.start()
    except Exception:
        pass


def _keepalive_loop():
    try:
        time.sleep(25)
    except Exception:
        pass
    while True:
        try:
            if _load_cookie(None):
                keepalive(None)
        except Exception:
            pass
        try:
            time.sleep(6 * 3600)
        except Exception:
            time.sleep(3600)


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


def _read_auth(app=None):
    try:
        with open(_auth_file(app), 'r', encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _write_auth(d, app=None):
    try:
        with open(_auth_file(app), 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)
        return True
    except Exception:
        return False


def _load_cookie(app=None):
    return (str(_read_auth(app).get('cookie') or '')).strip()


def _save_cookie(cookie, nickname='', user_id='', app=None, new_login=False, last_keepalive=None):
    old = _read_auth(app)
    now = int(time.time() * 1000)
    d = {
        'cookie': cookie,
        'nickname': nickname or ('' if new_login else old.get('nickname', '')),
        'userId': user_id or ('' if new_login else old.get('userId', '')),
        'updatedAt': now,
    }
    if new_login or not old.get('loginAt'):
        d['loginAt'] = now
    else:
        d['loginAt'] = old.get('loginAt')
    if last_keepalive is not None:
        d['lastKeepAlive'] = last_keepalive
    elif old.get('lastKeepAlive') and not new_login:
        d['lastKeepAlive'] = old.get('lastKeepAlive')
    if new_login:
        d['lastKeepAlive'] = now
    return _write_auth(d, app)


def _days(login_at):
    try:
        la = int(login_at or 0)
    except Exception:
        la = 0
    if not la:
        return 1
    elapsed = max(0, int(time.time() * 1000) - la)
    return max(1, elapsed // 86400000 + 1)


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
            out.update(_clean_cookie_pairs(pair))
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
    d = _read_auth(app)
    cookie = (str(d.get('cookie') or '')).strip()
    if not cookie or not _has_login_cookie(cookie):
        return {'loggedIn': False, 'days': 0}
    nickname, user_id, avatar = _profile_with(cookie)
    login_at = d.get('loginAt') or 0
    if not login_at:
        login_at = int(time.time() * 1000)
        _save_cookie(cookie, nickname or d.get('nickname', ''), user_id or d.get('userId', ''), app)
    return {
        'loggedIn': True,
        'nickname': nickname or d.get('nickname') or '网易云用户',
        'userId': user_id or d.get('userId', ''),
        'avatar': avatar,
        'loginAt': login_at,
        'days': _days(login_at),
        'lastKeepAlive': d.get('lastKeepAlive', 0),
    }


def keepalive(app=None):
    """登录保活：尝试刷新 token + 访问账号接口维持会话，返回已登录天数。"""
    d = _read_auth(app)
    cookie = (str(d.get('cookie') or '')).strip()
    if not cookie or not _has_login_cookie(cookie):
        return {'loggedIn': False, 'days': 0}
    new_pairs = {}
    try:
        st, h, b = _weapi_post('/weapi/login/token/refresh', {'csrf_token': ''},
                               cookie=cookie, timeout=10)
        jd = _json_or_empty(b)
        new_pairs.update(_parse_set_cookie_headers(h))
        new_pairs.update(_clean_cookie_pairs(jd.get('cookie') or ''))
    except Exception:
        pass
    merged = _merge_cookie(cookie, new_pairs) if new_pairs else cookie
    nickname, user_id, avatar = _profile_with(merged)
    now = int(time.time() * 1000)
    login_at = d.get('loginAt') or now
    _save_cookie(merged, nickname or d.get('nickname', ''), user_id or d.get('userId', ''),
                 app, new_login=False, last_keepalive=now)
    return {
        'loggedIn': True,
        'nickname': nickname or d.get('nickname') or '网易云用户',
        'userId': user_id or d.get('userId', ''),
        'days': _days(login_at),
        'loginAt': login_at,
        'lastKeepAlive': now,
        'refreshed': bool(new_pairs),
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
    cookie_pairs = {}
    d = {}
    # 1) 官方 weapi 接口（NeriPlayer / NeteaseCloudMusicApi 同款，803 会带 cookie）
    try:
        st, h, b = _weapi_post('/weapi/login/qrcode/client/login',
                               {'key': key, 'type': 1, 'csrf_token': ''},
                               cookie=_load_cookie(app), timeout=10)
        d = _json_or_empty(b)
        cookie_pairs.update(_parse_set_cookie_headers(h))
        cookie_pairs.update(_clean_cookie_pairs(d.get('cookie') or ''))
    except Exception:
        d = {}
    # 2) 回退旧版公开接口
    if not d.get('code'):
        try:
            api = ('https://music.163.com/api/login/qrcode/client/login?key='
                   + urllib.parse.quote(key) + '&type=1')
            st, h, b = _http_get(api, timeout=10, allow_redirect=True)
            d = _json_or_empty(b)
            cookie_pairs.update(_parse_set_cookie_headers(h))
            cookie_pairs.update(_clean_cookie_pairs(d.get('cookie') or ''))
        except Exception as e:
            return {'error': str(e), 'loggedIn': False}
    code = d.get('code')
    # 803 时如果还是没拿到 MUSIC_U，再补一次旧接口拿 Set-Cookie
    if str(code) == '803' and 'MUSIC_U' not in cookie_pairs:
        try:
            api = ('https://music.163.com/api/login/qrcode/client/login?key='
                   + urllib.parse.quote(key) + '&type=1')
            st, h, b = _http_get(api, timeout=10, allow_redirect=True)
            d2 = _json_or_empty(b)
            cookie_pairs.update(_parse_set_cookie_headers(h))
            cookie_pairs.update(_clean_cookie_pairs(d2.get('cookie') or ''))
        except Exception:
            pass
    if str(code) == '803':
        if 'MUSIC_U' in cookie_pairs:
            old = _load_cookie(app)
            merged = _merge_cookie(old, cookie_pairs)
            nickname, user_id, avatar = _profile_with(merged)
            _save_cookie(merged, nickname, user_id, app, new_login=True)
            return {'code': 803, 'message': '登录成功', 'loggedIn': True,
                    'nickname': nickname}
        return {'code': 803, 'message': '授权成功但未获取到登录 Cookie，请重试或改用网页登录',
                'loggedIn': False}
    return {'code': code if code is not None else 0,
            'message': d.get('message', ''), 'loggedIn': False}


def cookie_login(app=None, data=None):
    try:
        data = data or {}
        if 'cookie' not in data and isinstance(data.get('data'), dict):
            data = data.get('data') or {}
        raw = (data.get('cookie') or '').strip()
        if not raw:
            return {'error': '请粘贴包含 MUSIC_U 的 Cookie'}
        pairs = _clean_cookie_pairs(raw)
        cookie = _merge_cookie('', pairs)
        if not _has_login_cookie(cookie):
            return {'error': 'Cookie 里没有找到 MUSIC_U'}
        nickname, user_id, avatar = _profile_with(cookie)
        _save_cookie(cookie, nickname, user_id, app, new_login=True)
        return {'loggedIn': True, 'nickname': nickname or '网易云用户',
                'userId': user_id, 'avatar': avatar, 'saved': True}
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


def lyric(app=None, id=''):
    """按网易云歌曲 ID 获取歌词（带登录 Cookie）。"""
    sid = str(id or '').strip()
    if not sid:
        return {'lyric': '', 'error': '缺少歌曲 ID'}
    try:
        cookie = _load_cookie(app)
        url = 'https://music.163.com/api/song/lyric?id=%s&lv=1&kv=1&tv=-1' % urllib.parse.quote(sid)
        st, h, b = _http_get(url, cookie, timeout=10, allow_redirect=True)
        d = _json_or_empty(b)
        lrc = (d.get('lrc') or {}).get('lyric') or ''
        tlyric = (d.get('tlyric') or {}).get('lyric') or ''
        if not lrc:
            return {'lyric': '', 'error': '暂无歌词', 'tlyric': tlyric}
        return {'lyric': lrc, 'tlyric': tlyric}
    except Exception as e:
        return {'lyric': '', 'error': str(e)}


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
        var tip=el('fxlNetQrTip');
        if(!res||res.error){ if(tip)tip.textContent='查询状态失败，稍后重试…'; return; }
        if(res.loggedIn||res.code===803){
          if(res.loggedIn){
            stopQr();closeQr();toast('网易云登录成功'+(res.nickname?'：'+res.nickname:''));
            fxlNetRefresh();
          }else{
            stopQr();
            if(tip)tip.textContent='授权成功但没有拿到登录 Cookie：请关闭后重试，或点设置里的「网页登录」';
          }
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
      try{
        if(window.__fxlWasLogged!==!!s.loggedIn){
          window.__fxlWasLogged=!!s.loggedIn;
          window.dispatchEvent(new Event('fxl-auth-changed'));
        }
      }catch(e){}
      if(s.loggedIn){
        body.innerHTML='<div style="font-size:14px">✅ 已登录：<b>'+esc(s.nickname||'网易云用户')+'</b>'
          +(s.userId?'<span style="opacity:.5;font-size:12px">（UID '+esc(s.userId)+'）</span>':'')
          +'<span style="display:inline-block;margin-left:8px;padding:2px 8px;border-radius:8px;background:rgba(255,255,255,.10);font-size:12px">已登录 '+(s.days||1)+' 天</span>'
          +'</div><div style="font-size:12px;opacity:.6;margin-top:6px">登录状态长期保活中（每 6 小时自动续期） · 在线音乐的会员/受限歌曲会使用这个账号的权益解析播放地址。</div>'
          +'<div class="fxl-net-row"><button class="primary" onclick="fxlNetQr()">重新扫码</button>'
          +'<button class="primary" style="background:linear-gradient(135deg,#ff4d6d,#c2185b)" onclick="fxlNetWebLogin()">网页登录</button>'
          +'<button class="danger" onclick="fxlNetLogout()">退出登录</button></div>';
      }else{
        body.innerHTML='<div style="font-size:13px;opacity:.75">未登录 · 使用网易云官方接口登录，会员权益随账号生效</div>'
          +'<div class="fxl-net-row"><button class="primary" onclick="fxlNetQr()">扫码登录</button>'
          +'<button class="primary" style="background:linear-gradient(135deg,#ff4d6d,#c2185b)" onclick="fxlNetWebLogin()">网页登录</button>'
          +'<button onclick="fxlNetToggleCookie()">Cookie 登录</button></div>'
          +'<div id="fxlNetCookieBox" style="display:none;gap:8px;margin-top:10px;flex-wrap:wrap">'
          +'<input id="fxlNetCookieInput" type="password" placeholder="粘贴包含 MUSIC_U= 的 Cookie">'
          +'<button class="primary" onclick="fxlNetSaveCookie()">保存</button></div>';
      }
    }).catch(function(){});
  };
  window.fxlNetWebLogin=function(){
    try{
      if(window.FxlNative && window.FxlNative.openNeteaseLogin){
        window.FxlNative.openNeteaseLogin();
      }else{
        window.open('https://music.163.com/login','_blank');
      }
    }catch(e){toast('打开网页登录失败：'+e.message);}
  };
  document.addEventListener('visibilitychange', function(){
    if(!document.hidden){ setTimeout(function(){ if(typeof window.fxlNetRefresh==='function') window.fxlNetRefresh(); }, 300); }
  });
  window.addEventListener('focus', function(){ setTimeout(function(){ if(typeof window.fxlNetRefresh==='function') window.fxlNetRefresh(); }, 300); });
  // 登录保活：页面打开后先续期一次，之后每 6 小时自动续期
  function pingKeepAlive(first){
    fetch('/api/netease/keepalive').then(function(r){return r.json();}).then(function(d){
      if(d&&d.loggedIn&&first){ fxlNetRefresh(); }
    }).catch(function(){});
  }
  setTimeout(function(){ pingKeepAlive(true); }, 2500);
  setInterval(function(){ pingKeepAlive(false); }, 6*3600*1000);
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
