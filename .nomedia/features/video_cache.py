# 极速缓存本地化功能模块
# 需求：播放某部剧时，自动把它相关的集数缓存到本机（本地化），并记录"看了多少集"。
#   - data/video_cache/<剧名>/<集号>/ 存放本机缓存：m3u8 按分片存并生成本机播放列表；
#     直链 mp4 等存成单个文件
#   - data/video_cache.json 存索引：每部剧的集、状态、进度、体积、看了哪些集
#   - GET  /api/video_cache          列表 + 每集的本机播放地址
#   - POST /api/video_cache/track    记录播放进度并自动开始缓存（autosave）
#   - POST /api/video_cache/save     手动缓存某一集
#   - POST /api/video_cache/remove   删除某集/整部剧的缓存
# 播放出口在主程序里：/api/video_cache/playlist.m3u8、/api/video_cache/seg、/api/video_cache/media
# （都带 Range，支持拖动）

import json
import os
import threading
import time
import urllib.parse
import urllib.request

UA = ('Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36')
CHUNK = 256 * 1024
MAX_TOTAL_BYTES = 8 * 1024 * 1024 * 1024
MAX_FILE_BYTES = 2 * 1024 * 1024 * 1024
MAX_SEGMENTS = 3000

_lock = threading.Lock()
_rw_lock = threading.RLock()
_sem = threading.Semaphore(1)  # 【修补】缓存下载只跑 1 路：多路并行会和前台播放抢带宽

# 【修补】缓存下载限速：播放期间主动让路，避免"缓存拖动播放器后腿"造成播放卡顿
_last_play_ts = 0.0
PLAY_WINDOW = 30.0        # 距上次播放动作多少秒内算"正在播放"
PLAY_CHUNK_SLEEP = 0.30   # 播放中：每 256KB 让出 0.30s（约 0.8MB/s，够缓存但不再抢播放带宽）
IDLE_CHUNK_SLEEP = 0.02   # 没在播放：几乎全速


def _mark_play():
    global _last_play_ts
    try:
        _last_play_ts = time.time()
    except Exception:
        pass


def _playing_now():
    try:
        return (time.time() - _last_play_ts) < PLAY_WINDOW
    except Exception:
        return False


def _throttle():
    try:
        time.sleep(PLAY_CHUNK_SLEEP if _playing_now() else IDLE_CHUNK_SLEEP)
    except Exception:
        pass

_jobs = {}
_BAD = set('/' + chr(92) + ':*?' + chr(34) + '<>|' + chr(13) + chr(10) + chr(9) + ' ')


def _data_dir(app):
    base = None
    try:
        base = (getattr(app, 'config', {}) or {}).get('DATA_DIR')
    except Exception:
        base = None
    if not base:
        base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
    return base


def _root(app):
    p = os.path.join(_data_dir(app), 'video_cache')
    try:
        os.makedirs(p, exist_ok=True)
    except Exception:
        pass
    return p


def _safe(s):
    s = (s or '').strip()
    out = ''.join((c if c not in _BAD else '_') for c in s)
    out = out.strip('. _')
    return (out[:60] or 'x')


def _idx_path(app):
    return os.path.join(_data_dir(app), 'video_cache.json')


def _load(app):
    p = _idx_path(app)
    if os.path.exists(p):
        try:
            with open(p, 'r', encoding='utf-8') as f:
                raw = f.read()
            # 【修补】空文件/空白文件是正常初始状态，静默当作空索引，不再打印“读取失败”
            if not raw or not raw.strip():
                return {'dramas': {}}
            d = json.loads(raw)
            if isinstance(d, dict) and isinstance(d.get('dramas'), dict):
                return d
        except Exception as e:
            print('[极速缓存] 索引读取失败: %s' % e)
    return {'dramas': {}}


def _save(app, idx):
    with _rw_lock:
        return _save_locked(app, idx)


def _save_locked(app, idx):
    p = _idx_path(app)
    tmp = p + '.' + str(int(time.time() * 1000)) + '.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(idx, f, ensure_ascii=False)
        os.replace(tmp, p)
    except Exception as e:
        print('[极速缓存] 索引写入失败: %s' % e)


def _dir_size(path):
    total = 0
    try:
        for root, dirs, files in os.walk(path):
            for fn in files:
                try:
                    total += os.path.getsize(os.path.join(root, fn))
                except Exception:
                    pass
    except Exception:
        pass
    return total


def _total_size(app):
    return _dir_size(_root(app))


def _drama(app, idx, title):
    d = idx['dramas'].get(title)
    if not isinstance(d, dict):
        d = {'title': title, 'cover': '', 'total': 0, 'watched': {}, 'eps': {}, 'lastEp': '', 'lastTime': 0}
        idx['dramas'][title] = d
    return d


def _ep_dir(app, title, ep):
    return os.path.join(_root(app), _safe(title), _safe(ep))


def _is_hls(url):
    return '.m3u8' in (url or '').lower()


def _fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Referer': url})
    return urllib.request.urlopen(req, timeout=timeout)


def _playlist(url):
    r = _fetch(url)
    text = r.read().decode('utf-8', 'replace')
    return text, r.geturl()


def _pick_variant(text, base):
    lines = [l.strip() for l in text.splitlines()]
    if any(l.startswith('#EXT-X-STREAM-INF') for l in lines):
        for l in lines:
            if l and not l.startswith('#'):
                return urllib.parse.urljoin(base, l)
    return base


def _segments(text, base):
    out = []
    for l in text.splitlines():
        l = l.strip()
        if l and not l.startswith('#'):
            out.append(urllib.parse.urljoin(base, l))
    return out


def _set_job(title, ep, **kw):
    key = title + '|' + ep
    with _lock:
        j = _jobs.get(key) or {}
        j.update(kw)
        _jobs[key] = j


def _job(title, ep):
    return _jobs.get(title + '|' + ep) or {}


def _set_ep(app, title, ep, **kw):
    with _rw_lock:
        return _set_ep_locked(app, title, ep, **kw)


