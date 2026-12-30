# -*- coding: utf-8 -*-
"""在线音乐动态首页：网易云官方接口（登录后每日推荐/我的歌单，未登录热门榜/推荐歌单）。
提供真实歌曲/封面数据，供在线音乐页与「换一批」「AI推荐」刷新使用。"""
import os
import json
import random

_last_app = None

_CHARTS = [
    (3778678, '热歌榜'),
    (3779629, '新歌榜'),
    (2884035, '原创榜'),
    (19723756, '飙升榜'),
    (1978921795, '电音榜'),
    (19723756, '热歌榜'),
]


def init(app):
    global _last_app
    _last_app = app
    app.routes.append(('GET', '/api/netease/home', home))
    app.routes.append(('GET', '/api/netease/recommend', recommend))
    app.routes.append(('GET', '/api/netease/ai_recommend', ai_recommend))
    app.routes.append(('GET', '/api/netease/playlist', playlist))
    app.routes.append(('GET', '/api/netease/hot_search', hot_search))
    app.routes.append(('GET', '/api/netease/more_playlists', more_playlists))


def _na():
    from . import netease_auth as na
    return na


def _cookie(app=None):
    return _na()._load_cookie(app)


def _csrf(cookie):
    for seg in (cookie or '').split(';'):
        seg = seg.strip()
        if seg.startswith('__csrf='):
            return seg.split('=', 1)[1]
    return ''


def _post(path, data, app=None, timeout=12):
    na = _na()
    cookie = na._load_cookie(app)
    body = dict(data or {})
    body.setdefault('csrf_token', _csrf(cookie))
    st, h, b = na._weapi_post(path, body, cookie=cookie, timeout=timeout)
    return na._json_or_empty(b)


def _user_id(app=None):
    try:
        fp = _na()._auth_file(app)
        with open(fp, 'r', encoding='utf-8') as f:
            d = json.load(f)
        uid = str(d.get('userId') or '')
        if uid:
            return uid
    except Exception:
        pass
    try:
        cookie = _load_cookie(app)
        if cookie:
            nick, uid, avatar = _na()._profile_with(cookie)
            return str(uid or '')
    except Exception:
        pass
    return ''


def _norm_song(s):
    if not isinstance(s, dict):
        return None
    sid = s.get('id')
    if sid is None:
        return None
    artists = s.get('ar') or s.get('artists') or []
    if isinstance(artists, list):
        artist = '/'.join(str(a.get('name') or '') for a in artists if isinstance(a, dict)) or '未知'
    else:
        artist = str(artists)
    al = s.get('al') or s.get('album') or {}
    if not isinstance(al, dict):
        al = {}
    pic = al.get('picUrl') or s.get('picUrl') or ''
    dt = s.get('dt') or s.get('duration') or 0
    try:
        duration = int(dt) // 1000
    except Exception:
        duration = 0
    fee = s.get('fee', 0) or 0
    priv = s.get('privilege') or {}
    st = priv.get('st') if isinstance(priv, dict) else None
    restricted, badge = '', ''
    if fee == 4:
        restricted, badge = 'purchase', '付费'
    elif fee == 1:
        restricted, badge = 'member', '会员'
    elif fee == 8:
        restricted, badge = 'trial', '受限'
    elif st is not None and st < 0:
        restricted, badge = 'unavailable', '不可用'
    return {
        'id': str(sid),
        'name': s.get('name') or '',
        'artist': artist,
        'album': al.get('name') or '',
        'duration': duration,
        'url': '/api/netease/url?id=' + str(sid),
        'pic': pic,
        'fee': fee,
        'restricted': restricted,
        'badge': badge,
    }


def _norm_songs(lst, limit=30):
    out = []
    seen = set()
    for s in lst or []:
        n = _norm_song(s)
        if not n:
            continue
        if n['id'] in seen:
            continue
        seen.add(n['id'])
        out.append(n)
        if len(out) >= limit:
            break
    return out


def _playlist_card(p):
    if not isinstance(p, dict):
        return None
    pid = p.get('id')
    if pid is None:
        return None
    cover = p.get('coverImgUrl') or p.get('picUrl') or p.get('cover') or ''
    if not cover:
        cover = 'https://p1.music.126.net/placeholder.png'
    return {
        'id': str(pid),
        'name': p.get('name') or '歌单',
        'cover': cover,
        'trackCount': p.get('trackCount') or p.get('playCount') or 0,
    }


