# -*- coding: utf-8 -*-
"""专辑 AI 整理：Token 输入一次保存后隐藏，使用 Token 调用 AI 分类。"""
import os
import json
import urllib.request
import urllib.error

_last_app = None
_UA = 'Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36'


def init(app):
    global _last_app
    _last_app = app
    app.routes.append(('GET', '/api/album/ai_token_status', ai_token_status))
    app.routes.append(('POST', '/api/album/ai_token', ai_token_save))
    app.routes.append(('POST', '/api/album/ai_sort', ai_sort))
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


def _token_file(app=None):
    return os.path.join(_data_dir(app), 'ai_sort_token.json')


def _load_token(app=None):
    try:
        with open(_token_file(app), 'r', encoding='utf-8') as f:
            return (json.load(f).get('token') or '').strip()
    except Exception:
        return ''


def ai_token_status(app=None):
    return {'hasToken': bool(_load_token(app))}


def ai_token_save(app=None, data=None):
    try:
        data = data or {}
        token = (data.get('token') or '').strip()
        if not token:
            return {'error': 'Token 不能为空'}
        with open(_token_file(app), 'w', encoding='utf-8') as f:
            json.dump({'token': token}, f)
        return {'ok': True, 'hasToken': True}
    except Exception as e:
        return {'error': str(e)}


def _ai_infer(token, items):
    """items: [[idx, title], ...] -> {idx: artist}"""
    out = {}
    batch = []
    lines = []
    for idx, title in items:
        lines.append('%s\t%s' % (idx, str(title)[:120]))
        if len(lines) >= 100:
            batch.append(lines); lines = []
    if lines:
        batch.append(lines)
    for chunk in batch:
        body = json.dumps({
            'model': 'deepseek-chat',
            'messages': [
                {'role': 'system', 'content': '你是音乐库整理助手。输入是每行“编号\\t歌曲标题”。请推断每首歌的歌手名。只返回 JSON 对象，键是编号字符串，值是歌手名；无法判断填“未知”。不要 markdown 代码块。'},
                {'role': 'user', 'content': '\n'.join(chunk)},
            ],
            'max_tokens': 2048,
            'temperature': 0.2,
        }).encode('utf-8')
        req = urllib.request.Request(
            'https://api.deepseek.com/v1/chat/completions',
            data=body,
            headers={
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + token,
                'User-Agent': _UA,
            })
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                d = json.loads(resp.read().decode('utf-8', 'replace'))
            content = ''
            try:
                content = d['choices'][0]['message']['content']
            except Exception:
                content = ''
            content = content.strip()
            if content.startswith('```'):
                content = content.strip('`')
                if content.lower().startswith('json'):
                    content = content[4:]
            l = content.find('{'); r = content.rfind('}')
            if l >= 0 and r > l:
                parsed = json.loads(content[l:r + 1])
                if isinstance(parsed, dict):
                    for k, v in parsed.items():
                        out[str(k)] = str(v or '未知')
        except urllib.error.HTTPError as e:
            msg = ''
            try:
                msg = json.loads(e.read().decode('utf-8', 'replace')).get('error', {}).get('message', '')
            except Exception:
                pass
            raise Exception('AI 接口错误 %s %s' % (e.code, msg))
        except Exception as e:
            raise Exception(str(e))
    return out


def ai_sort(app=None, data=None):
    try:
        data = data or {}
        token = _load_token(app)
        if not token:
            return {'error': '还没有保存 Token'}
        raw_items = data.get('items') or []
        items = []
        for it in raw_items:
            if isinstance(it, (list, tuple)) and len(it) >= 2:
                items.append((str(it[0]), str(it[1])))
            elif isinstance(it, dict):
                items.append((str(it.get('idx', '')), str(it.get('title', ''))))
        if not items:
            return {'error': '没有可整理的歌曲'}
        artists = _ai_infer(token, items)
        return {'ok': True, 'artists': artists, 'count': len(artists)}
    except Exception as e:
        return {'error': str(e)}


def get_css():
    return '''
#fxlAiTokenBox{display:none;gap:6px;margin-bottom:8px;align-items:center;}
#fxlAiTokenBox input{flex:1;min-width:0;background:var(--input);border:1px solid var(--border);border-radius:8px;color:var(--text);padding:8px 10px;font-size:12px;outline:none;}
#fxlAiTokenBox button{background:linear-gradient(135deg,var(--accent),#a855f7);border:none;color:#fff;border-radius:8px;padding:8px 12px;font-size:12px;font-weight:600;cursor:pointer;white-space:nowrap;}
'''