def _set_ep_locked(app, title, ep, **kw):
    idx = _load(app)
    d = _drama(app, idx, title)
    e = d['eps'].get(ep) or {}
    e.update(kw)
    e['updated'] = int(time.time())
    d['eps'][ep] = e
    if kw.get('watched'):
        d['watched'][ep] = int(time.time())
    d['lastEp'] = ep
    d['lastTime'] = int(time.time())
    _save(app, idx)


def _download_hls(app, title, ep, url, d):
    text, base = _playlist(url)
    base = _pick_variant(text, base)
    if base != url:
        text, base = _playlist(base)
    segs = _segments(text, base)
    if not segs:
        raise Exception('播放列表里没有分片')
    if len(segs) > MAX_SEGMENTS:
        segs = segs[:MAX_SEGMENTS]
    total = len(segs)
    _set_ep(app, title, ep, status='caching', kind='hls', segs=total, url=url, progress=0, bytes=0)
    written = 0
    for i, s in enumerate(segs):
        r = _fetch(s, timeout=30)
        data = r.read()
        if not data:
            raise Exception('第 %d 个分片为空' % i)
        _throttle()  # 【修补】每个分片之间让路
        with open(os.path.join(d, 'seg_%05d.ts' % i), 'wb') as f:
            f.write(data)
        written += len(data)
        if written > MAX_FILE_BYTES:
            raise Exception('单集缓存超过上限')
        if i % 5 == 0 or i == total - 1:
            pct = int((i + 1) * 100 / total)
            _set_job(title, ep, running=True, done=i + 1, total=total, bytes=written)
            _set_ep(app, title, ep, status='caching', segs=total, progress=pct, bytes=written)
    lines = ['#EXTM3U', '#EXT-X-VERSION:3', '#EXT-X-TARGETDURATION:10', '#EXT-X-MEDIA-SEQUENCE:0']
    query = urllib.parse.urlencode({'t': title, 'e': ep})
    for i in range(total):
        lines.append('#EXTINF:10.0,')
        lines.append('/api/video_cache/seg?%s&i=%d' % (query, i))
    lines.append('#EXT-X-ENDLIST')
    with open(os.path.join(d, 'local.m3u8'), 'w', encoding='utf-8') as f:
        f.write(chr(10).join(lines))
    return written


def _download_direct(app, title, ep, url, d):
    pure = (url or '').split('?')[0]
    ext = os.path.splitext(pure)[1].lower()
    if ext not in ('.mp4', '.m4v', '.mov', '.flv', '.mkv', '.webm', '.ts', '.avi'):
        ext = '.mp4'
    fname = 'video' + ext
    r = _fetch(url)
    try:
        total = int(r.headers.get('Content-Length') or 0)
    except Exception:
        total = 0
    _set_ep(app, title, ep, status='caching', kind='file', file=fname, url=url, progress=0, bytes=0, size=0)
    written = 0
    target = os.path.join(d, fname)
    with open(target, 'wb') as f:
        while True:
            chunk = r.read(CHUNK)
            if not chunk:
                break
            f.write(chunk)
            written += len(chunk)
            _throttle()  # 【修补】播放中让路
            if written > MAX_FILE_BYTES:
                raise Exception('单文件缓存超过上限')
            if total and (written >= total or int(written * 100 / total) % 10 == 0):
                _set_ep(app, title, ep, status='caching', progress=int(written * 100 / total), bytes=written)
                _set_job(title, ep, running=True, done=written, total=total, bytes=written)
    return written


def _worker(app, title, ep, url):
    ok = False
    size = 0
    try:
        with _sem:
            if _total_size(app) > MAX_TOTAL_BYTES:
                _set_ep(app, title, ep, status='skipped', reason='本机缓存总量已达上限')
                _set_job(title, ep, running=False, ok=False)
                return
            _set_job(title, ep, running=True, ok=None, started=int(time.time()))
            d = _ep_dir(app, title, ep)
            os.makedirs(d, exist_ok=True)
            if _is_hls(url):
                size = _download_hls(app, title, ep, url, d)
            else:
                size = _download_direct(app, title, ep, url, d)
            ok = size > 0
    except Exception as e:
        print('[极速缓存] 失败 %s 第%s集: %s' % (title, ep, e))
        try:
            _set_ep(app, title, ep, status='fail', error=str(e))
        except Exception:
            pass
    finally:
        _set_job(title, ep, running=False, ok=bool(ok))
        if ok:
            try:
                _set_ep(app, title, ep, status='done', progress=100, bytes=size, size=size)
                print('[极速缓存] 完成 %s 第%s集，共 %d 字节' % (title, ep, size))
            except Exception:
                pass


def _is_junk_url(url):
    u = (url or '').lower()
    if not u.startswith('http'):
        return True
    for bad in ('.jpg', '.jpeg', '.png', '.webp', '.gif'):
        if u.endswith(bad):
            return True
    return False


def _start(app, title, ep, url):
    title = (title or '').strip()
    ep = str(ep or '1').strip()
    url = (url or '').strip()
    if not title or not url:
        return {'started': False, 'reason': '缺少剧名或地址'}
    if not url.lower().startswith('http'):
        return {'started': False, 'reason': '地址不合法'}
    key = title + '|' + ep
    with _lock:
        j = _jobs.get(key) or {}
        if j.get('running'):
            return {'started': False, 'reason': '这一集正在缓存中'}
    idx = _load(app)
    d = _drama(app, idx, title)
    e = d['eps'].get(ep) or {}
    if e.get('status') == 'done' and (e.get('file') or e.get('segs')):
        return {'started': False, 'reason': '这一集已缓存过', 'done': True}
    _set_ep(app, title, ep, status='queued', url=url, progress=0)
    threading.Thread(target=_worker, args=(app, title, ep, url), daemon=True).start()
    return {'started': True, 'reason': ''}


def init(app):
    app.routes.append(('GET', '/api/video_cache', list_cache))
    app.routes.append(('POST', '/api/video_cache/track', track))
    app.routes.append(('POST', '/api/video_cache/save', save_ep))
    app.routes.append(('POST', '/api/video_cache/remove', remove_ep))
    app.routes.append(('POST', '/api/video_cache/forget', forget_ep))
    app.routes.append(('POST', '/api/video_cache/queue', queue_episodes))
    app.routes.append(('GET', '/api/video_cache/prefetch', prefetch_api))
    threading.Thread(target=_prefetch_pump, args=(app,), daemon=True).start()
    print('[极速缓存] 后台预缓存线程已启动')