def _chart_detail(chart_id, limit=30):
    d = _post('/weapi/v6/playlist/detail', {'id': chart_id, 'n': 1000, 's': 8}, timeout=12)
    pl = d.get('playlist') or {}
    tracks = pl.get('tracks') or []
    return _norm_songs(tracks, limit), (pl.get('name') or ''), (pl.get('coverImgUrl') or '')


def _daily_songs(app, limit=30):
    d = _post('/weapi/v1/discovery/recommend/songs', {}, app, timeout=12)
    data = d.get('data') or d.get('recommend') or {}
    songs = data.get('dailySongs') if isinstance(data, dict) else None
    if not songs:
        songs = d.get('recommend') or []
    return _norm_songs(songs, limit)


def _user_playlists(app, limit=12, offset=0):
    uid = _user_id(app)
    if not uid:
        return [], False
    d = _post('/weapi/user/playlist', {'uid': uid, 'offset': offset, 'limit': limit,
                                       'includeVideo': True}, app, timeout=12)
    pls = d.get('playlist') or []
    out = []
    for p in pls:
        c = _playlist_card(p)
        if c:
            out.append(c)
        if len(out) >= limit:
            break
    has_more = bool(d.get('more')) or len(pls) >= limit
    return out, has_more


def _public_playlists(limit=12, offset=0):
    d = _post('/weapi/personalized/playlist', {'limit': limit, 'offset': offset, 'total': True, 'n': 1000}, timeout=12)
    res = d.get('result') or []
    out = []
    for p in res:
        if not isinstance(p, dict):
            continue
        pid = p.get('id')
        if pid is None:
            continue
        cover = p.get('coverImgUrl') or p.get('picUrl') or ''
        out.append({
            'id': str(pid),
            'name': p.get('name') or '推荐歌单',
            'cover': cover,
            'trackCount': p.get('trackCount') or p.get('playCount') or 0,
        })
        if len(out) >= limit:
            break
    has_more = bool(d.get('more')) or len(out) >= limit
    return out, has_more


def _logged_in(app):
    ck = _cookie(app)
    return bool(ck and 'MUSIC_U=' in ck)


def home(app=None, refresh=''):
    """在线音乐页默认首页：登录=每日推荐+我的歌单；未登录=热门榜+推荐歌单。"""
    try:
        songs = []
        playlists = []
        has_more = False
        playlist_offset = 0
        title = '推荐歌曲'
        if _logged_in(app):
            songs = _daily_songs(app, 30)
            playlists, has_more = _user_playlists(app, 12, 0)
            playlist_offset = len(playlists)
            title = '每日推荐'
            if songs:
                cover = songs[0].get('pic') or ''
                playlists = [{'id': 'daily', 'name': '每日推荐', 'cover': cover,
                              'trackCount': len(songs)}] + playlists
        if not songs:
            cid, cname = random.choice(_CHARTS)
            songs, ctitle, ccover = _chart_detail(cid, 24)
            title = ctitle or cname
        if not playlists:
            playlists, has_more = _public_playlists(12, 0)
            playlist_offset = len(playlists)
        return {'success': True, 'title': title, 'songs': songs,
                'playlists': playlists, 'loggedIn': _logged_in(app),
                'hasMore': has_more, 'playlistOffset': playlist_offset}
    except Exception as e:
        return {'success': False, 'error': str(e)}


def recommend(app=None, refresh=''):
    """「换一批」：每次随机挑一个我的歌单 / 榜单 / 每日推荐并打乱顺序。"""
    try:
        songs = []
        title = '换一批'
        if _logged_in(app):
            pls, _hm = _user_playlists(app, 20)
            # 50% 概率从随机歌单里取，50% 从每日推荐打乱
            if pls and random.random() < 0.55:
                p = random.choice(pls)
                d = _post('/weapi/v6/playlist/detail', {'id': p['id'], 'n': 1000, 's': 8}, app, timeout=12)
                pl = d.get('playlist') or {}
                tracks = _norm_songs(pl.get('tracks') or [], 200)
                if tracks:
                    random.shuffle(tracks)
                    songs = tracks[:24]
                    title = pl.get('name') or p.get('name') or '我的歌单'
            if not songs:
                songs = _daily_songs(app, 100)
                if songs:
                    random.shuffle(songs)
                    songs = songs[:24]
                    title = '每日推荐'
        if not songs:
            cid, cname = random.choice(_CHARTS)
            tracks, ctitle, ccover = _chart_detail(cid, 100)
            random.shuffle(tracks)
            songs = tracks[:20]
            title = ctitle or cname
        if not songs:
            return {'success': False, 'error': '暂时没有拿到歌曲，请稍后再试'}
        return {'success': True, 'title': title, 'songs': songs}
    except Exception as e:
        return {'success': False, 'error': str(e)}