def get_js():
    return r'''
(function(){
  function el(id){return document.getElementById(id);}
  function toast(msg){
    if(window.fxlToast){window.fxlToast(msg);return;}
    try{alert(msg);}catch(e){}
  }
  function ensureTokenBox(){
    var anchor=el('plsearch');
    if(!anchor||!anchor.parentNode)return;
    if(el('fxlAiTokenBox'))return;
    var box=document.createElement('div');
    box.id='fxlAiTokenBox';
    box.innerHTML='<input id="fxlAiTokenInput" type="password" placeholder="输入 AI 整理 Token（保存后自动隐藏）" autocomplete="off">'
      +'<button id="fxlAiTokenSave">保存</button>';
    anchor.parentNode.insertBefore(box, anchor);
    var save=el('fxlAiTokenSave');
    if(save) save.addEventListener('click', saveToken);
    var inp=el('fxlAiTokenInput');
    if(inp) inp.addEventListener('keydown', function(e){ if(e.key==='Enter'){e.preventDefault();saveToken();} });
  }
  function refreshTokenBox(){
    ensureTokenBox();
    fetch('/api/album/ai_token_status').then(function(r){return r.json();}).then(function(d){
      var box=el('fxlAiTokenBox'); if(!box)return;
      box.style.display=(d&&d.hasToken)?'none':'flex';
    }).catch(function(){});
  }
  window.fxlShowAiTokenBox=function(){
    ensureTokenBox();
    var box=el('fxlAiTokenBox'); if(box)box.style.display='flex';
    var inp=el('fxlAiTokenInput'); if(inp)setTimeout(function(){try{inp.focus();}catch(e){}},50);
  };
  function saveToken(){
    var inp=el('fxlAiTokenInput');
    var v=inp?inp.value.trim():'';
    if(!v){toast('请输入 Token');return;}
    fetch('/api/album/ai_token',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({token:v})})
      .then(function(r){return r.json();}).then(function(d){
        if(d&&d.error){toast('保存失败：'+d.error);return;}
        if(inp)inp.value='';
        var box=el('fxlAiTokenBox'); if(box)box.style.display='none';
        toast('Token 已保存，输入框已隐藏');
      }).catch(function(e){toast('保存失败：'+e.message);});
  }
  function localSort(){
    var created=0, added=0;
    for(var idx=0;idx<TL.length;idx++){
      var parts=String(TL[idx]||'').split(' - ');
      if(parts.length<2)continue;
      var artist=parts[0].trim();
      if(!artist)continue;
      var albumIdx=-1;
      for(var i=0;i<S.pl.length;i++){ if(S.pl[i].name===artist){albumIdx=i;break;} }
      if(albumIdx===-1){S.pl.push({name:artist,songs:[]});albumIdx=S.pl.length-1;created++;}
      if(!S.pl[albumIdx].songs.includes(idx)){S.pl[albumIdx].songs.push(idx);added++;}
    }
    sv('pl',S.pl); upl();
    return {created:created,added:added};
  }
  window.aiSortAlbums=async function(){
    try{
      var st=await fetch('/api/album/ai_token_status').then(function(r){return r.json();}).catch(function(){return {};});
      if(!st||!st.hasToken){
        window.fxlShowAiTokenBox();
        toast('请先输入 AI 整理 Token，保存后会自动隐藏');
        return;
      }
      if(!confirm('确定要 AI 智能整理专辑吗？\n将使用已保存的 Token 调用 AI 整理歌曲。'))return;
      var items=[];
      for(var idx=0;idx<TL.length;idx++){ items.push([idx, TL[idx]]); }
      toast('AI 整理中，请稍候…');
      var r=await fetch('/api/album/ai_sort',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({items:items})});
      var d=await r.json();
      if(!d||d.error)throw new Error((d&&d.error)||'AI 接口无响应');
      var map=d.artists||{};
      var created=0, added=0;
      for(var idx2=0; idx2<TL.length; idx2++){
        var artist=(map[String(idx2)]||'').trim();
        if(!artist||artist==='未知'){
          var parts=String(TL[idx2]||'').split(' - ');
          artist=(parts.length>=2 && parts[0].trim())?parts[0].trim():'未知专辑';
        }
        var albumIdx=-1;
        for(var i=0;i<S.pl.length;i++){ if(S.pl[i].name===artist){albumIdx=i;break;} }
        if(albumIdx===-1){S.pl.push({name:artist,songs:[]});albumIdx=S.pl.length-1;created++;}
        if(!S.pl[albumIdx].songs.includes(idx2)){S.pl[albumIdx].songs.push(idx2);added++;}
      }
      sv('pl',S.pl);upl();
      alert('✨ AI整理完成！\n\n新建专辑：'+created+' 个\n添加歌曲：'+added+' 首');
    }catch(e){
      var fb=localSort();
      toast('AI 整理失败，已按本地规则整理：'+e.message);
      alert('AI整理未成功：'+e.message+'\n\n已用本地规则整理：新建专辑 '+fb.created+' 个，添加 '+fb.added+' 首');
    }
  };
  function rebind(){
    ensureTokenBox();
    var old=el('aisortalb');
    if(old&&old.parentNode){
      var clone=old.cloneNode(true);
      old.parentNode.replaceChild(clone, old);
      clone.addEventListener('click', function(){ window.aiSortAlbums(); });
    }
    refreshTokenBox();
  }
  window.addEventListener('DOMContentLoaded', function(){ setTimeout(rebind, 700); });
  window.addEventListener('load', function(){ setTimeout(rebind, 900); });
  setTimeout(rebind, 1600);
})();
'''