def _play_url(title, ep, e):
    query = urllib.parse.urlencode({'t': title, 'e': ep})
    if e.get('kind') == 'hls' and e.get('segs'):
        return '/api/video_cache/playlist.m3u8?' + query
    if e.get('file'):
        return '/api/video_cache/media?' + query + '&f=' + urllib.parse.quote(e.get('file') or '')
    return ''


def list_cache(app):
    try:
        idx = _load(app)
        out = []
        for title, d in idx.get('dramas', {}).items():
            eps = []
            for ep, e in (d.get('eps') or {}).items():
                j = _job(title, ep)
                eps.append({
                    'ep': ep,
                    'status': e.get('status') or 'unknown',
                    'position': e.get('position') or 0,
                    'duration': e.get('duration') or 0,
                    'posTime': e.get('posTime') or 0,
                    'progress': e.get('progress') or 0,
                    'size': e.get('size') or e.get('bytes') or 0,
                    'segs': e.get('segs') or 0,
                    'kind': e.get('kind') or '',
                    'watched': bool((d.get('watched') or {}).get(ep)),
                    'running': bool(j.get('running')),
                    'play': _play_url(title, ep, e) if e.get('status') == 'done' else '',
                    'error': e.get('error') or '',
                    'url': e.get('url') or '',
                })

            def _epnum(x):
                try:
                    return int(x['ep'])
                except Exception:
                    return 0
            eps.sort(key=_epnum)
            out.append({
                'title': title,
                'cover': d.get('cover') or '',
                'total': d.get('total') or 0,
                'lastEp': d.get('lastEp') or '',
                'lastWatchedEp': d.get('lastWatchedEp') or '',
                'lastTime': d.get('lastTime') or 0,
                'watchedCount': len(d.get('watched') or {}),
                'cachedCount': len([x for x in eps if x['status'] == 'done']),
                'eps': eps,
            })
        out.sort(key=lambda x: x.get('lastTime') or 0, reverse=True)
        return {'success': True, 'items': out, 'total': len(out),
                'cacheBytes': _total_size(app), 'root': _root(app),
                'prefetch': prefetch_state(app)}
    except Exception as e:
        return {'success': False, 'error': str(e)}


def track(app, data=None):
    _mark_play()  # 【修补】记录播放动作时间，缓存下载据此让路
    with _rw_lock:
        return track_locked(app, data)


def track_locked(app, data=None):
    try:
        data = data if isinstance(data, dict) else {}
        title = str(data.get('title') or '').strip()
        if not title:
            return {'success': False, 'error': '缺少剧名'}
        ep = str(data.get('ep') or '1').strip()
        idx = _load(app)
        d = _drama(app, idx, title)
        if data.get('cover'):
            d['cover'] = str(data.get('cover'))
        try:
            tot = int(data.get('total') or 0)
            if tot > 0:
                d['total'] = tot
        except Exception:
            pass
        label = (data.get('epLabel') or '') or (ep + '集')
        if data.get('watched', True):
            d['watched'][ep] = int(time.time())
        d.setdefault('labels', {})[ep] = label
        d['lastEp'] = ep
        d['lastTime'] = int(time.time())
        url = str(data.get('url') or '').strip()
        if url:
            e = d['eps'].get(ep) or {}
            e['url'] = url
            if data.get('progress'):
                e['progress'] = data.get('progress')
            d['eps'][ep] = e
        # 时间缓存：记住这一集看到第几秒（0 不覆盖，避免刚进播放就把断点抹掉）
        try:
            pos = int(float(data.get('position') or 0))
        except Exception:
            pos = 0
        try:
            dur = int(float(data.get('duration') or 0))
        except Exception:
            dur = 0
        if pos > 0 or dur > 0:
            e = d['eps'].get(ep) or {}
            if pos > 0:
                e['position'] = pos
                e['posTime'] = int(time.time())
                d['lastWatchedEp'] = ep
            if dur > 0:
                e['duration'] = dur
            d['eps'][ep] = e
        _save(app, idx)
        res = {'success': True, 'watchedCount': len(d['watched']), 'started': False, 'reason': ''}
        if url and data.get('autosave', True) and not _is_junk_url(url):
            r = _start(app, title, ep, url)
            res['started'] = bool(r.get('started'))
            res['reason'] = r.get('reason') or ''
        return res
    except Exception as e:
        return {'success': False, 'error': str(e)}


def save_ep(app, data=None):
    with _rw_lock:
        return save_ep_locked(app, data)


def save_ep_locked(app, data=None):
    try:
        data = data if isinstance(data, dict) else {}
        title = str(data.get('title') or '').strip()
        ep = str(data.get('ep') or '1').strip()
        url = str(data.get('url') or '').strip()
        if not title or not url:
            return {'success': False, 'error': '缺少剧名或地址'}
        idx = _load(app)
        d = _drama(app, idx, title)
        e = d['eps'].get(ep) or {}
        e['url'] = url
        d['eps'][ep] = e
        d['lastEp'] = ep
        d['lastTime'] = int(time.time())
        _save(app, idx)
        r = _start(app, title, ep, url)
        return {'success': True, 'started': bool(r.get('started')), 'reason': r.get('reason') or ''}
    except Exception as e:
        return {'success': False, 'error': str(e)}


def remove_ep(app, data=None):
    with _rw_lock:
        return remove_ep_locked(app, data)