def ai_recommend(app=None, refresh=''):
    """「AI推荐」：结合登录态每日推荐 + 多个歌单随机混搭，每次结果不同。"""
    try:
        pool = []
        titles = []
        if _logged_in(app):
            # 每日推荐
            daily = _daily_songs(app, 100)
            if daily:
                pool.extend(daily)
                titles.append('每日推荐')
            # 随机两个我的歌单
            pls, _hm2 = _user_playlists(app, 20)
            random.shuffle(pls)
            for p in pls[:2]:
                try:
                    d = _post('/weapi/v6/playlist/detail', {'id': p['id'], 'n': 1000, 's': 8}, app, timeout=12)
                    pl = d.get('playlist') or {}
                    tracks = _norm_songs(pl.get('tracks') or [], 80)
                    pool.extend(tracks)
                except Exception:
                    pass
        if not pool:
            cid, cname = random.choice(_CHARTS)
            tracks, ctitle, ccover = _chart_detail(cid, 100)
            pool.extend(tracks)
            titles.append(ctitle or cname)
        # 去重
        uniq = []
        seen = set()
        for s in pool:
            if s['id'] in seen:
                continue
            seen.add(s['id'])
            uniq.append(s)
        if not uniq:
            return {'success': False, 'error': 'AI 推荐暂时没有结果'}
        random.shuffle(uniq)
        picked = uniq[:25]
        kw = ' / '.join(titles[:2]) if titles else '私人推荐'
        return {'success': True, 'title': 'AI推荐 · ' + (titles[0] if titles else '私人精选'),
                'keyword': '', 'songs': picked}
    except Exception as e:
        return {'success': False, 'error': str(e)}


def playlist(app=None, id=''):
    """打开某个歌单 / 每日推荐 / 榜单。"""
    try:
        pid = str(id or '').strip()
        if not pid:
            return {'success': False, 'error': '缺少歌单 ID'}
        if pid == 'daily':
            songs = _daily_songs(app, 200)
            return {'success': True, 'title': '每日推荐', 'songs': songs}
        if pid in [str(x[0]) for x in _CHARTS]:
            tracks, title, cover = _chart_detail(pid, 300)
            return {'success': True, 'title': title or '榜单', 'songs': tracks, 'cover': cover}
        d = _post('/weapi/v6/playlist/detail', {'id': pid, 'n': 1000, 's': 8}, app, timeout=12)
        pl = d.get('playlist') or {}
        tracks = _norm_songs(pl.get('tracks') or [], 300)
        if not tracks:
            # 尝试旧接口
            d2 = _post('/weapi/v3/playlist/detail', {'id': pid, 'n': 1000}, app, timeout=12)
            pl = d2.get('playlist') or pl
            tracks = _norm_songs(pl.get('tracks') or [], 300)
        return {'success': True, 'title': pl.get('name') or '歌单',
                'songs': tracks, 'cover': pl.get('coverImgUrl') or ''}
    except Exception as e:
        return {'success': False, 'error': str(e)}


def more_playlists(app=None, offset='0', limit='12'):
    """展开更多：分页拉取我的歌单 / 推荐歌单。"""
    try:
        try:
            off = max(0, int(offset or 0))
        except Exception:
            off = 0
        try:
            lim = max(1, min(30, int(limit or 12)))
        except Exception:
            lim = 12
        if _logged_in(app):
            pls, has_more = _user_playlists(app, lim, off)
        else:
            pls, has_more = _public_playlists(lim, off)
        return {'success': True, 'playlists': pls, 'hasMore': has_more,
                'nextOffset': off + len(pls)}
    except Exception as e:
        return {'success': False, 'error': str(e)}