def remove_ep_locked(app, data=None):
    try:
        import shutil
        data = data if isinstance(data, dict) else {}
        title = str(data.get('title') or '').strip()
        ep = str(data.get('ep') or '').strip()
        idx = _load(app)
        if title and title not in idx.get('dramas', {}):
            return {'success': False, 'error': '没有这部剧的缓存'}
        if title and ep:
            d = idx['dramas'][title]
            d.get('eps', {}).pop(ep, None)
            d.get('watched', {}).pop(ep, None)
            shutil.rmtree(_ep_dir(app, title, ep), ignore_errors=True)
        elif title:
            idx['dramas'].pop(title, None)
            shutil.rmtree(os.path.join(_root(app), _safe(title)), ignore_errors=True)
        else:
            for t in list(idx.get('dramas', {}).keys()):
                shutil.rmtree(os.path.join(_root(app), _safe(t)), ignore_errors=True)
            idx['dramas'] = {}
        _save(app, idx)
        return {'success': True, 'cacheBytes': _total_size(app)}
    except Exception as e:
        return {'success': False, 'error': str(e)}



def forget_ep(app, data=None):
    """只清掉某一集的观看进度（已缓存的文件不动）"""
    try:
        data = data if isinstance(data, dict) else {}
        title = str(data.get('title') or '').strip()
        ep = str(data.get('ep') or '').strip()
        if not title or not ep:
            return {'success': False, 'error': '缺少剧名或集号'}
        with _rw_lock:
            idx = _load(app)
            d = idx.get('dramas', {}).get(title)
            if not d:
                return {'success': False, 'error': '没有这部剧的记录'}
            e = (d.get('eps') or {}).get(ep)
            if isinstance(e, dict):
                e.pop('position', None)
                e.pop('duration', None)
                e.pop('posTime', None)
            d.get('watched', {}).pop(ep, None)
            if d.get('lastWatchedEp') == ep:
                d['lastWatchedEp'] = ''
            _save(app, idx)
        return {'success': True}
    except Exception as e:
        return {'success': False, 'error': str(e)}



def get_css():
    return '''
.danmu-video-cache-modal{position:fixed;inset:0;z-index:100060;background:rgba(0,0,0,.6);display:flex;align-items:center;justify-content:center}
.fxl-vc-box{width:min(92vw,560px);max-height:80vh;overflow:auto;background:#15161a;color:#eee;border-radius:16px;padding:14px}
.fxl-vc-head{display:flex;justify-content:space-between;align-items:center;font-weight:600;margin-bottom:10px}
.fxl-vc-close{cursor:pointer;opacity:.7;padding:4px 8px}
.fxl-vc-drama{margin-bottom:12px;border-bottom:1px solid rgba(255,255,255,.08);padding-bottom:8px}
.fxl-vc-title{font-size:14px;font-weight:600}
.fxl-vc-meta{font-size:12px;opacity:.65;margin:4px 0}
.fxl-vc-ep{display:flex;align-items:center;gap:8px;font-size:12px;padding:4px 0;flex-wrap:wrap}
.fxl-vc-ep button{background:rgba(255,255,255,.1);border:0;color:#eee;border-radius:8px;padding:4px 8px;font-size:12px}
.fxl-vc-ep .ok{color:#7fd18a}
.fxl-vc-ep .ing{color:#e2af6b}
.fxl-vc-ep .bad{color:#e06c6c}
.fxl-vc-empty{opacity:.6;padding:20px;text-align:center}
.fxl-vc-btn{background:rgba(255,255,255,.12);border:0;color:#eee;border-radius:10px;padding:6px 10px;font-size:12px;cursor:pointer}
'''


def get_js():
    return '''

// ====================== 极速缓存本地化 + 时间缓存（断点续播） ======================
(function () {
  var QT = String.fromCharCode(34);
  var lastKey = '';
  var lastPush = 0;
  var lastSnapshot = null;
  var lastOpen = false;
  var posMap = {};
  var lastSeenKey = '';
  var resumedKey = '';
  var resumeWindow = 0;
  var playMap = {};
  var fallbackKey = "";
  var stallTicks = 0;
  var lastAdvancePos = -1;

  function q(sel) { return document.querySelector(sel); }
  function videoEl() { return document.getElementById("ov-player"); }
  function playerOpen() {
    var m = document.getElementById("danmu-player-modal");
    return !!(m && m.style.display && m.style.display !== "none");
  }
  function titleNow() {
    var el = document.getElementById("ov-title");
    var t = el ? String(el.textContent || "").trim() : "";
    if (!t) {
      try { if (typeof watchHistory !== "undefined" && watchHistory && watchHistory.length) t = watchHistory[0].title || ""; } catch (e) {}
    }
    return t;
  }
  function epNow() {
    try { return String((window._lastPlayEpIdx || 0) + 1); } catch (e) { return ""; }
  }
  function ctx() {
    var url = window._lastPlayUrl || "";
    var forced = window.__fxlVCForce;
    if (forced && url && url.indexOf("\/api\/video_cache\/") === 0) {
      return { title: forced.title, ep: String(forced.ep), url: url };
    }
    if (!url || url.indexOf("\/api\/video_cache\/") === 0) return null;
    var title = titleNow();
    var ep = epNow();
    if (!title || !ep || ep === "0") return null;
    return { title: title, ep: ep, url: url };
  }
  function epLabel(ep) {
    try {
      if (typeof watchHistory !== "undefined" && watchHistory && watchHistory.length) {
        var r = watchHistory[0];
        if ((r.title || "") === titleNow() && r.episode) return r.episode;
      }
    } catch (e) {}
    return ep + "集";
  }
  function currentPos() {
    var v = videoEl();
    if (!v || !v.currentTime || !isFinite(v.currentTime)) return 0;
    return Math.floor(v.currentTime);
  }
  function currentDur() {
    var v = videoEl();
    if (!v || !v.duration || !isFinite(v.duration)) return 0;
    return Math.floor(v.duration);
  }
  function fmtTime(sec) {
    sec = Math.max(0, Math.floor(sec || 0));
    var h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    function pp(x) { return (x < 10 ? "0" : "") + x; }
    return (h > 0 ? (h + ":" + pp(m)) : m) + ":" + pp(s);
  }
  function post(path, body) {
    return fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) })
      .then(function (r) { return r.json(); });
  }
  function toast(m) {
    if (typeof danmuToast === "function") { danmuToast(m); return; }
    var el = document.createElement("div");
    el.className = "video-ext-toast";
    el.textContent = m;
    document.body.appendChild(el);
    setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 1800);
  }
  function pushPos(snap) {
    if (!snap || !snap.ctx || !snap.pos || snap.pos < 3) return;
    post("\/api\/video_cache\/track", {
      title: snap.ctx.title, ep: snap.ctx.ep, epLabel: epLabel(snap.ctx.ep), url: snap.ctx.url,
      position: snap.pos, duration: snap.dur || 0, progress: snap.dur ? Math.round(snap.pos * 100 / snap.dur) : 0,
      autosave: false, watched: true
    }).then(function () { posMap[snap.ctx.title + "|" + snap.ctx.ep] = snap.pos; }).catch(function () {});
  }
  function track(force) {
    try {
      var c = ctx();
      if (!c || !playerOpen()) return;
      var key = c.title + "|" + c.ep + "|" + c.url;
      var now = Date.now();
      var changed = (key !== lastKey);
      if (!changed && !force && (now - lastPush) < 15000) return;
      lastKey = key;
      lastPush = now;
      var pos = currentPos();
      var dur = currentDur();
      var body = {
        title: c.title, ep: c.ep, epLabel: epLabel(c.ep), url: c.url,
        mode: window._lastPlayMode || "", progress: dur ? Math.round(pos * 100 / dur) : 0,
        total: totalNow(), autosave: true, duration: dur
      };
      if (pos > 2) body.position = pos;
      post("\/api\/video_cache\/track", body).then(function (d) {
        if (d && d.started) toast("极速缓存中：" + c.title + " " + epLabel(c.ep));
      }).catch(function () {});
    } catch (e) {}
  }
  function refreshPosMap() {
    return fetch("\/api\/video_cache", { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (d) {
      if (!d || !d.success) return;
      (d.items || []).forEach(function (it) {
        (it.eps || []).forEach(function (e) {
          if (e.position) posMap[it.title + "|" + e.ep] = e.position;
          playMap[it.title + "|" + e.ep] = (e.status === "done" && e.play) ? e.play : "";
        });
      });
    }).catch(function () {});
  }
  var zoomOn = false;
  var zoomMemo = null;
  function fxlToggleVideoZoom() {
    zoomOn = !zoomOn;
    var m = document.getElementById("danmu-player-modal");
    var bar = document.querySelector(".online-mini-player");
    var right = document.querySelector(".danmu-player-right");
    var btn = document.getElementById("fxl-zoom-btn");
    if (zoomOn) {
      zoomMemo = { bar: bar ? bar.style.display : "", right: right ? right.style.display : "", height: m ? m.style.height : "", bottom: m ? m.style.bottom : "" };
      if (bar) bar.style.display = "none";
      if (right) right.style.display = "none";
      if (m) { m.style.bottom = "0px"; m.style.height = "100%"; m.__fxlBarH = -1; m.__fxlZoom = true; }
      if (btn) btn.innerHTML = "还原";
      toast("已放大到整屏，点「还原」恢复");
      try { var el = document.documentElement; if (el.requestFullscreen) el.requestFullscreen(); } catch (e) {}
    } else {
      var mem = zoomMemo || {};
      if (bar) bar.style.display = mem.bar || "";
      if (right) right.style.display = mem.right || "";
      if (m) { m.style.bottom = mem.bottom || "0px"; m.style.height = mem.height || "100%"; m.__fxlBarH = -1; m.__fxlZoom = false; }
      if (btn) btn.innerHTML = "放大";
      toast("已还原");
      try { if (document.fullscreenElement) document.exitFullscreen(); } catch (e) {}
    }
  }
  function ensureZoomBtn() {
    var head = document.querySelector(".danmu-player-header");
    if (!head || document.getElementById("fxl-zoom-btn")) return;
    var zb = document.createElement("button");
    zb.id = "fxl-zoom-btn";
    zb.type = "button";
    zb.className = "danmu-control-btn";
    zb.style.cssText = "margin-left:auto;opacity:.95";
    zb.innerHTML = "放大";
    zb.title = "放大到整屏（再点一次还原）";
    zb.onclick = function (ev) { if (ev && ev.stopPropagation) ev.stopPropagation(); fxlToggleVideoZoom(); };
    head.appendChild(zb);
  }
  function alignPlayerToMiniBar() {
    var m = document.getElementById("danmu-player-modal");
    if (!m) return;
    if (m.__fxlZoom) return;
    var bar = document.querySelector(".online-mini-player");
    var h = 0;
    if (bar) {
      var st = null;
      try { st = window.getComputedStyle ? window.getComputedStyle(bar) : null; } catch (e) {}
      var hidden = !!(st && (st.display === "none" || st.visibility === "hidden"));
      if (!hidden && bar.getBoundingClientRect) h = Math.round(bar.getBoundingClientRect().height || 0);
    }
    var want = h > 0 ? h : 0;
    if (want > (window.innerHeight || 800) * 0.4) want = 0;   // 量出离谱的高度就不动，避免把播放页挤没
    if (m.__fxlBarH !== want) {
      m.__fxlBarH = want;
      if (want > 0) { m.style.bottom = want + "px"; m.style.height = "calc(100% - " + want + "px)"; }
      else { m.style.bottom = "0px"; m.style.height = "100%"; }
    }
  }
  function tick() {
    alignPlayerToMiniBar();
    try { ensureZoomBtn(); } catch (e) {}
    try { syncQueue(ctx()); } catch (e) {}
    var open = playerOpen();
    var v = videoEl();
    if (open && !lastOpen) { lastSeenKey = ""; resumedKey = ""; resumeWindow = Date.now(); }
    if (open && v) {
      var c = ctx();
      if (c) {
        var key = c.title + "|" + c.ep + "|" + c.url;
        if (key !== lastSeenKey) { lastSeenKey = key; resumeWindow = Date.now(); resumedKey = ""; fallbackKey = ""; stallTicks = 0; }
        lastSnapshot = { ctx: c, pos: currentPos(), dur: currentDur(), key: key };
        var want = posMap[c.title + "|" + c.ep] || 0;
        var fresh = (Date.now() - resumeWindow) < 30000;
        if (want > 10 && fresh && resumedKey !== key && v.readyState >= 1 && v.currentTime < 5) {
          var dur2 = currentDur();
          if (!dur2 || want < dur2 - 20) {
            try { v.currentTime = want; toast("已从 " + fmtTime(want) + " 继续播放"); } catch (e) {}
          }
          resumedKey = key;
        }
        var epKey = c.title + "|" + c.ep;
        if (c.url.indexOf("/api/video_cache/") !== 0) {
          var posNow = currentPos();
          if (v.paused === false && posNow > 0) {
            if (posNow === lastAdvancePos) { stallTicks++; } else { stallTicks = 0; lastAdvancePos = posNow; }
            if (stallTicks >= 8 && fallbackKey !== epKey) {
              var localUrl = playMap[epKey] || "";
              if (localUrl) {
                fallbackKey = epKey;
                posMap[epKey] = posNow;
                window.__fxlVCForce = { title: c.title, ep: c.ep, key: localUrl };
                toast("网络卡顿，已切到本机缓存继续播放");
                try { if (typeof loadAndPlayVideo === "function") loadAndPlayVideo(localUrl, -1, "direct"); } catch (e2) {}
                stallTicks = 0;
              }
            }
          } else { stallTicks = 0; lastAdvancePos = posNow; }
        }
      }
    }
    if (lastOpen && !open) { pushPos(lastSnapshot); }
    lastOpen = open;
  }
  function totalNow() { try { return (window._currentEpisodes && window._currentEpisodes.length) || 0; } catch (e) { return 0; } }
  function fmtSize(b) {
    b = b || 0;
    if (b > 1073741824) return (b / 1073741824).toFixed(2) + " GB";
    if (b > 1048576) return (b / 1048576).toFixed(1) + " MB";
    if (b > 1024) return (b / 1024).toFixed(0) + " KB";
    return b + " B";
  }
  function stateText(e) {
    if (e.status === "done") return "<span class=" + QT + "ok" + QT + ">已缓存 " + fmtSize(e.size) + "</span>";
    if (e.running || e.status === "caching") return "<span class=" + QT + "ing" + QT + ">缓存中 " + (e.progress || 0) + "%</span>";
    if (e.status === "fail") return "<span class=" + QT + "bad" + QT + ">缓存失败" + (e.error ? ("：" + e.error) : "") + "</span>";
    if (e.status === "skipped") return "<span class=" + QT + "bad" + QT + ">已跳过（超出上限）</span>";
    if (e.status === "queued") return "<span class=" + QT + "ing" + QT + ">排队中</span>";
    return "<span>未缓存</span>";
  }
  function posText(e) {
    if (!e.position) return "";
    var t = "看到 " + fmtTime(e.position) + (e.duration ? (" / " + fmtTime(e.duration)) : "");
    return "<span style=" + QT + "color:#8fb7e2" + QT + ">" + t + "</span>";
  }
  var queuedKey = "";
  function syncQueue(c) {
    try {
      if (!c || !c.title) return;
      var lib = window._sourceLibrary;
      if (!lib || !lib.length) return;
      var i = window._lastPlaySrcIdx;
      if (typeof i !== "number" || i < 0 || i >= lib.length) i = 0;
      var s = lib[i] || null;
      var eps = s && s.episodes ? s.episodes : null;
      if (!eps || !eps.length) return;
      var want = lib.length > 1 ? (window._lastPlaySrcIdx || 0) : i;
      var key = c.title + "|" + eps.length + "|" + c.ep + "|" + want;
      if (queuedKey === key) return;
      var list = [];
      for (var n = 0; n < eps.length; n++) {
        var it = eps[n] || {};
        var u = it.url || it.playUrl || "";
        if (!u) continue;
        list.push({ ep: String(n + 1), url: u, label: it.name || ("第" + (n + 1) + "集") });
      }
      if (!list.length) return;
      queuedKey = key;
      post("\/api\/video_cache\/queue", { title: c.title, current: c.ep, limit: 2, eps: list })
        .then(function () {})
        .catch(function () { queuedKey = ""; });
    } catch (e) {}
  }
  function render() {
    fetch("\/api\/video_cache", { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (d) {
      var list = q(".fxl-vc-list");
      if (!list) return;
      if (!d || !d.success) { list.innerHTML = "<div class=" + QT + "fxl-vc-empty" + QT + ">读取失败</div>"; return; }
      (d.items || []).forEach(function (it) {
        (it.eps || []).forEach(function (e) {
          if (e.position) posMap[it.title + "|" + e.ep] = e.position;
          playMap[it.title + "|" + e.ep] = (e.status === "done" && e.play) ? e.play : "";
        });
      });
      if (!d.items || !d.items.length) {
        list.innerHTML = "<div class=" + QT + "fxl-vc-empty" + QT + ">还没有缓存。播放任意一集，会自动把这一集缓存到本机，同时记住看到第几分钟。</div>";
        return;
      }
      var html = "<div class=" + QT + "fxl-vc-meta" + QT + ">本机缓存共 " + fmtSize(d.cacheBytes) + "，存放于 " + (d.root || "") + "</div>";
      var pfd = (d.prefetch && d.prefetch.dramas) ? d.prefetch.dramas : (d.prefetch || []);
      var pfMap = {};
      pfd.forEach(function (x) { if (x && x.title) pfMap[x.title] = x; });
      var pfRun = [];
      pfd.forEach(function (x) { if (x && x.running) pfRun.push(x); });
      html += "<div class=" + QT + "fxl-vc-meta" + QT + ">后台预缓存：<span style=" + QT + "color:#00d4aa" + QT + ">" +
        (pfRun.length ? ("正在缓存 " + pfRun.map(function (x) { return x.title + " 第" + x.next + "集"; }).join("、")) : "空闲（有播放时自动接着缓存下一集）") +
        "</span>　·　已登记 " + pfd.length + " 部剧" + (d.cacheBytes ? ("　·　本机已占 " + fmtSize(d.cacheBytes)) : "") + "</div>";
      d.items.forEach(function (it) {
        var lastEpObj = null;
        (it.eps || []).forEach(function (x) { if (String(x.ep) === String(it.lastEp || it.lastWatchedEp)) lastEpObj = x; });
        var mine = "";
        if (lastEpObj && lastEpObj.position) mine = "　·　最近看到第" + lastEpObj.ep + "集 " + fmtTime(lastEpObj.position);
        html += "<div class=" + QT + "fxl-vc-drama" + QT + "><div class=" + QT + "fxl-vc-title" + QT + ">" + it.title + "</div>";
        html += "<div class=" + QT + "fxl-vc-meta" + QT + ">已看 " + (it.watchedCount || 0) + " 集" + (it.total ? (" / 共 " + it.total + " 集") : "") + "　·　已缓存 " + (it.cachedCount || 0) + " 集" + mine + "</div>";
        var pf = pfMap[it.title];
        if (pf) {
          var pfx = pf.running ? ("正在后台缓存 第" + pf.next + "集") : (pf.next ? ("下一集 第" + pf.next + "集 待缓存") : "本剧已缓存到当前进度");
          html += "<div class=" + QT + "fxl-vc-meta" + QT + " style=" + QT + "color:#00d4aa" + QT + ">后台预缓存：提前 " + pf.limit + " 集　·　" + pfx + "　·　已缓存 " + pf.cached + "/" + pf.episodes + " 集</div>";
        }
        (it.eps || []).forEach(function (e) {
          html += "<div class=" + QT + "fxl-vc-ep" + QT + "><span>第" + e.ep + "集</span>" + stateText(e) + posText(e) +
            (e.play ? "<button data-act=" + QT + "play" + QT + " data-play=" + QT + e.play + QT + " data-ep=" + QT + e.ep + QT + " data-title=" + QT + it.title + QT + ">本机播放</button>" : "") +
            (e.url ? "<button data-act=" + QT + "save" + QT + " data-ep=" + QT + e.ep + QT + " data-url=" + QT + e.url + QT + " data-title=" + QT + it.title + QT + ">缓存这一集</button>" : "") +
            "<button data-act=" + QT + "forget" + QT + " data-ep=" + QT + e.ep + QT + " data-title=" + QT + it.title + QT + ">清掉进度</button>" +
            "<button data-act=" + QT + "del" + QT + " data-ep=" + QT + e.ep + QT + " data-title=" + QT + it.title + QT + ">删除缓存</button>" +
            "</div>";
        });
        html += "</div>";
      });
      list.innerHTML = html;
      Array.prototype.forEach.call(list.querySelectorAll("button[data-act]"), function (btn) {
        btn.onclick = function () {
          var act = btn.getAttribute("data-act");
          var title = btn.getAttribute("data-title") || "";
          var ep = btn.getAttribute("data-ep") || "";
          if (act === "play") { playLocal(btn.getAttribute("data-play"), title, ep); return; }
          if (act === "save") {
            post("\/api\/video_cache\/save", { title: title, ep: ep, url: btn.getAttribute("data-url") })
              .then(function (r) { toast(r && r.started ? "已开始缓存" : ((r && r.reason) || "已处理")); render(); });
            return;
          }
          if (act === "forget") {
            post("\/api\/video_cache\/forget", { title: title, ep: ep }).then(function () {
              delete posMap[title + "|" + ep];
              resumedKey = "";
              toast("已清掉第" + ep + "集的观看进度");
              render();
            });
            return;
          }
          if (act === "del") {
            post("\/api\/video_cache\/remove", { title: title, ep: ep }).then(function () { render(); });
          }
        };
      });
    }).catch(function () {});
  }
  function closePanel() {
    var old = document.getElementById("danmu-video-cache-modal");
    if (old && old.parentNode) old.parentNode.removeChild(old);
  }
  function playLocal(playUrl, title, ep) {
    if (!playUrl) return;
    pushPos(lastSnapshot);
    var m = document.getElementById("danmu-player-modal");
    if (m) m.style.display = "flex";
    closePanel();
    window.__fxlVCForce = { title: title, ep: String(ep || 1), key: playUrl };
    if (typeof loadAndPlayVideo === "function") {
      try { loadAndPlayVideo(playUrl, -1, "direct"); toast("本机播放：" + (title || "") + " 第" + ep + "集"); }
      catch (e) { toast("本机播放失败：" + e.message); }
    } else {
      toast("播放器未就绪，请先打开在线影视");
    }
  }
  function open() {
    closePanel();
    var box = document.createElement("div");
    box.id = "danmu-video-cache-modal";
    box.className = "danmu-video-cache-modal";
    box.innerHTML = "<div class=" + QT + "fxl-vc-box" + QT + "><div class=" + QT + "fxl-vc-head" + QT + ">极速缓存（本机）<span class=" + QT + "fxl-vc-close" + QT + ">✕</span></div><div class=" + QT + "fxl-vc-list" + QT + ">加载中...</div></div>";
    document.body.appendChild(box);
    box.onclick = function (ev) { if (ev.target === box) closePanel(); };
    var c = box.querySelector(".fxl-vc-close");
    if (c) c.onclick = closePanel;
    render();
  }
  function injectButton() {
    if (!playerOpen()) return;
    if (document.getElementById("fxl-vc-enter")) return;
    var host = document.getElementById("danmu-player-right") || q(".danmu-player-right") || q(".danmu-player-toolbar") || q(".danmu-player-head");
    if (!host) return;
    var b = document.createElement("button");
    b.id = "fxl-vc-enter";
    b.className = "fxl-vc-btn";
    b.textContent = "极速缓存";
    b.onclick = open;
    host.appendChild(b);
  }
  window.openVideoCache = open;
  window.__fxlVC = { posMap: posMap, refreshPosMap: refreshPosMap };
  refreshPosMap();
  setInterval(function () { tick(); }, 1000);
  setInterval(function () { track(false); }, 5000);
  setInterval(function () { refreshPosMap(); }, 20000);
  setInterval(function () { injectButton(); }, 2000);
  setInterval(function () { if (document.getElementById("danmu-video-cache-modal")) render(); }, 4000);
  try {
    document.addEventListener("visibilitychange", function () { if (document.hidden) pushPos(lastSnapshot); });
    window.addEventListener("beforeunload", function () { pushPos(lastSnapshot); });
  } catch (e) {}
})();
'''