def hot_search(app=None):
    """网易云热搜关键词（给搜索栏热门搜索用）。"""
    try:
        d = _post('/weapi/search/hot', {'type': 1111}, app, timeout=10)
        res = d.get('result') or {}
        hots = res.get('hots') or []
        kws = []
        for h in hots:
            if isinstance(h, dict):
                kw = h.get('first') or ''
                if kw:
                    kws.append(kw)
        return {'success': True, 'keywords': kws[:15]}
    except Exception as e:
        return {'success': False, 'error': str(e)}


# ==================== 前端注入 ====================

def get_css():
    return '''
/* 在线音乐：真实封面与动态列表 */
.online-song-item, .song-item{align-items:center;}
.online-song-cover{width:40px;height:40px;border-radius:8px;object-fit:cover;margin-right:10px;flex:0 0 auto;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.12);}
.online-song-cover.fxl-cover-fallback{display:flex;align-items:center;justify-content:center;color:var(--accent);font-size:16px;}
#online-album-content.active{display:flex!important;flex-direction:column!important;min-height:0;}
#online-album-grid{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-rows:auto!important;gap:14px;flex:1 1 auto!important;min-height:120px;overflow-y:auto;align-content:start!important;}
#online-album-grid .album-card{min-width:0;display:flex;flex-direction:column;overflow:visible!important;}
#online-album-grid .album-cover{width:100%!important;height:auto!important;aspect-ratio:1/1!important;flex:none;overflow:hidden;position:relative;border-radius:12px;background:rgba(255,255,255,.06);}
#online-album-grid .album-cover img{position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover;display:block;border-radius:inherit;}
#online-album-grid .album-info{display:block!important;padding:8px 4px 2px!important;min-height:44px;}
#online-album-grid .album-name{font-size:13px!important;line-height:1.35;color:var(--text);}
#online-album-grid .album-cover .album-play-btn{pointer-events:none;}
#online-album-grid .album-card{cursor:pointer;}
#online-album-grid .album-desc{opacity:.55;font-size:11px;margin-top:2px;}
.fxl-online-loading{padding:30px;text-align:center;opacity:.65;font-size:13px;}
.fxl-playlist-cover{width:100%;aspect-ratio:1/1;object-fit:cover;border-radius:10px;margin-bottom:8px;background:rgba(255,255,255,.06);}
.fxl-online-more{display:block;width:100%;flex:0 0 auto;margin-top:8px;padding:7px 0 2px;background:none;border:none;border-top:1px dashed rgba(255,255,255,.12);color:var(--accent);font-size:12px;text-align:center;cursor:pointer;}
.fxl-online-more:disabled{opacity:.5;}
'''