# ====================== 后台预缓存（前台可查看） ======================
# 思路：前端只要把整部剧每一集的地址交给后台一次，后台就按“正在看的那一集之后”
# 顺序预缓存（一次只跑一集，不跟前台播放抢带宽），下一集在你点开之前就已经在本机了。
_prefetch = {}
_prefetch_lock = threading.Lock()
PREFETCH_DEFAULT = 2
PREFETCH_MAX = 5
PREFETCH_INTERVAL = 6


def queue_episodes(app, data=None):
    data = data if isinstance(data, dict) else {}
    title = str(data.get('title') or '').strip()
    if not title:
        return {'success': False, 'error': '缺少剧名'}
    try:
        limit = int(data.get('limit') or PREFETCH_DEFAULT)
    except Exception:
        limit = PREFETCH_DEFAULT
    limit = max(0, min(PREFETCH_MAX, limit))
    added = 0
    with _prefetch_lock:
        q = _prefetch.setdefault(title, {'queue': {}, 'labels': {}, 'limit': limit})
        q['limit'] = limit
        q['current'] = str(data.get('current') or q.get('current') or '').strip()
        for it in (data.get('eps') or []):
            if not isinstance(it, dict):
                continue
            e = str(it.get('ep') or '').strip()
            u = str(it.get('url') or '').strip()
            if not e or not u.lower().startswith('http') or _is_junk_url(u):
                continue
            if q['queue'].get(e) != u:
                q['queue'][e] = u
                added += 1
            if it.get('label'):
                q['labels'][e] = str(it.get('label')).strip()
        q['updated'] = int(time.time())
        total = len(q['queue'])
    return {'success': True, 'title': title, 'episodes': total, 'added': added, 'limit': limit}


def prefetch_state(app):
    """给前台看的数据：每部剧后台预缓存到哪一集、队列里还有几集。"""
    try:
        idx = _load(app)
    except Exception:
        idx = {'dramas': {}}
    with _prefetch_lock:
        snap = {t: {'queue': dict(q.get('queue') or {}), 'labels': dict(q.get('labels') or {}),
                    'limit': int(q.get('limit') or PREFETCH_DEFAULT),
                    'current': q.get('current') or '', 'updated': q.get('updated') or 0}
                for t, q in _prefetch.items()}
    running_any = False
    out = []
    for title, q in snap.items():
        d = (idx.get('dramas') or {}).get(title) or {}
        eps = d.get('eps') or {}
        cur = str(d.get('lastWatchedEp') or d.get('lastEp') or q.get('current') or '')
        order = sorted([e for e in q['queue'] if str(e).isdigit()], key=lambda x: int(x))
        items = []
        for e in order:
            st = (eps.get(e) or {}).get('status') or 'unknown'
            items.append({'ep': e, 'label': q['labels'].get(e) or '', 'status': st,
                          'progress': (eps.get(e) or {}).get('progress') or 0,
                          'running': bool((_job(title, e) or {}).get('running')), 'done': st == 'done'})
        nxt = ''
        ahead = 0
        if str(cur).isdigit():
            for e in order:
                if int(e) <= int(cur):
                    continue
                st = (eps.get(e) or {}).get('status') or 'unknown'
                if st == 'done':
                    ahead += 1
                    continue
                if st in ('skipped', 'fail'):
                    continue
                if not nxt:
                    nxt = e
        running = bool((_job(title, nxt) or {}).get('running')) if nxt else False
        running_any = running_any or running
        out.append({'title': title, 'current': cur, 'next': nxt, 'ahead': ahead, 'limit': q['limit'],
                    'episodes': len(order), 'cached': len([x for x in items if x['done']]),
                    'running': running, 'updated': q['updated'],
                    'pending': [x['ep'] for x in items if not x['done']][:q['limit']],
                    'items': items[-30:]})
    out.sort(key=lambda x: x.get('updated') or 0, reverse=True)
    return {'dramas': out, 'running': running_any, 'queued': len(out), 'interval': PREFETCH_INTERVAL}