def get_js():
    return r'''
(function(){
  function $id(id){return document.getElementById(id);}
  function esc(s){var d=document.createElement('div');d.textContent=(s==null?'':String(s));return d.innerHTML;}
  function toast(msg){ if(window.fxlToast){window.fxlToast(msg);} }
  var homeState = {title:'推荐歌曲', songs:[], playlists:[], hasMore:false, playlistOffset:0, loadingMore:false, loadingHome:false, retryCount:0};
  function renderSongList(){
    var list=$id('online-songs-list');
    var cnt=$id('online-songs-count');
    if(!list) return;
    if(cnt){
      cnt.innerHTML=(window.onlineSongs?onlineSongs.length:0)+' 首 <button onclick="fxlOnlineNextBatch()" style="margin-left:8px;padding:3px 10px;font-size:11px;background:linear-gradient(135deg,var(--accent),#a855f7);color:#fff;border:none;border-radius:6px;cursor:pointer;">✨ 换一批</button>';
    }
    var songs = window.onlineSongs || [];
    if(!songs.length){
      list.innerHTML='<div style="text-align:center;padding:40px;"><i class="fa-solid fa-wand-magic-sparkles" style="font-size:48px;margin-bottom:16px;display:block;color:var(--accent);"></i><p style="font-size:14px;opacity:.8;margin-bottom:20px;">不知道听什么？点一下推荐试试</p><button class="gbtn" onclick="aiRecommendSongs2()" style="background:linear-gradient(135deg,var(--accent),#a855f7);padding:10px 24px;font-size:14px;"><i class="fa-solid fa-sparkles"></i> AI推荐歌曲</button></div>';
      return;
    }
    list.innerHTML = songs.map(function(s,i){
      var cover = s.pic ? '<img class="online-song-cover" loading="lazy" src="'+esc(s.pic)+'" onerror="this.style.display=\'none\'">' : '<div class="online-song-cover fxl-cover-fallback">♪</div>';
      var badge = s.badge ? '<span class="fxl-limit-badge">'+esc(s.badge)+'</span>' : '';
      var isActive = (typeof ML !== 'undefined' && S.ci >= 0 && ML[S.ci] === s.url) ? ' active' : '';
      return '<div class="song-item'+isActive+'" onclick="playOnlineSong('+i+')">'
        + '<div class="song-info"><span class="song-idx">'+(i+1)+'</span>'+cover
        + '<span class="song-title">'+esc(s.name)+' - '+esc(s.artist)+badge+'</span></div>'
        + '<button class="song-fav" onclick="event.stopPropagation();addOnlineToFav('+i+')"><i class="fa-regular fa-heart"></i></button></div>';
    }).join('');
    if(window.fxlSaveOnlineList) setTimeout(window.fxlSaveOnlineList, 50);
  }
  window.updateOnlineSongsList2 = renderSongList;

  function renderPlaylistCards(){
    var grid=$id('online-album-grid');
    if(!grid) return;
    var pls = homeState.playlists || [];
    if(!pls.length){
      grid.innerHTML='<div style="opacity:.5;font-size:13px;padding:16px;text-align:center">暂无专辑/歌单</div>';
      return;
    }
    grid.innerHTML = pls.map(function(p,i){
      var cover = p.cover ? '<img src="'+esc(p.cover)+'" loading="lazy" onerror="this.style.display=\'none\'">' : '<i class="fa-solid fa-compact-disc album-icon"></i>';
      var sub = (p.trackCount ? (p.trackCount+' 首') : '');
      return '<div class="album-card" onclick="fxlOpenPlaylist('+i+')" title="'+esc(p.name)+'">'
        + '<div class="album-cover">'+cover+'<div class="album-play-btn"><i class="fa-solid fa-play"></i></div></div>'
        + '<div class="album-info"><div class="album-name">'+esc(p.name)+'</div><div class="album-desc">'+esc(sub)+'</div></div></div>';
    }).join('');
    ensureMoreBtn();
  }
  function ensureMoreBtn(){
    var content=$id('online-album-content');
    var grid=$id('online-album-grid');
    if(!content||!grid) return null;
    var btn=$id('fxlOnlineAlbumMore');
    if(!btn){
      btn=document.createElement('button');
      btn.id='fxlOnlineAlbumMore'; btn.type='button'; btn.className='fxl-online-more';
      btn.textContent='展开更多 ▾';
      btn.addEventListener('click', function(){ loadMorePlaylists(); });
      if(grid.nextSibling) content.insertBefore(btn, grid.nextSibling);
      else content.appendChild(btn);
    }
    if(homeState.loadingMore){ btn.disabled=true; btn.style.display='block'; btn.textContent='加载中…'; }
    else if(homeState.hasMore){ btn.disabled=false; btn.style.display='block'; btn.textContent='展开更多 ▾'; }
    else if((homeState.playlists||[]).length > 12){ btn.disabled=true; btn.style.display='block'; btn.textContent='已显示全部'; }
    else { btn.disabled=true; btn.style.display='none'; }
    return btn;
  }
  function loadMorePlaylists(){
    if(homeState.loadingMore || !homeState.hasMore) return;
    homeState.loadingMore=true; ensureMoreBtn();
    fetch('/api/netease/more_playlists?offset='+homeState.playlistOffset+'&limit=12')
      .then(function(r){return r.json();}).then(function(d){
        if(!d||!d.success){ toast('加载更多失败：'+(d&&d.error||'')); return; }
        var cur=homeState.playlists||[];
        var seen={}; cur.forEach(function(p){ seen[String(p.id)]=1; });
        (d.playlists||[]).forEach(function(p){ if(p && !seen[String(p.id)]){ cur.push(p); seen[String(p.id)]=1; } });
        homeState.playlists=cur;
        homeState.playlistOffset=d.nextOffset||(homeState.playlistOffset+(d.playlists||[]).length);
        homeState.hasMore=!!d.hasMore;
        savePlaylistsCache();
      }).catch(function(e){ toast('加载更多失败：'+e.message); })
      .finally(function(){ homeState.loadingMore=false; renderPlaylistCards(); });
  }
  window.renderRecommendedAlbums = renderPlaylistCards;
  window.fxlRenderPlaylists = renderPlaylistCards;

  function applySongs(title, songs){
    window.onlineSongs = songs || [];
    if(title){ var t=$id('online-songs-title'); if(t)t.textContent=title; }
    renderSongList();
    if(window.fxlSaveOnlineList) setTimeout(window.fxlSaveOnlineList, 80);
  }
  function loading(msg){
    var list=$id('online-songs-list');
    if(list) list.innerHTML='<div class="fxl-online-loading"><i class="fa-solid fa-spinner fa-spin"></i> '+(msg||'加载中...')+'</div>';
  }
  function savePlaylistsCache(){
    try{
      localStorage.setItem('fxl_online_playlists', JSON.stringify({
        playlists: homeState.playlists||[],
        hasMore: !!homeState.hasMore,
        offset: homeState.playlistOffset||0
      }));
    }catch(e){}
  }
  function restorePlaylistsCache(){
    try{
      var raw=localStorage.getItem('fxl_online_playlists');
      if(!raw) return false;
      var d=JSON.parse(raw);
      if(d && Array.isArray(d.playlists) && d.playlists.length){
        homeState.playlists=d.playlists;
        homeState.hasMore=!!d.hasMore;
        homeState.playlistOffset=d.offset||d.playlists.length;
        return true;
      }
    }catch(e){}
    return false;
  }
  function showHomeError(msg){
    try{
      toast('在线音乐加载失败，已使用缓存/可重试');
      var hasSongs = (window.onlineSongs && window.onlineSongs.length > 0);
      var hasPls = (homeState.playlists && homeState.playlists.length > 0);
      if(!hasSongs){
        var list=$id('online-songs-list');
        if(list) list.innerHTML='<div style="text-align:center;padding:30px;opacity:.8"><p style="font-size:14px">在线音乐加载失败</p><p style="font-size:12px;opacity:.6;margin-top:6px">'+esc(msg||'网络错误')+'</p><button class="gbtn" onclick="fxlLoadOnlineHome(true)" style="margin-top:12px">重试</button></div>';
      }
      if(!hasPls){
        var grid=$id('online-album-grid');
        if(grid) grid.innerHTML='<div style="opacity:.65;font-size:12px;padding:14px;text-align:center">专辑加载失败 <button class="gbtn" onclick="fxlLoadOnlineHome(true)" style="margin-left:6px">重试</button></div>';
      }
    }catch(e){}
  }
  window.fxlLoadOnlineHome = function(showLoading){
    if(homeState.loadingHome) return;
    homeState.loadingHome=true;
    var hasCachedSongs = !!(window.onlineSongs && window.onlineSongs.length);
    var hasCachedPls = !!(homeState.playlists && homeState.playlists.length);
    if(showLoading && !hasCachedSongs) loading('正在加载在线音乐...');
    fetch('/api/netease/home?refresh='+Date.now()).then(function(r){return r.json();}).then(function(d){
      homeState.loadingHome=false;
      if(!d||!d.success){
        if(homeState.retryCount < 1){
          homeState.retryCount++;
          setTimeout(function(){ window.fxlLoadOnlineHome(false); }, 2500);
          return;
        }
        showHomeError((d&&d.error)||'接口返回异常');
        return;
      }
      homeState.retryCount=0;
      homeState.title=d.title||'推荐歌曲';
      homeState.playlists=d.playlists||[];
      homeState.hasMore=!!d.hasMore;
      homeState.playlistOffset=d.playlistOffset||0;
      homeState.loadingMore=false;
      savePlaylistsCache();
      var hasOnline = (window.onlineSongs && window.onlineSongs.length > 0);
      if(!hasOnline){
        applySongs(homeState.title, d.songs||[]);
      } else {
        renderSongList();
      }
      renderPlaylistCards();
      var inp=$id('online-search-input');
      if(inp && !inp.value) inp.placeholder = d.loggedIn ? '搜索歌曲、歌手、专辑...（已登录网易云）' : '搜索歌曲、歌手、专辑...';
    }).catch(function(e){
      homeState.loadingHome=false;
      if(homeState.retryCount < 1){
        homeState.retryCount++;
        setTimeout(function(){ window.fxlLoadOnlineHome(false); }, 2500);
        return;
      }
      showHomeError(e && e.message ? e.message : '网络异常');
    });
  };
  window.fxlOnlineNextBatch = function(){
    loading('换一批中...');
    fetch('/api/netease/recommend?refresh='+Date.now()).then(function(r){return r.json();}).then(function(d){
      if(!d||!d.success){ toast('换一批失败：'+(d&&d.error||'')); return; }
      applySongs(d.title||'换一批', d.songs||[]);
    }).catch(function(e){ toast('换一批失败：'+e.message); });
  };
  window.aiRecommendSongs2 = function(){
    loading('AI 推荐中...');
    fetch('/api/netease/ai_recommend?refresh='+Date.now()).then(function(r){return r.json();}).then(function(d){
      if(!d||!d.success){ toast('AI推荐失败：'+(d&&d.error||'')); return; }
      applySongs(d.title||'AI推荐', d.songs||[]);
      var inp=$id('online-search-input'); if(inp) inp.value='';
    }).catch(function(e){ toast('AI推荐失败：'+e.message); });
  };
  window.fxlOpenPlaylist = function(i){
    var p=(homeState.playlists||[])[i];
    if(!p) return;
    loading('正在打开「'+p.name+'」...');
    fetch('/api/netease/playlist?id='+encodeURIComponent(p.id)).then(function(r){return r.json();}).then(function(d){
      if(!d||!d.success){ toast('打开失败：'+(d&&d.error||'')); return; }
      applySongs(d.title||p.name, d.songs||[]);
    }).catch(function(e){ toast('打开失败：'+e.message); });
  };
  window.playRecommendedAlbum = function(i){ window.fxlOpenPlaylist(i); };

  // 搜索栏热门搜索：优先使用网易云实时热搜
  window.renderHotSearch = function(){
    var container=$id('search-hot-tags');
    if(!container) return;
    function draw(list){
      container.innerHTML = (list||[]).map(function(k){
        return '<div class="hot-tag" onclick="searchByTag(this.textContent)">'+esc(k)+'</div>';
      }).join('');
    }
    fetch('/api/netease/hot_search').then(function(r){return r.json();}).then(function(d){
      if(d&&d.success&&d.keywords&&d.keywords.length){ draw(d.keywords); }
      else { draw(window.hotSearchKeywords||[]); }
    }).catch(function(){ draw(window.hotSearchKeywords||[]); });
  };
  // 专辑/歌词标签切换：切回专辑时自动重新显示/刷新歌单封面
  try{
    var _origSwitchOnlineTab = window.switchOnlineTab;
    window.switchOnlineTab = function(tab){
      if(typeof _origSwitchOnlineTab === 'function'){ _origSwitchOnlineTab(tab); }
      if(tab === 'albums'){
        var c = $id('online-album-content');
        if(c){ c.classList.add('active'); c.style.removeProperty('display'); }
        var g = $id('online-album-grid');
        if(g){ g.style.display='grid'; g.style.removeProperty('height'); }
        renderPlaylistCards();
        if(!(homeState.playlists||[]).length){ window.fxlLoadOnlineHome(false); }
      }else if(tab === 'lyric'){
        try{ if(typeof updateOnlineLyricPanel === 'function') updateOnlineLyricPanel(); }catch(e){}
        try{ if(typeof startOnlineLyricSync === 'function') startOnlineLyricSync(); }catch(e){}
      }
    };
  }catch(e){}
  // 原脚本里「换一批」/AI推荐/推荐专辑点击仍是旧逻辑，这里统一替换后重新绑定
  function initOnline(){
    // 清掉旧缓存里固定的专辑数据：只清我们页面旧的 album_cache_，保留其他
    try{
      Object.keys(localStorage).forEach(function(k){ if(k.indexOf('album_cache_')===0) localStorage.removeItem(k); });
    }catch(e){}
    restorePlaylistsCache();
    renderPlaylistCards();
    if(window.onlineSongs && window.onlineSongs.length) renderSongList();
    var needLoading = !((window.onlineSongs && window.onlineSongs.length) || (homeState.playlists && homeState.playlists.length));
    if(needLoading) loading('正在加载在线音乐...');
    window.fxlLoadOnlineHome(false);
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', function(){ setTimeout(initOnline, 900); });
  else setTimeout(initOnline, 900);
  window.addEventListener('fxl-auth-changed', function(){ window.fxlLoadOnlineHome(false); });
})();
'''