def prefetch_api(app, data=None):
    return {'success': True, 'prefetch': prefetch_state(app), 'cacheBytes': _total_size(app),
            'maxBytes': MAX_TOTAL_BYTES}


def _prefetch_tick(app):
    if any(bool(j.get('running')) for j in list(_jobs.values())):
        return                                   # 一次只跑一个，别和前台播放抢带宽
    if _total_size(app) > MAX_TOTAL_BYTES:
        return
    try:
        idx = _load(app)
    except Exception:
        return
    with _prefetch_lock:
        snap = {t: {'queue': dict(q.get('queue') or {}), 'limit': int(q.get('limit') or PREFETCH_DEFAULT),
                    'current': q.get('current') or ''} for t, q in _prefetch.items()}
    for title, q in snap.items():
        if q['limit'] <= 0:
            continue
        d = (idx.get('dramas') or {}).get(title) or {}
        eps = d.get('eps') or {}
        cur = str(d.get('lastWatchedEp') or d.get('lastEp') or q.get('current') or '')
        if not cur.isdigit():
            continue
        order = sorted([e for e in q['queue'] if str(e).isdigit()], key=lambda x: int(x))
        after = [e for e in order if int(e) > int(cur)]
        # 语义：始终让“正在看的那一集之后”保持 limit 集已经在本机
        ahead_done = [e for e in after if ((eps.get(e) or {}).get('status') or '') == 'done']
        if len(ahead_done) >= q['limit']:
            continue
        for e in after:
            st = (eps.get(e) or {}).get('status') or 'unknown'
            if st == 'done' or st in ('skipped', 'fail'):
                continue
            if (_job(title, e) or {}).get('running'):
                return
            url = q['queue'].get(e) or ''
            if not url:
                break
            r = _start(app, title, e, url)
            print('[极速缓存] 后台预缓存 %s 第%s集: %s' % (title, e, (r or {}).get('reason') or '已开始'))
            return


def _prefetch_pump(app):
    while True:
        try:
            _prefetch_tick(app)
        except Exception as e:
            print('[极速缓存] 预缓存循环异常: %s' % e)
        time.sleep(PREFETCH_INTERVAL)
