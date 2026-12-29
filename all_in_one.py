#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
枫溪铃音乐播放器 V3.1.9 修复版 第一代
完整保留3.0.0-3.0.6所有功能 + AI独立页面 + 三大模型API + 记忆 + 代码编辑器
新增：自定义背景、背景模糊、背景遮罩、卡片光晕、光晕透明度、主题重置、代码文件上传、AI代码生成与修改
V3.1.9：修复观看记录接口结构、补齐收藏页渲染函数、缓存限速、清理打包残留
"""
import os, sys, subprocess, webbrowser, json, mimetypes, time, hashlib, base64, re
from urllib.parse import unquote
from http.server import HTTPServer, ThreadingHTTPServer, SimpleHTTPRequestHandler
import secrets
import threading


# ====================== 在线影视：采集源默认值与工具函数 ======================
VIDEO_SOURCE_DEFAULTS = [
    {"name": "猫眼资源", "url": "https://api.maoyanapi.top/api.php/provide/vod", "enabled": True},
    {"name": "非凡资源", "url": "https://cj.ffzyapi.com/api.php/provide/vod/from/ffm3u8/", "enabled": True},
    {"name": "暴风资源", "url": "https://bfzyapi.com/api.php/provide/vod/from/bfzym3u8/", "enabled": True},
    {"name": "光速资源", "url": "https://api.guangsuapi.com/api.php/provide/vod", "enabled": True},
    {"name": "无尽资源", "url": "https://api.wujinapi.com/api.php/provide/vod/", "enabled": False},
    {"name": "红牛资源", "url": "https://api.hongniuzy.com/api.php/provide/vod", "enabled": False},
    {"name": "量子资源", "url": "https://api.lziapi.com/api.php/provide/vod", "enabled": False},
    {"name": "非凡资源2", "url": "https://cj.ffzyapi.com/api.php/provide/vod", "enabled": False},
]

VIDEO_SETTINGS_DEFAULT = {"timeout": 8, "concurrency": 6, "pageSize": 20, "maxPerSource": 20}


def build_video_api_url(base, keyword):
    """把采集源地址拼成带 ac=detail 与搜索关键词的完整 API 地址。"""
    from urllib.parse import quote
    base = (base or '').strip()
    if not base:
        return ''
    kw = quote(keyword or '')
    if 'ac=detail' in base:
        sep = '&' if '?' in base else '?'
        return base + sep + 'wd=' + kw
    if '/api.php' in base or '?ac=' in base or 'inc/' in base:
        sep = '&' if '?' in base else '?'
        return base + sep + 'ac=detail&wd=' + kw
    return base.rstrip('/') + '/api.php/provide/vod/?ac=detail&wd=' + kw


def parse_vod_play_url(raw):
    """解析苹果CMS的 vod_play_url：集名$地址#集名$地址；多播放线路之间用 $$$ 分隔，这里取第一条线路。"""
    if not raw:
        return []
    first_line = str(raw).split('$$$')[0]
    episodes = []
    for part in first_line.split('#'):
        part = part.strip()
        if not part:
            continue
        if '$' in part:
            name, url = part.split('$', 1)
            episodes.append({'name': (name or '').strip() or '正片', 'url': (url or '').strip()})
        else:
            episodes.append({'name': '正片', 'url': part})
    return [e for e in episodes if e['url']]


class _LimitedReader:
    """受限读取器：用于 HTTP Range 分段响应"""
    def __init__(self, fileobj, length):
        self._f = fileobj
        self.remaining = length
    def read(self, n=-1):
        if self.remaining <= 0:
            return b''
        if n is None or n < 0 or n > self.remaining:
            n = self.remaining
        data = self._f.read(n)
        self.remaining -= len(data)
        return data
    def close(self):
        try:
            self._f.close()
        except Exception:
            pass

# ====================== 全局配置 V3.1.9 ======================
CONFIG = {
    "SERVER_PORT": 8000,
    "HTML_FILE": "index.html",
    "TITLE": "枫溪铃音乐播放器 V3.1.9 修复版 第一代",
    "VERSION": "3.1.9",
    "MUSIC_DIRS": ["./music", "./MP3", "./FLAC", "./Downloads", "./Download", "./Media", os.path.expanduser("~/Music"), os.path.expanduser("~/Downloads")],
    "VIDEO_DIRS": ["./videos", "./MP4", "./movies", "./Downloads", "./Download", "./Media", os.path.expanduser("~/Videos"), os.path.expanduser("~/Downloads")],
    "SUPPORT_AUDIO": (".mp3",".flac",".wav",".ogg",".m4a",".aac",".wma",".ape",".aiff",".alac",".opus",".dsf",".dff"),
    "SUPPORT_VIDEO": (".mp4",".webm",".ogg",".mov",".mkv",".avi",".flv",".wmv",".m4v",".3gp",".rmvb",".mts",".m2ts",".ts",".vob"),
    "MAX_HISTORY": 200, "MAX_PLAYLISTS": 30, "MAX_FAVORITES": 1000, "MAX_AI_MEMORY": 500,
    "BROWSER_HOME": "https://www.baidu.com",
    "BROWSER_SEARCH": "https://www.baidu.com/s?wd=",
    "AI_MODELS": {
        "deepseek": {"name":"DeepSeek","api_url":"https://api.deepseek.com/v1/chat/completions","model":"deepseek-chat","max_tokens":8192,"temperature":0.7,"color":"#4f46e5"},
        "doubao": {"name":"豆包AI","api_url":"https://ark.cn-beijing.volces.com/api/v3/chat/completions","model":"doubao-pro-32k","max_tokens":4096,"temperature":0.7,"color":"#00d4aa"},
        "openclaw": {"name":"OpenClaw","api_url":"https://api.openclaw.ai/v1/chat/completions","model":"openclaw-v1","max_tokens":4096,"temperature":0.8,"color":"#f59e0b"}
    },
    "DEFAULT_AI_MODEL": "deepseek",
    "EQ_PRESETS": {
        "default":[0,0,0,0,0,0,0,0,0,0],"ancient":[2,1,-1,3,2,1,0,2,3,1],
        "pop":[-1,2,0,2,1,0,2,1,-1,0],"classic":[0,0,0,2,3,4,3,0,0,0],
        "rock":[5,4,-2,-1,2,3,4,3,2,1],"jazz":[3,2,0,-1,0,1,2,3,2,1],
        "bass":[6,5,3,0,0,-1,-2,0,0,0],"vocal":[-2,-1,2,4,3,2,0,-1,-2,0],
        "electronic":[4,3,0,-2,0,2,4,5,4,2],"lofi":[2,1,0,-1,-2,0,1,0,-1,0]
    }
}

# 危险接口鉴权 token：默认自动生成，可用环境变量 FXL_TOKEN 覆盖
AUTH_TOKEN = os.environ.get('FXL_TOKEN') or secrets.token_urlsafe(18)

NET_MUSIC = [
    "https://freetestdata.com/wp-content/uploads/2021/09/Free_Test_Data_100KB_MP3.mp3||测试音频",
    "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3||SoundHelix-1",
    "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-2.mp3||SoundHelix-2",
]
NET_VIDEO = [
    "https://sample-videos.com/video321/mp4/240/big_buck_bunny_240p_1mb.mp4||Big Buck Bunny",
]

os.environ['LANG'] = 'en_US.UTF-8'
sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout,'reconfigure') else None

# MIME注册
for e,t in [('.mp3','audio/mpeg'),('.flac','audio/flac'),('.wav','audio/wav'),
('.ogg','audio/ogg'),('.m4a','audio/x-m4a'),('.aac','audio/aac'),('.lrc','text/plain'),
('.mp4','video/mp4'),('.webm','video/webm'),('.mkv','video/x-matroska')]:
    mimetypes.add_type(t,e)

def scan_media(dirs, fmts, net_list):
    local, titles, lc = [], [], 0
    print(f"[扫描] 开始扫描，目录列表：{dirs}")
    for d in dirs:
        abs_d = os.path.abspath(d)
        print(f"[扫描] 检查目录：{abs_d}")
        if not os.path.exists(d):
            print(f"[扫描] 目录不存在，已创建：{abs_d}")
            os.makedirs(d, exist_ok=True); continue
        try:
            files = os.listdir(d)
            print(f"[扫描] 目录下共 {len(files)} 个文件")
            count = 0
            for f in files:
                fp = os.path.join(d,f)
                if os.path.isfile(fp) and f.lower().endswith(fmts):
                    local.append(fp.replace("\\","/"))
                    titles.append(os.path.splitext(f)[0])
                    lc += 1
                    count += 1
            print(f"[扫描] 找到 {count} 个音乐文件")
        except Exception as e:
            print(f"[扫描] 扫描出错：{e}")
    nc = 0
    for item in net_list:
        if "||" in item:
            u, t = item.split("||",1)
            local.append(u.strip()); titles.append(t.strip()); nc += 1
    print(f"[扫描] 完成！本地音乐：{lc} 首，网络音乐：{nc} 首，共 {lc+nc} 首")
    return local, titles

def generate_html(music_list, title_list, video_list, video_titles):
    mjs = json.dumps(music_list, ensure_ascii=False)
    tjs = json.dumps(title_list, ensure_ascii=False)
    vjs = json.dumps(video_list, ensure_ascii=False)
    vtjs = json.dumps(video_titles, ensure_ascii=False)
    cfg = json.dumps(CONFIG, ensure_ascii=False)
    
    html = f'''<!DOCTYPE html><html lang="zh-CN"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{CONFIG["TITLE"]}</title>
<script src="https://cdn.tailwindcss.com/3.3.3"></script>
<script src="lib/hls.min.js"></script>
<script>if(!window.Hls){{var _hlsFallback=document.createElement('script');_hlsFallback.src='https://cdn.jsdelivr.net/npm/hls.js@1.5.0/dist/hls.min.js';document.head.appendChild(_hlsFallback);}}</script>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.7.2/css/all.min.css">
<style>
/* ========== Core Page Control (first to ensure生效) ========== */
.page {{
  display: none !important;
  width: 100%;
  height: 100%;
  flex: 1;
  overflow: hidden;
  flex-direction: column;
}}
/* First page shows by default (fallback if JS fails) */
.page:first-of-type {{
  display: flex !important;
}}
/* Active page shows */
.page.active {{
  display: flex !important;
}}

/* ========== Landscape Optimization ========== */
@media (orientation: landscape) {{

    .cover {{
    width: 160px !important;
    height: 160px !important;
  }}
  
  .main-controls {{
    gap: 8px !important;
  }}
  
  .song-item {{
    padding: 8px 12px !important;
  }}
}}

/* 蛋蛋不语风格主题色 */
@font-face {{
  font-family: 'DINPro';
  src: url('assets/fonts/DINPro-Bold.otf') format('opentype');
  font-weight: bold;
}}
@font-face {{
  font-family: 'DINPro';
  src: url('assets/fonts/DINPro-Medium.otf') format('opentype');
  font-weight: 500;
}}
@font-face {{
  font-family: 'HarmonyOS Sans';
  src: url('assets/fonts/HarmonyOS_Sans_Regular.ttf') format('truetype');
  font-weight: normal;
}}
@font-face {{
  font-family: 'HarmonyOS Sans';
  src: url('assets/fonts/HarmonyOS_Sans_Bold.ttf') format('truetype');
  font-weight: bold;
}}

:root{{
  /* 蛋蛋不语风格主题色 */
  --bg:#191919;
  --card:rgba(255,255,255,.06);
  --input:rgba(255,255,255,.1);
  --border:rgba(255,255,255,.15);
  --text:#f0f0f0;
  --lyric-color:#f0f0f0;
  --accent:#E2AF6B;  /* 蛋蛋不语金色主题 */
  --accent-secondary:#FFC600;  /* 强调黄色 */
  --blur:20px;
  --sat:180%;
  --radius:12px;
  --bg-blur:0px;
  --bg-mask-opacity:0;
  --card-glow:0px;
  --card-glow-opacity:.5;
  --glow-color:rgba(226,175,107,.5);
  --font-main: 'HarmonyOS Sans', 'PingFang SC', system-ui, sans-serif;
  --font-num: 'DINPro', 'DIN', monospace;
}}
.dark{{--bg:#0f0f1e;--card:rgba(30,30,60,.4);--input:rgba(50,50,80,.5);--border:rgba(255,255,255,.25);--text:#e0e0f0;--accent:#bb86fc}}
*{{box-sizing:border-box;margin:0;padding:0}}body{{background:var(--bg);color:var(--text);font-family:"PingFang SC",system-ui,sans-serif;height:100vh;display:flex;flex-direction:column;overflow:hidden}}
.glass{{background:var(--card);backdrop-filter:blur(var(--blur)) saturate(var(--sat));-webkit-backdrop-filter:blur(var(--blur)) saturate(var(--sat));border:1px solid var(--border);border-radius:var(--radius);box-shadow:0 0 var(--card-glow) var(--card-glow) var(--glow-color)}}
.ginput{{background:var(--input);border:1px solid var(--border);border-radius:12px;color:var(--text);padding:8px 16px;outline:none}}
.ginput:focus{{border-color:var(--accent)}}
.gbtn{{background:var(--input);border:1px solid var(--border);border-radius:12px;color:var(--text);cursor:pointer;padding:8px 16px;display:flex;align-items:center;gap:6px;font-size:14px;transition:all .3s}}
.gbtn:hover{{background:rgba(199,146,234,.2);border-color:var(--accent)}}
.gbtn.on{{background:var(--accent);color:#fff;border-color:var(--accent)}}

/* +号按钮样式 */
.plus-btn{{
  width:44px;height:44px;border-radius:12px;
  background:rgba(255,255,255,.08);
  border:1px solid var(--border);
  color:var(--text);
  cursor:pointer;
  display:flex;align-items:center;justify-content:center;
  transition:all .2s;
  flex-shrink:0;
}}
.plus-btn:hover{{
  background:rgba(199,146,234,.2);
  border-color:var(--accent);
}}

/* 菜单项 */
.plus-menu-item{{
  display:flex;align-items:center;gap:12px;
  padding:12px 14px;border-radius:10px;
  cursor:pointer;transition:background .2s;
  font-size:14px;
}}
.plus-menu-item:hover{{
  background:rgba(255,255,255,.08);
}}

/* 附件小预览 */
.attach-thumb{{
  position:relative;
  width:40px;height:40px;
  border-radius:10px;
  overflow:hidden;
  border:1px solid var(--border);
  background:rgba(255,255,255,.08);
  flex-shrink:0;
  display:flex;align-items:center;justify-content:center;
}}
.attach-thumb img{{
  width:100%;height:100%;object-fit:cover;
}}
.attach-thumb .attach-icon{{
  font-size:20px;
}}
.attach-thumb .attach-remove{{
  position:absolute;top:-4px;right:-4px;
  width:18px;height:18px;border-radius:50%;
  background:#ef4444;color:#fff;
  border:none;font-size:12px;cursor:pointer;
  padding:0;line-height:1;
  display:flex;align-items:center;justify-content:center;
}}
.tabs{{display:flex;background:var(--card);backdrop-filter:blur(20px);border-bottom:1px solid var(--border)}}
.tab{{flex:1;padding:14px 0;text-align:center;cursor:pointer;border-bottom:3px solid transparent;font-size:14px;display:flex;align-items:center;justify-content:center;gap:6px}}
.tab.on{{color:var(--accent);border-bottom-color:var(--accent);background:rgba(255,255,255,.05)}}
.page{{display:none;flex:1;overflow:hidden;padding-bottom:60px;flex-direction:column}}
.page.on{{display:flex !important}}
.row{{display:flex;flex:1;padding:16px;gap:16px;overflow:hidden}}
.col{{flex:1;display:flex;flex-direction:column;gap:16px;overflow-y:auto}}
.side{{width:400px;display:flex;flex-direction:column;gap:16px;overflow-y:auto}}
.cover{{width:120px;height:120px;border-radius:16px;border:2px solid var(--border);background:var(--input);display:flex;align-items:center;justify-content:center;font-size:40px;color:var(--accent)}}
.cover img{{width:100%;height:100%;object-fit:cover}}
.prog{{position:relative;width:100%;height:6px;background:rgba(255,255,255,.1);border-radius:3px;cursor:pointer}}
.pfill{{position:absolute;top:0;left:0;height:100%;background:var(--accent);border-radius:3px;width:0%}}
.pthumb{{position:absolute;top:50%;left:0;transform:translate(-50%,-50%);width:14px;height:14px;background:#fff;border:3px solid var(--accent);border-radius:50%;opacity:0;transition:opacity .2s}}
.prog:hover .pthumb{{opacity:1}}
.cbtn{{width:36px;height:36px;border-radius:50%;background:var(--accent);color:#fff;border:none;font-size:16px;cursor:pointer;box-shadow:0 4px 16px rgba(199,146,234,.4);flex-shrink:0;display:flex;align-items:center;justify-content:center}}
.lyric{{color:var(--lyric-color,#fff);height:60px;overflow:hidden;text-align:center;cursor:pointer;padding:8px;border-radius:12px}}
.lyric:hover{{background:rgba(255,255,255,.1)}}
.msg{{max-width:85%;padding:12px 18px;border-radius:16px;font-size:14px;line-height:1.6;word-break:break-word}}
.msg.user{{background:var(--accent);color:#fff;align-self:flex-end;border-bottom-right-radius:4px}}
.msg.ai{{background:var(--input);color:var(--text);align-self:flex-start;border-bottom-left-radius:4px}}
.model-btn{{padding:10px;border-radius:12px;cursor:pointer;border:2px solid transparent;background:var(--input);text-align:center;font-size:13px;transition:all .3s}}
.model-btn.on{{border-color:var(--accent);background:rgba(199,146,234,.2)}}
.cm{{flex:1;background:var(--input);border:1px solid var(--border);border-radius:12px;padding:16px;font-family:'Consolas',monospace;font-size:14px;color:var(--text);resize:none;outline:none;line-height:1.6}}
.out{{height:200px;background:#000;color:#0f0;border-radius:12px;padding:16px;font-family:monospace;overflow-y:auto;font-size:13px}}
::-webkit-scrollbar{{width:5px}}::-webkit-scrollbar-thumb{{background:var(--accent);border-radius:3px}}
@keyframes fadeIn{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:translateY(0)}}}}
@media(max-width:768px){{.side{{display:none}}}}
body.custom-bg-active{{background:transparent}}
body.custom-bg-active::before{{content:'';position:fixed;top:0;left:0;width:100%;height:100%;background-image:var(--custom-bg-image);background-size:cover;background-position:center;background-attachment:fixed;filter:blur(var(--bg-blur));-webkit-filter:blur(var(--bg-blur));transform:scale(1.05);z-index:-2}}
body.custom-bg-active::after{{content:'';position:fixed;top:0;left:0;width:100%;height:100%;background-color:rgba(0,0,0,var(--bg-mask-opacity));z-index:-1}}
/* 手机版样式 */
body.mobile-mode .tabs{{overflow-x:auto;flex-wrap:nowrap;-webkit-overflow-scrolling:touch}}
body.mobile-mode .tab{{padding:12px 14px;font-size:14px;flex-shrink:0}}
body.mobile-mode .gbtn{{padding:10px 16px;font-size:15px}}
body.mobile-mode .cbtn{{width:52px;height:52px;font-size:22px}}
body.mobile-mode .cover{{width:120px;height:120px}}
body.mobile-mode .prog{{height:8px}}
body.mobile-mode .pthumb{{width:16px;height:16px}}
body.mobile-mode .lyric{{font-size:15px;height:70px}}
body.mobile-mode .ginput{{padding:10px;font-size:15px}}
body.mobile-mode .page{{padding:10px}}
body.mobile-mode .msg{{font-size:15px}}
body.mobile-mode .model-btn{{padding:8px 12px;font-size:13px}}
body.mobile-mode .side{{font-size:14px}}
body.mobile-mode #full-lyric-content{{font-size:1.1rem;line-height:2.2}}
body.mobile-mode .fl-line.active{{font-size:1.3rem}}
body.mobile-mode .row{{flex-direction:column}}
body.mobile-mode .col{{width:100%}}
body.mobile-mode .side{{width:100%;margin-top:10px}}


#bg-upload{{display:none}}
#full-lyric{{position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,.9);z-index:9999;display:none;flex-direction:column;align-items:center;justify-content:center;padding:40px}}
#full-lyric-close{{position:absolute;top:20px;right:20px;font-size:24px;cursor:pointer;color:#fff;background:none;border:none}}
#full-lyric-content{{width:100%;max-width:800px;height:70vh;overflow-y:auto;text-align:center;font-size:1.2rem;line-height:2.5;color:rgba(255,255,255,.6);scroll-behavior:smooth}}
.fl-line{{padding:10px 0;transition:all .3s;cursor:pointer}}
.fl-line.active{{color:var(--accent);font-size:1.5rem;font-weight:bold;text-shadow:0 0 20px rgba(199,146,234,.5)}}
.song-opt-btn{{display:block;width:100%;text-align:left;padding:8px 12px;margin:4px 0;background:rgba(199,146,234,.1);border:1px solid var(--border);border-radius:8px;color:var(--text);cursor:pointer;font-size:13px;transition:background .2s}}
.song-opt-btn:hover{{background:rgba(199,146,234,.3)}}

/* 歌单标签切换 */
.playlist-tabs{{display:flex;gap:6px;margin-bottom:14px;background:rgba(255,255,255,.06);padding:5px;border-radius:12px;backdrop-filter:blur(10px)}}
.playlist-tab{{flex:1;padding:9px 12px;text-align:center;border-radius:9px;cursor:pointer;font-size:13px;transition:all .25s;color:rgba(255,255,255,.6);font-weight:500}}
.playlist-tab:hover{{background:rgba(255,255,255,.1);color:rgba(255,255,255,.95)}}
.playlist-tab.active{{background:linear-gradient(135deg,var(--accent),#a855f7);color:#fff;font-weight:600;box-shadow:0 3px 10px rgba(199,146,234,.4)}}
.playlist-tab .tab-count{{font-size:11px;opacity:.8;margin-left:5px;background:rgba(255,255,255,.15);padding:2px 7px;border-radius:10px}}
.playlist-tab.active .tab-count{{background:rgba(255,255,255,.25)}}

/* 歌单项样式 */
.song-item{{display:flex;justify-content:space-between;align-items:center;padding:10px 12px;border-radius:10px;cursor:pointer;transition:all .2s;margin-bottom:2px}}
.song-item:hover{{background:rgba(255,255,255,.08)}}
.song-item.active{{background:rgba(199,146,234,.2);border-left:3px solid var(--accent);padding-left:9px}}
.song-item .song-info{{display:flex;align-items:center;gap:10px;flex:1;min-width:0}}
.song-item .song-idx{{width:24px;text-align:center;color:rgba(255,255,255,.4);font-size:12px;flex-shrink:0}}
.song-item.active .song-idx{{color:var(--accent)}}
.song-item .song-title{{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:13px}}
.song-item .song-fav{{background:none;border:none;cursor:pointer;color:rgba(255,255,255,.5);padding:4px 8px;border-radius:6px;transition:all .2s;flex-shrink:0}}

.song-item .song-fav:hover{{color:#f44;background:rgba(244,68,68,.1)}}
.song-item .song-fav.faved{{color:#f44}}
.song-item .song-add{{background:none;border:none;cursor:pointer;color:rgba(255,255,255,.4);padding:4px 6px;border-radius:6px;transition:all .2s;flex-shrink:0;opacity:0}}
.song-item:hover .song-add{{opacity:1}}
.song-item .song-add:hover{{color:var(--accent);background:rgba(199,146,234,.1)}}

/* 歌单滚动条美化 */
#mlist::-webkit-scrollbar{{width:6px}}
#mlist::-webkit-scrollbar-track{{background:transparent}}
#mlist::-webkit-scrollbar-thumb{{background:rgba(255,255,255,.2);border-radius:3px}}
#mlist::-webkit-scrollbar-thumb:hover{{background:rgba(255,255,255,.3)}}

/* 歌单面板样式 */
.playlist-panel-header{{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px}}
.playlist-panel-title{{font-weight:bold;font-size:14px;display:flex;align-items:center;gap:6px}}
.playlist-panel-title i{{color:var(--accent)}}
.playlist-count{{font-size:11px;opacity:.6;margin-left:4px}}
.new-playlist-btn{{background:linear-gradient(135deg,var(--accent),#a855f7);color:#fff;border:none;padding:7px 14px;border-radius:10px;font-size:12px;font-weight:500;cursor:pointer;transition:all .25s;display:flex;align-items:center;gap:5px;box-shadow:0 2px 8px rgba(199,146,234,.3)}}
.new-playlist-btn:hover{{transform:translateY(-1px);box-shadow:0 4px 12px rgba(199,146,234,.5)}}
.new-playlist-btn:active{{transform:translateY(0)}}
.playlist-item{{display:flex;justify-content:space-between;align-items:center;padding:11px 13px;border-radius:11px;cursor:pointer;transition:all .25s;margin-bottom:5px;border:1px solid transparent}}
.playlist-item:hover{{background:rgba(255,255,255,.08);border-color:rgba(255,255,255,.1)}}
.playlist-item.active{{background:rgba(199,146,234,.15);border-color:rgba(199,146,234,.3);border-left:3px solid var(--accent);padding-left:10px}}
.playlist-item .pl-info{{display:flex;align-items:center;gap:10px;flex:1;min-width:0}}
.playlist-item .pl-icon{{color:var(--accent);font-size:14px;flex-shrink:0}}
.playlist-item .pl-name{{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:13px}}
.playlist-item .pl-count{{font-size:11px;opacity:.6;flex-shrink:0}}
.playlist-item .pl-del{{background:none;border:none;cursor:pointer;color:rgba(255,255,255,.4);padding:4px 6px;border-radius:6px;transition:all .2s;flex-shrink:0;opacity:0}}
.playlist-item:hover .pl-del{{opacity:1}}
.playlist-item .pl-del:hover{{color:#f44;background:rgba(244,68,68,.1)}}
#pllist::-webkit-scrollbar{{width:6px}}
#pllist::-webkit-scrollbar-track{{background:transparent}}
#pllist::-webkit-scrollbar-thumb{{background:rgba(255,255,255,.2);border-radius:3px}}
#pllist::-webkit-scrollbar-thumb:hover{{background:rgba(255,255,255,.3)}}
#full-lyric-title{{color:#fff;font-size:1.5rem;margin-bottom:20px}}
#full-lyric-artist{{color:var(--accent);margin-bottom:30px}}

/* 手机模式 */
.mobile-mode .gbtn{{min-height:44px;min-width:44px;font-size:14px;padding:8px 16px}}
.mobile-mode .tab{{min-height:48px;font-size:13px;padding:0 10px}}
.mobile-mode .tabs{{gap:4px}}
.mobile-mode .cbtn{{width:52px;height:52px;font-size:18px}}
.mobile-mode .prog{{height:8px}}
.mobile-mode .pthumb{{width:16px;height:16px;top:-4px}}
.mobile-mode .lyric{{font-size:14px;line-height:1.8}}
.mobile-mode .ginput{{min-height:40px;font-size:14px}}
.mobile-mode .msg{{font-size:14px}}
.mobile-mode .cover{{width:160px;height:160px}}
.mobile-mode .glass{{padding:14px}}
.mobile-mode .row{{gap:10px}}
.mobile-mode .col{{gap:10px}}
.mobile-mode .side{{width:260px}}
.mobile-mode input[type="range"]{{height:32px}}
.mobile-mode .song-opt-btn{{min-height:40px;font-size:14px}}
.mobile-mode .model-btn{{min-height:40px;font-size:13px}}
.mobile-mode .cm{{font-size:13px}}
.mobile-mode .out{{font-size:13px}}

/* 专注模式 */
body.focus-mode .tabs{{display:none !important;}}
body.focus-mode .side{{display:none !important;}}
body.focus-mode #p-music{{height:100vh;padding:0;}}
body.focus-mode #p-music .row{{height:100%;margin:0;}}
body.focus-mode #p-music .col{{width:100%;height:100%;flex-direction:row;gap:16px;padding:16px;}}
body.focus-mode #p-music .col > .glass:first-child{{width:420px;flex-shrink:0;padding:32px 24px;justify-content:center;}}
body.focus-mode .cover{{width:280px;height:280px;font-size:80px;border-radius:20px;}}
body.focus-mode #p-music .col > .glass:last-child{{flex:1;height:100%;}}
body.focus-mode #mtitle{{font-size:1.5rem;}}
body.focus-mode .cbtn{{width:56px;height:56px;font-size:20px;}}
body.focus-mode .prog{{height:8px;}}
body.focus-mode .pthumb{{width:16px;height:16px;}}
body.focus-mode .playlist-panel{{display:none;position:fixed;right:20px;top:80px;bottom:20px;width:380px;z-index:900;background:var(--card);backdrop-filter:blur(var(--blur));-webkit-backdrop-filter:blur(var(--blur));border:1px solid var(--border);border-radius:var(--radius);padding:16px;flex-direction:column}}
body.focus-mode.show-playlist .playlist-panel{{display:flex}}
body.focus-mode.show-playlist .playlist-toggle-btn{{background:linear-gradient(135deg,#a855f7,var(--accent))}}
body.focus-mode .playlist-toggle-btn{{display:flex}}

/* 播放器大小调节 */
:root{{
  --side-width: 400px;
  --cover-size: 120px;
}}
#p-music .side{{width:var(--side-width);transition:width .3s ease, opacity .3s ease;}}
#p-music .cover{{width:var(--cover-size);height:var(--cover-size);transition:all .3s ease;}}

/* 最大模式 */
body.player-max-mode #p-music .side{{opacity:0;pointer-events:none;width:0;overflow:hidden;}}
body.player-max-mode #p-music .col > .glass:last-child{{display:none;}}
body.player-max-mode #p-music .col > .glass:first-child{{flex:1;width:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:24px;padding:40px;}}
body.player-max-mode #p-music .prog{{width:100%;max-width:500px;}}
body.player-max-mode #p-music .lyric{{max-width:500px;}}
body.player-max-mode #p-music #mtitle{{font-size:1.8rem;font-weight:700;}}
body.player-max-mode #p-music #martist{{font-size:1.1rem;}}
body.player-max-mode #p-music .lyric{{height:120px;font-size:15px;line-height:2;max-width:500px;width:100%;}}
body.player-max-mode #p-music .prog{{height:8px;}}
body.player-max-mode #p-music .pthumb{{width:18px;height:18px;}}
body.player-max-mode #p-music .cbtn{{width:64px;height:64px;font-size:24px;flex-shrink:0;}}
body.player-max-mode #p-music #play{{width:72px;height:72px;font-size:28px;background:linear-gradient(135deg,var(--accent),#a855f7);box-shadow:0 4px 20px rgba(199,146,234,.5);flex-shrink:0;}}
body.player-max-mode #p-music .main-controls{{width:100%;justify-content:center;gap:20px;align-items:center;flex-wrap:wrap;}}

/* 最大模式控制按钮 */
.max-control-btn{{position:fixed;top:20px;z-index:1000;background:rgba(0,0,0,.5);color:#fff;border:none;border-radius:50%;width:44px;height:44px;font-size:18px;cursor:pointer;backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);display:none;align-items:center;justify-content:center;transition:all .2s}}
.max-control-btn:hover{{background:rgba(0,0,0,.7);transform:scale(1.1)}}
body.player-max-mode .max-control-btn{{display:flex}}
.max-restore-btn{{right:20px}}
.max-playlist-btn{{right:74px}}

/* 最大模式下的歌曲列表按钮 */
.playlist-toggle-btn{{position:fixed;right:20px;bottom:20px;z-index:900;width:50px;height:50px;border-radius:50%;background:linear-gradient(135deg,var(--accent),#a855f7);color:#fff;border:none;font-size:18px;cursor:pointer;box-shadow:0 4px 20px rgba(199,146,234,.5);display:none;align-items:center;justify-content:center;transition:transform .2s, box-shadow .2s;}}
.playlist-toggle-btn:hover{{transform:scale(1.1);box-shadow:0 6px 25px rgba(199,146,234,.7);}}
body.player-max-mode .playlist-toggle-btn{{display:flex;}}

/* 最大模式下的歌曲列表面板 */
body.player-max-mode.show-max-playlist #p-music .col > .glass:last-child{{
  display:flex;
  position:fixed !important;
  right:20px;
  top:80px;
  bottom:80px;
  width:350px;
  z-index:899;
  background:var(--card);
  backdrop-filter:blur(var(--blur));
  -webkit-backdrop-filter:blur(var(--blur));
  border:1px solid var(--border);
  border-radius:var(--radius);
  padding:16px;
  flex-direction:column;
  box-shadow:0 8px 32px rgba(0,0,0,.3);
  animation:slideInRight .3s ease;
}}
@keyframes slideInRight{{
  from{{transform:translateX(100%);opacity:0;}}
  to{{transform:translateX(0);opacity:1;}}
}}


.theme-btn {{
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 2px solid rgba(255,255,255,.3);
  cursor: pointer;
  transition: all .2s;
}}
.theme-btn:hover {{
  transform: scale(1.2);
}}
.theme-btn.active {{
  border-color: #fff;
  box-shadow: 0 0 8px rgba(255,255,255,.8);
  transform: scale(1.1);
}}

.text-color-btn{{transition:all .2s;cursor:pointer}}
.text-color-btn:hover{{transform:scale(1.2)}}
.text-color-btn.active{{border-color:#fff !important;box-shadow:0 0 8px rgba(255,255,255,.5)}}


/* 在线歌曲列表高亮 */
.online-songs-list .song-item.active {{
  background: rgba(168,85,247,.15);
  border-left: 3px solid var(--accent);
  padding-left: 11px;
}}


/* ========== 在线影视页面 ========== */
#p-online-video.on {{
  display: flex !important;
  flex-direction: column !important;
  width: 100%;
  height: 100%;
}}

.online-main {{
  flex: 1;
  display: flex;
  gap: 16px;
  padding: 0 20px 20px;
  overflow: hidden;
}}

.online-left {{
  flex: 2;
  display: flex;
  flex-direction: column;
  gap: 16px;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: rgba(255,255,255,.15) rgba(255,255,255,.03);
}}

.online-left::-webkit-scrollbar {{
  width: 6px;
}}
.online-left::-webkit-scrollbar-track {{
  background: rgba(255,255,255,.03);
  border-radius: 3px;
}}
.online-left::-webkit-scrollbar-thumb {{
  background: rgba(255,255,255,.15);
  border-radius: 3px;
}}

.online-right {{
  width: 320px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}}

.video-player-container {{
  padding: 0;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #000;
  border-radius: 16px;
  border: 1px solid var(--border);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.4);
  position: relative;
}}

.video-player-container::before {{
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: linear-gradient(90deg, var(--accent), var(--accent2));
  opacity: 0.6;
  z-index: 1;
}}

.video-info {{
  padding: 20px;
}}

.category-panel {{
  padding: 16px;
}}

.category-tabs {{
  display: flex;
  flex-direction: column;
  gap: 6px;
}}

.category-tab {{
  padding: 10px 14px;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 0.9rem;
  display: flex;
  align-items: center;
  gap: 10px;
}}

.category-tab:hover {{
  background: rgba(255,255,255,.05);
}}

.category-tab.active {{
  background: rgba(168,85,247,.15);
  color: var(--accent);
  border-left: 3px solid var(--accent);
  padding-left: 11px;
}}

.video-list-panel {{
  flex: 1;
  padding: 16px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}}

.video-list {{
  flex: 1;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: rgba(255,255,255,.15) rgba(255,255,255,.03);
}}

.video-list::-webkit-scrollbar {{
  width: 5px;
}}
.video-list::-webkit-scrollbar-track {{
  background: rgba(255,255,255,.03);
  border-radius: 3px;
}}
.video-list::-webkit-scrollbar-thumb {{
  background: rgba(255,255,255,.15);
  border-radius: 3px;
}}

.video-item {{
  padding: 10px;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
  margin-bottom: 6px;
  display: flex;
  gap: 12px;
  align-items: center;
}}

.video-item:hover {{
  background: rgba(255,255,255,.05);
}}

.video-item.active {{
  background: rgba(168,85,247,.15);
  border-left: 3px solid var(--accent);
  padding-left: 7px;
}}

/* 手机竖屏响应式 */
@media (max-width: 768px) {{
  .online-main {{
    flex-direction: column;
    overflow-y: auto;
    height: auto;
  }}
  .online-left {{
    flex: none;
    overflow: visible;
  }}
  .online-right {{
    width: 100%;
    flex: none;
  }}
  .video-list-panel {{
    max-height: 400px;
  }}
  /* 视频页面竖屏：上下布局 */
  .online-main {{
    flex-direction: column !important;
  }}
  .video-player-col {{
    width: 100%;
    flex: none;
  }}
  .online-albums-col {{
    width: 100%;
    max-width: 100%;
    flex: none;
    margin-top: 16px;
  }}
  .video-player-container {{
    min-height: 200px;
    aspect-ratio: 16 / 9;
  }}
  .video-player-panel {{
    padding: 12px;
  }}
  /* 视频分类竖屏改成2列 */
  #video-category-grid {{
    grid-template-columns: repeat(2, 1fr);
    gap: 12px;
  }}
}}




/* ========== 在线音乐页面新布局 ========== */
#p-online.on {{
  display: flex !important;
  flex-direction: column !important;
  width: 100%;
  height: 100%;
}}
#p-video.on {{
  display: flex !important;
  flex-direction: column !important;
  width: 100%;
  height: 100%;
}}


.online-top-bar {{
  padding: 16px 20px;
  background: var(--card);
  backdrop-filter: blur(var(--blur));
  -webkit-backdrop-filter: blur(var(--blur));
  border-bottom: 1px solid var(--border);
  position: relative;
  z-index: 100;
}}

.online-search-wrapper {{
  display: flex;
  gap: 12px;
  align-items: center;
  max-width: 100%;
}}

.online-search-box {{
  flex: 1;
  position: relative;
  display: flex;
  align-items: center;
}}

.online-search-icon {{
  position: absolute;
  left: 14px;
  color: rgba(255,255,255,.4);
  font-size: .9rem;
  z-index: 1;
}}

.online-search-input {{
  width: 100%;
  padding: 10px 14px 10px 38px;
  background: rgba(255,255,255,.08);
  border: 1px solid var(--border);
  border-radius: 24px;
  color: #fff;
  font-size: .9rem;
  outline: none;
  transition: all .2s;
}}

.online-search-input:focus {{
  background: rgba(255,255,255,.12);
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(168,85,247,.15);
}}

.online-search-input::placeholder {{
  color: rgba(255,255,255,.4);
}}

.online-search-btn {{
  padding: 10px 20px;
  background: rgba(255,255,255,.1);
  border: 1px solid var(--border);
  border-radius: 24px;
  color: #fff;
  font-size: .9rem;
  cursor: pointer;
  transition: all .2s;
  white-space: nowrap;
}}

.online-search-btn:hover {{
  background: rgba(255,255,255,.15);
}}

.online-ai-btn {{
  padding: 10px 20px;
  background: linear-gradient(135deg, var(--accent), #a855f7);
  border: none;
  border-radius: 24px;
  color: #fff;
  font-size: .9rem;
  font-weight: 500;
  cursor: pointer;
  transition: all .2s;
  white-space: nowrap;
  display: flex;
  align-items: center;
  gap: 6px;
}}

.online-ai-btn:hover {{
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(168,85,247,.4);
}}

.online-main {{
  display: flex;
  gap: 16px;
  padding: 16px 20px;
  height: calc(100% - 60px);
  overflow: hidden;
  padding-bottom: 70px;
}}

.online-songs-col {{
  flex: 2;
  min-width: 0;
  display: flex;
  flex-direction: column;
}}

.online-albums-col {{
  flex: 1;
  min-width: 280px;
  max-width: 360px;
  display: flex;
  flex-direction: column;
}}

.online-songs-panel,
.online-albums-panel {{
  flex: 1;
  padding: 16px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}}

.online-panel-header {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 10px;
  border-bottom: 1px solid rgba(255,255,255,.08);
}}

.online-panel-title {{
  font-size: 1rem;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
}}

.online-songs-list {{
  flex: 1;
  overflow-y: auto;
}}

.online-empty {{
  text-align: center;
  padding: 60px 20px;
  opacity: .5;
}}

/* ========== 推荐专辑网格（网易云风格） ========== */
.online-album-grid {{
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 14px;
  overflow-y: auto;
  padding-right: 4px;
}}

.album-card {{
  cursor: pointer;
  transition: all .3s ease;
  border-radius: 12px;
  overflow: hidden;
}}

.album-card:hover {{
  transform: translateY(-4px);
}}

.album-cover {{
  width: 100%;
  aspect-ratio: 1 !important;
  border-radius: 12px;
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 16px rgba(0,0,0,.3);
  transition: all .3s ease;
}}

.album-card:hover .album-cover {{
  box-shadow: 0 8px 24px rgba(0,0,0,.4);
}}

.album-cover::after {{
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, transparent 60%, rgba(0,0,0,.4));
  opacity: 0;
  transition: opacity .3s;
}}

.album-card:hover .album-cover::after {{
  opacity: 1;
}}

.album-play-btn {{
  position: absolute;
  bottom: 10px;
  right: 10px;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: rgba(255,255,255,.95);
  color: #333;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: .9rem;
  opacity: 0;
  transform: translateY(10px);
  transition: all .3s ease;
  box-shadow: 0 2px 8px rgba(0,0,0,.3);
  z-index: 2;
}}

.album-card:hover .album-play-btn {{
  opacity: 1;
  transform: translateY(0);
}}

.album-icon {{
  font-size: 2.5rem;
  color: rgba(255,255,255,.8);
  opacity: .9;
}}

.album-info {{
  padding: 10px 4px 4px;
}}

.album-name {{
  font-size: .85rem;
  font-weight: 500;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}}

.album-desc {{
  font-size: .75rem;
  opacity: .6;
  margin-top: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}

/* 专辑封面渐变预设 */
.album-gradient-1 {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }}
.album-gradient-2 {{ background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); }}
.album-gradient-3 {{ background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); }}
.album-gradient-4 {{ background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%); }}
.album-gradient-5 {{ background: linear-gradient(135deg, #fa709a 0%, #fee140 100%); }}
.album-gradient-6 {{ background: linear-gradient(135deg, #a8edea 0%, #fed6e3 100%); }}
.album-gradient-7 {{ background: linear-gradient(135deg, #ff9a9e 0%, #fecfef 100%); }}
.album-gradient-8 {{ background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%); }}
.album-gradient-9 {{ background: linear-gradient(135deg, #a1c4fd 0%, #c2e9fb 100%); }}
.album-gradient-10 {{ background: linear-gradient(135deg, #d299c2 0%, #fef9d7 100%); }}

/* ========== 底部迷你播放条 ========== */
.online-mini-player {{
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  background: var(--card);
  backdrop-filter: blur(var(--blur));
  -webkit-backdrop-filter: blur(var(--blur));
  border-top: 1px solid var(--border);
  z-index: 999;
}}

.mini-player-progress {{
  height: 2px;
  background: rgba(255,255,255,.1);
  width: 100%;
  cursor: pointer;
}}

.mini-player-progress-fill {{
  height: 100%;
  background: var(--accent);
  transition: width .1s linear;
}}

.mini-player-content {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 16px;
}}

.mini-cover {{
  width: 44px;
  height: 44px;
  border-radius: 8px;
  background: rgba(255,255,255,.08);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  overflow: hidden;
  background-size: cover;
  background-position: center;
}}

.mini-info {{
  flex: 1;
  min-width: 0;
}}

.mini-title {{
  font-size: .9rem;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-bottom: 2px;
}}

.mini-artist {{
  font-size: .75rem;
  opacity: .6;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}

.mini-controls {{
  display: flex;
  align-items: center;
  gap: 8px;
}}

.mini-btn {{
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: none;
  background: rgba(255,255,255,.1);
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: .8rem;
  transition: all .2s;
}}

.mini-btn:hover {{
  background: rgba(255,255,255,.2);
}}

.mini-play-btn {{
  width: 38px;
  height: 38px;
  background: var(--accent);
  font-size: .9rem;
}}

.mini-play-btn:hover {{
  background: var(--accent);
  opacity: .9;
  transform: scale(1.05);
}}

/* ========== 当前播放高亮 ========== */
.online-song-item {{
  display: flex;
  align-items: center;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all .2s;
  margin-bottom: 4px;
}}

.online-song-item:hover {{
  background: rgba(255,255,255,.08);
}}

.online-song-item.active {{
  background: rgba(168,85,247,.15);
  border-left: 3px solid var(--accent);
  padding-left: 9px;
}}

.online-song-item.active .song-title {{
  color: var(--accent);
  font-weight: 500;
}}
/* ===== 蛋蛋不语风格视频页面 ===== */
/* 在线影视整体布局 */
#p-online-video {{
  display: flex;
  flex-direction: column;
  height: calc(100vh - 50px);
  background: var(--bg);
  overflow: hidden;
}}

/* 顶部搜索栏 */
.danmu-top-bar {{
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  background: rgba(255, 255, 255, 0.03);
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  flex-shrink: 0;
}}

.danmu-search-wrapper {{
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  background: rgba(255, 255, 255, 0.06);
  border-radius: 22px;
  padding: 9px 14px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  transition: all .2s;
  cursor: pointer;
}}

.danmu-search-wrapper:active {{
  background: rgba(255, 255, 255, 0.1);
}}

.danmu-search-icon {{
  color: var(--accent);
  font-size: 14px;
  opacity: .9;
}}

.danmu-search-input {{
  flex: 1;
  background: transparent;
  border: none;
  outline: none;
  color: var(--text);
  font-size: 14px;
  cursor: pointer;
}}

.danmu-search-input::placeholder {{
  color: var(--text-secondary);
  opacity: .6;
}}

.danmu-history-btn,
.danmu-category-btn {{
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 9px 14px;
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: var(--text);
  font-size: 13px;
  cursor: pointer;
  transition: all .2s;
  flex-shrink: 0;
}}

.danmu-history-btn:hover,
.danmu-category-btn:hover {{
  background: rgba(255, 255, 255, 0.1);
  border-color: var(--accent);
}}

.danmu-history-btn i,
.danmu-category-btn i {{
  color: var(--accent);
}}

/* 分类标签栏 */
.danmu-category-tabs {{
  display: flex;
  gap: 8px;
  padding: 10px 16px;
  overflow-x: auto;
  flex-shrink: 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  scrollbar-width: none;
}}

.danmu-category-tabs::-webkit-scrollbar {{
  display: none;
}}

.danmu-tab {{
  padding: 6px 16px;
  border-radius: 18px;
  font-size: 13px;
  color: var(--text-secondary);
  background: rgba(255, 255, 255, 0.05);
  cursor: pointer;
  white-space: nowrap;
  transition: all .2s;
  border: 1px solid transparent;
}}

.danmu-tab:hover {{
  color: var(--text);
  background: rgba(255, 255, 255, 0.09);
}}

.danmu-tab.active {{
  color: #1a1a1a;
  background: linear-gradient(135deg, #FFC600, #E2AF6B);
  font-weight: 600;
  box-shadow: 0 2px 12px rgba(226, 175, 107, 0.35);
}}

/* 主内容区 */
.danmu-main {{
  display: flex;
  flex: 1;
  overflow: hidden;
}}

/* 左侧导航 */
.danmu-sidebar {{
  width: 76px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px 8px;
  background: rgba(255, 255, 255, 0.02);
  border-right: 1px solid rgba(255, 255, 255, 0.06);
  overflow-y: auto;
}}

.danmu-sidebar-item {{
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 14px 4px;
  border-radius: 12px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all .2s;
  font-size: 11px;
}}

.danmu-sidebar-item i {{
  font-size: 20px;
}}

.danmu-sidebar-item:hover {{
  color: var(--text);
  background: rgba(255, 255, 255, 0.06);
}}

.danmu-sidebar-item.active {{
  color: var(--accent);
  background: rgba(226, 175, 107, 0.12);
  font-weight: 600;
}}

/* 右侧内容区 */
.danmu-content {{
  flex: 1;
  overflow-y: auto;
  padding: 14px 16px 40px 16px;
  scrollbar-width: thin;
  scrollbar-color: rgba(255,255,255,.15) transparent;
}}

.danmu-content::-webkit-scrollbar {{
  width: 5px;
}}

.danmu-content::-webkit-scrollbar-thumb {{
  background: rgba(255,255,255,.15);
  border-radius: 3px;
}}

/* 继续观看条 */
.danmu-continue-strip {{
  margin-bottom: 14px;
}}

/* 推荐分类卡片（三卡片：国产剧/综艺/美剧） */
.danmu-recommend-cards {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 18px;
}}

@media (max-width: 900px) {{
  .danmu-recommend-cards {{
    grid-template-columns: 1fr;
  }}
}}

.danmu-recommend-card {{
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.07);
  border-radius: 14px;
  overflow: hidden;
  transition: all .25s;
}}

.danmu-recommend-card:hover {{
  background: rgba(255, 255, 255, 0.07);
  border-color: rgba(226, 175, 107, 0.4);
  transform: translateY(-2px);
}}

.danmu-recommend-title {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  font-size: 15px;
  font-weight: 600;
  color: var(--text);
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}}

.danmu-recommend-title .danmu-recommend-more {{
  font-size: 12px;
  color: var(--accent);
  cursor: pointer;
  font-weight: 400;
  display: flex;
  align-items: center;
  gap: 4px;
}}

.danmu-recommend-title .danmu-recommend-more:hover {{
  opacity: .8;
}}

.danmu-recommend-list {{
  padding: 4px 8px;
}}

.danmu-recommend-item {{
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px;
  border-radius: 10px;
  cursor: pointer;
  transition: background .2s;
}}

.danmu-recommend-item:hover {{
  background: rgba(255, 255, 255, 0.05);
}}

.danmu-recommend-img {{
  width: 44px;
  height: 60px;
  border-radius: 6px;
  background: linear-gradient(135deg, rgba(226,175,107,.4), rgba(255,198,0,.2));
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: rgba(255,255,255,.6);
  font-size: 14px;
  overflow: hidden;
}}

.danmu-recommend-img img {{
  width: 100%;
  height: 100%;
  object-fit: cover;
}}

.danmu-recommend-info {{
  flex: 1;
  min-width: 0;
}}

.danmu-recommend-name {{
  font-size: 13px;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}

.danmu-recommend-rating {{
  font-size: 11px;
  color: var(--accent);
  margin-top: 2px;
}}

/* 年度榜单 */
.danmu-year-banner {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 18px;
}}

@media (max-width: 900px) {{
  .danmu-year-banner {{
    grid-template-columns: 1fr;
  }}
}}

.danmu-year-item {{
  border-radius: 14px;
  padding: 16px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  background: linear-gradient(135deg, rgba(226, 175, 107, 0.2), rgba(255, 198, 0, 0.08));
  border: 1px solid rgba(226, 175, 107, 0.3);
  transition: all .25s;
}}

.danmu-year-item:hover {{
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(226, 175, 107, 0.2);
}}

.danmu-year-item::before {{
  content: '';
  position: absolute;
  right: -20px;
  top: -20px;
  width: 80px;
  height: 80px;
  border-radius: 50%;
  background: rgba(255, 198, 0, 0.1);
}}

.danmu-year-title {{
  font-size: 22px;
  font-weight: 700;
  color: var(--accent);
}}

.danmu-year-subtitle {{
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}}

.danmu-year-item i {{
  position: absolute;
  right: 16px;
  bottom: 14px;
  font-size: 18px;
  color: var(--accent);
  opacity: .6;
}}

/* 横向区块 */
.danmu-hot-section {{
  margin-bottom: 20px;
}}

.danmu-section-header {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}}

.danmu-section-title {{
  font-size: 16px;
  font-weight: 600;
  color: var(--text);
  position: relative;
  padding-left: 10px;
}}

.danmu-section-title::before {{
  content: '';
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 3px;
  height: 14px;
  border-radius: 2px;
  background: linear-gradient(180deg, #FFC600, #E2AF6B);
}}

.danmu-section-more {{
  font-size: 12px;
  color: var(--accent);
  cursor: pointer;
  padding: 4px 10px;
  border-radius: 12px;
  background: rgba(226, 175, 107, 0.1);
  transition: all .2s;
  display: flex;
  align-items: center;
  gap: 4px;
}}

.danmu-section-more:hover {{
  background: rgba(226, 175, 107, 0.2);
}}

/* 横向滑动网格 */
.danmu-horizontal-grid {{
  display: flex;
  gap: 12px;
  overflow-x: auto;
  padding: 4px 2px 10px 2px;
  scrollbar-width: thin;
  scrollbar-color: rgba(255,255,255,.15) transparent;
}}

.danmu-horizontal-grid::-webkit-scrollbar {{
  height: 4px;
}}

.danmu-horizontal-grid::-webkit-scrollbar-thumb {{
  background: rgba(255,255,255,.15);
  border-radius: 2px;
}}

.danmu-horizontal-grid .danmu-video-card {{
  width: 130px;
  flex-shrink: 0;
}}

/* 视频卡片（通用，含网格） */
.danmu-video-card {{
  cursor: pointer;
  transition: all .25s;
  border-radius: 10px;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.05);
}}

.danmu-video-card:hover {{
  transform: translateY(-3px);
  border-color: rgba(226, 175, 107, 0.4);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.3);
}}

.danmu-video-cover {{
  position: relative;
  aspect-ratio: 2 / 3;
  background: linear-gradient(135deg, rgba(226, 175, 107, 0.3), rgba(255, 198, 0, 0.15));
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}}

.danmu-video-cover img {{
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}}

.danmu-video-rating {{
  position: absolute;
  top: 6px;
  right: 6px;
  background: linear-gradient(135deg, #FFC600, #E2AF6B);
  color: #1a1a1a;
  font-size: 11px;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
}}

.danmu-video-epbadge {{
  position: absolute;
  left: 6px;
  bottom: 6px;
  background: rgba(0, 0, 0, 0.65);
  color: var(--accent);
  font-size: 10px;
  padding: 2px 6px;
  border-radius: 6px;
  backdrop-filter: blur(4px);
}}

.danmu-video-title {{
  font-size: 13px;
  color: var(--text);
  padding: 8px 8px 2px 8px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}

.danmu-video-meta {{
  font-size: 11px;
  color: var(--text-secondary);
  padding: 0 8px 8px 8px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  opacity: .7;
}}

/* 视频分类网格（搜索结果/分类页） */
.danmu-video-grid {{
  padding: 4px 0 20px 0;
}}

.danmu-video-grid .video-list {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));
  gap: 12px;
}}

/* 我的页面 */
.danmu-my-page {{
  padding: 4px 0;
}}

/* 搜索弹窗 */
.danmu-search-modal,
.danmu-history-modal,
.danmu-analysis-modal {{
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: var(--bg);
  z-index: 200;
  display: flex;
  flex-direction: column;
  animation: danmuSlideUp .25s ease;
}}

@keyframes danmuSlideUp {{
  from {{ transform: translateY(30px); opacity: 0; }}
  to {{ transform: translateY(0); opacity: 1; }}
}}

.danmu-search-container,
.danmu-history-container,
.danmu-analysis-container {{
  display: flex;
  flex-direction: column;
  height: 100%;
  max-width: 860px;
  width: 100%;
  margin: 0 auto;
}}

.danmu-search-header,
.danmu-history-header,
.danmu-analysis-header {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  flex-shrink: 0;
}}

.danmu-back-btn {{
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.06);
  border: none;
  color: var(--text);
  font-size: 16px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: all .2s;
}}

.danmu-back-btn:hover {{
  background: rgba(255, 255, 255, 0.12);
  color: var(--accent);
}}

.danmu-search-box {{
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  background: rgba(255, 255, 255, 0.06);
  border-radius: 22px;
  padding: 10px 16px;
  border: 1px solid rgba(255, 255, 255, 0.1);
}}

.danmu-search-box i {{
  color: var(--accent);
  font-size: 14px;
}}

.danmu-search-box input {{
  flex: 1;
  background: transparent;
  border: none;
  outline: none;
  color: var(--text);
  font-size: 15px;
}}

.danmu-search-content,
.danmu-history-content,
.danmu-analysis-content {{
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}}

.danmu-search-section {{
  margin-bottom: 24px;
}}

.danmu-search-section-header {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}}

.danmu-search-section-title {{
  font-size: 16px;
  font-weight: 600;
  color: var(--text);
}}

.danmu-search-clear {{
  font-size: 13px;
  color: var(--text-secondary);
  cursor: pointer;
  opacity: .7;
}}

.danmu-search-clear:hover {{
  color: #ff6b6b;
}}

.danmu-search-subtitle {{
  font-size: 12px;
  color: var(--text-secondary);
  margin: -6px 0 12px 0;
  opacity: .7;
}}

.danmu-search-history {{
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}}

.danmu-search-history-item {{
  padding: 6px 14px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.06);
  color: var(--text);
  font-size: 13px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
  transition: all .2s;
}}

.danmu-search-history-item:hover {{
  background: rgba(226, 175, 107, 0.15);
  color: var(--accent);
}}

.danmu-search-history-item .danmu-search-history-del {{
  color: var(--text-secondary);
  font-size: 11px;
  opacity: .6;
}}

.danmu-hot-list {{
  display: flex;
  flex-direction: column;
  gap: 10px;
}}

.danmu-hot-item {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.03);
  cursor: pointer;
  transition: background .2s;
}}

.danmu-hot-item:hover {{
  background: rgba(255, 255, 255, 0.07);
}}

.danmu-hot-rank {{
  width: 24px;
  text-align: center;
  font-size: 16px;
  font-weight: 700;
  color: var(--text-secondary);
}}

.danmu-hot-rank.top3 {{
  color: var(--accent);
}}

.danmu-hot-thumb {{
  width: 40px;
  height: 54px;
  border-radius: 6px;
  background: linear-gradient(135deg, rgba(226,175,107,.3), rgba(255,198,0,.15));
  flex-shrink: 0;
  overflow: hidden;
}}

.danmu-hot-thumb img {{
  width: 100%;
  height: 100%;
  object-fit: cover;
}}

.danmu-hot-info {{
  flex: 1;
  min-width: 0;
}}

.danmu-hot-name {{
  font-size: 13px;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}

.danmu-hot-desc {{
  font-size: 11px;
  color: var(--text-secondary);
  margin-top: 2px;
  opacity: .7;
}}

/* 观看记录 */
.danmu-history-title,
.danmu-analysis-title {{
  flex: 1;
  font-size: 17px;
  font-weight: 600;
  color: var(--text);
}}

.danmu-history-actions {{
  display: flex;
  gap: 8px;
}}

.danmu-history-action-btn {{
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.06);
  border: none;
  color: var(--text-secondary);
  font-size: 15px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all .2s;
}}

.danmu-history-action-btn:hover {{
  background: rgba(255, 255, 255, 0.12);
  color: var(--accent);
}}

.danmu-history-search {{
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  background: rgba(255, 255, 255, 0.04);
  border-radius: 22px;
  margin: 0 16px 12px 16px;
  border: 1px solid rgba(255, 255, 255, 0.08);
}}

.danmu-history-search i {{
  color: var(--accent);
}}

.danmu-history-search input {{
  flex: 1;
  background: transparent;
  border: none;
  outline: none;
  color: var(--text);
  font-size: 14px;
}}

.danmu-continue-watch {{
  margin-bottom: 20px;
}}

.danmu-continue-card {{
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 12px;
  border-radius: 14px;
  background: linear-gradient(135deg, rgba(226,175,107,.12), rgba(255,198,0,.05));
  border: 1px solid rgba(226, 175, 107, 0.25);
  cursor: pointer;
  margin-bottom: 10px;
  transition: all .2s;
}}

.danmu-continue-card:hover {{
  background: linear-gradient(135deg, rgba(226,175,107,.2), rgba(255,198,0,.1));
}}

.danmu-continue-thumb {{
  width: 60px;
  height: 84px;
  border-radius: 8px;
  overflow: hidden;
  background: linear-gradient(135deg, rgba(226,175,107,.3), rgba(255,198,0,.15));
  flex-shrink: 0;
}}

.danmu-continue-thumb img {{
  width: 100%;
  height: 100%;
  object-fit: cover;
}}

.danmu-continue-info {{
  flex: 1;
  min-width: 0;
}}

.danmu-continue-name {{
  font-size: 15px;
  font-weight: 600;
  color: var(--text);
}}

.danmu-continue-ep {{
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}}

.danmu-continue-progress {{
  height: 4px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 2px;
  margin-top: 8px;
  overflow: hidden;
}}

.danmu-continue-progress-bar {{
  height: 100%;
  background: linear-gradient(90deg, #FFC600, #E2AF6B);
  border-radius: 2px;
}}

.danmu-all-history-header {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}}

.danmu-all-history-title {{
  font-size: 16px;
  font-weight: 600;
  color: var(--text);
}}

.danmu-all-history-count {{
  font-size: 13px;
  color: var(--accent);
}}

.danmu-history-list {{
  display: flex;
  flex-direction: column;
  gap: 10px;
}}

.danmu-history-item {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.05);
  cursor: pointer;
  transition: all .2s;
}}

.danmu-history-item:hover {{
  background: rgba(255, 255, 255, 0.06);
}}

.danmu-history-thumb {{
  width: 44px;
  height: 60px;
  border-radius: 6px;
  overflow: hidden;
  background: linear-gradient(135deg, rgba(226,175,107,.3), rgba(255,198,0,.15));
  flex-shrink: 0;
}}

.danmu-history-thumb img {{
  width: 100%;
  height: 100%;
  object-fit: cover;
}}

.danmu-history-info {{
  flex: 1;
  min-width: 0;
}}

.danmu-history-name {{
  font-size: 14px;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}

.danmu-history-sub {{
  font-size: 11px;
  color: var(--text-secondary);
  margin-top: 3px;
  opacity: .7;
}}

.danmu-history-del {{
  color: var(--text-secondary);
  font-size: 14px;
  opacity: .5;
  cursor: pointer;
  padding: 6px;
}}

.danmu-history-del:hover {{
  color: #ff6b6b;
  opacity: 1;
}}

.danmu-privacy-tip {{
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 12px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.03);
  font-size: 12px;
  color: var(--text-secondary);
  opacity: .7;
  margin-top: 16px;
}}

.danmu-privacy-tip i {{
  color: var(--accent);
  margin-top: 2px;
}}

/* 观影分析 */
.danmu-analysis-info-btn {{
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.06);
  border: none;
  color: var(--text-secondary);
  font-size: 15px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}}

.danmu-analysis-info-btn:hover {{
  color: var(--accent);
}}

.danmu-time-filter {{
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
  overflow-x: auto;
}}

.danmu-time-tab {{
  padding: 7px 16px;
  border-radius: 18px;
  font-size: 13px;
  color: var(--text-secondary);
  background: rgba(255, 255, 255, 0.05);
  cursor: pointer;
  white-space: nowrap;
  transition: all .2s;
}}

.danmu-time-tab.active {{
  color: #1a1a1a;
  background: linear-gradient(135deg, #FFC600, #E2AF6B);
  font-weight: 600;
}}

.danmu-overview-card {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px;
  border-radius: 14px;
  background: linear-gradient(135deg, rgba(226,175,107,.12), rgba(255,198,0,.05));
  border: 1px solid rgba(226, 175, 107, 0.25);
  margin-bottom: 14px;
}}

.danmu-overview-icon {{
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: linear-gradient(135deg, #FFC600, #E2AF6B);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #1a1a1a;
  font-size: 18px;
  flex-shrink: 0;
}}

.danmu-overview-content {{
  flex: 1;
}}

.danmu-overview-title {{
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
}}

.danmu-overview-desc {{
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 3px;
}}

.danmu-overview-question {{
  color: var(--text-secondary);
  font-size: 16px;
  opacity: .6;
  cursor: pointer;
}}

.danmu-stats-grid {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  margin-bottom: 14px;
}}

@media (max-width: 600px) {{
  .danmu-stats-grid {{
    grid-template-columns: repeat(2, 1fr);
  }}
}}

.danmu-stat-card {{
  padding: 14px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.06);
  text-align: center;
}}

.danmu-stat-icon {{
  color: var(--accent);
  font-size: 18px;
}}

.danmu-stat-number {{
  font-size: 22px;
  font-weight: 700;
  color: var(--text);
  margin: 6px 0 2px 0;
}}

.danmu-stat-label {{
  font-size: 11px;
  color: var(--text-secondary);
}}

.danmu-trend-card {{
  padding: 16px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.06);
}}

.danmu-trend-header {{
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
}}

.danmu-trend-header i {{
  color: var(--accent);
}}

.danmu-trend-desc {{
  font-size: 11px;
  color: var(--text-secondary);
  margin: 6px 0 12px 0;
  opacity: .7;
}}

.danmu-trend-chart {{
  display: flex;
  align-items: flex-end;
  gap: 8px;
  height: 180px;
}}

.danmu-trend-bar {{
  flex: 1;
  background: linear-gradient(180deg, #FFC600, #E2AF6B);
  border-radius: 6px 6px 0 0;
  min-height: 4px;
  position: relative;
  transition: opacity .2s;
  cursor: pointer;
}}

.danmu-trend-bar:hover {{
  opacity: .8;
}}

/* 确认弹窗 */
.danmu-confirm-modal {{
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(0, 0, 0, 0.6);
  z-index: 300;
  display: flex;
  align-items: center;
  justify-content: center;
  backdrop-filter: blur(4px);
  animation: danmuFadeIn .2s ease;
}}

@keyframes danmuFadeIn {{
  from {{ opacity: 0; }}
  to {{ opacity: 1; }}
}}

.danmu-confirm-box {{
  width: 300px;
  background: #242424;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 16px;
  padding: 24px 20px;
  text-align: center;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.4);
  animation: danmuScaleIn .2s ease;
}}

@keyframes danmuScaleIn {{
  from {{ transform: scale(.9); opacity: 0; }}
  to {{ transform: scale(1); opacity: 1; }}
}}

.danmu-confirm-title {{
  font-size: 17px;
  font-weight: 600;
  color: var(--text);
}}

.danmu-confirm-desc {{
  font-size: 13px;
  color: var(--text-secondary);
  margin: 10px 0 20px 0;
}}

.danmu-confirm-buttons {{
  display: flex;
  gap: 10px;
}}

.danmu-confirm-cancel,
.danmu-confirm-ok {{
  flex: 1;
  padding: 10px;
  border-radius: 10px;
  font-size: 14px;
  cursor: pointer;
  border: none;
  transition: all .2s;
}}

.danmu-confirm-cancel {{
  background: rgba(255, 255, 255, 0.08);
  color: var(--text);
}}

.danmu-confirm-cancel:hover {{
  background: rgba(255, 255, 255, 0.14);
}}

.danmu-confirm-ok {{
  background: linear-gradient(135deg, #FFC600, #E2AF6B);
  color: #1a1a1a;
  font-weight: 600;
}}

.danmu-confirm-ok:hover {{
  filter: brightness(1.1);
}}

/* 播放器弹窗 */
.danmu-player-modal {{
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: var(--bg);
  z-index: 250;
  display: flex;
  flex-direction: column;
  animation: danmuFadeIn .2s ease;
}}

.danmu-player-container {{
  flex: 1;
  display: flex;
  overflow: hidden;
}}

.danmu-player-left {{
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  position: relative;
}}

.danmu-player-header {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  flex-shrink: 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}}

.danmu-player-header span {{
  font-size: 14px;
  color: var(--text);
  font-weight: 600;
}}

.danmu-player-left video {{
  flex: 1;
  min-height: 0;
}}

/* 播放器加载/错误覆盖层 */
.danmu-player-loading, .danmu-player-error {{
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  background: rgba(10, 10, 12, 0.85);
  color: var(--text);
  z-index: 5;
  text-align: center;
  padding: 20px;
}}
.danmu-player-loading i {{
  font-size: 30px;
  color: var(--accent);
}}
.danmu-player-loading p, .danmu-player-error p {{
  font-size: 13px;
  color: var(--text-secondary);
  margin: 0;
}}
.danmu-player-error i {{
  font-size: 30px;
  color: #ff6b6b;
}}
.danmu-player-error button {{
  margin-top: 6px;
  padding: 8px 22px;
  border-radius: 8px;
  background: linear-gradient(135deg, rgba(226, 175, 107, 0.25), rgba(255, 198, 0, 0.15));
  border: 1px solid var(--accent);
  color: var(--accent);
  font-size: 13px;
  cursor: pointer;
  transition: all .2s;
}}
.danmu-player-error button:hover {{
  background: var(--accent);
  color: #111;
}}

.danmu-player-right {{
  width: 360px;
  flex-shrink: 0;
  overflow-y: auto;
  padding: 16px;
  background: rgba(255, 255, 255, 0.02);
  border-left: 1px solid rgba(255, 255, 255, 0.06);
  scrollbar-width: thin;
  scrollbar-color: rgba(255,255,255,.15) transparent;
}}

.danmu-player-info h2 {{
  margin: 0 0 10px 0;
  font-size: 19px;
  color: var(--text);
}}

.danmu-tags {{
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}}

.danmu-tag {{
  font-size: 11px;
  padding: 3px 10px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.06);
  color: var(--text-secondary);
  border: 1px solid rgba(255, 255, 255, 0.08);
}}

.danmu-tag-green {{
  color: #4ade80;
  background: rgba(74, 222, 128, 0.1);
  border-color: rgba(74, 222, 128, 0.2);
}}

.danmu-tag-orange {{
  color: var(--accent);
  background: rgba(226, 175, 107, 0.1);
  border-color: rgba(226, 175, 107, 0.2);
}}

.danmu-player-section {{
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
}}

.danmu-player-section .danmu-section-header {{
  margin-bottom: 10px;
}}

.danmu-player-section .danmu-section-header i {{
  color: var(--accent);
}}

.danmu-player-section .danmu-section-header span {{
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
}}

.danmu-player-section .danmu-section-header .danmu-source-count,
.danmu-player-section .danmu-section-header .danmu-actor-count {{
  margin-left: auto;
  font-size: 11px;
  color: var(--text-secondary);
  font-weight: 400;
}}

/* 播放源 */
.danmu-source-grid {{
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}}

.danmu-source-item {{
  padding: 6px 14px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: var(--text);
  font-size: 12px;
  cursor: pointer;
  transition: all .2s;
}}

.danmu-source-item:hover {{
  border-color: var(--accent);
}}

.danmu-source-item.active {{
  background: linear-gradient(135deg, rgba(226, 175, 107, 0.25), rgba(255, 198, 0, 0.15));
  border-color: var(--accent);
  color: var(--accent);
  font-weight: 600;
}}

/* 播放源资源库（下滑懒加载） */
.danmu-source-library {{
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 200px;
  overflow-y: auto;
  padding-right: 4px;
}}
.danmu-library-item {{
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.08);
  cursor: pointer;
  transition: all .2s;
  flex-shrink: 0;
}}
.danmu-library-item:hover {{
  border-color: var(--accent);
}}
.danmu-library-item.active {{
  background: linear-gradient(135deg, rgba(226, 175, 107, 0.22), rgba(255, 198, 0, 0.12));
  border-color: var(--accent);
}}
.danmu-library-item.fail, .danmu-library-item.empty {{
  opacity: .4;
  cursor: not-allowed;
}}
.danmu-library-item .lib-icon {{
  width: 30px; height: 30px; flex-shrink: 0;
  border-radius: 8px;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, rgba(226, 175, 107, 0.25), rgba(255, 198, 0, 0.12));
  color: var(--accent); font-size: 13px;
}}
.danmu-library-item.fail .lib-icon, .danmu-library-item.empty .lib-icon {{
  background: rgba(255,255,255,0.06); color: #888;
}}
.danmu-library-item .lib-name {{
  flex: 1; font-size: 13px; font-weight: 600; color: var(--text);
}}
.danmu-library-item .lib-status {{
  font-size: 11px; color: #4caf50; flex-shrink: 0;
}}
.danmu-library-item.fail .lib-status, .danmu-library-item.empty .lib-status {{
  color: #888;
}}
.danmu-library-item .lib-eps {{
  font-size: 11px; color: var(--text-secondary); flex-shrink: 0;
}}
.danmu-library-loading {{
  text-align: center; color: var(--text-secondary);
  font-size: 12px; padding: 10px; opacity: .7;
}}
.danmu-library-refresh {{
  margin-left: auto; width: 24px; height: 24px; border-radius: 6px;
  background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.1);
  color: var(--text); font-size: 11px; cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: all .2s;
}}
.danmu-library-refresh:hover {{
  border-color: var(--accent); color: var(--accent);
}}

/* 选集 */
.danmu-episode-grid {{
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  max-height: 180px;
  overflow-y: auto;
}}

.danmu-episode-item {{
  width: 52px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: var(--text);
  font-size: 12px;
  cursor: pointer;
  transition: all .2s;
  flex-shrink: 0;
}}

.danmu-episode-item:hover {{
  border-color: var(--accent);
}}

.danmu-episode-item.active {{
  background: linear-gradient(135deg, #FFC600, #E2AF6B);
  color: #1a1a1a;
  font-weight: 600;
  border-color: transparent;
}}

/* 演员 */
.danmu-actor-grid {{
  display: flex;
  gap: 10px;
  overflow-x: auto;
  padding: 4px 2px 8px 2px;
}}

.danmu-actor-card {{
  width: 68px;
  flex-shrink: 0;
  text-align: center;
}}

.danmu-actor-avatar {{
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: linear-gradient(135deg, rgba(226, 175, 107, 0.4), rgba(255, 198, 0, 0.2));
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  color: var(--text);
  margin: 0 auto;
  border: 2px solid rgba(226, 175, 107, 0.3);
  overflow: hidden;
}}

.danmu-actor-avatar img {{
  width: 100%;
  height: 100%;
  object-fit: cover;
}}

.danmu-actor-name {{
  font-size: 11px;
  color: var(--text);
  margin-top: 6px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}

.danmu-actor-role {{
  font-size: 10px;
  color: var(--text-secondary);
  opacity: .6;
}}

/* 剧照 */
.danmu-screenshot-grid {{
  display: flex;
  gap: 10px;
  overflow-x: auto;
  padding: 4px 2px 8px 2px;
}}

.danmu-screenshot-item {{
  width: 120px;
  height: 68px;
  border-radius: 8px;
  background: linear-gradient(135deg, rgba(226, 175, 107, 0.25), rgba(255, 198, 0, 0.1));
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  font-size: 12px;
  flex-shrink: 0;
  overflow: hidden;
  cursor: pointer;
}}

.danmu-screenshot-item img {{
  width: 100%;
  height: 100%;
  object-fit: cover;
}}

/* 分类筛选页 */
.danmu-filter-page {{
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: var(--bg);
  z-index: 260;
  display: flex;
  flex-direction: column;
  animation: danmuSlideUp .25s ease;
}}

.danmu-filter-header {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  flex-shrink: 0;
}}

.danmu-filter-header h2 {{
  flex: 1;
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  color: var(--text);
}}

.danmu-search-btn {{
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: linear-gradient(135deg, #FFC600, #E2AF6B);
  border: none;
  color: #1a1a1a;
  font-size: 15px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}}

.danmu-filter-content {{
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}}

.danmu-filter-row {{
  margin-bottom: 20px;
}}

.danmu-filter-label {{
  display: block;
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 10px;
}}

.danmu-filter-tags {{
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}}

.danmu-filter-tag {{
  padding: 6px 14px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.07);
  color: var(--text-secondary);
  font-size: 12px;
  cursor: pointer;
  transition: all .2s;
}}

.danmu-filter-tag:hover {{
  border-color: var(--accent);
  color: var(--text);
}}

.danmu-filter-tag.active {{
  background: linear-gradient(135deg, rgba(226, 175, 107, 0.25), rgba(255, 198, 0, 0.15));
  border-color: var(--accent);
  color: var(--accent);
  font-weight: 600;
}}

/* 全屏播放页 */
.danmu-fullscreen-player {{
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: #000;
  z-index: 400;
  display: flex;
  flex-direction: column;
}}

.danmu-fullscreen-header {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 16px;
  color: #fff;
  flex-shrink: 0;
}}

.danmu-fullscreen-header .danmu-back-btn {{
  background: rgba(255, 255, 255, 0.1);
  color: #fff;
}}

.danmu-fullscreen-header > span {{
  font-size: 14px;
}}

.danmu-fullscreen-status {{
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  opacity: .8;
}}

.danmu-fullscreen-content {{
  flex: 1;
  min-height: 0;
}}

.danmu-fullscreen-controls {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  flex-shrink: 0;
}}

.danmu-control-btn {{
  background: none;
  border: none;
  color: #fff;
  font-size: 15px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
  opacity: .85;
  transition: opacity .2s;
  padding: 6px;
}}

.danmu-control-btn:hover {{
  opacity: 1;
}}

.danmu-progress-bar {{
  flex: 1;
  height: 4px;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 2px;
  overflow: hidden;
}}

.danmu-progress-current {{
  height: 100%;
  background: linear-gradient(90deg, #FFC600, #E2AF6B);
  border-radius: 2px;
}}

.danmu-time {{
  font-size: 12px;
  color: rgba(255, 255, 255, 0.8);
}}

.danmu-lock-btn {{
  position: absolute;
  right: 16px;
  bottom: 80px;
  background: rgba(255, 255, 255, 0.1);
  border: none;
  color: #fff;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}}

/* 弹出菜单 */
.danmu-popup-menu {{
  position: fixed;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 400px;
  max-width: 92vw;
  background: #242424;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 16px 16px 0 0;
  z-index: 350;
  padding: 16px;
  box-shadow: 0 -10px 40px rgba(0, 0, 0, 0.4);
  animation: danmuSlideUp .2s ease;
}}

.danmu-popup-header {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 15px;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 12px;
}}

.danmu-popup-count {{
  font-size: 12px;
  color: var(--text-secondary);
  font-weight: 400;
}}

.danmu-popup-list {{
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  max-height: 320px;
  overflow-y: auto;
}}

.danmu-popup-item {{
  padding: 8px 16px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.06);
  color: var(--text);
  font-size: 13px;
  cursor: pointer;
  transition: all .2s;
  border: 1px solid rgba(255, 255, 255, 0.08);
}}

.danmu-popup-item:hover {{
  border-color: var(--accent);
}}

.danmu-popup-item.active {{
  background: linear-gradient(135deg, #FFC600, #E2AF6B);
  color: #1a1a1a;
  font-weight: 600;
  border-color: transparent;
}}

/* 弹出面板 */
.danmu-popup-panel {{
  position: fixed;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 420px;
  max-width: 92vw;
  background: #242424;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 16px 16px 0 0;
  z-index: 350;
  padding: 16px;
  box-shadow: 0 -10px 40px rgba(0, 0, 0, 0.4);
  animation: danmuSlideUp .2s ease;
}}

.danmu-popup-close {{
  background: none;
  border: none;
  color: var(--text-secondary);
  font-size: 16px;
  cursor: pointer;
  padding: 4px;
}}

.danmu-popup-hint {{
  font-size: 12px;
  color: var(--text-secondary);
  opacity: .7;
  margin: 0 0 12px 0;
}}

.danmu-danmu-input {{
  width: 100%;
  padding: 10px 14px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.1);
  color: var(--text);
  font-size: 14px;
  outline: none;
  box-sizing: border-box;
}}

.danmu-danmu-count {{
  text-align: right;
  font-size: 11px;
  color: var(--text-secondary);
  margin: 6px 0 12px 0;
}}

.danmu-send-btn {{
  width: 100%;
  padding: 12px;
  border-radius: 10px;
  background: linear-gradient(135deg, #FFC600, #E2AF6B);
  border: none;
  color: #1a1a1a;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}}

/* 跳过设置 */
.danmu-skip-item {{
  margin-bottom: 16px;
  padding-bottom: 14px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}}

.danmu-skip-item:last-child {{
  border-bottom: none;
  margin-bottom: 0;
  padding-bottom: 0;
}}

.danmu-skip-header {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 14px;
  color: var(--text);
  margin-bottom: 10px;
}}

.danmu-skip-duration {{
  font-size: 12px;
  color: var(--text-secondary);
  margin: 0 0 10px 0;
  opacity: .7;
}}

.danmu-slider-range {{
  width: 100%;
  accent-color: #E2AF6B;
}}

.danmu-skip-presets {{
  display: flex;
  gap: 8px;
  margin-top: 10px;
}}

.danmu-skip-preset {{
  padding: 5px 14px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: var(--text);
  font-size: 12px;
  cursor: pointer;
  transition: all .2s;
}}

.danmu-skip-preset.active {{
  background: linear-gradient(135deg, #FFC600, #E2AF6B);
  color: #1a1a1a;
  font-weight: 600;
  border-color: transparent;
}}

/* 开关 */
.danmu-switch {{
  position: relative;
  display: inline-block;
  width: 44px;
  height: 24px;
}}

.danmu-switch input {{
  opacity: 0;
  width: 0;
  height: 0;
}}

.danmu-slider {{
  position: absolute;
  cursor: pointer;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(255, 255, 255, 0.15);
  transition: .4s;
  border-radius: 24px;
}}

.danmu-slider:before {{
  position: absolute;
  content: '';
  height: 18px;
  width: 18px;
  left: 3px;
  bottom: 3px;
  background-color: white;
  transition: .4s;
  border-radius: 50%;
}}

.danmu-switch input:checked + .danmu-slider {{
  background-color: #E2AF6B;
}}

.danmu-switch input:checked + .danmu-slider:before {{
  transform: translateX(20px);
}}

/* 加载/空状态 */
.danmu-loading,
.danmu-empty {{
  grid-column: 1 / -1;
  text-align: center;
  padding: 40px;
  opacity: .6;
}}

.danmu-loading i {{
  font-size: 32px;
  margin-bottom: 16px;
  display: block;
  color: var(--accent);
}}

/* 响应式 */
@media (max-width: 768px) {{
  .danmu-player-container {{
    flex-direction: column;
  }}
  .danmu-player-right {{
    width: 100%;
    border-left: none;
    border-top: 1px solid rgba(255, 255, 255, 0.06);
  }}
  .danmu-sidebar {{
    width: 60px;
  }}
  .danmu-video-grid .video-list {{
    grid-template-columns: repeat(auto-fill, minmax(110px, 1fr));
  }}
}}

/* ===== 视频页面专用样式 ===== */
.video-player-col {{
  flex: 1;
  display: flex;
  flex-direction: column;
}}

.video-player-panel {{
  height: 100%;
  display: flex;
  flex-direction: column;
  padding: 20px;
}}

.video-player-container {{
  aspect-ratio: 16 / 9;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #000;
  border-radius: 12px;
  overflow: hidden;
  min-height: 200px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
}}

.video-info {{
  flex-shrink: 0;
  padding-top: 16px;
}}

/* 视频分类网格 */
#video-category-grid {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  overflow-y: auto;
  padding: 4px 4px 8px 0;
}}

/* 视频分类卡片样式 */
.video-category-card {{
  background: var(--card);
  backdrop-filter: blur(var(--blur)) saturate(var(--sat));
  -webkit-backdrop-filter: blur(var(--blur)) saturate(var(--sat));
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 20px 12px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
}}

.video-category-card::before {{
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: linear-gradient(90deg, var(--accent), var(--accent2));
  opacity: 0;
  transition: opacity 0.3s;
}}

.video-category-card:hover {{
  transform: translateY(-4px);
  box-shadow: 0 12px 32px rgba(199, 146, 234, 0.2);
  border-color: var(--accent);
}}

.video-category-card:hover::before {{
  opacity: 1;
}}

.video-category-icon {{
  width: 56px;
  height: 56px;
  margin: 0 auto 12px auto;
  background: linear-gradient(135deg, var(--accent), var(--accent2));
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: white;
  box-shadow: 0 4px 12px rgba(199, 146, 234, 0.3);
  transition: transform 0.3s;
}}

.video-category-card:hover .video-category-icon {{
  transform: scale(1.1);
}}

.video-category-name {{
  font-size: 0.85rem;
  font-weight: 500;
  color: var(--text);
}}

/* 视频列表项样式 */
.video-item {{
  display: flex;
  align-items: center;
  padding: 12px;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s ease;
  gap: 12px;
  margin-bottom: 6px;
}}

.video-item:hover {{
  background: rgba(255, 255, 255, 0.08);
  transform: translateX(4px);
}}

.video-item.active {{
  background: rgba(199, 146, 234, 0.15);
  border-left: 3px solid var(--accent);
  padding-left: 9px;
}}

.video-item-cover {{
  width: 120px;
  height: 67px;
  border-radius: 8px;
  background: linear-gradient(135deg, var(--accent), var(--accent2));
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 24px;
  color: white;
  position: relative;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}}

.video-item-cover::after {{
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.2);
  opacity: 0;
  transition: opacity 0.2s;
}}

.video-item:hover .video-item-cover::after {{
  opacity: 1;
}}

.video-item-cover i {{
  position: relative;
  z-index: 1;
  transition: transform 0.2s;
}}

.video-item:hover .video-item-cover i {{
  transform: scale(1.2);
}}

.video-item-info {{
  flex: 1;
  min-width: 0;
}}

.video-item-title {{
  font-size: 0.9rem;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-bottom: 6px;
  color: var(--text);
}}

.video-item-desc {{
  font-size: 0.78rem;
  opacity: 0.6;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.4;
}}
ght: 500;
}}

.online-song-item .song-idx {{
  width: 24px;
  text-align: center;
  font-size: .8rem;
  opacity: .5;
  flex-shrink: 0;
}}

.online-song-item.active .song-idx {{
  display: none;
}}

.online-song-item .playing-icon {{
  display: none;
  width: 24px;
  text-align: center;
  color: var(--accent);
  font-size: .8rem;
  flex-shrink: 0;
}}

.online-song-item.active .playing-icon {{
  display: block;
}}

.online-song-item .song-info {{
  flex: 1;
  min-width: 0;
}}

.online-song-item .song-title {{
  font-size: .9rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}

.online-song-item .song-artist {{
  font-size: .75rem;
  opacity: .6;
  margin-top: 2px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}

.online-song-item .song-actions {{
  display: flex;
  gap: 6px;
  opacity: 0;
  transition: opacity .2s;
}}

.online-song-item:hover .song-actions {{
  opacity: 1;
}}

.online-song-item.active .song-actions {{
  opacity: 1;
}}

.song-action-btn {{
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: none;
  background: rgba(255,255,255,.1);
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: .75rem;
  transition: all .2s;
}}

.song-action-btn:hover {{
  background: rgba(255,255,255,.2);
}}


  /* 在线音乐/视频页面精致滚动条 */
  .online-songs-list::-webkit-scrollbar,
  .online-album-grid::-webkit-scrollbar {{
    width: 6px;
  }}
  .online-songs-list::-webkit-scrollbar-track,
  .online-album-grid::-webkit-scrollbar-track {{
    background: rgba(255,255,255,.02);
    border-radius: 3px;
  }}
  .online-songs-list::-webkit-scrollbar-thumb,
  .online-album-grid::-webkit-scrollbar-thumb {{
    background: rgba(255,255,255,.15);
    border-radius: 3px;
  }}
  .online-songs-list::-webkit-scrollbar-thumb:hover,
  .online-album-grid::-webkit-scrollbar-thumb:hover {{
    background: rgba(255,255,255,.25);
  }}
/* ========== 搜索历史/热门搜索 ========== */
.search-history-panel {{
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  margin-top: 8px;
  background: var(--card);
  backdrop-filter: blur(var(--blur));
  -webkit-backdrop-filter: blur(var(--blur));
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 12px;
  z-index: 1000;
  box-shadow: 0 8px 24px rgba(0,0,0,.3);
  max-height: 300px;
  overflow-y: auto;
}}

.search-history-section {{
  margin-bottom: 12px;
}}

.search-history-section:last-child {{
  margin-bottom: 0;
}}

.search-history-header {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}}

.search-history-title {{
  font-size: .8rem;
  font-weight: 500;
  opacity: .7;
  display: flex;
  align-items: center;
  gap: 6px;
}}

.search-clear-btn {{
  background: none;
  border: none;
  color: rgba(255,255,255,.5);
  font-size: .75rem;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
  transition: color .2s;
}}

.search-clear-btn:hover {{
  color: rgba(255,255,255,.8);
}}

.search-history-tags {{
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}}

.search-tag {{
  padding: 4px 12px;
  background: rgba(255,255,255,.08);
  border: 1px solid rgba(255,255,255,.1);
  border-radius: 16px;
  font-size: .8rem;
  cursor: pointer;
  transition: all .2s;
  white-space: nowrap;
}}

.search-tag:hover {{
  background: rgba(168,85,247,.2);
  border-color: var(--accent);
  color: var(--accent);
}}

.search-history-empty {{
  font-size: .8rem;
  opacity: .4;
  padding: 8px 0;
}}

/* ========== 选中状态（双击播放） ========== */
.online-song-item.selected {{
  background: rgba(255,255,255,.06);
}}


/* ========== 标签切换 ========== */
.online-tabs {{
  display: flex;
  border-bottom: 1px solid var(--border);
  margin-bottom: 12px;
}}

.online-tab {{
  flex: 1;
  padding: 10px 0;
  text-align: center;
  cursor: pointer;
  opacity: .6;
  transition: all .2s;
  font-size: .9rem;
  border-bottom: 2px solid transparent;
}}

.online-tab.active {{
  opacity: 1;
  color: var(--accent);
  border-bottom-color: var(--accent);
  font-weight: 500;
}}

.online-tab-content {{
  display: none;
  flex: 1;
  overflow-y: auto;
}}

.online-tab-content.active {{
  display: flex;
  flex-direction: column;
}}

/* ========== 歌词面板 ========== */
.online-lyric-panel {{
  flex: 1;
  overflow-y: auto;
  padding: 20px 10px;
  text-align: center;
  scrollbar-width: thin;
  scrollbar-color: rgba(168,85,247,.3) transparent;
}}

.online-lyric-panel::-webkit-scrollbar {{
  width: 4px;
}}

.online-lyric-panel::-webkit-scrollbar-thumb {{
  background: rgba(168,85,247,.3);
  border-radius: 2px;
}}

.online-lyric-empty {{
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  gap: 8px;
}}

.online-lyric-line {{
  padding: 8px 4px;
  font-size: .85rem;
  opacity: .4;
  line-height: 1.6;
  transition: all .3s;
}}

.online-lyric-line.active {{
  opacity: 1;
  color: var(--accent);
  font-size: .95rem;
  font-weight: 500;
}}



/* ========== 音质选择 ========== */
.quality-selector {{
  position: relative;
}}

.quality-btn {{
  padding: 10px 16px;
  background: rgba(255,255,255,.08);
  border: 1px solid var(--border);
  border-radius: 24px;
  color: #fff;
  font-size: .85rem;
  cursor: pointer;
  transition: all .2s;
  display: flex;
  align-items: center;
  gap: 6px;
  white-space: nowrap;
}}

.quality-btn:hover {{
  background: rgba(255,255,255,.15);
  border-color: var(--accent);
}}

.quality-menu {{
  position: absolute;
  top: 100%;
  right: 0;
  margin-top: 8px;
  background: var(--card);
  backdrop-filter: blur(var(--blur));
  -webkit-backdrop-filter: blur(var(--blur));
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 6px;
  min-width: 140px;
  z-index: 9999;
  display: none;
  box-shadow: 0 8px 24px rgba(0,0,0,.3);
}}

.quality-menu.show {{
  display: block;
}}

.quality-option {{
  padding: 10px 14px;
  border-radius: 8px;
  cursor: pointer;
  transition: background .2s;
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: .85rem;
}}

.quality-option:hover {{
  background: rgba(168,85,247,.15);
  color: var(--accent);
}}



/* 设置页面布局（和在线音乐页一致，确保能滚动） */
#p-settings.on {{
  display: flex !important;
  flex-direction: column !important;
  width: 100%;
  height: 100%;
}}


/* ========== 设置页面精致化 ========== */

  
  /* 横屏两个卡片都占满高度 */
  
  
/* 开发规则卡片 */
.dev-rules-card {{
  overflow: hidden;
}}
.dev-rules-card h2 {{
  padding: 20px 24px 12px 24px;
  margin: 0;
  font-size: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
  border-bottom: 1px solid var(--border);
}}
.dev-rules-card h2 i {{
  color: var(--accent);
}}
.dev-rules-content {{
  padding: 16px 24px 20px 24px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px 24px;
}}
.rule-item {{
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  opacity: 0.9;
}}
.rule-num {{
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--accent), var(--accent2));
  color: white;
  font-size: 11px;
  font-weight: bold;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(199,146,234,0.3);
}}
.rule-text {{
  line-height: 1.4;
}}

/* 竖屏开发规则：单列 */
@media (orientation: portrait) {{
  .dev-rules-content {{
    grid-template-columns: 1fr;
    gap: 8px;
  }}
}}

/* ========== 装饰元素 ========== */
  .sakura-decoration {{
    position: absolute;
    top: -10px;
    right: -20px;
    width: 200px;
    height: 200px;
    pointer-events: none;
    overflow: hidden;
    z-index: 0;
  }}
  
  /* 樱花枝条 */
  .sakura-branch {{
    position: absolute;
    top: 20px;
    right: 10px;
    width: 120px;
    height: 3px;
    background: linear-gradient(90deg, transparent, #8b5a2b, #6b4423);
    border-radius: 2px;
    transform: rotate(-20deg);
    transform-origin: right center;
  }}
  .sakura-branch::before {{
    content: "";
    position: absolute;
    top: -1px;
    left: 30px;
    width: 40px;
    height: 2px;
    background: #6b4423;
    border-radius: 2px;
    transform: rotate(30deg);
    transform-origin: left center;
  }}
  .sakura-branch::after {{
    content: "";
    position: absolute;
    top: 1px;
    left: 60px;
    width: 30px;
    height: 2px;
    background: #6b4423;
    border-radius: 2px;
    transform: rotate(-25deg);
    transform-origin: left center;
  }}
  
  /* 枝上的樱花 */
  .sakura-flower {{
    position: absolute;
    width: 16px;
    height: 16px;
    background: radial-gradient(circle, #ffb7c5 30%, #ff8fab 60%, transparent 70%);
    border-radius: 50%;
    box-shadow: 0 0 8px rgba(255,183,197,0.6);
  }}
  .sakura-flower.f1 {{ top: 12px; right: 80px; transform: rotate(-20deg) scale(1); }}
  .sakura-flower.f2 {{ top: 28px; right: 50px; transform: rotate(-15deg) scale(0.8); }}
  .sakura-flower.f3 {{ top: 8px; right: 35px; transform: rotate(-25deg) scale(0.6); }}
  
  /* 飘落的花瓣 */
  .sakura-petal {{
    position: absolute;
    width: 10px;
    height: 10px;
    background: #ffc0cb;
    border-radius: 0 100% 0 100%;
    opacity: 0.8;
    box-shadow: 0 0 4px rgba(255,192,203,0.5);
  }}
  
  /* 飘落动画 */
  @keyframes sakuraFall {{
    0% {{
      transform: translateY(0) translateX(0) rotate(0deg);
      opacity: 0;
    }}
    10% {{ opacity: 0.9; }}
    90% {{ opacity: 0.7; }}
    100% {{
      transform: translateY(400px) translateX(-80px) rotate(360deg);
      opacity: 0;
    }}
  }}
  
  .sakura-petal.p1 {{
    top: 30px;
    right: 60px;
    animation: sakuraFall 8s ease-in-out infinite;
    animation-delay: 0s;
  }}
  .sakura-petal.p2 {{
    top: 20px;
    right: 90px;
    animation: sakuraFall 10s ease-in-out infinite;
    animation-delay: 2s;
  }}
  .sakura-petal.p3 {{
    top: 40px;
    right: 40px;
    animation: sakuraFall 7s ease-in-out infinite;
    animation-delay: 4s;
  }}
  .sakura-petal.p4 {{
    top: 15px;
    right: 120px;
    animation: sakuraFall 9s ease-in-out infinite;
    animation-delay: 1s;
  }}
  .sakura-petal.p5 {{
    top: 35px;
    right: 75px;
    animation: sakuraFall 11s ease-in-out infinite;
    animation-delay: 3s;
  }}
  
  /* 装饰光晕 */
  .deco-glow {{
    position: absolute;
    border-radius: 50%;
    filter: blur(40px);
    opacity: 0.3;
    pointer-events: none;
    z-index: 0;
  }}
  .deco-glow.glow1 {{
    top: -50px;
    left: -50px;
    width: 200px;
    height: 200px;
    background: var(--accent);
    animation: floatGlow 6s ease-in-out infinite;
  }}
  .deco-glow.glow2 {{
    bottom: 50px;
    right: -30px;
    width: 150px;
    height: 150px;
    background: var(--accent2);
    animation: floatGlow 8s ease-in-out infinite reverse;
  }}
  
  @keyframes floatGlow {{
    0%, 100% {{ transform: translate(0, 0) scale(1); opacity: 0.25; }}
    50% {{ transform: translate(20px, -20px) scale(1.1); opacity: 0.4; }}
  }}
  
  /* 让设置页面容器相对定位，装饰绝对定位 */
  #p-settings > div:first-of-type {{
    position: relative;
    overflow: hidden;
  }}
  
  /* 卡片层级高于装饰 */
  #p-settings .glass {{
    position: relative;
    z-index: 1;
  }}
  
  /* 标题层级高于装饰 */
  #p-settings .page-title,
  #p-settings .page-subtitle {{
    position: relative;
    z-index: 2;
  }}
  
  /* 卡片悬浮效果增强 */
  #p-settings .glass {{
    transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  }}
  #p-settings .glass:hover {{
    transform: translateY(-4px);
    box-shadow: 0 12px 40px rgba(0,0,0,0.2), 0 0 30px rgba(var(--accent-rgb), 0.15);
  }}
  
  /* 设置项hover效果 */
  #p-settings .glass > div:last-child > div {{
    transition: all 0.2s ease;
    padding: 4px 8px;
    border-radius: 8px;
    margin: 0 -8px;
  }}
  #p-settings .glass > div:last-child > div:hover {{
    background: rgba(255,255,255,0.05);
  }}
  
  /* 滑块美化增强 */
  input[type="range"] {{
    transition: all 0.2s ease;
  }}
  input[type="range"]:hover {{
    filter: brightness(1.2);
  }}
  
  /* 颜色选择器hover放大 */
  .color-option {{
    transition: all 0.2s ease;
  }}
  .color-option:hover {{
    transform: scale(1.3);
    box-shadow: 0 0 10px currentColor;
  }}
  
#p-settings .glass {{
    height: 100% !important;
    display: flex !important;
    flex-direction: column !important;
    overflow: hidden !important;
  }}
  
  /* 卡片标题不缩放 */
  #p-settings .glass h2 {{
    flex-shrink: 0 !important;
  }}
  
  /* 卡片内容区域滚动 */
  #p-settings .glass > div:last-child {{
    flex: 1 !important;
    overflow-y: auto !important;
  }}
  
  /* 两个卡片的滚动条都加粗，明显 */
  #p-settings .glass > div::-webkit-scrollbar {{
    width: 12px !important;
  }}
  #p-settings .glass > div::-webkit-scrollbar-track {{
    background: rgba(255,255,255,0.1);
    border-radius: 6px;
    margin: 8px 0;
  }}
  #p-settings .glass > div::-webkit-scrollbar-thumb {{
    background: linear-gradient(180deg, var(--accent), var(--accent2));
    border-radius: 6px;
    transition: all 0.3s;
  }}
  #p-settings .glass > div::-webkit-scrollbar-thumb:hover {{
    background: linear-gradient(180deg, var(--accent2), var(--accent));
    width: 14px;
  }}
  
  /* 横屏两个卡片各占一半 */
  #p-settings .glass {{
    flex: 1 !important;
    min-width: 0;
  }}
  
  /* 设置卡片内容底部padding，确保最后一项不被挡住 */
  #p-settings .glass > div:last-child {{
    padding-bottom: 80px !important;
  }}

/* 精致滚动条 - 右侧小条 */
  #p-settings > div:first-of-type::-webkit-scrollbar, #p-settings .glass > div:last-child {{
    overflow-y: auto !important;
  }}

  #p-settings .glass > div::-webkit-scrollbar {{
    width: 14px;
  }}
  #p-settings > div:first-of-type::-webkit-scrollbar, #p-settings .glass > div::-webkit-scrollbar-track {{
    background: rgba(255,255,255,.03);
    border-radius: 4px;
    margin: 8px 0;
  }}
  #p-settings > div:first-of-type::-webkit-scrollbar, #p-settings .glass > div::-webkit-scrollbar-thumb {{
    background: linear-gradient(180deg, var(--accent), var(--accent2));
    border-radius: 4px;
    transition: all .3s;
  }}
  #p-settings > div:first-of-type::-webkit-scrollbar, #p-settings .glass > div::-webkit-scrollbar-thumb:hover {{
    width: 12px;
    background: linear-gradient(180deg, var(--accent2), var(--accent));
  }}

#p-settings > div:first-of-type:active {{
  cursor: grabbing;
}}
#p-settings > div:first-of-type::-webkit-scrollbar {{
  width: 6px;
}}
#p-settings > div:first-of-type::-webkit-scrollbar-track {{
  background: transparent;
}}
#p-settings > div:first-of-type::-webkit-scrollbar-thumb {{
  background: var(--accent);
  border-radius: 3px;
  opacity: .5;
}}

/* 页面大标题 */
.settings-page-title {{
  text-align: center;
  margin-bottom: 12px;
}}
.settings-page-title h1 {{
  font-size: 1.9rem;
  font-weight: 700;
  margin-bottom: 8px;
  background: linear-gradient(135deg, var(--accent), var(--glow-color));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}}
.settings-page-title p {{
  font-size: 14px;
  opacity: .55;
  margin: 0;
}}

/* -------- 设置页面方形开发守则入口 -------- */
.dev-rules-entry {{
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-top: 16px;
  margin-bottom: 8px;
  position: relative;
  z-index: 10;
}}
.dev-rules-entry-btn {{
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 28px;
  background: linear-gradient(135deg, var(--accent), #a855f7);
  color: #fff;
  border: none;
  border-radius: 12px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  box-shadow: 0 4px 16px rgba(199, 146, 234, 0.4);
  transition: all 0.3s ease;
}}
.dev-rules-entry-btn:hover {{
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(199, 146, 234, 0.6);
}}
.dev-rules-entry-btn:active {{
  transform: translateY(0);
}}
.dev-rules-entry-btn i {{
  font-size: 18px;
}}
.dev-rules-entry-arrow {{
  margin-top: 6px;
  font-size: 20px;
  color: var(--accent);
  animation: bounceDown 1.5s ease-in-out infinite;
  opacity: 0.8;
}}
@keyframes bounceDown {{
  0%, 100% {{ transform: translateY(0); }}
  50% {{ transform: translateY(6px); }}
}}

/* 卡片优化 */
#p-settings .glass {{
  border-radius: 18px !important;
  padding: 26px !important;
  position: relative;
  overflow: hidden;
  transition: all .35s cubic-bezier(.4,0,.2,1);
  border: 1px solid var(--border);
}}
#p-settings .glass::before {{
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: linear-gradient(90deg, transparent, var(--accent), var(--glow-color), var(--accent), transparent);
  opacity: .7;
}}
#p-settings .glass:hover {{
  transform: translateY(-3px);
  box-shadow: 0 12px 40px rgba(0,0,0,.25), 0 0 60px rgba(0,0,0,.05);
  border-color: rgba(255,255,255,.15);
}}

/* 卡片标题优化 */
#p-settings h2 {{
  font-size: 1.15rem !important;
  font-weight: 600 !important;
  margin-bottom: 22px !important;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  gap: 12px;
  letter-spacing: .3px;
}}
#p-settings h2 i {{
  font-size: 1.25rem;
  color: var(--accent);
  width: 28px;
  height: 28px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: rgba(255,255,255,.05);
  border-radius: 8px;
}}

/* 设置项间距 */
#p-settings .glass > div:last-child {{
  gap: 18px !important;
}}

/* 标签优化 */
#p-settings label {{
  font-size: 13.5px;
  font-weight: 500;
  margin-bottom: 8px;
  display: block;
  opacity: .85;
  letter-spacing: .2px;
}}

/* 输入框优化 */
#p-settings .ginput {{
  border-radius: 12px !important;
  padding: 11px 16px !important;
  transition: all .3s ease;
  border: 1px solid var(--border);
  background: var(--input);
  font-size: 14px;
}}
#p-settings .ginput:focus {{
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(255,255,255,.05), 0 0 20px rgba(0,0,0,.1);
  background: var(--card);
  transform: translateY(-1px);
}}

/* 按钮优化 */
#p-settings .gbtn {{
  border-radius: 12px !important;
  padding: 10px 18px !important;
  font-weight: 500;
  transition: all .3s cubic-bezier(.4,0,.2,1);
  font-size: 14px;
}}
#p-settings .gbtn:hover {{
  transform: translateY(-2px);
  border-color: var(--accent);
  box-shadow: 0 6px 20px rgba(0,0,0,.2);
  background: rgba(255,255,255,.08);
}}
#p-settings .gbtn:active {{
  transform: translateY(0);
}}

/* 主按钮（保存） */
#p-settings #savekeys {{
  background: linear-gradient(135deg, var(--accent), var(--glow-color)) !important;
  color: white !important;
  border: none !important;
  font-weight: 600;
  justify-content: center;
  margin-top: 6px;
  padding: 13px !important;
  border-radius: 14px !important;
  box-shadow: 0 6px 24px rgba(0,0,0,.25);
  font-size: 15px;
  letter-spacing: .5px;
}}
#p-settings #savekeys:hover {{
  transform: translateY(-3px);
  box-shadow: 0 10px 30px rgba(0,0,0,.3);
  filter: brightness(1.1);
}}
#p-settings #savekeys:active {{
  transform: translateY(-1px);
}}

/* 颜色选择按钮优化 */
#p-settings .theme-btn,
#p-settings .text-color-btn {{
  width: 28px !important;
  height: 28px !important;
  transition: all .3s cubic-bezier(.4,0,.2,1);
  position: relative;
}}
#p-settings .theme-btn:hover,
#p-settings .text-color-btn:hover {{
  transform: scale(1.2);
  box-shadow: 0 4px 12px rgba(0,0,0,.3);
  z-index: 2;
}}

/* 行内设置项对齐 */
#p-settings .glass > div:last-child > div[style*="justify-content:space-between"] {{
  padding: 10px 0;
  border-bottom: 1px solid rgba(255,255,255,.03);
}}
#p-settings .glass > div:last-child > div[style*="justify-content:space-between"]:last-child {{
  border-bottom: none;
}}


/* ========== 设置页面响应式布局 ========== */
/* 装饰元素绝对定位，脱离grid流，不参与单元格布局 */
#p-settings .settings-page-title {{
  position: relative;
}}
#p-settings .sakura-decoration,
#p-settings .deco-glow {{
  position: absolute !important;
  pointer-events: none;
}}

/* -------- 宽大屏横屏（855dp加宽设备，>=860px，两栏并排） -------- */
/* 【V3.1.9】已移除失效的横屏设置页规则（DOM 里没有外层容器，交由 .on 栅格统一接管） */

/* -------- 窄横屏（普通手机/小平板，<=859px，降级两栏） -------- */
/* 【V3.1.9】已移除失效的横屏设置页规则（DOM 里没有外层容器，交由 .on 栅格统一接管） */

/* -------- 竖屏：全部设备维持原有逻辑，完全不动 -------- */
@media (orientation: portrait) {{
  #p-settings > div:first-of-type {{
    display: flex !important;
    flex-direction: column !important;
    gap: 24px !important;
  }}
  #p-settings .api-card,
  #p-settings .ui-card {{
    display: block !important;
    height: auto !important;
    padding: 24px !important;
    overflow: visible !important;
  }}
  #p-settings .api-card h2,
  #p-settings .ui-card h2 {{
    flex-shrink: 1 !important;
    padding: 0 !important;
    margin: 0 0 16px 0 !important;
  }}
  #p-settings .api-card > div:last-child,
  #p-settings .ui-card > div:last-child {{
    flex: none !important;
    overflow: visible !important;
    padding: 0 !important;
  }}
}}

/* -------- 开发守则折叠样式 -------- */
.dev-rules-card {{
  max-width: 320px !important;
  max-height: 480px !important;
}}
.dev-rules-card .dev-rules-toggle {{
  cursor: pointer;
  user-select: none;
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0 !important;
  padding-bottom: 0 !important;
}}
.dev-rules-card:not(.collapsed) .dev-rules-toggle {{
  margin-bottom: 16px !important;
}}
.dev-rules-card .dev-rules-arrow {{
  font-size: 14px;
  opacity: 0.7;
  transition: transform 0.3s ease;
}}
.dev-rules-card.collapsed .dev-rules-arrow {{
  transform: rotate(-90deg);
}}
.dev-rules-card.collapsed .dev-rules-content {{
  display: none;
}}
/* 折叠时同步压缩外层，消除空白占位 */
.dev-rules-card.collapsed {{
  max-height: 70px !important;
  padding-bottom: 0 !important;
  overflow: hidden !important;
}}
.dev-rules-card {{
  transition: max-height 0.3s ease, padding 0.3s ease;
}}


/* API密钥配置卡片加宽 */
#p-settings .glass.api-card {{
  min-width: 450px !important;
}}

/* 视频源卡片样式 */
#p-settings .glass.video-source-card {{
  min-width: 450px !important;
}}

.video-source-item {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  background: rgba(255,255,255,0.05);
  border-radius: 8px;
  border: 1px solid var(--border);
}}

.video-source-item .source-info {{
  flex: 1;
  min-width: 0;
}}

.video-source-item .source-name {{
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 4px;
}}

.video-source-item .source-url {{
  font-size: 11px;
  opacity: 0.6;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}

.video-source-item .source-status {{
  margin-left: 12px;
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 4px;
}}

.video-source-item .source-status.online {{
  background: rgba(82, 196, 26, 0.2);
  color: #52c41a;
}}

.video-source-item .source-status.offline {{
  background: rgba(255, 77, 79, 0.2);
  color: #ff4d4f;
}}

.video-source-item .source-status.testing {{
  background: rgba(250, 173, 20, 0.2);
  color: #faad14;
}}

.video-source-item input[type="checkbox"] {{
  margin-left: 12px;
  width: 18px;
  height: 18px;
  cursor: pointer;
}}

/* -------- 开发守则侧边面板 -------- */
.dev-rules-panel {{
  position: fixed;
  top: 0;
  right: -400px;
  width: 380px;
  max-width: 90vw;
  height: 100%;
  background: var(--card);
  backdrop-filter: blur(var(--blur));
  -webkit-backdrop-filter: blur(var(--blur));
  border-left: 1px solid var(--border);
  z-index: 1500;
  transition: right 0.35s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  flex-direction: column;
  box-shadow: -4px 0 30px rgba(0, 0, 0, 0.3);
}}
.dev-rules-panel.open {{
  right: 0;
}}
.dev-rules-panel-header {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}}
.dev-rules-panel-header h2 {{
  margin: 0;
  font-size: 18px;
  display: flex;
  align-items: center;
  gap: 10px;
}}
.dev-rules-panel-header h2 i {{
  color: var(--accent);
}}
.dev-rules-panel-close {{
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: transparent;
  border: none;
  color: var(--text);
  font-size: 18px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
  opacity: 0.7;
}}
.dev-rules-panel-close:hover {{
  background: rgba(255, 255, 255, 0.1);
  opacity: 1;
}}
.dev-rules-panel-content {{
  flex: 1;
  overflow-y: auto;
  padding: 20px 24px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}}
.dev-rules-panel-content .rule-item {{
  display: flex;
  gap: 12px;
  padding: 12px;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 10px;
  border: 1px solid rgba(255, 255, 255, 0.05);
  transition: all 0.2s;
}}
.dev-rules-panel-content .rule-item:hover {{
  background: rgba(199, 146, 234, 0.08);
  border-color: rgba(199, 146, 234, 0.2);
  transform: translateX(4px);
}}
.dev-rules-panel-content .rule-num {{
  flex-shrink: 0;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--accent), #a855f7);
  color: #fff;
  font-size: 13px;
  font-weight: bold;
  display: flex;
  align-items: center;
  justify-content: center;
}}
.dev-rules-panel-content .rule-text {{
  font-size: 14px;
  line-height: 1.6;
  color: var(--text);
  opacity: 0.9;
}}
.dev-rules-panel-footer {{
  padding: 16px 24px;
  border-top: 1px solid var(--border);
  text-align: center;
  font-size: 12px;
  opacity: 0.5;
  flex-shrink: 0;
}}

/* 开发守则遮罩 */
.dev-rules-overlay {{
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(0, 0, 0, 0.5);
  z-index: 1400;
  opacity: 0;
  visibility: hidden;
  transition: all 0.3s ease;
}}
.dev-rules-overlay.show {{
  opacity: 1;
  visibility: visible;
}}

/* 手机端适配 */
@media (max-width: 768px) {{
  .dev-rules-panel {{
    width: 100%;
    max-width: 100%;
    right: -100%;
  }}
}}
/* ===== V3.1.9 卡片 / 设置页 视觉优化 ===== */
.glass{{transition:border-color .25s ease, box-shadow .25s ease;}}
.glass:hover{{border-color:rgba(226,175,107,.30);}}
.page .glass:hover{{box-shadow:0 12px 30px rgba(0,0,0,.28);}}

/* 功能页卡片统一微交互 */
.fav-card,.live-card,.history-item,.download-item,.cache-item,.video-card{{transition:transform .2s ease, box-shadow .2s ease, border-color .2s ease;}}
.fav-card:hover,.live-card:hover,.history-item:hover,.download-item:hover,.cache-item:hover,.video-card:hover{{transform:translateY(-2px);box-shadow:0 10px 24px rgba(0,0,0,.25);}}

/* 主导航轻微反馈 */
.tab{{transition:color .2s ease, background .2s ease;}}
.tab:hover{{color:var(--accent);}}

/* 设置页：卡片不再撑满整屏，统一头部与内边距 */
#p-settings{{padding:16px 16px 96px 16px!important;gap:14px!important;}}
#p-settings .glass{{height:auto!important;flex:0 0 auto!important;border-radius:18px!important;border:1px solid rgba(255,255,255,.10)!important;background:linear-gradient(180deg,rgba(255,255,255,.075),rgba(255,255,255,.032))!important;box-shadow:0 10px 28px rgba(0,0,0,.22)!important;}}
#p-settings .glass>h2{{padding:14px 18px!important;margin:0!important;font-size:15px!important;font-weight:700!important;display:flex!important;align-items:center!important;gap:8px!important;border-bottom:1px solid rgba(255,255,255,.08)!important;background:linear-gradient(90deg,rgba(226,175,107,.16),rgba(226,175,107,0))!important;flex-shrink:0!important;}}
#p-settings .glass>h2 i{{color:var(--accent);}}
#p-settings .glass>div:last-child{{flex:0 0 auto!important;overflow:visible!important;padding:16px 18px 18px 18px!important;}}
#p-settings label{{display:block;font-size:12px;font-weight:600;opacity:.72;margin-bottom:6px;letter-spacing:.2px;}}
#p-settings .ginput{{border-radius:10px;background:rgba(255,255,255,.055);}}
#p-settings .ginput:focus{{background:rgba(255,255,255,.085);}}
#p-settings .settings-page-title h1{{font-size:1.6rem;letter-spacing:.5px;}}
#p-settings .settings-page-title p{{font-size:13px;opacity:.5;}}

/* ===== V3.1.9 版本管理中心：竖屏收紧 / 横屏右侧窄长条 ===== */
#p-settings .vc-banner{{padding:14px 16px!important;}}
#p-settings .vc-title{{font-size:15px!important;}}
#p-settings .vc-badge{{padding:6px 10px!important;margin-top:6px!important;}}
#p-settings .vc-badge span{{font-size:12px!important;}}
#p-settings .glass>.vc-body{{padding:12px!important;gap:10px!important;}}
#p-settings .vc-latest{{padding:10px 12px!important;}}
#p-settings .vc-item{{padding:9px 10px!important;gap:8px!important;}}
#p-settings .vc-dl{{padding:5px 10px!important;font-size:11px!important;}}
#p-settings .version-update-btn{{padding:10px!important;font-size:12px!important;}}

/* 【V3.1.9】版本卡已改为悬浮气泡，横屏栅格移除 */

/* ===== V3.1.9 版本中心：右下角小卡片按钮 + 气泡 ===== */
#fxl-vc-fab{{position:fixed;right:14px;bottom:calc(92px + env(safe-area-inset-bottom,0px));z-index:9000;width:52px;height:52px;border-radius:16px;border:1px solid rgba(255,255,255,.18);background:linear-gradient(135deg,#667eea,#764ba2);color:#fff;font-size:19px;display:none;align-items:center;justify-content:center;cursor:pointer;box-shadow:0 10px 24px rgba(0,0,0,.35);transition:transform .18s ease,box-shadow .18s ease,background .18s ease;}}
#fxl-vc-fab:hover{{transform:translateY(-2px);box-shadow:0 14px 30px rgba(0,0,0,.42);}}
#fxl-vc-fab:active{{transform:scale(.95);}}
#fxl-vc-fab.on{{background:linear-gradient(135deg,#4c3a8f,#764ba2);}}
#fxl-vc-bubble{{position:fixed;right:14px;bottom:calc(156px + env(safe-area-inset-bottom,0px));z-index:9001;width:min(330px,calc(100vw - 28px));max-height:min(62vh,520px);display:flex;flex-direction:column;border-radius:18px;overflow:hidden;background:rgba(26,26,30,.94);backdrop-filter:blur(18px) saturate(160%);-webkit-backdrop-filter:blur(18px) saturate(160%);border:1px solid rgba(255,255,255,.12);box-shadow:0 18px 50px rgba(0,0,0,.5);transform:translateY(14px) scale(.96);opacity:0;pointer-events:none;transition:transform .24s cubic-bezier(.22,1,.36,1),opacity .18s ease;}}
#fxl-vc-bubble.on{{transform:none;opacity:1;pointer-events:auto;}}
.fxl-vc-bubble-head{{display:flex;align-items:center;gap:8px;padding:11px 12px;border-bottom:1px solid rgba(255,255,255,.08);font-size:13px;font-weight:700;color:#fff;flex-shrink:0;background:linear-gradient(90deg,rgba(102,126,234,.28),rgba(118,75,162,.10));}}
.fxl-vc-bubble-ver{{margin-left:auto;font-size:11px;font-weight:600;padding:2px 8px;border-radius:999px;background:rgba(255,255,255,.14);color:#e8e8f0;}}
.fxl-vc-bubble-close{{background:transparent;border:none;color:#cfcfd6;font-size:14px;cursor:pointer;padding:2px 4px;line-height:1;}}
.fxl-vc-bubble-body{{flex:1;overflow-y:auto;overscroll-behavior:contain;}}
#fxl-vc-bubble .version-card{{background:transparent!important;border:none!important;box-shadow:none!important;border-radius:0!important;height:auto!important;overflow:visible!important;}}
#fxl-vc-bubble .vc-banner{{display:none!important;}}
#fxl-vc-bubble .glass>.vc-body{{padding:12px!important;gap:10px!important;overflow:visible!important;}}
#fxl-vc-bubble .vc-item{{padding:8px 10px!important;}}
#fxl-vc-bubble .vc-dl{{padding:4px 9px!important;font-size:11px!important;}}
#fxl-vc-bubble .version-update-btn{{padding:9px!important;font-size:12px!important;}}
#fxl-vc-bubble .vc-latest{{padding:10px 12px!important;}}
@media (orientation: landscape){{
  #fxl-vc-fab{{bottom:calc(80px + env(safe-area-inset-bottom,0px));width:46px;height:46px;border-radius:14px;font-size:17px;}}
  #fxl-vc-bubble{{bottom:calc(138px + env(safe-area-inset-bottom,0px));width:min(300px,42vw);max-height:min(70vh,460px);}}
}}

</style></head><body class="dark">
<div class="tabs">
<div class="tab on" data-p="music"><i class="fa-solid fa-music"></i>音乐</div>
<div class="tab" data-p="play"><i class="fa-solid fa-expand"></i>播放</div>
<div class="tab" data-p="online"><i class="fa-solid fa-cloud"></i>在线音乐</div>
<div class="tab" data-p="video"><i class="fa-solid fa-film"></i>视频</div>
<div class="tab" data-p="online-video"><i class="fa-solid fa-clapperboard"></i>在线影视</div>
<div class="tab" data-p="browser"><i class="fa-solid fa-globe"></i>浏览器</div>
<div class="tab" data-p="harness"><i class="fa-solid fa-plug"></i>Harness</div>
<div class="tab" data-p="deploy"><i class="fa-solid fa-rocket"></i>一键部署</div>
<div class="tab" data-p="ai"><i class="fa-solid fa-robot"></i>AI助手</div>
<div class="tab" data-p="code"><i class="fa-solid fa-code"></i>代码</div>
<div class="tab" data-p="voicelib"><i class="fa-solid fa-microphone-lines"></i>人声字库</div>
<div class="tab" data-p="settings"><i class="fa-solid fa-gear"></i>设置</div>
</div>

<div class="page on" id="p-music"><div class="row">
<div class="col">
<div class="glass" style="padding:20px;display:flex;flex-direction:column;align-items:center;gap:12px">
<div class="cover" id="cover"><i class="fa-solid fa-music"></i></div>
<div style="font-size:1.1rem;font-weight:600" id="mtitle">枫溪铃 V3.1.9</div>
<div style="color:var(--accent)" id="martist">个性定制版 第一代</div>
<div class="lyric" id="lyric"><div id="ltext">—— 选择音乐播放 ——</div></div>
<div class="prog" id="pbar"><div class="pfill" id="pfill"></div><div class="pthumb" id="pthumb"></div></div>
<div style="display:flex;justify-content:space-between;width:100%;font-size:12px"><span id="ctime">00:00</span><span id="ttime">00:00</span></div>
<div class="main-controls" style="display:flex;gap:12px;align-items:center">
<button class="gbtn" id="shuffle"><i class="fa-solid fa-shuffle"></i></button>
<button class="gbtn" id="prev"><i class="fa-solid fa-backward"></i></button>
<button class="cbtn" id="play"><i class="fa-solid fa-play" id="picon"></i></button>
<button class="gbtn" id="next"><i class="fa-solid fa-forward"></i></button>
<button class="gbtn" id="loop"><i class="fa-solid fa-repeat"></i></button>
</div>
<div style="display:flex;gap:6px;flex-wrap:wrap;justify-content:center">
<button class="gbtn" id="single"><i class="fa-solid fa-retweet"></i>单曲</button>
<button class="gbtn" id="fav"><i class="fa-regular fa-heart" id="favi"></i>收藏</button>
<div style="position:relative;display:inline-block">
  <button class="gbtn" id="albumMenuBtn" title="专辑菜单">
    <i class="fa-solid fa-compact-disc"></i> 专辑 <i class="fa-solid fa-caret-down" style="font-size:10px;margin-left:2px"></i>
  </button>
  <div id="albumDropdown" style="display:none;position:absolute;bottom:100%;left:0;margin-bottom:4px;background:var(--card);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);border:1px solid var(--border);border-radius:10px;min-width:140px;box-shadow:0 4px 20px rgba(0,0,0,.3);z-index:100;padding:4px">
    <div style="padding:8px 12px;cursor:pointer;font-size:13px;border-radius:6px;transition:background .2s" onmouseover="this.style.background='rgba(199,146,234,.2)'" onmouseout="this.style.background=''" onclick="if(S.ci<0){{alert('请先播放歌曲');return}};addToPlaylist(S.ci);document.getElementById('albumDropdown').style.display='none'">
      <i class="fa-solid fa-plus" style="width:16px;display:inline-block;color:var(--accent)"></i> 添加到专辑
    </div>
    <div style="padding:8px 12px;cursor:pointer;font-size:13px;border-radius:6px;transition:background .2s" onmouseover="this.style.background='rgba(199,146,234,.2)'" onmouseout="this.style.background=''" onclick="var n=prompt('专辑名称：');if(n){{S.pl.push({{name:n,songs:[]}});sv('pl',S.pl);upl()}};document.getElementById('albumDropdown').style.display='none'">
      <i class="fa-solid fa-folder-plus" style="width:16px;display:inline-block;color:var(--accent)"></i> 新建专辑
    </div>
    <div style="padding:8px 12px;cursor:pointer;font-size:13px;border-radius:6px;transition:background .2s" onmouseover="this.style.background='rgba(199,146,234,.2)'" onmouseout="this.style.background=''" onclick="aiSortAlbums();document.getElementById('albumDropdown').style.display='none'">
      <i class="fa-solid fa-wand-magic-sparkles" style="width:16px;display:inline-block;color:var(--accent)"></i> AI智能整理
    </div>
    <div style="padding:8px 12px;cursor:pointer;font-size:13px;border-radius:6px;transition:all .2s;color:#ff6b6b" onmouseover="this.style.background='rgba(255,107,107,.15)'" onmouseout="this.style.background=''" onclick="if(confirm('确定要删除所有专辑吗？此操作不可撤销！')){{S.pl=[];sv('pl',S.pl);upl()}};document.getElementById('albumDropdown').style.display='none'">
      <i class="fa-solid fa-trash-can" style="width:16px;display:inline-block;color:#ff6b6b"></i> 删除所有专辑
    </div>
  </div>
</div>
<button class="gbtn" id="focusBtn" onclick="toggleFocusMode()"><i class="fa-solid fa-expand"></i> 专注</button>
<button class="gbtn" onclick="switchToPlayPage()"><i class="fa-solid fa-expand"></i> 播放页</button>
    <button class="gbtn" id="lrcfull">全屏歌词</button>
<button class="gbtn" id="speed"><span id="spd">1.0x</span></button>
<button class="gbtn" id="locBtn" onclick="scrollToCurrent()"><i class="fa-solid fa-location-crosshairs"></i> 定位</button>
</div>
<div style="display:flex;align-items:center;gap:8px;width:100%;margin-top:8px">
<i class="fa-solid fa-volume-low"></i><input type="range" min="0" max="100" value="80" style="flex:1" id="vol"><i class="fa-solid fa-volume-high"></i>
</div>
</div>
<div class="glass" style="position:relative;padding:12px 16px;flex:1;overflow-y:auto;display:flex;flex-direction:column">
<div id="playlist-title" style="display:none;align-items:center;justify-content:space-between;margin-bottom:10px">
<span style="font-size:13px;font-weight:bold"><i class="fa-solid fa-folder" style="color:var(--accent)"></i> <span id="current-pl-name"></span></span>
<button class="gbtn" style="font-size:11px;padding:4px 8px" onclick="exitPlaylist()"><i class="fa-solid fa-arrow-left"></i> 返回全部</button>
</div>
<div class="playlist-tabs" id="main-tabs">
<div class="playlist-tab active" data-tab="all" onclick="switchPlaylistTab('all')"><i class="fa-solid fa-music"></i> 全部 <span class="tab-count" id="all-count">{len(music_list)}</span></div>
<div class="playlist-tab" data-tab="fav" onclick="switchPlaylistTab('fav')"><i class="fa-solid fa-heart"></i> 收藏 <span class="tab-count" id="fav-count">0</span></div>
<div class="playlist-tab" data-tab="online" onclick="switchPlaylistTab('online')"><i class="fa-solid fa-cloud"></i> 在线</div>
</div>
<div style="display:flex;gap:8px;margin-bottom:12px"><input class="ginput" style="flex:1" id="search" placeholder="搜索歌曲..."><select class="ginput" id="sort"><option>默认</option><option>名称</option><option>最近</option></select></div>
<div style="font-size:12px;opacity:.7;margin-bottom:8px">共 <span id="mcount">{len(music_list)}</span> 首</div>


<div id="mlist">

</div><div style="position:sticky;padding-top:10px;bottom:16px;display:flex;justify-content:flex-end;z-index:100">


<div style="display:flex;justify-content:flex-end;padding-top:10px;position:sticky;bottom:16px;z-index:10">
  <button onclick="scrollToCurrent()" style="width:42px;height:42px;border-radius:50%;background:linear-gradient(135deg,var(--accent),#a855f7);color:#fff;border:none;cursor:pointer;box-shadow:0 4px 20px rgba(199,146,234,.6);display:flex;align-items:center;justify-content:center;font-size:18px;transition:all .2s" onmouseover="this.style.transform='scale(1.15)';this.style.boxShadow='0 6px 24px rgba(199,146,234,.8)'" onmouseout="this.style.transform='scale(1)';this.style.boxShadow='0 4px 20px rgba(199,146,234,.6)'" title="定位到当前播放歌曲">
    <i class="fa-solid fa-location-crosshairs"></i>
  </button>
</div>
</div>






</div>
</div>
<div class="side">
<div class="glass" style="padding:16px"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px"><b><i class="fa-solid fa-clock"></i> 历史</b><button style="font-size:12px;opacity:.7" id="clrhist">清空</button></div><div id="hist" style="max-height:200px;overflow-y:auto;font-size:13px"></div></div>
<div class="glass" style="padding:16px">
<div class="playlist-panel-header">
<span class="playlist-panel-title"><i class="fa-solid fa-compact-disc"></i> 专辑 <span class="playlist-count" id="pl-count">0</span></span><button class="gbtn" id="aisortalb" style="font-size:11px;padding:4px 8px" title="AI智能整理">✨ AI整理</button>
<button class="new-playlist-btn" id="newpl"><i class="fa-solid fa-plus"></i> 新建专辑</button>
</div>
<div style="margin-bottom:10px">
    <input type="text" id="plsearch" placeholder="🔍 搜索专辑..." oninput="upl()" style="width:100%;padding:8px 12px;background:var(--input);border:1px solid var(--border);border-radius:8px;color:var(--text);font-size:13px;outline:none;transition:border-color .2s" onfocus="this.style.borderColor='var(--accent)'" onblur="this.style.borderColor='var(--border)'">
  </div>
<div id="pllist" style="max-height:200px;overflow-y:auto"></div>
</div>
<div class="glass" style="padding:16px"><b style="margin-bottom:8px;display:block"><i class="fa-solid fa-sliders"></i> 均衡器</b><div style="display:flex;flex-wrap:wrap;gap:4px;margin-bottom:8px" id="eqp"></div><div id="eqs"></div>
      <div style="margin-top:12px;padding-top:12px;border-top:1px solid var(--border);display:flex;align-items:center;gap:8px">
        <i class="fa-regular fa-clock" style="color:var(--accent);font-size:14px"></i>
        <span style="font-size:13px;flex:1;opacity:.8">定时关闭</span>
        <button class="gbtn" id="sleep" style="padding:4px 10px;font-size:12px">关闭</button>
      </div>
    </div>
</div>
</div></div>


<div class="page" id="p-play" style="position:relative;display:flex;height:calc(100vh - 50px);width:100%;">
<button onclick="scrollToCurrentPlay()" style="position:absolute;bottom:80px;right:20px;width:36px;height:36px;border-radius:50%;background:rgba(255,255,255,.1);color:var(--text);border:1px solid var(--border);cursor:pointer;backdrop-filter:blur(10px);display:flex;align-items:center;justify-content:center;font-size:16px;z-index:10;transition:all .2s" onmouseover="this.style.background='rgba(199,146,234,.3)';this.style.borderColor='var(--accent)'" onmouseout="this.style.background='rgba(255,255,255,.1)';this.style.borderColor='var(--border)'" title="定位到当前歌曲">
  <i class="fa-solid fa-location-crosshairs"></i>
</button>

  <div class="row" style="height:calc(100vh - 80px);gap:20px;">
    <div class="col" style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:20px;">
      <div class="glass" style="width:100%;padding:40px;display:flex;flex-direction:column;align-items:center;gap:20px;flex:1;">
        <div class="cover" id="play-cover" style="width:280px;height:280px;font-size:80px;border-radius:24px;"><i class="fa-solid fa-music"></i></div>
        <div style="text-align:center;">
          <div style="font-size:1.8rem;font-weight:700;margin-bottom:8px;" id="play-title">枫溪铃音乐播放器</div>
          <div style="font-size:1.1rem;color:var(--accent);" id="play-artist">选择一首歌曲开始播放</div>
        </div>
        <div class="lyric" id="play-lyric" style="width:100%;max-width:500px;height:120px;font-size:15px;line-height:2;">
          <div id="play-ltext">—— 暂无歌词 ——</div>
        </div>
        <div style="width:100%;max-width:600px;">
          <div class="prog" id="play-pbar" style="height:8px;">
            <div class="pfill" id="play-pfill" style="width:0%;"></div>
            <div class="pthumb" id="play-pthumb" style="left:0%;"></div>
          </div>
          <div style="display:flex;justify-content:space-between;margin-top:8px;font-size:12px;opacity:.7;">
            <span id="play-curtime">00:00</span>
            <span id="play-tottime">00:00</span>
          </div>
        </div>
        <div style="display:flex;align-items:center;gap:20px;">
          <button class="cbtn" onclick="pp()" style="width:48px;height:48px;font-size:16px;">
            <i class="fa-solid fa-backward-step"></i>
          </button>
          <button class="cbtn" onclick="tp()" style="width:64px;height:64px;font-size:24px;">
            <i class="fa-solid fa-play" id="play-picon"></i>
          </button>
          <button class="cbtn" onclick="pn()" style="width:48px;height:48px;font-size:16px;">
            <i class="fa-solid fa-forward-step"></i>
          </button>
        </div>
      </div>
      
      <!-- 视频标题栏 -->
      
    </div>
    <div class="col" style="width:380px;">
      <div class="glass" style="height:100%;padding:16px;display:flex;flex-direction:column;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
          <div style="font-weight:600;display:flex;align-items:center;gap:8px;">
            <i class="fa-solid fa-list-music"></i> 播放列表
          </div>
          <button class="gbtn" onclick="exitPlayPage()" style="font-size:12px;padding:4px 10px;"><i class="fa-solid fa-arrow-left"></i> 返回</button>
        </div>
        <div style="display:flex;gap:8px;margin-bottom:12px;">
          <input class="ginput" id="play-search" placeholder="搜索歌曲..." style="flex:1;" oninput="updatePlayList()">
        </div>
        <div id="play-list" style="flex:1;overflow-y:auto;"></div>
      </div>
    </div>
  </div>
</div>


<div class="page" id="p-online">
  <!-- 顶部搜索栏 -->
  <div class="online-top-bar">
    <div class="online-search-wrapper">
      <div class="online-search-box">
        <i class="fa-solid fa-magnifying-glass online-search-icon"></i>
        <input type="text" id="online-search-input" class="online-search-input" placeholder="搜索歌曲、歌手、专辑..." onfocus="showSearchHistoryPanel()" onblur="setTimeout(hideSearchHistoryPanel, 200)" onkeydown="if(event.key==='Enter')searchOnlineMusic2()">
        <!-- 搜索历史/热门搜索面板 -->
        <div class="search-history-panel" id="search-history-panel" style="display:none">
          <div class="search-history-section">
            <div class="search-history-header">
              <span class="search-history-title"><i class="fa-solid fa-clock-rotate-left"></i> 搜索历史</span>
              <button class="search-clear-btn" onclick="clearSearchHistory()"><i class="fa-solid fa-trash-can"></i> 清空</button>
            </div>
            <div class="search-history-tags" id="search-history-tags"></div>
          </div>
          <div class="search-history-section">
            <div class="search-history-header">
              <span class="search-history-title"><i class="fa-solid fa-fire" style="color:#ff6b6b"></i> 热门搜索</span>
            </div>
            <div class="search-history-tags" id="search-hot-tags"></div>
          </div>
        </div>
      </div>
      <button class="online-search-btn" onclick="searchOnlineMusic2()">搜索</button>
      <button class="online-ai-btn" onclick="aiRecommendSongs2()">
        <i class="fa-solid fa-wand-magic-sparkles"></i> AI推荐
      </button>
      <div class="quality-selector">
        <button class="quality-btn" onclick="toggleQualityMenu()">
          <i class="fa-solid fa-signal"></i>
          <span id="current-quality">标准</span>
          <i class="fa-solid fa-chevron-down" style="font-size:.7rem;margin-left:4px"></i>
        </button>
        <div class="quality-menu" id="quality-menu">
          <div class="quality-option" onclick="setQuality('standard', '标准')">
            <span>标准音质</span>
            <span style="opacity:.5;font-size:.75rem">128k</span>
          </div>
          <div class="quality-option" onclick="setQuality('higher', '较高')">
            <span>较高音质</span>
            <span style="opacity:.5;font-size:.75rem">192k</span>
          </div>
          <div class="quality-option" onclick="setQuality('highest', '极高')">
            <span>极高音质</span>
            <span style="opacity:.5;font-size:.75rem">320k</span>
          </div>
        </div>
      </div>
    </div>
  </div>
  
  <!-- 主内容区 -->
  <div class="online-main">
    <!-- 左侧歌曲列表 -->
    <div class="online-songs-col">
      <div class="glass online-songs-panel">
        <div class="online-panel-header">
          <span class="online-panel-title">
            <i class="fa-solid fa-music" style="color:var(--accent)"></i>
            <span id="online-songs-title">推荐歌曲</span>
          </span>
          <span style="font-size:12px;opacity:.6">共 <span id="online-songs-count">0</span> 首</span>
        </div>
        <div id="online-songs-list" class="online-songs-list">
          <div class="online-empty">
            <i class="fa-solid fa-cloud" style="font-size:64px;margin-bottom:16px;opacity:.4"></i>
            <p style="opacity:.6">点击「AI推荐」或搜索歌曲</p>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 右侧推荐专辑 -->
    <div class="online-albums-col">
      <div class="glass online-albums-panel">
        <!-- 标签切换 -->
        <div class="online-tabs">
          <div class="online-tab active" data-tab="albums" onclick="switchOnlineTab('albums')">
            <i class="fa-solid fa-compact-disc"></i> 专辑
          </div>
          <div class="online-tab" data-tab="lyric" onclick="switchOnlineTab('lyric')">
            <i class="fa-solid fa-music"></i> 歌词
          </div>
        </div>
        
        <!-- 专辑内容 -->
        <div id="online-album-content" class="online-tab-content active">
          <div id="online-album-grid" class="online-album-grid">
            <!-- 专辑网格由JS渲染 -->
          </div>
        </div>
        
        <!-- 歌词内容 -->
        <div id="online-lyric-content" class="online-tab-content">
          <div class="online-lyric-panel" id="online-lyric-panel">
            <div class="online-lyric-empty">
              <i class="fa-solid fa-music" style="font-size:32px;opacity:.3"></i>
              <p style="opacity:.5;font-size:.85rem">暂无歌词</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
  
  <!-- 底部迷你播放条 -->
  
</div>
<div class="page" id="p-video">
  <!-- 顶部搜索栏 -->
  <div class="online-top-bar">
    <div class="online-search-wrapper">
      <div class="online-search-box">
        <i class="fa-solid fa-magnifying-glass online-search-icon"></i>
        <input type="text" id="video-search-input" class="online-search-input" placeholder="搜索电影、电视剧、动漫、综艺..." onkeydown="if(event.key==='Enter')searchOnlineVideo()">
      </div>
    </div>
    <button class="online-search-btn" onclick="searchOnlineVideo()">搜索</button>
    <button class="online-ai-btn" onclick="aiRecommendVideos()">
      <i class="fa-solid fa-wand-magic-sparkles"></i> AI推荐
    </button>
  </div>
  
  <!-- 主内容区 -->
  <div class="online-main">
    <!-- 左侧播放器 -->
    <div class="video-player-col">
      <div class="glass video-player-panel">
        <div class="video-player-container" style="display:flex;align-items:center;justify-content:center;background:#000;border-radius:12px;min-height:300px">
          <video id="vid" controls style="max-width:100%;max-height:65vh;border-radius:12px"></video>
        </div>
        <div class="video-info" id="video-info" style="margin-top:16px">
          <h3 id="video-title" style="font-size:1.2rem;margin-bottom:4px">选择一个视频开始播放</h3>
          <p id="video-desc" style="opacity:.6;font-size:.85rem">从右侧列表选择，或者搜索你想看的内容</p>
        </div>
      </div>
    </div>
    
    <!-- 右侧面板 -->
    <div class="online-albums-col">
      <div class="glass online-albums-panel">
        <!-- 标签切换 -->
        <div class="online-tabs">
          <div class="online-tab active" data-tab="categories" onclick="switchVideoTab('categories')">
            <i class="fa-solid fa-th-large"></i> 分类
          </div>
          <div class="online-tab" data-tab="online" onclick="switchVideoTab('online')">
            <i class="fa-solid fa-cloud"></i> 在线
          </div>
          <div class="online-tab" data-tab="local" onclick="switchVideoTab('local')">
            <i class="fa-solid fa-folder"></i> 本地
          </div>
        </div>
        
        <!-- 分类内容 -->
        <div id="video-tab-categories" class="online-tab-content active">
          <div id="video-category-grid" class="online-album-grid">
          </div>
        </div>
        
        <!-- 在线列表内容 -->
        <div id="video-tab-online" class="online-tab-content">
          <div class="online-panel-header" style="margin-bottom:12px">
            <span class="online-panel-title">
              <i class="fa-solid fa-film" style="color:var(--accent)"></i>
              <span id="online-video-title">搜索结果</span>
            </span>
          </div>
          <div id="online-video-list" class="online-songs-list">
            <div class="online-empty">
              <i class="fa-solid fa-film" style="font-size:64px;margin-bottom:16px;opacity:.4"></i>
              <p style="opacity:.6">点击分类或搜索视频</p>
            </div>
          </div>
        </div>
        
        <!-- 本地列表内容 -->
        <div id="video-tab-local" class="online-tab-content">
          <div style="margin-bottom:12px">
            <input class="ginput" style="width:100%" id="vsearch" placeholder="搜索本地视频...">
          </div>
          <div id="vlist" class="online-songs-list" style="max-height:none"></div>
          <div style="margin-top:12px;padding-top:12px;border-top:1px solid var(--border)">
            <div style="font-size:.85rem;opacity:.7;margin-bottom:8px">URL播放</div>
            <div style="display:flex;gap:8px">
              <input class="ginput" style="flex:1" id="vurl" placeholder="输入视频URL...">
              <button class="gbtn" id="loadv">播放</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>
<div class="page" id="p-online-video">
  <!-- ===== 顶部搜索栏 ===== -->
  <div class="danmu-top-bar">
    <div class="danmu-search-wrapper">
      <i class="fa-solid fa-magnifying-glass danmu-search-icon"></i>
      <input type="text" id="ov-search" class="danmu-search-input" placeholder="搜索你想看的..." onclick="openSearchPage()" readonly>
    </div>
    <button class="danmu-history-btn" onclick="showVideoHistory()">
      <i class="fa-regular fa-clock"></i> 历史
    </button>
    <button class="danmu-category-btn" onclick="showVideoFilter()">
      <i class="fa-solid fa-layer-group"></i> 分类
    </button>
  </div>
  
  <!-- ===== 分类标签栏 ===== -->
  <div class="danmu-category-tabs">
    <div class="danmu-tab active" data-cat="recommend" onclick="switchVideoCategory('recommend')">推荐</div>
    <div class="danmu-tab" data-cat="tv" onclick="switchVideoCategory('tv')">电视剧</div>
    <div class="danmu-tab" data-cat="movie" onclick="switchVideoCategory('movie')">电影</div>
    <div class="danmu-tab" data-cat="variety" onclick="switchVideoCategory('variety')">综艺</div>
    <div class="danmu-tab" data-cat="anime" onclick="switchVideoCategory('anime')">动漫</div>
    <div class="danmu-tab" data-cat="documentary" onclick="switchVideoCategory('documentary')">纪录片</div>
  </div>
  
  <!-- ===== 主内容区 ===== -->
  <div class="danmu-main">
    <!-- 左侧导航 -->
    <div class="danmu-sidebar">
      <div class="danmu-sidebar-item active" onclick="navigateTo('home')">
        <i class="fa-solid fa-house"></i>
        <span>首页</span>
      </div>
      <div class="danmu-sidebar-item" onclick="navigateTo('tv')">
        <i class="fa-solid fa-tv"></i>
        <span>电视</span>
      </div>
      <div class="danmu-sidebar-item" onclick="navigateTo('short')">
        <i class="fa-solid fa-play"></i>
        <span>短剧</span>
      </div>
      <div class="danmu-sidebar-item" onclick="navigateTo('my')">
        <i class="fa-solid fa-user"></i>
        <span>我的</span>
      </div>
    </div>
    
    <!-- 右侧内容区 -->
    <div class="danmu-content">
      <!-- 继续观看条（推荐页顶部） -->
      <div class="danmu-continue-strip" id="danmu-continue-strip" style="display:none">
      </div>
      
      <!-- 推荐分类卡片（国产剧/综艺/美剧 三卡片） -->
      <div class="danmu-recommend-cards" id="danmu-recommend-cards">
      </div>
      
      <!-- 年度榜单 -->
      <div class="danmu-year-banner" id="danmu-year-banner">
      </div>
      
      <!-- 热门推荐（横向滑动区块） -->
      <div class="danmu-hot-section">
        <div class="danmu-section-header">
          <span class="danmu-section-title">热门</span>
          <span class="danmu-section-more" onclick="searchOnlineVideo('热门电影')">更多 ></span>
        </div>
        <div class="danmu-horizontal-grid" id="danmu-hot-grid">
        </div>
      </div>

      <!-- 最新推荐 -->
      <div class="danmu-hot-section">
        <div class="danmu-section-header">
          <span class="danmu-section-title">最新</span>
          <span class="danmu-section-more" onclick="searchOnlineVideo('最新电影')">更多 ></span>
        </div>
        <div class="danmu-horizontal-grid" id="new-hot-grid">
        </div>
      </div>

      <!-- 豆瓣高分 -->
      <div class="danmu-hot-section">
        <div class="danmu-section-header">
          <span class="danmu-section-title">豆瓣高分</span>
          <span class="danmu-section-more" onclick="searchOnlineVideo('豆瓣高分电影')">更多 ></span>
        </div>
        <div class="danmu-horizontal-grid" id="douban-hot-grid">
        </div>
      </div>

      <!-- 华语 -->
      <div class="danmu-hot-section">
        <div class="danmu-section-header">
          <span class="danmu-section-title">华语</span>
          <span class="danmu-section-more" onclick="searchOnlineVideo('华语电影')">更多 ></span>
        </div>
        <div class="danmu-horizontal-grid" id="china-hot-grid">
        </div>
      </div>

      <!-- 欧美 -->
      <div class="danmu-hot-section">
        <div class="danmu-section-header">
          <span class="danmu-section-title">欧美</span>
          <span class="danmu-section-more" onclick="searchOnlineVideo('欧美电影')">更多 ></span>
        </div>
        <div class="danmu-horizontal-grid" id="western-hot-grid">
        </div>
      </div>
      
      <!-- 视频分类网格（用于分类/搜索页面） -->
      <div class="danmu-video-grid" id="danmu-video-grid" style="display:none">
        <div id="ov-video-list" class="video-list">
          <div style="text-align:center;padding:40px;color:var(--text-secondary);font-size:0.9rem">
            <i class="fa-solid fa-film" style="font-size:2rem;margin-bottom:12px;opacity:0.5"></i><br>
            点击分类加载视频列表
          </div>
        </div>
      </div>
      
      <!-- 我的页面（视频源设置） -->
      <div class="danmu-my-page" id="danmu-my-page" style="display:none">
        <div class="glass video-source-card" style="display:flex;flex-direction:column;padding:0;overflow:hidden;background:rgba(255,255,255,0.05);border-radius:16px;margin-bottom:16px">
          <h2 style="padding:20px 24px 16px 24px;flex-shrink:0;margin:0;font-size:18px"><i class="fa-solid fa-database"></i> 视频源设置</h2>
          <div style="flex:1;overflow-y:auto;padding:0 24px 24px 24px;display:flex;flex-direction:column;gap:12px;">
            <div style="display:flex;justify-content:space-between;align-items:center">
              <span>超时时间（秒）</span>
              <input type="range" min="5" max="60" value="15" id="videoTimeout" style="width:150px">
              <span id="videoTimeoutV">15秒</span>
            </div>
            <div style="display:flex;justify-content:space-between;align-items:center">
              <span>并发请求数</span>
              <input type="range" min="1" max="10" value="5" id="videoConcurrency" style="width:150px">
              <span id="videoConcurrencyV">5个</span>
            </div>
            <div style="display:flex;justify-content:space-between;align-items:center">
              <span>每页显示数量</span>
              <input type="range" min="10" max="50" value="20" id="videoPageSize" style="width:150px">
              <span id="videoPageSizeV">20个</span>
            </div>
            
            <div style="margin-top:12px;padding-top:12px;border-top:1px solid var(--border)">
              <h3 style="font-size:14px;margin-bottom:12px;opacity:.8">启用的视频源</h3>
              <div id="videoSourcesList" style="display:flex;flex-direction:column;gap:8px">
              </div>
              <button class="gbtn" id="testVideoSources" style="margin-top:12px;font-size:12px">测试所有源</button>
              <button class="gbtn" id="saveVideoSources" style="margin-top:8px;font-size:12px">保存设置</button>
              <div id="videoSettingsHint" style="font-size:11px;opacity:.6;margin-top:6px">设置改动会自动保存</div>
              <div style="font-size:11px;opacity:.45;margin-top:4px">保存在 data/video_settings.json，浏览器另存有一份备份，换包重装后会自动恢复。</div>
            </div>            </div>
            
            <div style="margin-top:12px;padding-top:12px;border-top:1px solid var(--border)">
              <h3 style="font-size:14px;margin-bottom:12px;opacity:.8"><i class="fa-solid fa-robot"></i> AI智能找源</h3>
              <div style="display:flex;flex-direction:column;gap:12px">
                <div>
                  <label style="font-size:12px;opacity:.7">DeepSeek API 密钥</label>
                  <input type="password" id="deepseekApiKey" placeholder="输入你的DeepSeek API密钥" style="width:100%;margin-top:4px;padding:8px 12px;border-radius:8px;border:1px solid var(--border);background:rgba(0,0,0,0.2);color:var(--text)">
                </div>
                <button class="gbtn" id="aiFindSources" style="font-size:12px">AI智能寻找可用源</button>
                <div id="aiFindResult" style="font-size:12px;opacity:.7"></div>
              </div>
            </div>
          </div>
        </div>
      </div>
      
      <!-- 电视剧页面：真实分类搜索 -->
      <div class="danmu-tv-page" id="danmu-tv-page" style="display:none">
        <div class="glass" style="padding:24px;background:rgba(255,255,255,0.05);border-radius:16px">
          <h2 style="margin:0 0 16px 0;font-size:20px"><i class="fa-solid fa-tv"></i> 电视剧</h2>
          <p style="opacity:0.6;margin:0 0 14px 0;font-size:13px">内容来自各采集源，点开即可播放。</p>
          <div class="danmu-cat-page-grid" id="danmu-tv-grid"><div class="cast-empty">加载中…</div></div>
        </div>
      </div>
      
      <!-- 短剧页面：真实分类搜索（此页不再过滤短剧） -->
      <div class="danmu-short-page" id="danmu-short-page" style="display:none">
        <div class="glass" style="padding:24px;background:rgba(255,255,255,0.05);border-radius:16px">
          <h2 style="margin:0 0 16px 0;font-size:20px"><i class="fa-solid fa-play"></i> 短剧</h2>
          <p style="opacity:0.6;margin:0 0 14px 0;font-size:13px">短剧专区（此页保留短剧结果）。</p>
          <div class="danmu-cat-page-grid" id="danmu-short-grid"><div class="cast-empty">加载中…</div></div>
        </div>
      </div>
    </div>
  </div>
  
  <!-- ===== 搜索页面弹窗 ===== -->
  <div class="danmu-search-modal" id="danmu-search-modal" style="display:none">
    <div class="danmu-search-container">
      <div class="danmu-search-header">
        <button class="danmu-back-btn" onclick="closeSearchPage()">
          <i class="fa-solid fa-arrow-left"></i>
        </button>
        <div class="danmu-search-box">
          <i class="fa-solid fa-magnifying-glass"></i>
          <input type="text" id="danmu-search-input" placeholder="搜索电影、剧集、动漫或综艺" onkeypress="if(event.key==='Enter')doSearchFromModal()">
        </div>
      </div>
      
      <!-- 搜索前视图：最近搜索 + 热门推荐 -->
      <div class="danmu-search-content" id="danmu-search-before">
        <div class="danmu-search-section">
          <div class="danmu-search-section-header">
            <span class="danmu-search-section-title">最近搜索</span>
            <span class="danmu-search-clear" onclick="clearSearchHistory()">清空</span>
          </div>
          <div class="danmu-search-history" id="danmu-search-history">
          </div>
        </div>
        
        <div class="danmu-search-section">
          <div class="danmu-search-section-header">
            <span class="danmu-search-section-title">热门推荐</span>
          </div>
          <p class="danmu-search-subtitle">发现大家正在看的内容</p>
          <div class="danmu-hot-list" id="danmu-hot-list">
          </div>
        </div>
      </div>
      
      <!-- 搜索后视图：结果列表 -->
      <div class="danmu-search-content" id="danmu-search-after" style="display:none">
        <div id="danmu-search-result-title" style="font-size:18px;font-weight:600;margin:16px 0 12px;color:var(--text);"></div>
        <div id="danmu-source-warning" style="display:none;background:rgba(255,193,7,0.12);border:1px solid rgba(255,193,7,0.3);border-radius:10px;padding:12px 16px;margin-bottom:16px;display:none;align-items:center;justify-content:space-between;">
          <span style="font-size:13px;color:rgba(255,193,7,0.9);"><i class="fa-solid fa-circle-info"></i> <span id="danmu-source-warning-text"></span></span>
          <button onclick="retrySearchInModal()" style="background:none;border:none;color:var(--accent);font-size:13px;cursor:pointer;font-weight:600;">重试失败源</button>
        </div>
        <div id="danmu-search-results" style="display:flex;flex-direction:column;gap:12px;"></div>
      </div>
    </div>
  </div>
  
  <!-- ===== 观看记录页面弹窗 ===== -->
  <div class="danmu-history-modal" id="danmu-history-modal" style="display:none">
    <div class="danmu-history-container">
      <div class="danmu-history-header">
        <button class="danmu-back-btn" onclick="closeHistoryPage()">
          <i class="fa-solid fa-arrow-left"></i>
        </button>
        <span class="danmu-history-title">观看记录</span>
        <div class="danmu-history-actions">
          <button class="danmu-history-action-btn" onclick="clearAllHistory()">
            <i class="fa-solid fa-trash"></i>
          </button>
          <button class="danmu-history-action-btn" onclick="showWatchAnalysis()">
            <i class="fa-solid fa-chart-column"></i>
          </button>
        </div>
      </div>
      
      <div class="danmu-history-search">
        <i class="fa-solid fa-magnifying-glass"></i>
        <input type="text" placeholder="搜索片名、年份、类型或剧集">
      </div>
      
      <div class="danmu-history-content">
        <div class="danmu-continue-watch" id="danmu-continue-watch">
        </div>
        
        <div class="danmu-all-history">
          <div class="danmu-all-history-header">
            <span class="danmu-all-history-title">全部记录</span>
            <span class="danmu-all-history-count" id="danmu-history-count">0 部</span>
          </div>
          <div class="danmu-history-list" id="danmu-history-list">
          </div>
        </div>
        
        <div class="danmu-privacy-tip">
          <i class="fa-solid fa-shield-halved"></i>
          <span>请放心，观看记录仅保存在本地，用于多端续播。最多保存 1000 条记录，超出后自动移除最早的观看记录</span>
        </div>
      </div>
    </div>
  </div>
  
  <!-- ===== 观影分析页面弹窗 ===== -->
  <div class="danmu-analysis-modal" id="danmu-analysis-modal" style="display:none">
    <div class="danmu-analysis-container">
      <div class="danmu-analysis-header">
        <button class="danmu-back-btn" onclick="closeAnalysisPage()">
          <i class="fa-solid fa-arrow-left"></i>
        </button>
        <span class="danmu-analysis-title">观影分析</span>
        <button class="danmu-analysis-info-btn">
          <i class="fa-solid fa-circle-info"></i>
        </button>
      </div>
      
      <div class="danmu-analysis-content">
        <div class="danmu-time-filter">
          <div class="danmu-time-tab active" data-period="7" onclick="switchAnalysisPeriod(this)">近 7 天</div>
          <div class="danmu-time-tab" data-period="30" onclick="switchAnalysisPeriod(this)">近 30 天</div>
          <div class="danmu-time-tab" data-period="365" onclick="switchAnalysisPeriod(this)">近 12 个月</div>
          <div class="danmu-time-tab" data-period="all" onclick="switchAnalysisPeriod(this)">全部</div>
        </div>
        
        <div class="danmu-overview-card">
          <div class="danmu-overview-icon">
            <i class="fa-solid fa-chart-column"></i>
          </div>
          <div class="danmu-overview-content">
            <div class="danmu-overview-title">你的最近观看概览</div>
            <div class="danmu-overview-desc" id="danmu-overview-desc">近 7 天有 0 部作品的最近观看记录</div>
          </div>
          <div class="danmu-overview-question">
            <i class="fa-regular fa-circle-question"></i>
          </div>
        </div>
        
        <div class="danmu-stats-grid">
          <div class="danmu-stat-card">
            <i class="fa-solid fa-film danmu-stat-icon"></i>
            <div class="danmu-stat-number" id="danmu-stat-total">0</div>
            <div class="danmu-stat-label">近期记录</div>
          </div>
          <div class="danmu-stat-card">
            <i class="fa-solid fa-play danmu-stat-icon"></i>
            <div class="danmu-stat-number" id="danmu-stat-continue">0</div>
            <div class="danmu-stat-label">可继续</div>
          </div>
          <div class="danmu-stat-card">
            <i class="fa-solid fa-check danmu-stat-icon"></i>
            <div class="danmu-stat-number" id="danmu-stat-finished">0</div>
            <div class="danmu-stat-label">播至片尾</div>
          </div>
          <div class="danmu-stat-card">
            <i class="fa-solid fa-table-cells danmu-stat-icon"></i>
            <div class="danmu-stat-number" id="danmu-stat-types">0</div>
            <div class="danmu-stat-label">内容类型</div>
          </div>
        </div>
        
        <!-- 最近活动趋势 -->
        <div class="danmu-trend-card">
          <div class="danmu-trend-header">
            <i class="fa-solid fa-chart-column"></i>
            <span>最近活动趋势</span>
          </div>
          <div class="danmu-trend-desc">按每部作品最近一次观看时间统计，点击柱形查看作品</div>
          <div class="danmu-trend-chart" id="danmu-trend-chart">
          </div>
        </div>
      </div>
    </div>
  </div>
  
  <!-- ===== 清空确认弹窗 ===== -->
  <div class="danmu-confirm-modal" id="danmu-confirm-modal" style="display:none">
    <div class="danmu-confirm-box">
      <div class="danmu-confirm-title">清空观看记录</div>
      <div class="danmu-confirm-desc">将清空本机的观看记录，是否继续？</div>
      <div class="danmu-confirm-buttons">
        <button class="danmu-confirm-cancel" onclick="closeConfirmModal()">取消</button>
        <button class="danmu-confirm-ok" onclick="confirmClearHistory()">清空</button>
      </div>
    </div>
  </div>
  
  <!-- ===== 视频播放器弹窗 ===== -->
  <div class="danmu-player-modal" id="danmu-player-modal" style="display:none">
    <div class="danmu-player-container">
      <div class="danmu-player-left">
        <div class="danmu-player-header">
          <button class="danmu-back-btn" onclick="closeVideoPlayer()">
            <i class="fa-solid fa-arrow-left"></i>
          </button>
          <span id="danmu-current-episode">第1集</span>
        </div>
        <video id="ov-player" controls style="width:100%;height:100%;background:#000">
          <source src="" type="video/mp4">
          您的浏览器不支持视频播放
        </video>
        <div class="danmu-player-loading" id="ov-player-loading" style="display:none">
          <i class="fa-solid fa-spinner fa-spin"></i>
          <p id="ov-player-loading-text">正在加载视频...</p>
        </div>
        <div class="danmu-player-error" id="ov-player-error" style="display:none">
          <i class="fa-solid fa-triangle-exclamation"></i>
          <p id="ov-player-error-text">播放失败</p>
          <button onclick="retryPlay()">重试</button>
        </div>
      </div>
      <div class="danmu-player-right">
        <div class="danmu-player-info">
          <h2 id="ov-title">欢迎使用在线影视</h2>
          <div class="danmu-tags">
            <span class="danmu-tag" id="ov-year">-</span>
            <span class="danmu-tag" id="ov-region">-</span>
            <span class="danmu-tag danmu-tag-green" id="ov-type">-</span>
            <span class="danmu-tag danmu-tag-orange" id="ov-lang">-</span>
            <span class="danmu-tag" id="ov-update">-</span>
            <span class="danmu-tag danmu-tag-orange" id="ov-rating">豆瓣 0.0</span>
            <span class="danmu-tag" id="ov-episodes">0集</span>
          </div>
        </div>
        
        <div class="danmu-player-section">
          <div class="danmu-section-header">
            <i class="fa-solid fa-play"></i>
            <span>播放源</span>
            <span class="danmu-source-count"></span>
          </div>
          <div class="danmu-source-grid">
          </div>
        </div>
        
        <div class="danmu-player-section">
          <div class="danmu-section-header">
            <i class="fa-solid fa-layer-group"></i>
            <span>资源库</span>
            <span class="danmu-source-count" id="ov-library-count"></span>
            <button class="danmu-library-refresh" onclick="refreshSourceLibrary()" title="刷新全部播放源"><i class="fa-solid fa-rotate"></i></button>
          </div>
          <div class="danmu-source-library" id="danmu-source-library">
            <div class="danmu-library-loading"><i class="fa-solid fa-spinner fa-spin"></i> 正在探索全部播放源...</div>
          </div>
        </div>
        
        <div class="danmu-player-section">
          <div class="danmu-section-header">
            <i class="fa-solid fa-list"></i>
            <span>选集</span>
          </div>
          <div class="danmu-episode-grid">
          </div>
        </div>
        
        <div class="danmu-player-section">
          <div class="danmu-section-header">
            <i class="fa-solid fa-file-lines"></i>
            <span>剧情简介</span>
          </div>
          <p id="ov-desc" style="color:var(--text-secondary);font-size:0.9rem;line-height:1.6">
            搜索或选择右侧分类，开始观看精彩视频内容
          </p>
        </div>
        
        <div class="danmu-player-section">
          <div class="danmu-section-header">
            <i class="fa-solid fa-users"></i>
            <span>演员</span>
            <span class="danmu-actor-count" id="ov-actor-count">0人</span>
          </div>
          <div class="danmu-actor-grid" id="ov-actors">
          </div>
        </div>
        
        <div class="danmu-player-section">
          <div class="danmu-section-header">
            <i class="fa-solid fa-image"></i>
            <span>剧照</span>
          </div>
          <div class="danmu-screenshot-grid" id="ov-screenshots">
          </div>
        </div>
      </div>
    </div>
  </div>
  
  <!-- ===== 分类筛选页 ===== -->
  <div class="danmu-filter-page" id="danmu-filter-page" style="display:none">
    <div class="danmu-filter-header">
      <button class="danmu-back-btn" onclick="closeVideoFilter()">
        <i class="fa-solid fa-arrow-left"></i>
      </button>
      <h2>分类筛选</h2>
      <button class="danmu-search-btn" onclick="searchByFilter()">
        <i class="fa-solid fa-magnifying-glass"></i>
      </button>
    </div>
    <div class="danmu-filter-content">
      <div class="danmu-filter-row">
        <span class="danmu-filter-label">类型</span>
        <div class="danmu-filter-tags">
          <span class="danmu-filter-tag active">全部</span>
          <span class="danmu-filter-tag">电影</span>
          <span class="danmu-filter-tag">电视剧</span>
          <span class="danmu-filter-tag">动漫</span>
          <span class="danmu-filter-tag">综艺</span>
          <span class="danmu-filter-tag">纪录片</span>
          <span class="danmu-filter-tag">短片</span>
        </div>
      </div>
      <div class="danmu-filter-row">
        <span class="danmu-filter-label">题材</span>
        <div class="danmu-filter-tags">
          <span class="danmu-filter-tag active">全部</span>
          <span class="danmu-filter-tag">剧情</span>
          <span class="danmu-filter-tag">喜剧</span>
          <span class="danmu-filter-tag">动作</span>
          <span class="danmu-filter-tag">爱情</span>
          <span class="danmu-filter-tag">科幻</span>
          <span class="danmu-filter-tag">动画</span>
          <span class="danmu-filter-tag">悬疑</span>
          <span class="danmu-filter-tag">惊悚</span>
          <span class="danmu-filter-tag">恐怖</span>
          <span class="danmu-filter-tag">犯罪</span>
          <span class="danmu-filter-tag">同性</span>
          <span class="danmu-filter-tag">音乐</span>
          <span class="danmu-filter-tag">歌舞</span>
          <span class="danmu-filter-tag">传记</span>
          <span class="danmu-filter-tag">历史</span>
          <span class="danmu-filter-tag">战争</span>
          <span class="danmu-filter-tag">西部</span>
          <span class="danmu-filter-tag">奇幻</span>
          <span class="danmu-filter-tag">冒险</span>
          <span class="danmu-filter-tag">灾难</span>
          <span class="danmu-filter-tag">武侠</span>
        </div>
      </div>
      <div class="danmu-filter-row">
        <span class="danmu-filter-label">地区</span>
        <div class="danmu-filter-tags">
          <span class="danmu-filter-tag active">全部</span>
          <span class="danmu-filter-tag">中国大陆</span>
          <span class="danmu-filter-tag">美国</span>
          <span class="danmu-filter-tag">中国香港</span>
          <span class="danmu-filter-tag">中国台湾</span>
          <span class="danmu-filter-tag">英国</span>
          <span class="danmu-filter-tag">日本</span>
          <span class="danmu-filter-tag">泰国</span>
          <span class="danmu-filter-tag">韩国</span>
          <span class="danmu-filter-tag">法国</span>
          <span class="danmu-filter-tag">德国</span>
          <span class="danmu-filter-tag">西班牙</span>
          <span class="danmu-filter-tag">加拿大</span>
          <span class="danmu-filter-tag">意大利</span>
          <span class="danmu-filter-tag">印度</span>
          <span class="danmu-filter-tag">俄罗斯</span>
          <span class="danmu-filter-tag">伊朗</span>
          <span class="danmu-filter-tag">澳大利亚</span>
          <span class="danmu-filter-tag">爱尔兰</span>
          <span class="danmu-filter-tag">瑞典</span>
          <span class="danmu-filter-tag">巴西</span>
          <span class="danmu-filter-tag">丹麦</span>
        </div>
      </div>
      <div class="danmu-filter-row">
        <span class="danmu-filter-label">年份</span>
        <div class="danmu-filter-tags">
          <span class="danmu-filter-tag active">全部</span>
          <span class="danmu-filter-tag">2026</span>
          <span class="danmu-filter-tag">2025</span>
          <span class="danmu-filter-tag">2024</span>
          <span class="danmu-filter-tag">2023</span>
          <span class="danmu-filter-tag">2022</span>
          <span class="danmu-filter-tag">2021</span>
          <span class="danmu-filter-tag">2020</span>
          <span class="danmu-filter-tag">2015-2020</span>
          <span class="danmu-filter-tag">2010-2015</span>
          <span class="danmu-filter-tag">2000-2010</span>
          <span class="danmu-filter-tag">1990-2000</span>
          <span class="danmu-filter-tag">1949-1990</span>
        </div>
      </div>
      <div class="danmu-filter-row">
        <span class="danmu-filter-label">排序</span>
        <div class="danmu-filter-tags">
          <span class="danmu-filter-tag active">默认</span>
          <span class="danmu-filter-tag">热度</span>
          <span class="danmu-filter-tag">评分</span>
          <span class="danmu-filter-tag">最新</span>
        </div>
      </div>
    </div>
  </div>
  
  <!-- ===== 全屏播放页 ===== -->
  <div class="danmu-fullscreen-player" id="danmu-fullscreen-player" style="display:none">
    <div class="danmu-fullscreen-header">
      <button class="danmu-back-btn" onclick="closeFullscreenPlayer()">
        <i class="fa-solid fa-arrow-left"></i>
      </button>
      <span id="danmu-fullscreen-episode">第1集</span>
      <div class="danmu-fullscreen-status">
        <span>03:58</span>
        <i class="fa-solid fa-battery-three-quarters"></i>
        <span>33%</span>
        <i class="fa-solid fa-globe"></i>
        <i class="fa-solid fa-tv"></i>
      </div>
    </div>
    <div class="danmu-fullscreen-content">
      <video id="ov-fullscreen-player" controls style="width:100%;height:100%;background:#000">
        <source src="" type="video/mp4">
      </video>
    </div>
    <div class="danmu-fullscreen-controls">
      <button class="danmu-control-btn" onclick="togglePlayPause()">
        <i class="fa-solid fa-play"></i>
      </button>
      <button class="danmu-control-btn">
        <i class="fa-solid fa-forward-step"></i>
      </button>
      <div class="danmu-progress-bar">
        <div class="danmu-progress-current" style="width:30%"></div>
      </div>
      <span class="danmu-time">02:09 / 46:52</span>
      <button class="danmu-control-btn" onclick="showEpisodeMenu()">
        <i class="fa-solid fa-list"></i> 选集
      </button>
      <button class="danmu-control-btn" onclick="showSpeedMenu()">
        <i class="fa-solid fa-gauge-high"></i> 1.0X
      </button>
      <button class="danmu-control-btn" onclick="showStretchMenu()">
        <i class="fa-solid fa-expand"></i> 原始
      </button>
      <button class="danmu-control-btn" onclick="showDanmuPanel()">
        <i class="fa-solid fa-comment"></i>
      </button>
      <button class="danmu-control-btn" onclick="toggleFullscreen()">
        <i class="fa-solid fa-compress"></i>
      </button>
    </div>
    <button class="danmu-lock-btn">
      <i class="fa-solid fa-lock"></i>
    </button>
  </div>
  
  <!-- ===== 选集菜单弹窗 ===== -->
  <div class="danmu-popup-menu" id="danmu-episode-menu" style="display:none">
    <div class="danmu-popup-header">
      <span>选集</span>
      <span class="danmu-popup-count"></span>
    </div>
    <div class="danmu-popup-list">
    </div>
  </div>
  
  <!-- ===== 播放倍速菜单 ===== -->
  <div class="danmu-popup-menu" id="danmu-speed-menu" style="display:none">
    <div class="danmu-popup-header">
      <span>播放倍速</span>
    </div>
    <div class="danmu-popup-list">
      <div class="danmu-popup-item">0.5X</div>
      <div class="danmu-popup-item active">1.0X</div>
      <div class="danmu-popup-item">1.25X</div>
      <div class="danmu-popup-item">1.5X</div>
      <div class="danmu-popup-item">1.75X</div>
      <div class="danmu-popup-item">2.0X</div>
      <div class="danmu-popup-item">2.5X</div>
      <div class="danmu-popup-item">3.0X</div>
    </div>
  </div>
  
  <!-- ===== 拉伸模式菜单 ===== -->
  <div class="danmu-popup-menu" id="danmu-stretch-menu" style="display:none">
    <div class="danmu-popup-header">
      <span>拉伸模式</span>
    </div>
    <div class="danmu-popup-list">
      <div class="danmu-popup-item active">原始</div>
      <div class="danmu-popup-item">拉伸</div>
      <div class="danmu-popup-item">等比</div>
    </div>
  </div>
  
  <!-- ===== 发送弹幕面板 ===== -->
  <div class="danmu-popup-panel" id="danmu-danmu-panel" style="display:none">
    <div class="danmu-popup-header">
      <span>发送弹幕</span>
      <button class="danmu-popup-close">
        <i class="fa-solid fa-xmark"></i>
      </button>
    </div>
    <p class="danmu-popup-hint">仅本地显示，不会上传到服务器</p>
    <input type="text" class="danmu-danmu-input" placeholder="输入弹幕内容..." maxlength="50">
    <div class="danmu-danmu-count">0/50</div>
    <button class="danmu-send-btn">
      <i class="fa-solid fa-paper-plane"></i> 发送弹幕
    </button>
  </div>
  
  <!-- ===== 跳过设置面板 ===== -->
  <div class="danmu-popup-panel" id="danmu-skip-panel" style="display:none">
    <div class="danmu-popup-header">
      <span>跳过设置</span>
      <button class="danmu-popup-close">
        <i class="fa-solid fa-xmark"></i>
      </button>
    </div>
    <div class="danmu-skip-item">
      <div class="danmu-skip-header">
        <span>跳过片头</span>
        <label class="danmu-switch">
          <input type="checkbox" checked>
          <span class="danmu-slider"></span>
        </label>
      </div>
      <p class="danmu-skip-duration">跳过时长: 2分钟</p>
      <input type="range" min="0" max="300" value="120" class="danmu-slider-range">
      <div class="danmu-skip-presets">
        <button class="danmu-skip-preset">30秒</button>
        <button class="danmu-skip-preset">60秒</button>
        <button class="danmu-skip-preset">90秒</button>
        <button class="danmu-skip-preset active">120秒</button>
      </div>
    </div>
    <div class="danmu-skip-item">
      <div class="danmu-skip-header">
        <span>跳过片尾</span>
        <label class="danmu-switch">
          <input type="checkbox" checked>
          <span class="danmu-slider"></span>
        </label>
      </div>
    </div>
  </div>
</div>

<div class="page" id="p-browser"><div style="display:flex;flex:1;flex-direction:column;overflow:hidden">
<div style="display:flex;gap:8px;padding:12px;background:var(--card);border-bottom:1px solid var(--border);flex-wrap:wrap;align-items:center">
<button class="gbtn" id="bback"><i class="fa-solid fa-arrow-left"></i></button>
<button class="gbtn" id="bfwd"><i class="fa-solid fa-arrow-right"></i></button>
<button class="gbtn" id="bref"><i class="fa-solid fa-rotate-right"></i></button>
<button class="gbtn" id="bhome"><i class="fa-solid fa-house"></i></button>
<button class="gbtn" id="bbookmark" title="添加书签"><i class="fa-solid fa-star"></i></button>
<button class="gbtn" id="bhistory" title="历史记录"><i class="fa-solid fa-clock-rotate-left"></i></button>
<input class="ginput" style="flex:1;min-width:200px" id="burl" value="https://www.baidu.com" placeholder="输入网址...">
<button class="gbtn" id="bgo">前往</button>
<button class="gbtn" id="bopen" title="新窗口打开">↗</button>
</div>
<div style="flex:1;position:relative">
<div id="bwelcome" style="position:absolute;top:0;left:0;width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:flex-start;padding-top:60px;gap:30px;overflow-y:auto">
<div style="text-align:center">
<div id="bw-time" style="font-size:3rem;font-weight:300;color:var(--text);margin-bottom:8px">00:00</div>
<div id="bw-date" style="font-size:1rem;opacity:.7;color:var(--text)">2026年1月1日 星期一</div>
</div>
<div style="width:100%;max-width:600px">
<div class="glass" style="display:flex;align-items:center;padding:4px 16px;border-radius:24px">
<i class="fa-solid fa-magnifying-glass" style="color:var(--accent);margin-right:12px"></i>
<input type="text" id="bw-search" placeholder="搜索或输入网址..." style="flex:1;background:none;border:none;outline:none;color:var(--text);padding:12px 0;font-size:16px" onkeydown="if(event.key=='Enter')bwSearch()">
<button class="gbtn" style="border-radius:20px;padding:8px 20px" onclick="bwSearch()">搜索</button>
</div>
</div>
<div style="display:flex;gap:20px;width:100%;max-width:800px;flex-wrap:wrap;justify-content:center">
<div id="bw-bookmarks-panel" style="width:380px;display:none">
<div class="glass" style="padding:16px">
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
<b><i class="fa-solid fa-star" style="color:var(--accent)"></i> 书签</b>
</div>
<div id="bw-bookmarks" style="max-height:300px;overflow-y:auto;display:flex;flex-direction:column;gap:8px">
<div style="text-align:center;opacity:.5;padding:20px;font-size:13px">暂无书签</div>
</div>
</div>
</div>
<div id="bw-history-panel" style="width:380px;display:none">
<div class="glass" style="padding:16px">
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
<b><i class="fa-solid fa-clock-rotate-left" style="color:var(--accent)"></i> 历史记录</b>
<button class="gbtn" style="font-size:12px" onclick="clearHistory()">清除</button>
</div>
<div id="bw-history" style="max-height:300px;overflow-y:auto;display:flex;flex-direction:column;gap:4px">
<div style="text-align:center;opacity:.5;padding:20px;font-size:13px">暂无历史记录</div>
</div>
</div>
</div>
</div>
<i class="fa-solid fa-globe" style="font-size:60px;color:var(--accent)"></i><h2>枫溪铃浏览器</h2>
<div style="display:flex;flex-direction:column;gap:16px;max-width:800px;width:100%">
<div style="display:flex;gap:10px;flex-wrap:wrap;justify-content:center">
<button class="gbtn" onclick="nav('https://www.baidu.com')"><i class="fa-brands fa-searchengin"></i> 百度</button>
<button class="gbtn" onclick="nav('https://www.google.com')"><i class="fa-brands fa-google"></i> Google</button>
<button class="gbtn" onclick="nav('https://www.bilibili.com')"><i class="fa-brands fa-bilibili"></i> B站</button>
<button class="gbtn" onclick="nav('https://www.douyin.com')"><i class="fa-solid fa-music"></i> 抖音</button>
<button class="gbtn" onclick="nav('https://www.kuaishou.com')"><i class="fa-solid fa-video"></i> 快手</button>
</div>
<div style="display:flex;gap:10px;flex-wrap:wrap;justify-content:center">
<button class="gbtn" onclick="nav('https://weibo.com')"><i class="fa-brands fa-weibo"></i> 微博</button>
<button class="gbtn" onclick="nav('https://www.zhihu.com')"><i class="fa-brands fa-zhihu"></i> 知乎</button>
<button class="gbtn" onclick="nav('https://www.douban.com')"><i class="fa-solid fa-book"></i> 豆瓣</button>
<button class="gbtn" onclick="nav('https://www.taobao.com')"><i class="fa-solid fa-cart-shopping"></i> 淘宝</button>
<button class="gbtn" onclick="nav('https://www.jd.com')"><i class="fa-solid fa-bag-shopping"></i> 京东</button>
</div>
<div style="display:flex;gap:10px;flex-wrap:wrap;justify-content:center">
<button class="gbtn" onclick="nav('https://github.com')"><i class="fa-brands fa-github"></i> GitHub</button>
<button class="gbtn" onclick="nav('https://juejin.cn')"><i class="fa-solid fa-code"></i> 掘金</button>
<button class="gbtn" onclick="nav('https://www.csdn.net')"><i class="fa-solid fa-laptop-code"></i> CSDN</button>
<button class="gbtn" onclick="nav('https://music.163.com')"><i class="fa-solid fa-headphones"></i> 网易云</button>
<button class="gbtn" onclick="nav('https://pan.baidu.com')"><i class="fa-solid fa-cloud"></i> 百度网盘</button>
</div>
<div style="display:flex;gap:10px;flex-wrap:wrap;justify-content:center">
<button class="gbtn" onclick="nav('https://www.12306.cn')"><i class="fa-solid fa-train"></i> 12306</button>
<button class="gbtn" onclick="nav('https://youku.com')"><i class="fa-solid fa-play"></i> 优酷</button>
<button class="gbtn" onclick="nav('https://www.iqiyi.com')"><i class="fa-solid fa-tv"></i> 爱奇艺</button>
<button class="gbtn" onclick="nav('https://v.qq.com')"><i class="fa-brands fa-qq"></i> 腾讯视频</button>
<button class="gbtn" onclick="nav('https://www.pinduoduo.com')"><i class="fa-solid fa-tags"></i> 拼多多</button>
</div>
</div></div>
<iframe id="biframe" style="width:100%;height:100%;border:none;display:none" sandbox="allow-same-origin allow-scripts allow-popups allow-forms"></iframe>
</div>
</div></div>

<div class="page" id="p-harness"><div style="flex:1;display:flex;flex-direction:column;overflow:hidden">
  <!-- DeepSeek Harness：AI 工作台（对话 / 图片生成 / 记忆库 / 设置） -->
  <div style="display:flex;align-items:center;gap:6px;padding:8px 16px;border-bottom:1px solid var(--border);background:rgba(0,0,0,0.15);overflow-x:auto;flex-shrink:0">
    <span style="font-size:14px;font-weight:700;white-space:nowrap;margin-right:8px"><i class="fa-solid fa-bolt" style="color:var(--accent)"></i> DeepSeek Harness</span>
    <button id="aiSubTab-chat" class="ai-subtab" style="background:rgba(199,146,234,.2);border:1px solid var(--accent);color:var(--accent);border-radius:8px;padding:6px 14px;font-size:12px;cursor:pointer;white-space:nowrap" onclick="switchAiSubTab('chat')">💬 对话</button>
    <button id="aiSubTab-image" class="ai-subtab" style="background:transparent;border:1px solid transparent;color:var(--text);opacity:.7;border-radius:8px;padding:6px 14px;font-size:12px;cursor:pointer;white-space:nowrap" onclick="switchAiSubTab('image')">🖼️ 图片生成</button>
    <button id="aiSubTab-memory" class="ai-subtab" style="background:transparent;border:1px solid transparent;color:var(--text);opacity:.7;border-radius:8px;padding:6px 14px;font-size:12px;cursor:pointer;white-space:nowrap" onclick="switchAiSubTab('memory')">📚 记忆库</button>
    <button id="aiSubTab-settings" class="ai-subtab" style="background:transparent;border:1px solid transparent;color:var(--text);opacity:.7;border-radius:8px;padding:6px 14px;font-size:12px;cursor:pointer;white-space:nowrap" onclick="switchAiSubTab('settings')">⚙️ 设置</button>
    <button id="aiSubTab-terminal" class="ai-subtab" style="background:transparent;border:1px solid transparent;color:var(--text);opacity:.7;border-radius:8px;padding:6px 14px;font-size:12px;cursor:pointer;white-space:nowrap" onclick="switchAiSubTab('terminal')">💻 终端</button>
  </div>

  <!-- 对话子Tab: Agent侧栏 + AGI聊天 -->
  <div id="aiSubPage-chat" style="flex:1;display:flex;overflow:hidden">
    <!-- Agent列表 -->
    <div style="width:170px;background:var(--card);border-right:1px solid var(--border);display:flex;flex-direction:column;overflow:hidden;flex-shrink:0">
      <!-- 记忆库附件面板（顶部） -->
      <div style="border-bottom:1px solid var(--border);flex-shrink:0">
        <div style="padding:8px 12px;font-size:11px;opacity:.6;cursor:pointer;display:flex;justify-content:space-between;align-items:center" onclick="AGI.toggleAttachPanel()">
          <span><i class="fa-solid fa-paperclip"></i> 记忆库附件</span>
          <i class="fa-solid fa-chevron-down" id="agiAttachChevron" style="transition:transform .2s"></i>
        </div>
        <div id="agiAttachPanel" style="display:none;max-height:180px;overflow-y:auto;padding:6px;border-top:1px solid var(--border)">
          <div id="agiAttachList" style="display:flex;flex-direction:column;gap:4px"></div>
          <div style="text-align:center;opacity:.4;font-size:10px;padding:8px" id="agiAttachEmpty">暂无附件</div>
          <div style="padding:6px 4px;display:flex;gap:4px">
            <button style="flex:1;font-size:10px;padding:4px;background:rgba(199,146,234,.15);border:1px solid var(--accent);color:var(--accent);border-radius:6px;cursor:pointer" onclick="AGI.refreshAttachList()"><i class="fa-solid fa-rotate"></i> 刷新</button>
            <button style="flex:1;font-size:10px;padding:4px;background:rgba(255,107,107,.1);border:1px solid #ff6b6b;color:#ff6b6b;border-radius:6px;cursor:pointer" onclick="AGI.clearAttachments()"><i class="fa-solid fa-xmark"></i> 清除</button>
          </div>
        </div>
      </div>
      <div style="padding:10px 12px;font-size:11px;opacity:.6;border-bottom:1px solid var(--border)"><i class="fa-solid fa-robot"></i> Agent 选择</div>
      <div style="padding:6px;overflow-y:auto;flex:1" id="dshAgentList"><div style="text-align:center;opacity:.5;padding:16px;font-size:11px">加载中...</div></div>
    </div>
    <!-- 聊天区 -->
    <div style="flex:1;display:flex;flex-direction:column;overflow:hidden">
      <!-- 顶部栏：切换UI按钮 -->
      <div style="display:flex;justify-content:flex-end;padding:4px 12px;border-bottom:1px solid var(--border)">
        <button id="uiSwitchBtn" style="font-size:11px;padding:4px 10px;border-radius:6px;border:1px solid var(--border);background:rgba(0,0,0,.2);color:var(--text);cursor:pointer" onclick="goAiClassic()">
          <i class="fa-solid fa-comments"></i> 经典对话
        </button>
      </div>
      <div class="agi-chat-area" id="agiChatArea"><div style="text-align:center;padding:40px 20px;opacity:.4"><i class="fa-solid fa-comments" style="font-size:36px"></i><div style="margin-top:8px">开始对话吧</div></div></div>
      <div class="agi-input-area">
        <!-- 参数调节面板 -->
        <div style="width:100%;margin-bottom:8px">
          <div style="font-size:11px;opacity:.6;cursor:pointer;display:flex;justify-content:space-between;align-items:center;padding:4px 0" onclick="AGI.toggleParamPanel()">
            <span><i class="fa-solid fa-sliders"></i> 参数调节</span>
            <i class="fa-solid fa-chevron-down" id="agiParamChevron" style="transition:transform .2s"></i>
          </div>
          <div id="agiParamPanel" style="display:none;padding:8px 0;display:none;flex-direction:column;gap:8px">
            <div>
              <div style="display:flex;justify-content:space-between;font-size:11px;margin-bottom:4px">
                <span style="opacity:.7">Temperature</span>
                <span id="agiTempVal" style="color:var(--accent);font-weight:600">0.7</span>
              </div>
              <input type="range" id="agiTempSlider" min="0" max="2" step="0.1" value="0.7" style="width:100%;accent-color:var(--accent)" oninput="AGI.onTempChange(this.value)">
            </div>
            <div>
              <div style="display:flex;justify-content:space-between;font-size:11px;margin-bottom:4px">
                <span style="opacity:.7">Max Tokens</span>
                <span id="agiMaxTokVal" style="color:var(--accent);font-weight:600">4096</span>
              </div>
              <input type="range" id="agiMaxTokSlider" min="256" max="8192" step="256" value="4096" style="width:100%;accent-color:var(--accent)" oninput="AGI.onMaxTokChange(this.value)">
            </div>
          </div>
        </div>
        <!-- 已选附件预览区 -->
        <div id="agiSelectedAttachments" style="display:none;width:100%;padding:8px 0;display:none;flex-wrap:wrap;gap:6px">
        </div>
        <div style="display:flex;gap:8px;align-items:flex-end;width:100%;position:relative">
          <div style="position:relative;flex-shrink:0">
            <button class="agi-btn agi-btn-secondary" style="padding:8px 12px" onclick="AGI.togglePlusMenu(event)" title="更多功能"><i class="fa-solid fa-plus"></i></button>
            <!-- 加号弹窗菜单 -->
            <div id="agiPlusMenu" style="display:none;position:absolute;bottom:100%;left:0;margin-bottom:6px;background:var(--card);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);border:1px solid var(--border);border-radius:10px;min-width:160px;box-shadow:0 4px 20px rgba(0,0,0,.3);z-index:100;padding:4px">
              <div style="padding:8px 12px;cursor:pointer;font-size:13px;border-radius:6px;display:flex;align-items:center;gap:8px;transition:background .2s" onmouseover="this.style.background='rgba(199,146,234,.2)'" onmouseout="this.style.background=''" onclick="AGI.quickUploadAttachment('image');AGI.hidePlusMenu()">
                <i class="fa-solid fa-image" style="width:16px;color:var(--accent)"></i> 上传图片
              </div>
              <div style="padding:8px 12px;cursor:pointer;font-size:13px;border-radius:6px;display:flex;align-items:center;gap:8px;transition:background .2s" onmouseover="this.style.background='rgba(199,146,234,.2)'" onmouseout="this.style.background=''" onclick="AGI.quickUploadAttachment('file');AGI.hidePlusMenu()">
                <i class="fa-solid fa-file" style="width:16px;color:var(--accent)"></i> 上传文件
              </div>
              <div style="height:1px;background:var(--border);margin:4px 0"></div>
              <div style="padding:8px 12px;font-size:13px;border-radius:6px;display:flex;align-items:center;gap:8px;opacity:.4;cursor:not-allowed">
                <i class="fa-solid fa-camera" style="width:16px"></i> 拍照 <span style="font-size:10px;opacity:.6">(即将推出)</span>
              </div>
              <div style="padding:8px 12px;font-size:13px;border-radius:6px;display:flex;align-items:center;gap:8px;opacity:.4;cursor:not-allowed">
                <i class="fa-solid fa-microphone" style="width:16px"></i> 语音输入 <span style="font-size:10px;opacity:.6">(即将推出)</span>
              </div>
              <div style="padding:8px 12px;font-size:13px;border-radius:6px;display:flex;align-items:center;gap:8px;opacity:.4;cursor:not-allowed">
                <i class="fa-solid fa-location-dot" style="width:16px"></i> 位置分享 <span style="font-size:10px;opacity:.6">(即将推出)</span>
              </div>
            </div>
          </div>
          <textarea id="agiInput" placeholder="输入消息，Enter发送..." rows="1" style="flex:1" onkeydown="if(event.key==='Enter'&&!event.shiftKey){{event.preventDefault();AGI.sendMessage();}}"></textarea>
          <select id="agiProviderSelect" style="flex-shrink:0;padding:8px 6px;background:var(--card);border:1px solid var(--border);color:var(--text);border-radius:8px;font-size:11px;cursor:pointer;outline:none;max-width:80px" onchange="AGI.onProviderChange(this.value)">
            <option value="deepseek">DeepSeek</option>
            <option value="doubao">豆包AI</option>
            <option value="openclaw">OpenClaw</option>
            <option value="custom">自定义</option>
          </select>
          <select id="agiModelSelect" style="flex-shrink:0;padding:8px 6px;background:var(--card);border:1px solid var(--border);color:var(--text);border-radius:8px;font-size:11px;cursor:pointer;outline:none;max-width:180px" onchange="AGI.onModelChange(this.value)">
          </select>
          <button class="agi-btn agi-btn-primary" onclick="AGI.sendMessage()"><i class="fa-solid fa-paper-plane"></i> 发送</button>
        </div>
        <div style="display:flex;gap:8px;justify-content:flex-end;width:100%;margin-top:6px">
          <button class="agi-btn agi-btn-secondary" onclick="AGI.speakLastMessage()"><i class="fa-solid fa-volume-up"></i> 朗读</button>
          <button class="agi-btn agi-btn-secondary" onclick="AGI.saveLastAsWordItem()"><i class="fa-solid fa-bookmark"></i> 存词条</button>
          <button class="agi-btn agi-btn-danger" onclick="AGI.clearMessages()"><i class="fa-solid fa-trash"></i> 清空</button>
        </div>
      </div>
    </div>
  </div>

  <!-- 图片生成子Tab -->
  <div id="aiSubPage-image" style="flex:1;display:none;overflow:hidden">
    <div style="padding:16px;display:flex;flex-direction:column;gap:12px;overflow-y:auto;flex:1">
      <div>
        <div style="font-size:12px;opacity:.6;margin-bottom:6px">提示词</div>
        <textarea class="agi-setting-input" id="agiImgPrompt" rows="3" placeholder="描述你想生成的图片..."></textarea>
      </div>
      <div style="display:flex;gap:12px;flex-wrap:wrap">
        <div style="flex:1;min-width:140px">
          <div style="font-size:12px;opacity:.6;margin-bottom:6px">风格</div>
          <select class="agi-setting-input" id="agiImgStyle">
            <option value="anime">动漫</option>
            <option value="realistic">写实</option>
            <option value="cyberpunk">赛博朋克</option>
            <option value="guofeng">国风</option>
            <option value="warm">温馨</option>
          </select>
        </div>
        <div style="flex:1;min-width:140px">
          <div style="font-size:12px;opacity:.6;margin-bottom:6px">尺寸</div>
          <select class="agi-setting-input" id="agiImgSize">
            <option value="1:1">1:1</option>
            <option value="3:4">3:4</option>
            <option value="4:3">4:3</option>
            <option value="16:9">16:9</option>
          </select>
        </div>
      </div>
      <button class="agi-btn agi-btn-primary" id="agiImgGenBtn" onclick="AGI.generateImage()"><i class="fa-solid fa-wand-magic-sparkles"></i> 生成图片</button>
      <div class="agi-img-preview" id="agiImgPreview">
        <img id="agiImgPreviewImg" src="" alt="preview">
        <div style="margin-top:10px">
          <button class="agi-btn agi-btn-primary" onclick="AGI.downloadCurrentImage()"><i class="fa-solid fa-download"></i> 下载</button>
        </div>
      </div>
      <div>
        <div style="font-size:13px;font-weight:600;margin-bottom:8px"><i class="fa-solid fa-clock-rotate-left"></i> 生成历史</div>
        <div class="agi-img-history" id="agiImgHistory"></div>
      </div>
    </div>
  </div>

  <!-- 记忆库子Tab -->
  <div id="aiSubPage-memory" style="flex:1;display:none;overflow:hidden">
    <div class="agi-memory-toolbar">
      <span style="font-size:13px;color:var(--text);font-weight:600"><i class="fa-solid fa-folder-open"></i> 记忆库</span>
      <span id="agiMemMode" style="font-size:11px;opacity:.6;padding:2px 8px;background:var(--input);border-radius:8px">普通模式</span>
      <span id="agiMemStats" style="font-size:11px;opacity:.5"></span>
      <div style="flex:1"></div>
      <button class="agi-btn agi-btn-secondary agi-btn-sm" onclick="AGI.createFolder()"><i class="fa-solid fa-folder-plus"></i> 新建文件夹</button>
      <button class="agi-btn agi-btn-secondary agi-btn-sm" onclick="document.getElementById('agiMemUploadInput').click()"><i class="fa-solid fa-upload"></i> 上传</button>
      <input type="file" id="agiMemUploadInput" style="display:none" multiple onchange="AGI.uploadSelectedFiles(event)">
      <button class="agi-btn agi-btn-secondary agi-btn-sm" onclick="AGI.organizeMemory()"><i class="fa-solid fa-box-archive"></i> 整理</button>
      <button class="agi-btn agi-btn-secondary agi-btn-sm" onclick="AGI.refreshMemory()"><i class="fa-solid fa-rotate-right"></i> 刷新</button>
    </div>
    <div class="agi-memory-layout">
      <div class="agi-memory-tree" id="agiMemTree"></div>
      <div class="agi-memory-filelist" id="agiMemFileList"></div>
    </div>
  </div>

  <!-- 设置子Tab -->
  <div id="aiSubPage-settings" style="flex:1;display:none;overflow-y:auto;flex-direction:column">
    <div style="padding:16px;max-width:600px">
      <div style="font-size:15px;font-weight:600;margin-bottom:16px"><i class="fa-solid fa-robot"></i> AGI 对话设置</div>
      <div class="agi-setting-row">
        <span class="agi-setting-label">对话API地址</span>
        <input type="text" class="agi-setting-input" id="agiSetApiUrl" placeholder="https://api.example.com/v1/chat/completions">
      </div>
      <div class="agi-setting-row">
        <span class="agi-setting-label">对话API密钥</span>
        <input type="password" class="agi-setting-input" id="agiSetApiKey" placeholder="sk-...">
      </div>
      <div class="agi-setting-row">
        <span class="agi-setting-label">模型名称</span>
        <input type="text" class="agi-setting-input" id="agiSetModel" placeholder="如：deepseek-chat">
      </div>
      <div class="agi-setting-row">
        <span class="agi-setting-label">上下文长度</span>
        <input type="number" class="agi-setting-input" id="agiSetContextLen" value="2048" min="256" max="128000">
      </div>
      <div style="border-top:1px solid var(--border);margin:16px 0"></div>
      <div style="font-size:15px;font-weight:600;margin-bottom:16px"><i class="fa-solid fa-image"></i> 图片生成设置</div>
      <div class="agi-setting-row">
        <span class="agi-setting-label">图片API地址</span>
        <input type="text" class="agi-setting-input" id="agiSetImgApiUrl" placeholder="https://api.example.com/v1/images/generations">
      </div>
      <div class="agi-setting-row">
        <span class="agi-setting-label">图片API密钥</span>
        <input type="password" class="agi-setting-input" id="agiSetImgApiKey" placeholder="sk-...">
      </div>
      <div style="border-top:1px solid var(--border);margin:16px 0"></div>
      <div style="font-size:15px;font-weight:600;margin-bottom:16px"><i class="fa-solid fa-eye"></i> 视觉模型设置（看图分析）</div>
      <div class="agi-setting-row">
        <span class="agi-setting-label">视觉API地址</span>
        <input type="text" class="agi-setting-input" id="agiSetVisionUrl" placeholder="https://api.example.com/v1/chat/completions">
      </div>
      <div class="agi-setting-row">
        <span class="agi-setting-label">视觉模型名</span>
        <input type="text" class="agi-setting-input" id="agiSetVisionModel" placeholder="如：gpt-4o / doubao-vision-pro / qwen-vl-plus">
      </div>
      <div class="agi-setting-row">
        <span class="agi-setting-label">视觉API密钥</span>
        <input type="password" class="agi-setting-input" id="agiSetVisionKey" placeholder="留空则复用对话密钥">
      </div>
      <div style="font-size:11px;opacity:.5;margin:-4px 0 12px">支持任何 OpenAI 兼容的多模态接口；填好后带图片的消息会自动走视觉模型。</div>
      <div style="border-top:1px solid var(--border);margin:16px 0"></div>
      <div style="font-size:15px;font-weight:600;margin-bottom:16px"><i class="fa-solid fa-database"></i> 记忆库设置</div>
      <div class="agi-setting-row">
        <span class="agi-setting-label">记忆库模式</span>
        <div style="display:flex;align-items:center;gap:8px">
          <span style="font-size:12px;opacity:.6">普通</span>
          <div class="vl-toggle" id="agiSetMemMode" onclick="this.classList.toggle('on');AGI.toggleMemoryMode()"></div>
          <span style="font-size:12px;opacity:.6">专业</span>
        </div>
      </div>
      <div style="border-top:1px solid var(--border);margin:16px 0"></div>
      <div style="font-size:15px;font-weight:600;margin-bottom:16px"><i class="fa-solid fa-key"></i> 多模型API密钥</div>
      <div class="agi-setting-row">
        <span class="agi-setting-label">DeepSeek Key</span>
        <input type="password" class="agi-setting-input" id="agiDsKey" placeholder="sk-...">
      </div>
      <div class="agi-setting-row">
        <span class="agi-setting-label">豆包 Key</span>
        <input type="password" class="agi-setting-input" id="agiDbKey" placeholder="...">
      </div>
      <div class="agi-setting-row">
        <span class="agi-setting-label">OpenClaw Key</span>
        <input type="password" class="agi-setting-input" id="agiOckKey" placeholder="...">
      </div>
      <div style="margin-top:16px;display:flex;gap:8px">
        <button class="agi-btn agi-btn-primary" onclick="AGI.saveSettings();saveAiKeys()"><i class="fa-solid fa-save"></i> 保存全部设置</button>
      </div>
      <div id="agiSetStatus" style="font-size:12px;opacity:.7;margin-top:10px;min-height:18px"></div>
    </div>
  </div>

  <!-- 终端子Tab -->
  <div id="aiSubPage-terminal" style="flex:1;display:none;overflow:hidden;flex-direction:column;padding:12px;gap:10px">
    <!-- 工具条 -->
    <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;flex-shrink:0">
      <span style="font-size:11px;padding:3px 10px;border-radius:999px;background:rgba(63,185,80,.12);color:#3fb950;border:1px solid rgba(63,185,80,.25)">● 已连接</span>
      <span id="termCwdChip" style="font-size:11px;opacity:.55;font-family:ui-monospace,Menlo,Consolas,monospace;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:44vw">~</span>
      <div style="flex:1"></div>
      <button class="gbtn" style="font-size:11px;padding:4px 10px" onclick="termCopyAll()"><i class="fa-solid fa-copy"></i> 复制</button>
      <button class="gbtn" style="font-size:11px;padding:4px 10px" onclick="clearTerminal2()"><i class="fa-solid fa-eraser"></i> 清屏</button>
    </div>
    <!-- 快捷命令 -->
    <div style="display:flex;gap:6px;overflow-x:auto;flex-shrink:0;padding-bottom:2px">
      <button onclick="runQuickCmd('pwd')" style="font-size:11px;padding:4px 10px;border-radius:999px;border:1px solid var(--border);background:rgba(255,255,255,.05);color:var(--text);cursor:pointer;white-space:nowrap">pwd</button>
      <button onclick="runQuickCmd('ls -la')" style="font-size:11px;padding:4px 10px;border-radius:999px;border:1px solid var(--border);background:rgba(255,255,255,.05);color:var(--text);cursor:pointer;white-space:nowrap">ls -la</button>
      <button onclick="runQuickCmd('df -h')" style="font-size:11px;padding:4px 10px;border-radius:999px;border:1px solid var(--border);background:rgba(255,255,255,.05);color:var(--text);cursor:pointer;white-space:nowrap">df -h</button>
      <button onclick="runQuickCmd('uname -a')" style="font-size:11px;padding:4px 10px;border-radius:999px;border:1px solid var(--border);background:rgba(255,255,255,.05);color:var(--text);cursor:pointer;white-space:nowrap">uname -a</button>
      <button onclick="runQuickCmd('python3 --version')" style="font-size:11px;padding:4px 10px;border-radius:999px;border:1px solid var(--border);background:rgba(255,255,255,.05);color:var(--text);cursor:pointer;white-space:nowrap">python3</button>
    </div>
    <!-- 控制台 -->
    <div style="flex:1;display:flex;flex-direction:column;border-radius:14px;border:1px solid var(--border);background:#0b0d12;overflow:hidden;min-height:0">
      <div style="display:flex;align-items:center;gap:6px;padding:8px 12px;border-bottom:1px solid rgba(255,255,255,.06);background:#11141b;flex-shrink:0">
        <span style="width:10px;height:10px;border-radius:50%;background:#ff5f56;display:inline-block"></span>
        <span style="width:10px;height:10px;border-radius:50%;background:#ffbd2e;display:inline-block"></span>
        <span style="width:10px;height:10px;border-radius:50%;background:#27c93f;display:inline-block"></span>
        <span style="margin-left:8px;font-size:11px;color:#8b949e">枫溪铃 · 终端</span>
      </div>
      <div id="terminalBody" style="flex:1;overflow-y:auto;padding:12px 14px;font-family:ui-monospace,Menlo,Consolas,'Courier New',monospace;font-size:12.5px;line-height:1.65;color:#c9d1d9;white-space:pre-wrap;word-break:break-word"></div>
      <div style="display:flex;align-items:center;gap:8px;padding:10px 12px;border-top:1px solid rgba(255,255,255,.06);background:#11141b;flex-shrink:0">
        <span id="terminalPrompt" style="color:#58a6ff;font-weight:600;white-space:nowrap;font-family:ui-monospace,monospace;font-size:12.5px">user@fengxiling:~$</span>
        <input type="text" id="terminalInput" autocomplete="off" spellcheck="false" placeholder="输入命令，回车执行…" style="flex:1;background:transparent;border:none;outline:none;color:#e6edf3;font-family:ui-monospace,monospace;font-size:12.5px">
      </div>
    </div>
  </div>

</div></div>

<div class="page" id="p-deploy"><div style="flex:1;display:flex;flex-direction:column;overflow:hidden">
  <!-- 顶部欢迎区 -->
  <div style="padding:28px 24px;background:linear-gradient(135deg, rgba(16,185,129,0.15), rgba(59,130,246,0.15));border-bottom:1px solid var(--border);text-align:center">
    <div style="font-size:3rem;margin-bottom:10px">🚀</div>
    <h1 style="font-size:1.8rem;margin:0 0 6px 0;background:linear-gradient(135deg, #10b981, #3b82f6);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text">一键部署 Harness</h1>
    <p style="margin:0;opacity:.7;font-size:14px">选择适合你的方式，快速开始使用 DeepSeek Harness</p>
  </div>

  <!-- 内容区 -->
  <div style="flex:1;overflow-y:auto;padding:20px 24px;display:flex;flex-direction:column;gap:16px">
    <!-- 方式一：在线试用 -->
    <div class="glass" style="padding:20px;border-left:4px solid #10b981">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:12px">
        <div>
          <span style="display:inline-block;padding:4px 10px;border-radius:6px;background:rgba(16,185,129,0.2);color:#10b981;font-size:12px;font-weight:600;margin-bottom:8px">推荐 · 零门槛</span>
          <h2 style="margin:0;font-size:1.1rem">方式一：在线试用 🌐</h2>
        </div>
        <i class="fa-solid fa-globe" style="font-size:1.5rem;opacity:.6"></i>
      </div>
      <p style="margin:0 0 12px 0;font-size:13px;opacity:.75">不用装任何东西，直接在浏览器里体验 Harness</p>
      <button class="gbtn" style="width:100%;justify-content:center;padding:12px;background:linear-gradient(135deg, #10b981, #059669)" onclick="navDeploy('https://deepseek.com/harness/')">
        <i class="fa-solid fa-arrow-up-right-from-square"></i> 立即在线体验
      </button>
    </div>

    <!-- 方式二：npm 安装 -->
    <div class="glass" style="padding:20px;border-left:4px solid #3b82f6">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:12px">
        <div>
          <span style="display:inline-block;padding:4px 10px;border-radius:6px;background:rgba(59,130,246,0.2);color:#3b82f6;font-size:12px;font-weight:600;margin-bottom:8px">推荐 · 开发者</span>
          <h2 style="margin:0;font-size:1.1rem">方式二：npm 一键安装 📦</h2>
        </div>
        <i class="fa-brands fa-npm" style="font-size:1.5rem;opacity:.6"></i>
      </div>
      <p style="margin:0 0 12px 0;font-size:13px;opacity:.75">有 Node.js 环境的话，一行命令搞定</p>
      <div style="background:rgba(0,0,0,0.3);border-radius:8px;padding:12px;font-family:monospace;font-size:13px;margin-bottom:12px;overflow-x:auto">
        <code style="color:#10b981">npx dsh@latest</code>
      </div>
      <button class="gbtn" style="width:100%;justify-content:center;padding:12px;background:linear-gradient(135deg, #3b82f6, #2563eb)" onclick="copyCmd('npx dsh@latest')">
        <i class="fa-regular fa-copy"></i> 复制命令
      </button>
    </div>

    <!-- 方式三：GitHub Codespaces -->
    <div class="glass" style="padding:20px;border-left:4px solid #8b5cf6">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:12px">
        <div>
          <span style="display:inline-block;padding:4px 10px;border-radius:6px;background:rgba(139,92,246,0.2);color:#8b5cf6;font-size:12px;font-weight:600;margin-bottom:8px">云端开发</span>
          <h2 style="margin:0;font-size:1.1rem">方式三：GitHub Codespaces ☁️</h2>
        </div>
        <i class="fa-solid fa-cloud" style="font-size:1.5rem;opacity:.6"></i>
      </div>
      <p style="margin:0 0 12px 0;font-size:13px;opacity:.75">用 GitHub 云端开发环境，手机也能玩</p>
      <button class="gbtn" style="width:100%;justify-content:center;padding:12px;background:linear-gradient(135deg, #8b5cf6, #7c3aed)" onclick="navDeploy('https://github.com/codespaces/new?repo=deepseek-ai/deepseek-harness')">
        <i class="fa-brands fa-github"></i> 在 Codespaces 中打开
      </button>
    </div>

    <!-- 方式四：下载桌面版 -->
    <div class="glass" style="padding:20px;border-left:4px solid #f59e0b">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:12px">
        <div>
          <span style="display:inline-block;padding:4px 10px;border-radius:6px;background:rgba(245,158,11,0.2);color:#f59e0b;font-size:12px;font-weight:600;margin-bottom:8px">桌面应用</span>
          <h2 style="margin:0;font-size:1.1rem">方式四：下载桌面版 💻</h2>
        </div>
        <i class="fa-solid fa-desktop" style="font-size:1.5rem;opacity:.6"></i>
      </div>
      <p style="margin:0 0 12px 0;font-size:13px;opacity:.75">有电脑的话，下载安装包直接安装</p>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
        <button class="gbtn" style="padding:10px;font-size:13px" onclick="navDeploy('https://github.com/deepseek-ai/deepseek-harness/releases')">
          <i class="fa-brands fa-windows"></i> Windows
        </button>
        <button class="gbtn" style="padding:10px;font-size:13px" onclick="navDeploy('https://github.com/deepseek-ai/deepseek-harness/releases')">
          <i class="fa-brands fa-apple"></i> macOS
        </button>
      </div>
    </div>

    <!-- 手机用户特别说明 -->
    <div class="glass" style="padding:20px;background:linear-gradient(135deg, rgba(236,72,153,0.1), rgba(168,85,247,0.1));border:1px solid rgba(236,72,153,0.2)">
      <h2 style="margin:0 0 10px 0;font-size:1rem;display:flex;align-items:center;gap:10px">
        <i class="fa-solid fa-mobile-screen" style="color:#ec4899"></i> 📱 手机用户怎么玩？
      </h2>
      <div style="font-size:13px;opacity:.8;line-height:1.7">
        <p style="margin:0 0 8px 0">没有电脑也没关系！推荐你用这两种方式：</p>
        <p style="margin:0 0 6px 0"><b style="color:#10b981">① 在线试用</b> — 直接打开官网就能用，最方便</p>
        <p style="margin:0 0 6px 0"><b style="color:#8b5cf6">② GitHub Codespaces</b> — 云端开发环境，手机浏览器就能操作</p>
        <p style="margin:0">等有电脑了再用 npm 或桌面版，体验更完整～</p>
      </div>
    </div>

    <!-- 学习资源 -->
    <div class="glass" style="padding:20px">
      <h2 style="margin:0 0 14px 0;font-size:1rem;display:flex;align-items:center;gap:10px">
        <i class="fa-solid fa-book-open" style="color:var(--accent)"></i> 学习资源
      </h2>
      <div style="display:flex;flex-direction:column;gap:8px">
        <button class="gbtn" style="justify-content:flex-start;padding:12px 16px;font-size:13px" onclick="navDeploy('https://deepseek-harness.github.io/deepseek-harness/guide/quick-start.html')">
          <i class="fa-solid fa-play" style="width:18px;color:#10b981"></i> 快速开始指南
        </button>
        <button class="gbtn" style="justify-content:flex-start;padding:12px 16px;font-size:13px" onclick="navDeploy('https://deepseek-harness.github.io/deepseek-harness/')">
          <i class="fa-solid fa-book" style="width:18px;color:#3b82f6"></i> 官方文档
        </button>
        <button class="gbtn" style="justify-content:flex-start;padding:12px 16px;font-size:13px" onclick="navDeploy('https://github.com/deepseek-ai/deepseek-harness/tree/main/examples')">
          <i class="fa-solid fa-lightbulb" style="width:18px;color:#f59e0b"></i> 示例项目
        </button>
        <button class="gbtn" style="justify-content:flex-start;padding:12px 16px;font-size:13px" onclick="navDeploy('https://github.com/deepseek-ai/deepseek-harness/discussions')">
          <i class="fa-solid fa-comments" style="width:18px;color:#8b5cf6"></i> 社区讨论
        </button>
      </div>
    </div>

    <!-- 底部信息 -->
    <div style="text-align:center;opacity:.5;font-size:12px;padding:10px">
      枫溪铃 × DeepSeek Harness 一键部署
    </div>
  </div>
</div></div>

<div class="page" id="p-ai"><div style="flex:1;display:flex;flex-direction:column;overflow:hidden">
  <!-- 经典版子页面：旧版 AI 助手 -->
  <div id="aiSubPage-classic" style="flex:1;display:flex;overflow:hidden;position:relative">
    <!-- 前往 DeepSeek Harness 页面的按钮 -->
    <button onclick="goHarnessChat()" style="position:absolute;top:8px;right:8px;z-index:20;font-size:11px;padding:6px 12px;border-radius:8px;border:1px solid var(--border);background:rgba(199,146,234,.2);color:var(--accent);cursor:pointer">
      <i class="fa-solid fa-rotate-left"></i> 前往 DeepSeek Harness
    </button>
    <div class="row" style="width:100%;height:100%">
      <!-- 左侧边栏：模型选择 + 记忆库 + 参数 -->
      <div style="width:280px;background:var(--card);border-right:1px solid var(--border);display:flex;flex-direction:column;padding:12px;gap:12px;overflow-y:auto">
        <b><i class="fa-solid fa-cube"></i> 选择模型</b>
        <div style="display:flex;flex-direction:column;gap:8px" id="models"></div>
        <hr style="border-color:var(--border)">
        <b><i class="fa-solid fa-memory"></i> 记忆库</b>
        <div class="glass" style="padding:8px;max-height:200px;overflow-y:auto;font-size:12px" id="memoryp">
          <button class="gbtn" style="font-size:12px" id="clrmem">清除记忆</button>
        </div>
        <hr style="border-color:var(--border)">
        <div style="display:flex;flex-direction:column;gap:8px;font-size:12px">
          <label>Temperature: <span id="tval">0.7</span></label>
          <input type="range" min="0" max="2" step=".1" value="0.7" id="temp" oninput="document.getElementById('tval').textContent=this.value">
          <label>Max Tokens: <span id="mtval">4096</span></label>
          <input type="range" min="256" max="8192" step="256" value="4096" id="mtok" oninput="document.getElementById('mtval').textContent=this.value">
        </div>
      </div>
      
      <!-- 右侧：聊天区 + 输入区 -->
      <div style="flex:1;display:flex;flex-direction:column;overflow:hidden">
        <!-- 聊天区 -->
        <div style="flex:1;overflow-y:auto;padding:24px;display:flex;flex-direction:column;gap:16px" id="aichat">
          <div class="msg ai">👋 欢迎使用枫溪铃AI多模型助手！<br>支持 DeepSeek / 豆包 / OpenClaw<br>请在设置页面配置API密钥后使用</div>
        </div>
        
        <!-- 输入区 -->
        <div style="padding:16px;border-top:1px solid var(--border);background:var(--card);display:flex;flex-direction:column;gap:8px;position:relative">
          <!-- +号弹出菜单 -->
          <div id="aiPlusMenu" style="display:none;position:absolute;bottom:100%;left:16px;right:16px;margin-bottom:8px;background:var(--card);border:1px solid var(--border);border-radius:12px;box-shadow:0 -4px 20px rgba(0,0,0,.3);z-index:10">
            <div style="padding:14px 16px;font-size:14px;opacity:.9;border-bottom:1px solid var(--border);display:flex;align-items:center;gap:8px">
              <i class="fa-solid fa-paperclip" style="font-size:16px"></i> 上传附件
            </div>
            <div style="padding:8px">
              <div class="plus-menu-item" onclick="aiMenuAction('upload')">
                <span style="font-size:20px">📁</span>
                <span style="flex:1">本地文件</span>
                <span style="opacity:.4">›</span>
              </div>
              <div class="plus-menu-item" onclick="aiMenuAction('image')">
                <span style="font-size:20px">🖼️</span>
                <span style="flex:1">图片</span>
                <span style="opacity:.4">›</span>
              </div>
              <div class="plus-menu-item" onclick="aiMenuAction('project')">
                <span style="font-size:20px">📂</span>
                <span style="flex:1">当前项目的文件</span>
                <span style="opacity:.4">›</span>
              </div>
              <div class="plus-menu-item" onclick="aiMenuAction('artifacts')">
                <span style="font-size:20px">🏗️</span>
                <span style="flex:1">我的产物</span>
                <span style="opacity:.4">›</span>
              </div>
            </div>
            <div style="height:6px;background:rgba(255,255,255,.03)"></div>
            <div style="padding:8px">
              <div class="plus-menu-item" onclick="aiMenuAction('commands')">
                <span style="font-size:20px">⚡</span>
                <span style="flex:1">命令</span>
                <span style="opacity:.4">›</span>
              </div>
              <div class="plus-menu-item" onclick="aiMenuAction('plugins')">
                <span style="font-size:20px">🧩</span>
                <span style="flex:1">插件</span>
                <span style="opacity:.4">›</span>
              </div>
              <div class="plus-menu-item" onclick="aiMenuAction('skills')">
                <span style="font-size:20px">🎯</span>
                <span style="flex:1">技能</span>
                <span style="opacity:.4">›</span>
              </div>
            </div>
          </div>
          
          <!-- 附件预览区 -->
          <div id="aiAttachPreview" style="display:none;flex-wrap:wrap;gap:6px"></div>
          
          <!-- 输入行 -->
          <div style="display:flex;gap:8px;align-items:center">
            <input type="file" id="aiFileInput" style="display:none" multiple accept="image/*,.txt,.pdf,.doc,.docx,.md,.csv,.json,.py,.js,.html,.css">
            <input type="file" id="aiImgInput" style="display:none" multiple accept="image/*" onchange="onAiFileSelected(this)">
            
            <!-- +号按钮 -->
            <button class="plus-btn" onclick="toggleAiPlusMenu()" title="更多功能" style="width:40px;height:40px;border-radius:12px;border:1px solid var(--border);background:rgba(0,0,0,.2);color:var(--text);cursor:pointer;display:flex;align-items:center;justify-content:center;flex-shrink:0">
              <i class="fa-solid fa-plus" style="font-size:18px"></i>
            </button>
            
            <!-- 输入框 -->
            <div style="flex:1;position:relative">
              <input class="ginput" style="width:100%;padding-right:100px" id="aiin" placeholder="输入消息，Shift+Enter换行...">
            </div>
            
            <!-- 模型选择 -->
            <select id="aiModelSel" style="background:rgba(255,255,255,.08);border:1px solid var(--border);border-radius:10px;padding:8px 10px;color:var(--text);font-size:12px;cursor:pointer">
              <option value="deepseek">DeepSeek</option>
              <option value="doubao">豆包AI</option>
              <option value="openclaw">OpenClaw</option>
            </select>
            
            <!-- 发送按钮 -->
            <button class="gbtn" id="aisend" style="background:linear-gradient(135deg, #4f46e5, #7c3aed);width:44px;height:44px;border-radius:12px;padding:0;display:flex;align-items:center;justify-content:center;cursor:pointer;border:none;color:#fff" onclick="sai()">
              <i class="fa-solid fa-arrow-up" style="font-size:16px"></i>
            </button>
            <button class="gbtn" id="aistop" style="display:none;background:#ef4444;width:44px;height:44px;border-radius:12px;padding:0;align-items:center;justify-content:center;cursor:pointer;border:none;color:#fff" onclick="if(S.ac)S.ac.abort()">
              <i class="fa-solid fa-stop" style="font-size:14px"></i>
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</div></div>

<div class="page" id="p-code"><div class="row">
<div style="flex:1;display:flex;flex-direction:column;gap:8px">
<div style="display:flex;gap:8px;align-items:center">
<select class="ginput" id="clang"><option value="javascript">JavaScript</option><option value="python">Python</option><option value="html">HTML</option><option value="css">CSS</option></select>
<button class="gbtn" id="run">▶运行</button>
<button class="gbtn" id="savecode">💾保存</button>
<button class="gbtn" id="clearcode">🗑清空</button>
<label class="gbtn" for="code-upload" style="cursor:pointer">📂上传</label>
<input type="file" id="code-upload" style="display:none" accept=".js,.py,.html,.css,.txt,.json">
<button class="gbtn" id="aicoding" style="background:rgba(199,146,234,.2);border-color:var(--accent)">🤖 AI编程</button>
</div>
<div id="ai-code-panel" class="glass" style="display:none;padding:12px;gap:8px;flex-direction:column">
<div style="display:flex;gap:8px;align-items:center">
<select class="ginput" id="ai-code-mode" style="font-size:12px">
<option value="generate">✨ 生成代码</option>
<option value="modify">✏️ 修改代码</option>
<option value="explain">📖 解释代码</option>
<option value="fix">🐛 修复Bug</option>
<option value="optimize">⚡ 优化代码</option>
</select>
<button class="gbtn" id="ai-code-run" style="font-size:12px;background:var(--accent);color:#fff">🚀 执行</button>
<button class="gbtn" id="ai-code-stop" style="font-size:12px;display:none">⏹ 停止</button>
<button class="gbtn" id="ai-code-close" style="font-size:12px">✕</button>
</div>
<textarea class="ginput" id="ai-code-prompt" placeholder="输入你的需求，例如：写一个冒泡排序算法..." style="width:100%;min-height:60px;resize:vertical;font-size:13px"></textarea>
<div id="ai-code-status" style="font-size:12px;opacity:.7">就绪</div>
</div>
<textarea class="cm" id="ceditor" placeholder="// 在此编写代码..." spellcheck="false"></textarea>
</div>
<div style="width:380px;display:flex;flex-direction:column;gap:16px">
<div class="glass" style="flex:1;display:flex;flex-direction:column">
<div style="display:flex;justify-content:space-between;align-items:center;padding:12px 16px;border-bottom:1px solid var(--border)"><b>输出</b><button class="gbtn" style="font-size:12px" id="clrout">清除</button></div>
<div class="out" id="output">运行结果在此显示...</div>
</div>
<div class="glass" style="padding:16px"><b style="margin-bottom:8px;display:block">代码片段</b><div id="snippets" style="max-height:200px;overflow-y:auto;font-size:13px"></div><button class="gbtn" style="margin-top:8px;font-size:12px" id="clrsnip">清除所有</button></div>
</div>
</div></div>

<div class="page" id="p-settings"><div style="flex:1;padding:24px 24px 80px 24px;overflow-y:auto;display:flex;flex-direction:column;gap:24px">
<div class="settings-page-title">
<h1><i class="fa-solid fa-gear"></i> 设置</h1>
<p>个性化你的专属播放器</p>
  <!-- 方形开发守则入口按钮（带箭头） -->
  <div class="dev-rules-entry">
    <button class="dev-rules-entry-btn" onclick="toggleDevRulesPanel()">
      <i class="fa-solid fa-scroll"></i> 开发守则
    </button>
    <div class="dev-rules-entry-arrow">
      <i class="fa-solid fa-chevron-down"></i>
    </div>
  </div>
  <!-- 樱花装饰 -->
  <div class="sakura-decoration">
    <div class="sakura-branch"></div>
    <div class="sakura-flower f1"></div>
    <div class="sakura-flower f2"></div>
    <div class="sakura-flower f3"></div>
    <div class="sakura-petal p1"></div>
    <div class="sakura-petal p2"></div>
    <div class="sakura-petal p3"></div>
    <div class="sakura-petal p4"></div>
    <div class="sakura-petal p5"></div>
  </div>
  
  <!-- 装饰光晕 -->
  <div class="deco-glow glow1"></div>
  <div class="deco-glow glow2"></div>

</div>
<div class="glass api-card" style="display:flex;flex-direction:column;padding:0;overflow:hidden">
<h2><i class="fa-solid fa-key"></i> API密钥配置</h2>
<div style="flex:1;overflow-y:auto;padding:0 24px 80px 24px;display:flex;flex-direction:column;gap:12px">
<div><label>DeepSeek API Key</label><input class="ginput" style="width:100%" id="dskey" type="password" placeholder="sk-..."></div>
<div><label>豆包 API Key</label><input class="ginput" style="width:100%" id="dbkey" type="password" placeholder="输入豆包密钥..."></div>
<div><label>OpenClaw API Key</label><input class="ginput" style="width:100%" id="ockey" type="password" placeholder="输入OpenClaw密钥..."></div>
<div><label>对话模型</label><select class="ginput" style="width:100%;height:40px;cursor:pointer;-webkit-appearance:none;appearance:none;background-image:url('data:image/svg+xml;utf8,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%2212%22 height=%2212%22 viewBox=%220 0 12 12%22><path fill=%22%23999%22 d=%22M6 8L1 3h10z%22/></svg>');background-repeat:no-repeat;background-position:right 12px center;padding-right:32px" id="modelSelect"><option value="deepseek-chat" selected>deepseek-chat（标准）</option><option value="deepseek-flash">deepseek-flash（快速）</option><option value="deepseek-v4-flash">deepseek-v4-flash（V4）</option><option value="deepseek-v4.1-flash">deepseek-v4.1-flash（最新，支持多模态）</option><option value="custom">自定义（在下方输入）</option></select></div>
<div id="customModelRow" style="display:none"><label>自定义模型名</label><input class="ginput" style="width:100%" id="customModel" placeholder="输入模型名称..."></div>
<button class="gbtn" id="savekeys">保存API密钥</button>
</div></div>
<div class="glass ui-card" style="display:flex;flex-direction:column;padding:0;overflow:hidden">
<h2 style="padding:24px 24px 16px 24px;flex-shrink:0;margin:0"><i class="fa-solid fa-palette"></i> 外观设置</h2>
<div style="flex:1;overflow-y:auto;padding:0 24px 80px 24px;display:flex;flex-direction:column;gap:12px;">
<div style="display:flex;justify-content:space-between;align-items:center"><span>深色模式</span><button class="gbtn" id="dmode">🌙 已开启</button></div>
<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
<span>主题选择</span>
<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
<button class="theme-btn" data-theme="classic" style="width:22px;height:22px;border-radius:50%;border:2px solid rgba(255,255,255,.3);background:#c792ea;cursor:pointer;transition:all .2s" title="经典紫" onclick="applyTheme('classic')"></button>
<button class="theme-btn" data-theme="ocean" style="width:22px;height:22px;border-radius:50%;border:2px solid rgba(255,255,255,.3);background:#4096ff;cursor:pointer;transition:all .2s" title="深海蓝" onclick="applyTheme('ocean')"></button>
<button class="theme-btn" data-theme="forest" style="width:22px;height:22px;border-radius:50%;border:2px solid rgba(255,255,255,.3);background:#52c41a;cursor:pointer;transition:all .2s" title="森系绿" onclick="applyTheme('forest')"></button>
<button class="theme-btn" data-theme="sunset" style="width:22px;height:22px;border-radius:50%;border:2px solid rgba(255,255,255,.3);background:#ff7a45;cursor:pointer;transition:all .2s" title="落日橙" onclick="applyTheme('sunset')"></button>
<button class="theme-btn" data-theme="sakura" style="width:22px;height:22px;border-radius:50%;border:2px solid rgba(255,255,255,.3);background:#eb2f96;cursor:pointer;transition:all .2s" title="樱花粉" onclick="applyTheme('sakura')"></button>
<button class="theme-btn" data-theme="cyber" style="width:22px;height:22px;border-radius:50%;border:2px solid rgba(255,255,255,.3);background:#00f0ff;cursor:pointer;transition:all .2s" title="赛博朋克" onclick="applyTheme('cyber')"></button>
</div>
</div>

<div style="display:flex;justify-content:space-between;align-items:center"><span>
<span style="font-size:13px;font-weight:600">字体颜色</span>
<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
<button class="text-color-btn" data-color="#f0f0f0" style="width:22px;height:22px;border-radius:50%;border:2px solid rgba(255,255,255,.3);background:#f0f0f0;cursor:pointer;transition:all .2s" title="默认白" onclick="setTextColor('#f0f0f0')"></button>
<button class="text-color-btn" data-color="#4096ff" style="width:22px;height:22px;border-radius:50%;border:2px solid rgba(255,255,255,.3);background:#4096ff;cursor:pointer;transition:all .2s" title="天空蓝" onclick="setTextColor('#4096ff')"></button>
<button class="text-color-btn" data-color="#52c41a" style="width:22px;height:22px;border-radius:50%;border:2px solid rgba(255,255,255,.3);background:#52c41a;cursor:pointer;transition:all .2s" title="森系绿" onclick="setTextColor('#52c41a')"></button>
<button class="text-color-btn" data-color="#faad14" style="width:22px;height:22px;border-radius:50%;border:2px solid rgba(255,255,255,.3);background:#faad14;cursor:pointer;transition:all .2s" title="落日黄" onclick="setTextColor('#faad14')"></button>
<button class="text-color-btn" data-color="#eb2f96" style="width:22px;height:22px;border-radius:50%;border:2px solid rgba(255,255,255,.3);background:#eb2f96;cursor:pointer;transition:all .2s" title="樱花粉" onclick="setTextColor('#eb2f96')"></button>
<button class="text-color-btn" data-color="#c792ea" style="width:22px;height:22px;border-radius:50%;border:2px solid rgba(255,255,255,.3);background:#c792ea;cursor:pointer;transition:all .2s" title="经典紫" onclick="setTextColor('#c792ea')"></button>
</div>
虚化程度</span><input type="range" min="0" max="40" value="20" id="blur" style="width:150px"><span id="bv">20px</span></div>
<div style="display:flex;justify-content:space-between;align-items:center"><span>饱和度</span><input type="range" min="50" max="300" value="180" id="sat" style="width:150px"><span id="sv">180%</span></div>

<div style="display:flex;justify-content:space-between;align-items:center"><span>背景模糊</span><input type="range" min="0" max="20" value="0" id="bgblur" style="width:150px"><span id="bgblurv">0px</span></div>
<div style="display:flex;justify-content:space-between;align-items:center"><span>背景遮罩</span><input type="range" min="0" max="100" value="0" id="bgmask" style="width:150px"><span id="bgmaskv">0%</span></div>
<div style="display:flex;justify-content:space-between;align-items:center"><span>卡片光晕</span><input type="range" min="0" max="30" value="0" id="cardglow" style="width:150px"><span id="cardglowv">0px</span></div>
<div style="display:flex;justify-content:space-between;align-items:center"><span>光晕透明度</span><input type="range" min="0" max="100" value="50" id="glowopacity" style="width:150px"><span id="glowopacityv">50%</span></div>
<div style="display:flex;justify-content:space-between;align-items:center"><span>自定义背景</span><label class="gbtn" for="bg-upload" style="font-size:12px">📷 上传图片</label><input type="file" id="bg-upload" accept="image/*"></div>
<div style="display:flex;justify-content:space-between;align-items:center">
<span>播放器大小</span>
<div style="display:flex;align-items:center;gap:8px">
<input type="range" min="0" max="100" value="0" id="playersize" style="width:150px">
<span id="psv" style="font-size:12px;min-width:40px">标准</span>
</div>
</div>

</div>
<div style="display:flex;justify-content:space-between;align-items:center"><span>重置外观</span><button class="gbtn" id="resettheme" style="font-size:12px">🔄 重置</button></div></div></div>

<div style="text-align:center;opacity:.5;font-size:12px;padding:20px">枫溪铃 V3.1.9 · 个性定制版 第一代</div>
</div></div>

<!-- 版本中心：右下角悬浮小卡片按钮 + 气泡 -->
<button id="fxl-vc-fab" type="button" title="版本管理中心" aria-label="版本管理中心" onclick="toggleVersionBubble(event)">
  <i class="fa-solid fa-cloud-arrow-down"></i>
</button>
<div id="fxl-vc-bubble" role="dialog" aria-label="版本管理中心">
  <div class="fxl-vc-bubble-head">
    <span><i class="fa-solid fa-cloud-arrow-down"></i> 版本管理中心</span>
    <span class="fxl-vc-bubble-ver">V3.1.9</span>
    <button type="button" class="fxl-vc-bubble-close" aria-label="关闭" onclick="closeVersionBubble(event)">✕</button>
  </div>
  <div class="fxl-vc-bubble-body">
<!-- 版本管理中心 -->
<div class="glass version-card" style="display:flex;flex-direction:column;padding:0;overflow:hidden;border:none">
  <!-- 头部横幅 -->
  <div class="vc-banner" style="background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);padding:24px;position:relative;overflow:hidden">
    <div style="position:absolute;top:-50%;right:-20%;width:200px;height:200px;background:rgba(255,255,255,0.1);border-radius:50%"></div>
    <div style="position:absolute;bottom:-30%;left:-10%;width:150px;height:150px;background:rgba(255,255,255,0.05);border-radius:50%"></div>
    <div style="position:relative;z-index:1">
      <div style="display:flex;align-items:center;gap:12px;margin-bottom:8px">
        <div style="width:40px;height:40px;background:rgba(255,255,255,0.2);border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:18px">
          <i class="fa-solid fa-cloud-arrow-down"></i>
        </div>
        <div>
          <div class="vc-title" style="font-size:18px;font-weight:700;color:white">版本管理中心</div>
          <div style="font-size:12px;opacity:.8">检查更新 · 下载历史版本</div>
        </div>
      </div>
      <div class="vc-badge" style="background:rgba(255,255,255,0.15);border-radius:10px;padding:10px 14px;display:inline-block;margin-top:8px">
        <span style="font-size:13px;color:white">当前版本：</span>
        <span style="font-size:15px;font-weight:700;color:white">V3.1.9 第一代</span>
      </div>
    </div>
  </div>
  
  <!-- 内容区 -->
  <div class="vc-body" style="flex:1;overflow-y:auto;padding:20px;display:flex;flex-direction:column;gap:16px">
    
    <!-- 检查更新按钮 -->
    <button class="version-update-btn" onclick="alert('正在检查更新...')" style="width:100%;padding:14px;background:linear-gradient(135deg,#4facfe,#00f2fe);border:none;border-radius:12px;color:white;font-size:14px;font-weight:600;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:8px;transition:all .2s;box-shadow:0 4px 15px rgba(79,172,254,0.3)">
      <i class="fa-solid fa-rotate"></i> 检查更新
    </button>
    
    <!-- 最新版本信息 -->
    <div class="vc-latest" style="background:rgba(76,175,80,0.1);border-radius:12px;padding:16px;border:1px solid rgba(76,175,80,0.2)">
      <div style="display:flex;align-items:center;gap:8px;margin-bottom:10px">
        <div style="width:28px;height:28px;background:rgba(76,175,80,0.2);border-radius:8px;display:flex;align-items:center;justify-content:center">
          <i class="fa-solid fa-check" style="color:#4caf50;font-size:12px"></i>
        </div>
        <span style="font-size:14px;font-weight:600;color:#4caf50">已是最新版本</span>
      </div>
      <div style="font-size:12px;opacity:.7;line-height:1.6;padding-left:36px">
        当前已是最新版本，无需更新。<br>
        如有新版本，此处会自动提醒。
      </div>
    </div>
    
    <!-- 分隔线 -->
    <div style="display:flex;align-items:center;gap:12px;margin:4px 0">
      <div style="flex:1;height:1px;background:rgba(255,255,255,0.1)"></div>
      <span style="font-size:12px;opacity:.5">历史版本</span>
      <div style="flex:1;height:1px;background:rgba(255,255,255,0.1)"></div>
    </div>
    
    <!-- 历史版本列表 -->
    <div style="display:flex;flex-direction:column;gap:10px">
      <!-- V3.1.9 -->
      <div class="vc-item" style="background:rgba(255,255,255,0.03);border-radius:12px;padding:14px;display:flex;justify-content:space-between;align-items:center;border:1px solid rgba(74,158,255,0.3)">
        <div style="flex:1">
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">
            <span style="font-size:14px;font-weight:600">V3.1.9 第一代</span>
            <span style="background:rgba(74,158,255,0.2);color:#4a9eff;font-size:10px;padding:2px 8px;border-radius:10px">当前</span>
          </div>
          <div style="font-size:11px;opacity:.6">在线影视版 · 搜索/播放/选集</div>
        </div>
        <button class="vc-dl" style="padding:8px 16px;background:rgba(74,158,255,0.2);border:none;border-radius:8px;color:#4a9eff;font-size:12px;cursor:pointer" onclick="alert('已是最新版本')">下载</button>
      </div>
      
      <!-- V3.1.5 -->
      <div class="vc-item" style="background:rgba(255,255,255,0.03);border-radius:12px;padding:14px;display:flex;justify-content:space-between;align-items:center">
        <div style="flex:1">
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">
            <span style="font-size:14px;font-weight:600">V3.1.5 第一代</span>
          </div>
          <div style="font-size:11px;opacity:.6">极速缓存 · 断点续播 · 后台预缓存</div>
        </div>
        <button class="vc-dl" style="padding:8px 16px;background:rgba(255,255,255,0.1);border:none;border-radius:8px;color:white;font-size:12px;cursor:pointer;opacity:.7" onclick="alert('历史版本下载即将上线')">下载</button>
      </div>
      
      <!-- V3.1.2 -->
      <div class="vc-item" style="background:rgba(255,255,255,0.03);border-radius:12px;padding:14px;display:flex;justify-content:space-between;align-items:center">
        <div style="flex:1">
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">
            <span style="font-size:14px;font-weight:600">V3.1.2 第一代</span>
          </div>
          <div style="font-size:11px;opacity:.6">AI助手版 · 对话/文件/图片</div>
        </div>
        <button class="vc-dl" style="padding:8px 16px;background:rgba(255,255,255,0.1);border:none;border-radius:8px;color:white;font-size:12px;cursor:pointer;opacity:.7" onclick="alert('历史版本下载即将上线')">下载</button>
      </div>
      
      <!-- V3.1.1 -->
      <div class="vc-item" style="background:rgba(255,255,255,0.03);border-radius:12px;padding:14px;display:flex;justify-content:space-between;align-items:center">
        <div style="flex:1">
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">
            <span style="font-size:14px;font-weight:600">V3.1.1 第一代</span>
          </div>
          <div style="font-size:11px;opacity:.6">基础版 · 音乐/语音/记忆</div>
        </div>
        <button class="vc-dl" style="padding:8px 16px;background:rgba(255,255,255,0.1);border:none;border-radius:8px;color:white;font-size:12px;cursor:pointer;opacity:.7" onclick="alert('历史版本下载即将上线')">下载</button>
      </div>
      
      <!-- V3.1.0 -->
      <div class="vc-item" style="background:rgba(255,255,255,0.03);border-radius:12px;padding:14px;display:flex;justify-content:space-between;align-items:center">
        <div style="flex:1">
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">
            <span style="font-size:14px;font-weight:600">V3.1.0 第一代</span>
          </div>
          <div style="font-size:11px;opacity:.6">初版 · 音乐播放器</div>
        </div>
        <button class="vc-dl" style="padding:8px 16px;background:rgba(255,255,255,0.1);border:none;border-radius:8px;color:white;font-size:12px;cursor:pointer;opacity:.7" onclick="alert('历史版本下载即将上线')">下载</button>
      </div>
    </div>
    
    <!-- 底部说明 -->
    <div class="vc-note" style="text-align:center;opacity:.4;font-size:11px;margin-top:8px">
      <i class="fa-solid fa-info-circle"></i> 历史版本下载功能即将上线
    </div>
    
  </div>
</div>
  </div>
</div>
<script>
function toggleVersionBubble(ev){{
  if(ev) ev.stopPropagation();
  var b=document.getElementById('fxl-vc-bubble');
  var f=document.getElementById('fxl-vc-fab');
  if(!b) return;
  var on=b.classList.toggle('on');
  if(f) f.classList.toggle('on', on);
}}
function closeVersionBubble(ev){{
  if(ev) ev.stopPropagation();
  var b=document.getElementById('fxl-vc-bubble');
  var f=document.getElementById('fxl-vc-fab');
  if(b) b.classList.remove('on');
  if(f) f.classList.remove('on');
}}
document.addEventListener('click', function(e){{
  var b=document.getElementById('fxl-vc-bubble');
  var f=document.getElementById('fxl-vc-fab');
  if(!b || !b.classList.contains('on')) return;
  if(b.contains(e.target) || (f && f.contains(e.target))) return;
  b.classList.remove('on');
  if(f) f.classList.remove('on');
}}, true);
document.addEventListener('keydown', function(e){{ if(e.key==='Escape') closeVersionBubble(); }});
// 【V3.1.9】版本按钮与气泡只在设置页出现，不污染其它页面
function syncVersionFab(){{
  var s=document.getElementById('p-settings');
  var show=!!(s && s.classList.contains('on'));
  var f=document.getElementById('fxl-vc-fab');
  var b=document.getElementById('fxl-vc-bubble');
  if(f) f.style.display = show ? 'flex' : 'none';
  if(!show && b){{
    b.classList.remove('on');
    if(f) f.classList.remove('on');
  }}
}}
(function(){{
  function boot(){{
    var s=document.getElementById('p-settings');
    if(s && window.MutationObserver){{
      try{{ new MutationObserver(syncVersionFab).observe(s, {{attributes:true, attributeFilter:['class']}}); }}catch(e){{}}
    }}
    document.addEventListener('click', function(e){{
      var t=e.target && e.target.closest ? e.target.closest('.tab') : null;
      if(t) setTimeout(syncVersionFab, 0);
    }}, true);
    syncVersionFab();
  }}
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
}})();
</script>

<audio id="audio" preload="metadata"></audio>
<!-- 最大模式控制按钮 -->
<button class="max-control-btn max-restore-btn" onclick="$('playersize').value=0;$('playersize').dispatchEvent(new Event('input'))" title="恢复标准大小">
  <i class="fa-solid fa-compress"></i>
</button>
<button class="max-control-btn max-playlist-btn" onclick="toggleMaxPlaylist()" title="播放列表">
  <i class="fa-solid fa-list"></i>
</button>

<div id="full-lyric" >
  <button id="full-lyric-close" onclick="toggleFullLyric()">×</button>
  <div id="full-lyric-title">歌曲标题</div>
  <div id="full-lyric-artist">歌手</div>
  <div id="full-lyric-content"></div>
</div>
<!-- 最大模式下的歌曲列表切换按钮 -->
<button class="playlist-toggle-btn" onclick="toggleMaxPlaylist()" title="显示/隐藏歌曲列表">
  <i class="fa-solid fa-list"></i>
</button>

<!-- 开发守则侧边面板遮罩 -->
<div class="dev-rules-overlay" id="devRulesOverlay" onclick="toggleDevRulesPanel()"></div>

<!-- 开发守则侧边面板 -->
<div class="dev-rules-panel" id="devRulesPanel">
  <div class="dev-rules-panel-header">
    <h2><i class="fa-solid fa-scroll"></i> 开发守则</h2>
    <button class="dev-rules-panel-close" onclick="toggleDevRulesPanel()" title="关闭">
      <i class="fa-solid fa-xmark"></i>
    </button>
  </div>
  <div class="dev-rules-panel-content">
    <!-- 项目愿景 -->
    <div class="rule-item" style="background:rgba(74,158,255,0.1);border-left:3px solid #4a9eff">
      <span class="rule-num">🎯</span>
      <span class="rule-text"><strong>项目愿景：</strong>把枫溪铃从音乐播放器升级成<strong>万能工作台</strong>，此工作台非彼工作台，是万能的。前端负责做动态，后端负责抓取数据，前后端都是万能的。</span>
    </div>
    
    <!-- 核心理念 -->
    <div class="rule-item" style="background:rgba(74,158,255,0.05)">
      <span class="rule-num">💡</span>
      <span class="rule-text"><strong>核心理念：</strong>不用手机root，直接在浏览器里运行，自己就可以在网上随便摆弄。用户只负责做搜集，喜欢收集东西，将它们通通都放在一起。</span>
    </div>
    
    <!-- AI管理站 -->
    <div class="rule-item" style="background:rgba(74,158,255,0.05)">
      <span class="rule-num">🤖</span>
      <span class="rule-text"><strong>AI管理站：</strong>背后直接做一个AI管理站，管理所有的东西。通过悬浮按钮跟AI对话，想要什么直接让它跳转。用户说"我想听音乐"就跳音乐，说"我想看千与千寻"就搜索播放。</span>
    </div>
    
    <!-- 首创功能 -->
    <div class="rule-item" style="background:rgba(255,193,7,0.1);border-left:3px solid #ffc107">
      <span class="rule-num">🏆</span>
      <span class="rule-text"><strong>首创功能：</strong>用户是<strong>第一个用AI辅助寻找视频数据源</strong>的人。一般人找源都是手动抓包一个个测，用户直接让AI帮找源，并发测试，自动筛选可用源。</span>
    </div>
    
    <!-- 超时问题解决 -->
    <div class="rule-item" style="background:rgba(255,193,7,0.05)">
      <span class="rule-num">⏱️</span>
      <span class="rule-text"><strong>超时问题解决思路：</strong>遇到超时不要往小的方向缩（减少源、减少时间），要<strong>往大的方向推</strong>（增加超时时间，给后端足够时间并发请求所有源）。前端40秒，后端30秒，单个源15秒。</span>
    </div>
    
    <!-- 开源精神 -->
    <div class="rule-item" style="background:rgba(76,175,80,0.1);border-left:3px solid #4caf50">
      <span class="rule-num">📖</span>
      <span class="rule-text"><strong>开源精神：</strong>这个代码谁都可以用，不管是谁。但是不是自己的就不是自己的，别人永远都会停更，所有人都会停更。但<strong>做过的东西，它会永远存在</strong>。</span>
    </div>
    
    <!-- 收集癖 -->
    <div class="rule-item" style="background:rgba(76,175,80,0.05)">
      <span class="rule-num">📦</span>
      <span class="rule-text"><strong>收集癖：</strong>用户有个爱好，喜欢收集东西，并且可以将它们通通都放在一起。音乐、影视、AI、语音、记忆...通通塞进枫溪铃，一个页面搞定。</span>
    </div>
    
    <!-- 分隔线 -->
    <div style="height:1px;background:rgba(255,255,255,0.1);margin:12px 0"></div>
    
    <!-- 已完成功能 -->
    <div class="rule-item" style="background:rgba(76,175,80,0.1)">
      <span class="rule-num">✅</span>
      <span class="rule-text"><strong>已完成功能清单：</strong></span>
    </div>
    <div class="rule-item">
      <span class="rule-num">1</span>
      <span class="rule-text">音乐播放（本地+在线）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">2</span>
      <span class="rule-text">在线影视（搜索、播放、选集、详情）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">3</span>
      <span class="rule-text">AI助手（对话、文件、图片）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">4</span>
      <span class="rule-text">语音系统 + 人声字库</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">5</span>
      <span class="rule-text">记忆库（文件库、图片库）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">6</span>
      <span class="rule-text">搜索历史（最近搜索、热门推荐）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">7</span>
      <span class="rule-text">观看记录（继续观看、全部记录）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">8</span>
      <span class="rule-text">观影分析（时间筛选、统计卡片、趋势图）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">9</span>
      <span class="rule-text">AI智能找源（DeepSeek API）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">10</span>
      <span class="rule-text">内置浏览器</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">11</span>
      <span class="rule-text">代码编辑器</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">12</span>
      <span class="rule-text">Harness + 一键部署</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">13</span>
      <span class="rule-text">预制推荐框架（打开页面就有内容）</span>
    </div>
    
    <!-- 分隔线 -->
    <div style="height:1px;background:rgba(255,255,255,0.1);margin:12px 0"></div>
    
    <!-- 待开发功能 -->
    <div class="rule-item" style="background:rgba(255,152,0,0.1)">
      <span class="rule-num">⏳</span>
      <span class="rule-text"><strong>待开发功能清单：</strong></span>
    </div>
    <div class="rule-item">
      <span class="rule-num">1</span>
      <span class="rule-text">分类筛选功能（UI有了，功能还没做）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">2</span>
      <span class="rule-text">电视剧页面（现在是"即将上线"）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">3</span>
      <span class="rule-text">短剧页面（现在是"即将上线"）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">4</span>
      <span class="rule-text">AI管理站（统一管理所有功能和数据）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">5</span>
      <span class="rule-text">悬浮AI按钮（语音指挥，自动跳转）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">6</span>
      <span class="rule-text">4K/2K画质支持</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">7</span>
      <span class="rule-text">AI补帧（720P秒变4K 120帧）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">8</span>
      <span class="rule-text">实时超高清增强</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">9</span>
      <span class="rule-text">演员真实头像（现在是首字母）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">10</span>
      <span class="rule-text">剧照真实展示（现在是占位符）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">11</span>
      <span class="rule-text">多播放源真正切换（现在只有默认/备用）</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">12</span>
      <span class="rule-text"><strong>AI自动去广告</strong>（未来功能）：视频源进入枫溪铃后，AI管理站自动识别并裁剪广告片段，重新处理后实时同步给播放器播放。进来带广告，出去是干净的！</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">13</span>
      <span class="rule-text"><strong>开源信息收集器</strong>（未来功能）：在内置浏览器里收集所有开源信息，搜索、收藏、关注开源项目，看到好的代码直接用到枫溪铃里。正循环：收集开源→增强枫溪铃→收集更多！</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">14</span>
      <span class="rule-text"><strong>内置更新下载</strong>：每次更新都在枫溪铃里面放下载链接，用户点击直接下载最新版本，不用每次找AI要压缩包。还能显示版本号、更新日志、自动检查更新。</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">15</span>
      <span class="rule-text"><strong>版本管理中心</strong>（设置标签内）：能审查版本、能下载、还能找到以前所有的压缩包。历史版本列表，想下哪个下哪个，想回退就回退。更新日志、版本号、下载按钮全在里面。</span>
    </div>
    
    <!-- 分隔线 -->
    <div style="height:1px;background:rgba(255,255,255,0.1);margin:12px 0"></div>
    
    <!-- 技术架构 -->
    <div class="rule-item" style="background:rgba(156,39,176,0.1)">
      <span class="rule-num">🏗️</span>
      <span class="rule-text"><strong>技术架构：</strong></span>
    </div>
    <div class="rule-item">
      <span class="rule-num">前端</span>
      <span class="rule-text">HTML+CSS+JS，一万多行，负责做动态UI和交互</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">后端</span>
      <span class="rule-text">Python，负责抓取数据、跑AI、处理语音</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">通信</span>
      <span class="rule-text">前后端分离，通过REST API连接</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">存储</span>
      <span class="rule-text">localStorage保存用户数据，本地文件保存媒体</span>
    </div>
    
    <!-- 分隔线 -->
    <div style="height:1px;background:rgba(255,255,255,0.1);margin:12px 0"></div>
    
    <!-- 开发守则 -->
    <div class="rule-item" style="background:rgba(244,67,54,0.1)">
      <span class="rule-num">📋</span>
      <span class="rule-text"><strong>开发守则（必须遵守）：</strong></span>
    </div>
    <div class="rule-item">
      <span class="rule-num">1</span>
      <span class="rule-text">不破坏原有功能，新功能单独实现</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">2</span>
      <span class="rule-text">好的功能直接复用，不重新写避免写坏</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">3</span>
      <span class="rule-text">在最新版本基础上修复，绝不倒退版本</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">4</span>
      <span class="rule-text">界面布局要精准，严禁错位重叠失效</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">5</span>
      <span class="rule-text">改CSS前先核对结构，确认选择器准确</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">6</span>
      <span class="rule-text">布局修改横竖屏都要检查，互不影响</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">7</span>
      <span class="rule-text">没彻底搞清楚问题，绝不发包</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">8</span>
      <span class="rule-text">改完生成真实页面测试，不只编译</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">9</span>
      <span class="rule-text">f-string花括号双重检查，确保运行不报错</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">10</span>
      <span class="rule-text">发版前三步测试：Python → JS → 布局</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">11</span>
      <span class="rule-text">小问题不单独发版，等大更新一起修</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">12</span>
      <span class="rule-text">压缩包命名规范：版本号+代数+更新说明</span>
    </div>
    
    <!-- 分隔线 -->
    <div style="height:1px;background:rgba(255,255,255,0.1);margin:12px 0"></div>
    
    <!-- 重要对话记录 -->
    <div class="rule-item" style="background:rgba(0,188,212,0.1)">
      <span class="rule-num">💬</span>
      <span class="rule-text"><strong>重要对话记录：</strong></span>
    </div>
    <div class="rule-item">
      <span class="rule-num">📝</span>
      <span class="rule-text">"千与千寻好看，爱看。" —— 用户在自己做的播放器里看千与千寻</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">📝</span>
      <span class="rule-text">"千寻她在四分二十多秒之间进这个涵洞的时候，她在害怕。" —— 用户看得很仔细</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">📝</span>
      <span class="rule-text">"我应该是第一个用AI辅助寻找数据源的人。" —— 用户的首创</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">📝</span>
      <span class="rule-text">"要不是我想出来那一招，你和deepseek都还想不到，往大的方向去推。" —— 超时问题的解决思路</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">📝</span>
      <span class="rule-text">"所有人都会停更，但我做过的东西，它会永远存在。" —— 创造的意义</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">📝</span>
      <span class="rule-text">"我这人吧有个爱好，喜欢收集东西，并且还可以将它们通通都放在一起。" —— 收集癖</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">📝</span>
      <span class="rule-text">"这只是一个长一点的代码而已。" —— 用户的谦虚</span>
    </div>
    <div class="rule-item">
      <span class="rule-num">📝</span>
      <span class="rule-text">"踩过的坑比屎还多。" —— 开发一年多的感慨</span>
    </div>
  </div>
  <div class="dev-rules-panel-footer">
    枫溪铃 V3.1.9 · 第一代
  </div>
</div>
<script>

// 开发守则折叠切换
function toggleDevRules() {{
  var card = document.querySelector('.dev-rules-card');
  if (card) {{
    card.classList.toggle('collapsed');
  }}
}}

// 开发守则侧边面板切换
function toggleDevRulesPanel() {{
  var panel = document.getElementById('devRulesPanel');
  var overlay = document.getElementById('devRulesOverlay');
  if (panel && overlay) {{
    panel.classList.toggle('open');
    overlay.classList.toggle('show');
    // 禁止背景滚动
    if (panel.classList.contains('open')) {{
      document.body.style.overflow = 'hidden';
    }} else {{
      document.body.style.overflow = '';
    }}
  }}
}}
var C={cfg};
var ML={mjs};var TL={tjs};var VL={vjs};var VT={vtjs};
var $=function(id) {{ return document.getElementById(id); }};
var S={{ci:-1,pm:'order',vol:.8,spd:1,fav:JSON.parse(localStorage.fav||'[]'),hist:JSON.parse(localStorage.hist||'[]'),pl:JSON.parse(localStorage.pl||'[]'),ly:[],dark:!0,mobile:!1,blur:20,sat:180,bgBlur:0,bgMaskOpacity:0,cardGlow:0,glowOpacity:.5,customBg:null,playerSize:parseInt(localStorage.playerSize||0),sleepT:null,sleepM:0,cm:'deepseek',mem:JSON.parse(localStorage.mem||'[]'),keys:JSON.parse(localStorage.keys||'{{}}'),snip:JSON.parse(localStorage.snip||'[]'),gen:!1,ac:null}};
// 预设主题
var THEMES = {{
  classic: {{
    name: '经典紫',
    bg: '#1a1a2e',
    card: 'rgba(255,255,255,.08)',
    input: 'rgba(255,255,255,.15)',
    border: 'rgba(255,255,255,.2)',
    text: '#f0f0f0',
    accent: '#c792ea',
    glow: 'rgba(199,146,234,.5)'
  }},
  ocean: {{
    name: '深海蓝',
    bg: '#142538',
    card: 'rgba(100,150,255,.1)',
    input: 'rgba(100,150,255,.15)',
    border: 'rgba(100,180,255,.25)',
    text: '#e0e8f0',
    accent: '#4096ff',
    glow: 'rgba(64,150,255,.5)'
  }},
  forest: {{
    name: '森系绿',
    bg: '#142b16',
    card: 'rgba(100,200,100,.1)',
    input: 'rgba(100,200,100,.15)',
    border: 'rgba(100,220,100,.25)',
    text: '#e6f7e9',
    accent: '#52c41a',
    glow: 'rgba(82,196,26,.5)'
  }},
  sunset: {{
    name: '落日橙',
    bg: '#2a1510',
    card: 'rgba(255,150,100,.1)',
    input: 'rgba(255,150,100,.15)',
    border: 'rgba(255,150,50,.25)',
    text: '#f0e0d8',
    accent: '#ff7a45',
    glow: 'rgba(255,122,69,.5)'
  }},
  sakura: {{
    name: '樱花粉',
    bg: '#2a101a',
    card: 'rgba(255,150,200,.1)',
    input: 'rgba(255,150,200,.15)',
    border: 'rgba(255,130,190,.25)',
    text: '#f0d8e4',
    accent: '#eb2f96',
    glow: 'rgba(235,47,150,.5)'
  }},
  cyber: {{
    name: '赛博朋克',
    bg: '#0a0514',
    card: 'rgba(0,240,255,.08)',
    input: 'rgba(0,240,255,.12)',
    border: 'rgba(0,240,255,.3)',
    text: '#d0d0ff',
    accent: '#00f0ff',
    glow: 'rgba(0,240,255,.6)'
  }}
}};

function applyTheme(key){{
  var t=THEMES[key];
  if(!t)return;
  var r=document.documentElement;
  r.style.setProperty('--bg',t.bg);
  r.style.setProperty('--card',t.card);
  r.style.setProperty('--input',t.input);
  r.style.setProperty('--border',t.border);
  r.style.setProperty('--text',t.text);
  r.style.setProperty('--accent',t.accent);
  r.style.setProperty('--glow-color',t.glow);
  localStorage.theme=key;
  document.querySelectorAll('.theme-btn').forEach(b=>{{
    b.classList.toggle('active',b.dataset.theme===key);
  }});
}}

function setTextColor(color){{
  document.documentElement.style.setProperty('--text', color);
  localStorage.textColor = color;
  // 更新按钮选中状态
  document.querySelectorAll('.text-color-btn').forEach(b=>{{
    b.classList.toggle('active', b.dataset.color === color);
  }});
}}

function ft(s){{if(isNaN(s))return'00:00';var m=Math.floor(s/60),sc=Math.floor(s%60);return`${{m.toString().padStart(2,'0')}}:${{sc.toString().padStart(2,'0')}}`}}
function sv(k,v){{localStorage[k]=JSON.stringify(v)}}
function pm(i){{if(i<0||i>=ML.length)return;S.ci=i;ah(i);$('audio').src=ML[i];$('audio').load();$('mtitle').textContent=TL[i];$('cover').style.backgroundImage='';$('cover').innerHTML='<i class="fa-solid fa-music"></i>';$('martist').textContent='加载中...';$('full-lyric-title').textContent=TL[i];$('full-lyric-artist').textContent='枫溪铃音乐';if($('play-title')){{$('play-title').textContent=TL[i];$('play-artist').textContent='加载中...';$('play-cover').style.backgroundImage='';$('play-cover').innerHTML='<i class="fa-solid fa-music"></i>';}}$('audio').play().then(()=>{{$('picon').className='fa-solid fa-pause';if($('play-picon'))$('play-picon').className='fa-solid fa-pause';uf()}}).catch(()=>{{}});ll(TL[i]);um();updatePlayList()}}
function tp(){{if(S.ci<0&&ML.length>0){{pm(0);return}}if($('audio').paused)$('audio').play();else $('audio').pause();$('picon').className=$('audio').paused?'fa-solid fa-play':'fa-solid fa-pause'}}
function pn(){{
  if(S.pm=='single'){{
    $('audio').currentTime=0;
    $('audio').play();
    return
  }}
  // 在线模式
  if(currentPlaylistTab==='online' && onlineSongs.length>0){{
    var idx=onlineSongs.findIndex(s=>s.url===ML[S.ci]);
    var next;
    if(S.pm==='shuffle'){{
      next=Math.floor(Math.random()*onlineSongs.length);
    }}else{{
      next=idx+1;
      if(next>=onlineSongs.length)next=0;
    }}
    playOnlineSong(next);
    return;
  }}
  // 获取当前列表
  var list=[];
  for(var i=0;i<ML.length;i++)list.push(i);
  // 专辑筛选
  if(currentPlaylist>=0 && currentPlaylist<S.pl.length){{
    list=S.pl[currentPlaylist].songs;
  }}
  // 收藏筛选
  if(currentPlaylistTab==='fav'){{
    list=list.filter(i=>S.fav.includes(i));
  }}
  if(list.length===0){{
    var n=S.pm=='shuffle'?Math.floor(Math.random()*ML.length):S.ci+1;
    if(n>=ML.length)n=0;
    pm(n);
    return;
  }}
  var pos=list.indexOf(S.ci);
  if(pos===-1)pos=0;
  var nextPos;
  if(S.pm==='shuffle'){{
    nextPos=Math.floor(Math.random()*list.length);
  }}else{{
    nextPos=pos+1;
    if(nextPos>=list.length)nextPos=0;
  }}
  pm(list[nextPos]);
}}
function pp(){{
  // 在线模式
  if(currentPlaylistTab==='online' && onlineSongs.length>0){{
    var idx=onlineSongs.findIndex(s=>s.url===ML[S.ci]);
    var prev;
    if(S.pm==='shuffle'){{
      prev=Math.floor(Math.random()*onlineSongs.length);
    }}else{{
      prev=idx-1;
      if(prev<0)prev=onlineSongs.length-1;
    }}
    playOnlineSong(prev);
    return;
  }}
  // 获取当前列表
  var list=[];
  for(var i=0;i<ML.length;i++)list.push(i);
  // 专辑筛选
  if(currentPlaylist>=0 && currentPlaylist<S.pl.length){{
    list=S.pl[currentPlaylist].songs;
  }}
  // 收藏筛选
  if(currentPlaylistTab==='fav'){{
    list=list.filter(i=>S.fav.includes(i));
  }}
  if(list.length===0){{
    var p=S.ci-1;
    if(p<0)p=ML.length-1;
    pm(p);
    return;
  }}
  var pos=list.indexOf(S.ci);
  if(pos===-1)pos=0;
  var prevPos;
  if(S.pm==='shuffle'){{
    prevPos=Math.floor(Math.random()*list.length);
  }}else{{
    prevPos=pos-1;
    if(prevPos<0)prevPos=list.length-1;
  }}
  pm(list[prevPos]);
}}

function scrollToCurrent(){{
  // 找到歌曲列表容器
  var list = document.getElementById('mlist');
  if(!list) return;
  
  // 先找有active类的歌曲（全部/收藏/专辑模式）
  var active = list.querySelector('.song-item.active');
  
  // 在线模式特殊处理
  if(!active && typeof currentPlaylistTab !== 'undefined' && currentPlaylistTab === 'online' && typeof onlineSongs !== 'undefined'){{
    var currentUrl = document.querySelector('audio')?.src;
    if(currentUrl){{
      var idx = -1;
      for(var i=0; i<onlineSongs.length; i++){{
        if(onlineSongs[i].url === currentUrl){{
          idx = i;
          break;
        }}
      }}
      if(idx >= 0){{
        var items = list.querySelectorAll('.song-item');
        if(items[idx]) active = items[idx];
      }}
    }}
  }}
  
  if(active){{
    // 平滑滚动到中间位置
    active.scrollIntoView({{
      behavior: 'smooth',
      block: 'center'
    }});
    
    // 高亮闪烁一下
    var origBg = active.style.background;
    active.style.background = 'rgba(199,146,234,.35)';
    setTimeout(()=>{{
      active.style.background = origBg;
    }}, 900);
  }}
}}
// 播放页定位函数
function scrollToCurrentPlay(){{
  var list = document.getElementById('play-list');
  if(!list) return;
  var active = list.querySelector('.song-item.active');
  if(active){{
    // 平滑滚动到中间位置
    active.scrollIntoView({{
      behavior: 'smooth',
      block: 'center'
    }});
    var origBg = active.style.background;
    active.style.background = 'rgba(199,146,234,.35)';
    setTimeout(()=>{{
      active.style.background = origBg;
    }}, 900);
  }}
}}

function uf(){{var f=S.fav.includes(S.ci);$('favi').className=f?'fa-solid fa-heart':'fa-regular fa-heart'}}
function tf(){{if(S.ci<0)return;if(S.fav.includes(S.ci))S.fav=S.fav.filter(i=>i!==S.ci);else S.fav.push(S.ci);sv('fav',S.fav);uf();um()}}
function ah(i){{S.hist=S.hist.filter(x=>x!==i);S.hist.unshift(i);if(S.hist.length>200)S.hist.pop();sv('hist',S.hist);uh()}}
function uh(){{$('hist').innerHTML=S.hist.slice(0,20).map(i=>`<div onclick="pm(${{i}})" style="padding:6px 8px;cursor:pointer;border-radius:4px;font-size:13px">${{TL[i]||'未知'}}</div>`).join('')||'<div style="text-align:center;opacity:.5">暂无</div>'}}
async function ll(t){{S.ly=[];var ck='lyric_'+ML[S.ci];if(localStorage[ck]){{try{{plr(localStorage[ck]);$('ltext').textContent=S.ly.length?'♪ 歌词已加载':'—— 暂无歌词 ——';return}}catch(e){{localStorage.removeItem(ck)}}}};
// 页面加载时应用保存的主题
if(localStorage.theme && THEMES[localStorage.theme]){{
  setTimeout(()=>applyTheme(localStorage.theme), 100);
  setTimeout(()=>{{
    if(localStorage.textColor){{
      setTextColor(localStorage.textColor);
    }}
  }}, 100);
}}
$('ltext').textContent='—— 暂无歌词 ——';try{{var u=ML[S.ci].replace(/\.(mp3|flac|wav|ogg|m4a|aac)$/i,'.lrc');var r=await fetch(u,{{signal:AbortSignal.timeout(3000)}});if(r.ok){{var tx=await r.text();if(tx&&tx.length>10){{plr(tx);if(S.ly.length){{localStorage[ck]=tx;$('ltext').textContent='♪ 歌词已加载';return}}}}}}}}catch(e){{}};$('ltext').textContent='🔍 搜索歌词中...';try{{var s=TL[S.ci].replace(/\.(mp3|flac|wav|ogg|m4a|aac)$/i,'');var r=await fetch('/api/lyric?song='+encodeURIComponent(s),{{signal:AbortSignal.timeout(8000)}});if(r.ok){{var d=await r.json();if(d.lyric&&d.lyric.length>10){{plr(d.lyric);if(S.ly.length){{localStorage[ck]=d.lyric;$('ltext').textContent='♪ 歌词已加载';return}}}}}}}}catch(e){{console.log('在线歌词搜索失败:',e)}};$('ltext').textContent='—— 暂无歌词 ——'}}

function plr(t){{var ls=t.split(/\\r?\\n/),rg=/\[(\d{{2}}):(\d{{2}})(?:\.|:)(\d{{2,3}})?\]/,ly=[];ls.forEach(l=>{{var m=l.match(rg);if(m){{var tm=parseInt(m[1])*60+parseInt(m[2])+(m[3]?parseInt(m[3])/(m[3].length===2?100:1000):0),ct=l.replace(/\[[^\]]*\]/g,'').trim();if(ct)ly.push({{time:tm,content:ct}})}}}});ly.sort((a,b)=>a.time-b.time);S.ly=ly;updateFullLyric()}}
function getCurLyric(){{if(!S.ly.length)return null;var cur=S.ly[0];for(var i=0;i<S.ly.length;i++){{if($('audio').currentTime>=S.ly[i].time)cur=S.ly[i];else break}}return cur}}
function toggleFullLyric(){{var p=$('full-lyric');if(!p)return;p.style.display=p.style.display==='none'?'flex':'none';updateFullLyric()}}
function updateFullLyric(){{var c=$('full-lyric-content');if(!c)return;if(!S.ly.length){{c.innerHTML='<div style="opacity:.5;text-align:center;padding:40px">暂无歌词</div>';return}}var cur=getCurLyric();c.innerHTML=S.ly.map((l,i)=>`<div class="fl-line ${{l===cur?'active':''}}" data-idx="${{i}}" onclick="seekLyric(${{i}})">${{l.content}}</div>`).join('');var active=c.querySelector('.active');if(active)active.scrollIntoView({{behavior:'smooth',block:'center'}})}}
function seekLyric(i){{if(S.ly[i]){{$('audio').currentTime=S.ly[i].time}}}}
function toggleFocusMode(){{
  document.body.classList.toggle('focus-mode');
  localStorage.setItem('focusMode', document.body.classList.contains('focus-mode'));
  var btn=$('focusBtn');
  if(btn){{
    if(document.body.classList.contains('focus-mode')){{
      btn.innerHTML='<i class="fa-solid fa-compress"></i> 退出';
    }}else{{
      btn.innerHTML='<i class="fa-solid fa-expand"></i> 专注';
    }}
  }}
  // 退出专注模式时，同时关闭播放列表面板
  if(!document.body.classList.contains('focus-mode')){{
    document.body.classList.remove('show-playlist');
  }}
}}

// 切换播放列表面板
function togglePlaylistPanel(){{
  document.body.classList.toggle('show-playlist');
  localStorage.setItem('showPlaylist', document.body.classList.contains('show-playlist'));
}}
var currentPlaylistTab='all';
var currentPlaylist=-1;
var onlineSongs=[]; // 在线搜索结果
var isSearching=false; // 当前选中的歌单索引，-1表示全部
function switchPlaylistTab(tab){{
  currentPlaylistTab=tab;
  document.querySelectorAll('.playlist-tab').forEach(t=>t.classList.remove('active'));
  document.querySelector(`.playlist-tab[data-tab="${{tab}}"]`).classList.add('active');
  if(tab==='online'){{
    $('search').placeholder='🔍 输入歌名按回车搜索，或点击AI推荐...';
    $('search').focus();
    // 如果还没有搜索结果，自动推荐一批
    if(onlineSongs.length===0){{
      aiRecommendSongs();
    }}
  }}else{{
    $('search').placeholder='搜索歌曲...';
  }}
  um();
}}
function updateFavCount(){{
  $('fav-count').textContent=S.fav.length;
}}
function um(){{
  // 在线搜索模式
  if(currentPlaylistTab==='online'){{
    $('mcount').innerHTML=onlineSongs.length+' 首 <button onclick="aiRecommendSongs()" style="margin-left:8px;padding:3px 10px;font-size:11px;background:linear-gradient(135deg,var(--accent),#a855f7);color:#fff;border:none;border-radius:6px;cursor:pointer;">✨ 换一批</button>';
    if(onlineSongs.length===0){{
      $('mlist').innerHTML='<div style="text-align:center;padding:40px;"><i class="fa-solid fa-wand-magic-sparkles" style="font-size:48px;margin-bottom:16px;display:block;color:var(--accent);"></i><p style="font-size:14px;opacity:.8;margin-bottom:20px;">不知道听什么？让AI给你推荐吧~</p><button class="gbtn" onclick="aiRecommendSongs()" style="background:linear-gradient(135deg,var(--accent),#a855f7);padding:10px 24px;font-size:14px;"><i class="fa-solid fa-sparkles"></i> AI推荐歌曲</button></div>';
    }}else{{
      $('mlist').innerHTML=onlineSongs.map((s,i)=>`
        <div class="song-item" onclick="playOnlineSong(${{i}})">
          <div class="song-info">
            <span class="song-idx">${{i+1}}</span>
            <span class="song-title">🌐 ${{s.name}} - ${{s.artist}}</span>
          </div>
          <button class="song-fav" onclick="event.stopPropagation();addOnlineToFav(${{i}})">
            <i class="fa-regular fa-heart"></i>
          </button>
        </div>
      `).join('');
    }}
    return;
  }}
  // 更新歌单标题
  if(currentPlaylist>=0 && currentPlaylist<S.pl.length){{
    $('playlist-title').style.display='flex';
    $('main-tabs').style.display='none';
    $('current-pl-name').textContent=S.pl[currentPlaylist].name;
  }}else{{
    $('playlist-title').style.display='none';
    $('main-tabs').style.display='flex';
  }}
  var f=($('search').value||'').toLowerCase(),sb=$('sort').value;
  var songs=ML.map((s,i)=>({{src:s,title:TL[i],idx:i}}));
  // 歌单筛选
  if(currentPlaylist>=0 && currentPlaylist<S.pl.length){{
    var plSongs=S.pl[currentPlaylist].songs;
    songs=songs.filter(s=>plSongs.includes(s.idx));
  }}
  // 收藏筛选
  if(currentPlaylistTab==='fav')songs=songs.filter(s=>S.fav.includes(s.idx));
  // 搜索筛选
  if(f)songs=songs.filter(s=>s.title.toLowerCase().includes(f));
  if(sb=='名称')songs.sort((a,b)=>a.title.localeCompare(b.title));
  else if(sb=='最近')songs.sort((a,b)=>{{var ai=S.hist.indexOf(a.idx),bi=S.hist.indexOf(b.idx);return(ai==-1?999:ai)-(bi==-1?999:bi)}});
  $('mcount').textContent=songs.length;
  $('mlist').innerHTML=songs.map(s=>`
    <div class="song-item ${{s.idx===S.ci?'active':''}}" onclick="pm(${{s.idx}})">
      <div class="song-info">
        <span class="song-idx">${{s.idx+1}}</span>
        <span class="song-title">${{s.src.startsWith('http')?'🌐':'🎵'}} ${{s.title}}</span>
      </div>
      <button class="song-fav ${{S.fav.includes(s.idx)?'faved':''}}" onclick="event.stopPropagation();tfi(${{s.idx}})">
        <i class="fa-${{S.fav.includes(s.idx)?'solid':'regular'}} fa-heart"></i>
      </button>
    </div>
  `).join('')}}
// AI推荐关键词库
var aiKeywords=[
  '周杰伦','林俊杰','陈奕迅','薛之谦','毛不易',
  '邓紫棋','许嵩','李荣浩','华晨宇','周深',
  '轻音乐','纯音乐','古风','电子','流行',
  '民谣','摇滚','R&B','说唱','古典',
  '爵士','蓝调','治愈','睡前','学习',
  '工作','运动','旅行','回忆','夏天'
];

// ========== 在线音乐独立页面功能 ==========
function aiRecommendSongs(){{
  // 随机选3-5个关键词组合，或者选一个
  var keyword=aiKeywords[Math.floor(Math.random()*aiKeywords.length)];
  searchOnlineMusic(keyword);
}}
async function searchOnlineMusic(keyword){{
  if(!keyword||isSearching)return;
  isSearching=true;
  $('mlist').innerHTML='<div style="text-align:center;padding:40px;opacity:.6;"><i class="fa-solid fa-spinner fa-spin" style="font-size:32px;margin-bottom:16px;display:block;"></i><p>搜索中...</p></div>';
  try{{
    var r=await fetch('/api/search_music?keyword='+encodeURIComponent(keyword));
    var d=await r.json();
    onlineSongs=d.songs||[];
    um();
  }}catch(e){{
    $('mlist').innerHTML='<div style="text-align:center;padding:40px;opacity:.6;"><i class="fa-solid fa-exclamation-triangle" style="font-size:32px;margin-bottom:16px;display:block;"></i><p>搜索失败，请稍后重试</p></div>';
    console.error('搜索失败:',e);
  }}finally{{
    isSearching=false;
  }}
}}
function exitPlayPage(){{
  // 切换回音乐标签页
  document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on'));
  document.querySelectorAll('.page').forEach(x=>x.classList.remove('on'));
  document.querySelector('.tab[data-p="music"]').classList.add('on');
  $('p-music').classList.add('on');
}}

function switchToPlayPage(){{
  // 切换到播放标签页
  document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on'));
  document.querySelectorAll('.page').forEach(x=>x.classList.remove('on'));
  document.querySelector('.tab[data-p="play"]').classList.add('on');
  $('p-play').classList.add('on');
  updatePlayList();
  syncPlayPage();
}}
function updatePlayList(){{
  var f=($('play-search').value||'').toLowerCase();
  var songs=ML.map((s,i)=>({{src:s,title:TL[i],idx:i}}));
  if(f)songs=songs.filter(s=>s.title.toLowerCase().includes(f));
  $('play-list').innerHTML=songs.map(s=>`
    <div class="song-item ${{s.idx===S.ci?'active':''}}" onclick="pm(${{s.idx}})" style="padding:10px 12px;border-radius:8px;cursor:pointer;display:flex;align-items:center;gap:10px;margin-bottom:4px;">
      <span style="width:24px;text-align:center;opacity:.6;font-size:12px;">${{s.idx+1}}</span>
      <span style="flex:1;font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${{s.title}}</span>
    </div>
  `).join('');
}}
function syncPlayPage(){{
  if(S.ci<0||S.ci>=ML.length)return;
  $('play-title').textContent=TL[S.ci];
  $('play-artist').textContent='正在播放';
  var cover=$('cover'),playCover=$('play-cover');
  if(cover.style.backgroundImage){{
    playCover.style.backgroundImage=cover.style.backgroundImage;
    playCover.style.backgroundSize='cover';
    playCover.innerHTML='';
  }}else{{
    playCover.style.backgroundImage='';
    playCover.innerHTML='<i class="fa-solid fa-music"></i>';
  }}
  $('play-picon').className=$('audio').paused?'fa-solid fa-play':'fa-solid fa-pause';
  // 同步时间和进度条
  var a=$('audio');
  if(!isNaN(a.duration)){{
    $('play-curtime').textContent=ft(a.currentTime);
    $('play-tottime').textContent=ft(a.duration);
    var p=a.currentTime/a.duration*100;
    $('play-pfill').style.width=p+'%';
    $('play-pthumb').style.left=p+'%';
  }}
  // 同步歌词
  var ltext=$('play-ltext');
  if(ltext && S.ly.length){{
    var cur=getCurLyric();
    if(cur){{
      ltext.textContent=cur.content;
      ltext.style.color='var(--accent)';
    }}
  }}else if(ltext){{
    ltext.textContent='—— 暂无歌词 ——';
    ltext.style.color='';
  }}
}}

// 播放页面进度条拖动
(function(){{
  var pbar=$('play-pbar');
  if(!pbar)return;
  var dragging=false;
  pbar.addEventListener('mousedown',function(e){{
    dragging=true;
    updatePlayProgress(e);
  }});
  document.addEventListener('mousemove',function(e){{
    if(dragging)updatePlayProgress(e);
  }});
  document.addEventListener('mouseup',function(e){{
    if(dragging){{
      dragging=false;
      var a=$('audio');
      if(a.duration){{
        var rect=pbar.getBoundingClientRect();
        var pct=(e.clientX-rect.left)/rect.width;
        pct=Math.max(0,Math.min(1,pct));
        a.currentTime=pct*a.duration;
      }}
    }}
  }});
  function updatePlayProgress(e){{
    var rect=pbar.getBoundingClientRect();
    var pct=(e.clientX-rect.left)/rect.width;
    pct=Math.max(0,Math.min(1,pct));
    $('play-pfill').style.width=pct*100+'%';
    $('play-pthumb').style.left=pct*100+'%';
  }}
}})();


// 切换到播放页面
function exitPlayPage(){{
  // 切换回音乐标签页
  document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on'));
  document.querySelectorAll('.page').forEach(x=>x.classList.remove('on'));
  document.querySelector('.tab[data-p="music"]').classList.add('on');
  $('p-music').classList.add('on');
}}

function switchToPlayPage(){{
  document.querySelectorAll('.page').forEach(x=>x.classList.remove('on'));
  $('p-play').classList.add('on');
  updatePlayList();
  syncPlayPage();
}}
// 退出播放页面
function exitPlayPage(){{
  document.querySelectorAll('.page').forEach(x=>x.classList.remove('on'));
  $('p-music').classList.add('on');
}}

// 播放页面进度条拖动
(function(){{
  var pbar=$('play-pbar');
  if(!pbar)return;
  var dragging=false;
  pbar.addEventListener('mousedown',function(e){{
    dragging=true;
    updatePlayProgress(e);
  }});
  document.addEventListener('mousemove',function(e){{
    if(dragging)updatePlayProgress(e);
  }});
  document.addEventListener('mouseup',function(e){{
    if(dragging){{
      dragging=false;
      var a=$('audio');
      if(a.duration){{
        var rect=pbar.getBoundingClientRect();
        var pct=(e.clientX-rect.left)/rect.width;
        pct=Math.max(0,Math.min(1,pct));
        a.currentTime=pct*a.duration;
      }}
    }}
  }});
  function updatePlayProgress(e){{
    var rect=pbar.getBoundingClientRect();
    var pct=(e.clientX-rect.left)/rect.width;
    pct=Math.max(0,Math.min(1,pct));
    $('play-pfill').style.width=pct*100+'%';
    $('play-pthumb').style.left=pct*100+'%';
  }}
}})();

setInterval(()=>{{
  if(!$('p-play').classList.contains('on'))return;
  var a=$('audio');
  if(a.duration){{
    var p=(a.currentTime/a.duration)*100;
    $('play-pfill').style.width=p+'%';
    $('play-pthumb').style.left=p+'%';
    $('play-curtime').textContent=ft(a.currentTime);
    $('play-tottime').textContent=ft(a.duration);
  }}
  $('play-picon').className=a.paused?'fa-solid fa-play':'fa-solid fa-pause';
}},500);

function loadPlaylist(i){{
  currentPlaylist=i;
  // 高亮当前歌单
  document.querySelectorAll('.playlist-item').forEach((el,idx)=>{{
    el.classList.toggle('active', idx===i);
  }});
  um();
}}
function exitPlaylist(){{
  currentPlaylist=-1;
  // 取消歌单高亮
  document.querySelectorAll('.playlist-item').forEach(el=>el.classList.remove('active'));
  um();
}}
async function aiSortAlbum(){{
  var btn = $('aialbum') || $('aisortalb');
  if (!btn) return;
  if(S.ci<0){{alert('请先播放歌曲');return}}
  var mc=C.AI_MODELS[S.cm],key=S.keys[S.cm];
  if(!key){{alert('请先在设置页面配置API密钥');return}}
  var songName=TL[S.ci];
  var originalText=btn.innerHTML;
  btn.innerHTML='<i class="fa-solid fa-spinner fa-spin"></i> 分析中...';
  btn.disabled=true;
  try{{
    var prompt='请分析歌曲《'+songName+'》的歌手和专辑名称，只返回JSON格式，不要其他文字，格式：{{"artist":"歌手名","album":"专辑名"}}。如果不确定就填"未知"。';
    var res=await fetch(mc.api_url,{{
      method:'POST',
      headers:{{'Content-Type':'application/json',Authorization:'Bearer '+key}},
      body:JSON.stringify({{
        model:mc.model,
        messages:[{{role:'system',content:'你是音乐识别助手，只返回JSON。'}},{{role:'user',content:prompt}}],
        max_tokens:500,
        temperature:0.3
      }})
    }});
    if(!res.ok){{var e=await res.json().catch(()=>({{}}));throw new Error(e.error?.message||'API错误:'+res.status)}}
    var d=await res.json();
    var rp=d.choices[0].message.content;
    var artist='未知',album='未知';
    var fb=rp.indexOf('{{');
    var lb=rp.lastIndexOf('}}');
    if(fb>=0&&lb>fb){{
      var jsonStr=rp.substring(fb,lb+1);
      try{{
        var data=JSON.parse(jsonStr);
        artist=data.artist||'未知';
        album=data.album||'未知';
      }}catch(e){{}}
    }}
    if(artist==='未知'&&album==='未知'){{
      alert('AI未能识别出歌曲信息，请重试');
      btn.innerHTML=originalText;
      btn.disabled=false;
      return;
    }}
    var albumName=album!=='未知'?album:(artist!=='未知'?artist+'的专辑':'未知专辑');
    var albumIdx=S.pl.findIndex(p=>p.name===albumName);
    if(albumIdx===-1){{
      S.pl.push({{name:albumName,songs:[]}});
      albumIdx=S.pl.length-1;
    }}
    if(!S.pl[albumIdx].songs.includes(S.ci)){{
      S.pl[albumIdx].songs.push(S.ci);
      sv('pl',S.pl);
      upl();
    }}
    alert('✅ AI整理成功！歌手：'+artist+'，专辑：'+albumName+'，已添加到「'+albumName+'」专辑');
  }}catch(e){{
    alert('AI整理失败：'+e.message);
  }}
  btn.innerHTML=originalText;
  btn.disabled=false;
}}

function addToPlaylist(songIdx){{
  if(!S.pl.length){{
    alert('请先创建歌单~');
    return;
  }}
  var n=prompt('输入歌单序号添加（共'+S.pl.length+'个歌单）：');
  if(n){{
    var idx=parseInt(n)-1;
    if(idx>=0 && idx<S.pl.length){{
      if(!S.pl[idx].songs.includes(songIdx)){{
        S.pl[idx].songs.push(songIdx);
        sv('pl',S.pl);
        upl();
        alert('已添加到「'+S.pl[idx].name+'」');
      }}else{{
        alert('这首歌已经在歌单里了~');
      }}
    }}else{{
      alert('歌单序号不对~');
    }}
  }}
}}
function upl(){{
  var kw=$('plsearch')?.value?.trim().toLowerCase()||'';
  var filtered=S.pl.map((p,i)=>({{...p, idx:i}})).filter(p=>!kw||p.name.toLowerCase().includes(kw));
  $('pl-count').textContent=kw?`${{filtered.length}}/${{S.pl.length}}`:S.pl.length;
  $('pllist').innerHTML=filtered.map(p=>`
    <div class="playlist-item" onclick="loadPlaylist(${{p.idx}})">
      <div class="pl-info">
        <i class="fa-solid fa-folder pl-icon"></i>
        <span class="pl-name">${{p.name}}</span>
        <span class="pl-count">${{p.songs.length}}首</span>
      </div>
      <button class="pl-del" onclick="event.stopPropagation();dpl(${{p.idx}})" title="删除专辑">
        <i class="fa-solid fa-trash"></i>
      </button>
    </div>
  `).join('')||`<div style="text-align:center;opacity:.5;padding:20px;font-size:13px">${{kw?'没有匹配的专辑':'暂无专辑，点击上方新建~'}}</div>`;
}}
function dpl(i){{if(confirm('删除歌单？')){{S.pl.splice(i,1);sv('pl',S.pl);upl()}}}}
function lv(s){{$('vid').src=s;$('vid').play().catch(()=>{{}})}}
function uv(){{var f=($('vsearch').value||'').toLowerCase();$('vlist').innerHTML=VL.map((s,i)=>{{if(f&&!VT[i].toLowerCase().includes(f))return'';return`<div onclick="lv('${{s}}')" style="padding:10px;cursor:pointer;border-radius:8px">${{s.startsWith('http')?'🌐':'🎬'}} ${{VT[i]}}</div>`}}).join('')}}

function vnext(){{
  // 视频下一个，直接在全部列表中计算
  var current = 0;
  var vidSrc = $('vid').src;
  for(var i=0;i<VL.length;i++){{
    if(VL[i] === vidSrc || vidSrc.endsWith(VL[i])){{
      current = i;
      break;
    }}
  }}
  var next = current + 1;
  if(next >= VL.length) next = 0;
  $('vid').src = VL[next];
  $('vid').play().catch(()=>{{}});
}}

function vprev(){{
  // 视频上一个，直接在全部列表中计算
  var current = 0;
  var vidSrc = $('vid').src;
  for(var i=0;i<VL.length;i++){{
    if(VL[i] === vidSrc || vidSrc.endsWith(VL[i])){{
      current = i;
      break;
    }}
  }}
  var prev = current - 1;
  if(prev < 0) prev = VL.length - 1;
  $('vid').src = VL[prev];
  $('vid').play().catch(()=>{{}});
}}

function aiSortAlbums(){{
  if(!confirm('确定要AI智能整理专辑吗？\\n将自动按歌手名分类。')) return;
  var created=0, added=0;
  for(var idx=0;idx<TL.length;idx++){{
    var title=TL[idx];
    var parts=title.split(' - ');
    if(parts.length<2) continue;
    var artist=parts[0].trim();
    if(!artist) continue;
    var albumIdx=-1;
    for(var i=0;i<S.pl.length;i++){{
      if(S.pl[i].name===artist){{
        albumIdx=i;
        break;
      }}
    }}
    if(albumIdx===-1){{
      S.pl.push({{name:artist,songs:[]}});
      albumIdx=S.pl.length-1;
      created++;
    }}
    if(!S.pl[albumIdx].songs.includes(idx)){{
      S.pl[albumIdx].songs.push(idx);
      added++;
    }}
  }}
  sv('pl',S.pl);
  upl();
  alert('✨ AI整理完成！\\n\\n新建专辑：'+created+' 个\\n添加歌曲：'+added+' 首');
}}

function nav(u){{if(!u.startsWith('http'))u='https://'+u;$('biframe').src=u;$('biframe').style.display='block';$('bwelcome').style.display='none';$('burl').value=u;addHistory(u,u)}}

// Harness页面跳转浏览器
function navHarness(u){{
  document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on'));
  document.querySelectorAll('.page').forEach(x=>x.classList.remove('on'));
  document.querySelector('.tab[data-p="browser"]').classList.add('on');
  $('p-browser').classList.add('on');
  nav(u);
}}

// ========== Harness 标签切换 ==========
var _terminalCwd = '';
var _terminalHistory = [];
var _termHistIdx = -1;
var _curDshTask = null;

function switchHTab(tab){{
  // 切换按钮样式
  document.querySelectorAll('.htab-btn').forEach(b=>{{
    b.style.background = 'transparent';
    b.style.borderColor = 'transparent';
    b.style.opacity = '.7';
    b.style.color = 'var(--text)';
  }});
  var btn = document.getElementById('htab-'+tab);
  if(btn){{
    btn.style.background = 'rgba(199,146,234,.2)';
    btn.style.borderColor = 'var(--accent)';
    btn.style.color = 'var(--accent)';
    btn.style.opacity = '1';
  }}
  // 切换内容
  ['overview','dsh','source','terminal'].forEach(t=>{{
    var el = document.getElementById('hpage-'+t);
    if(el) el.style.display = (t===tab) ? 'flex' : 'none';
  }});
  if(tab==='dsh' && !window._dshTasksLoaded){{
    window._dshTasksLoaded = true;
    loadDshTasks();
  }}
  if(tab==='source' && !window._dshSrcLoaded){{
    window._dshSrcLoaded = true;
    loadDshDir('');
  }}
  if(tab==='terminal'){{
    if(!window._terminalInited){{ initTerminal(); }}
    setTimeout(()=>{{ try{{ $('terminalInput').focus(); }}catch(e){{}} }}, 100);
  }}
}}

// ========== 任务列表 ==========
async function loadDshTasks(){{
  try{{
    var r = await fetch('/api/dsh/tasks');
    var d = await r.json();
    if(d.error){{ $('dshTaskList').innerHTML='<div style="color:#f44;padding:10px">加载失败</div>'; return; }}
    var h = '';
    (d.tasks||[]).forEach(function(t){{
      var icon = t.type==='example' ? 'fa-flask' : 'fa-robot';
      h += '<div style="padding:8px 10px;cursor:pointer;border-radius:6px;margin-bottom:4px;font-size:12px" onmouseover="this.style.background=\\'rgba(255,255,255,.08)\\'" onmouseout="this.style.background=\\'\\'" onclick="selectDshTask(\\''+t.id.replace(/'/g,"\\\\'")+'\\',\\''+t.name.replace(/'/g,"\\\\'")+'\\',\\''+t.path.replace(/'/g,"\\\\'")+'\\')">';
      h += '<div style="display:flex;align-items:center;gap:6px"><i class="fa-solid '+icon+'" style="color:var(--accent);font-size:11px"></i><span>'+t.name+'</span></div></div>';
    }});
    $('dshTaskList').innerHTML = h || '<div style="text-align:center;opacity:.5;padding:20px">暂无任务</div>';
  }}catch(e){{ $('dshTaskList').innerHTML='<div style="color:#f44;padding:10px">加载失败</div>'; }}
}}

function selectDshTask(id,name,path){{
  _curDshTask = {{id:id,name:name,path:path}};
  $('dshTaskInfo').innerHTML = '<div style="font-weight:600;font-size:13px">'+name+'</div><div style="font-size:11px;opacity:.6;margin-top:2px">路径: '+path+'</div>';
  $('dshRunPanel').style.display = 'flex';
}}

async function runDshTask(){{
  if(!_curDshTask) return;
  var log = $('dshLog');
  log.textContent += '▶ 正在启动: '+_curDshTask.name+'\\n';
  try{{
    var r = await fetch('/api/dsh/run?task='+encodeURIComponent(_curDshTask.id)+'&path='+encodeURIComponent(_curDshTask.path));
    var d = await r.json();
    if(d.error){{ log.textContent += '❌ '+d.error+'\\n'; return; }}
    log.textContent += d.log + '\\n✅ 完成 (ID: '+d.run_id+')\\n';
  }}catch(e){{ log.textContent += '❌ 失败: '+e.message+'\\n'; }}
  log.scrollTop = log.scrollHeight;
}}

// ========== 源码浏览 ==========
async function loadDshDir(path){{
  try{{
    var r = await fetch('/api/dsh/list?path='+encodeURIComponent(path));
    var d = await r.json();
    if(d.error) return;
    var h = '';
    (d.items||[]).forEach(function(it){{
      var ic = it.type==='dir' ? 'fa-folder' : 'fa-file-lines';
      var cl = it.type==='dir' ? 'color:var(--accent)' : '';
      var ck = it.type==='dir'
        ? "loadDshDir('"+it.path.replace(/'/g,"\\\\'")+"')"
        : "loadDshFile('"+it.path.replace(/'/g,"\\\\'")+"')";
      h += '<div style="padding:5px 8px;cursor:pointer;border-radius:4px;display:flex;align-items:center;gap:6px" onmouseover="this.style.background=\\'rgba(255,255,255,.08)\\'" onmouseout="this.style.background=\\'\\'" onclick="'+ck+'">';
      h += '<i class="fa-solid '+ic+'" style="font-size:11px;'+cl+'"></i><span style="flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:11px">'+it.name+'</span>';
      if(it.type==='file' && it.size) h += '<span style="font-size:10px;opacity:.4">'+fmtSize(it.size)+'</span>';
      h += '</div>';
    }});
    $('dshFileTree').innerHTML = h || '<div style="text-align:center;opacity:.5;padding:20px">空目录</div>';
  }}catch(e){{}}
}}

async function loadDshFile(path){{
  $('dshFilePath').innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> 加载中...';
  $('dshFileContent').innerHTML = '<div style="text-align:center;opacity:.5;padding:20px">加载中...</div>';
  try{{
    var r = await fetch('/api/dsh/file?path='+encodeURIComponent(path));
    var d = await r.json();
    if(d.error){{
      $('dshFilePath').textContent = path;
      $('dshFileContent').innerHTML = '<div style="color:#f59e0b;padding:20px">'+d.error+'</div>';
      return;
    }}
    $('dshFilePath').innerHTML = '<i class="fa-solid fa-file-lines"></i> '+path+'<span style="margin-left:auto;opacity:.5">'+fmtSize(d.size)+'</span>';
    if(d.ext==='.md'||d.ext==='.mdx'){{
      $('dshFileContent').innerHTML = '<div style="max-width:800px">'+simpleMd(d.content)+'</div>';
    }}else{{
      $('dshFileContent').innerHTML = '<pre style="margin:0;padding:12px;background:rgba(0,0,0,0.2);border-radius:8px;overflow:auto;font-size:11px;line-height:1.5"><code>'+escHtml(d.content)+'</code></pre>';
    }}
  }}catch(e){{ $('dshFileContent').innerHTML='<div style="color:#f44;padding:20px">加载失败</div>'; }}
}}

function fmtSize(b){{
  if(b<1024) return b+'B';
  if(b<1024*1024) return (b/1024).toFixed(1)+'KB';
  return (b/1024/1024).toFixed(1)+'MB';
}}
function escHtml(s){{ var d=document.createElement('div'); d.textContent=s; return d.innerHTML; }}
function simpleMd(md){{
  var lines=md.split('\\n'), html='', inCode=false, buf=[];
  for(var i=0;i<lines.length;i++){{
    var ln=lines[i];
    if(ln.startsWith('```')){{
      if(!inCode){{ inCode=true; buf=[]; }}
      else{{ inCode=false; html+='<pre style="background:rgba(0,0,0,.3);padding:10px;border-radius:6px;font-size:11px;overflow:auto;border:1px solid var(--border)"><code>'+escHtml(buf.join('\\n'))+'</code></pre>'; }}
      continue;
    }}
    if(inCode){{ buf.push(ln); continue; }}
    if(!ln.trim()){{ html+='<br>'; continue; }}
    if(ln.startsWith('# ')){{ html+='<h1 style="font-size:1.3rem;margin:12px 0 6px">'+ln.substring(2)+'</h1>'; continue; }}
    if(ln.startsWith('## ')){{ html+='<h2 style="font-size:1.1rem;margin:10px 0 5px">'+ln.substring(3)+'</h2>'; continue; }}
    if(ln.startsWith('### ')){{ html+='<h3 style="font-size:1rem;margin:8px 0 4px">'+ln.substring(4)+'</h3>'; continue; }}
    if(/^[-*]\\s+/.test(ln)){{ html+='<div style="padding:4px 0 4px 16px">• '+ln.replace(/^[-*]\\s+/,'')+'</div>'; continue; }}
    if(ln.startsWith('> ')){{ html+='<blockquote style="border-left:3px solid var(--accent);padding-left:10px;margin:6px 0;opacity:.8">'+ln.substring(2)+'</blockquote>'; continue; }}
    html+='<p style="margin:4px 0;line-height:1.6;font-size:13px">'+ln+'</p>';
  }}
  return html;
}}

// ========== Web 终端 ==========
function initTerminal(){{
  window._terminalInited = true;
  fetch('/api/terminal/init').then(r=>r.json()).then(d=>{{
    if(d.error) return;
    _terminalCwd = d.cwd;
    updateTermPrompt(d.user, d.host);
    appendTerm(d.welcome, 'info');
  }}).catch(()=>{{ appendTerm('无法连接终端服务\\n', 'error'); }});

  var inp = $('terminalInput');
  if(inp){{
    inp.addEventListener('keydown', function(e){{
      if(e.key==='Enter'){{
        var cmd = this.value.trim();
        if(cmd){{
          _terminalHistory.push(cmd);
          _termHistIdx = _terminalHistory.length;
          execTerm(cmd);
        }}
        this.value = '';
      }}else if(e.key==='ArrowUp'){{
        e.preventDefault();
        if(_termHistIdx>0){{ _termHistIdx--; this.value=_terminalHistory[_termHistIdx]; }}
      }}else if(e.key==='ArrowDown'){{
        e.preventDefault();
        if(_termHistIdx<_terminalHistory.length-1){{ _termHistIdx++; this.value=_terminalHistory[_termHistIdx]; }}
        else{{ _termHistIdx=_terminalHistory.length; this.value=''; }}
      }}
    }});
  }}
}}

function updateTermPrompt(user, host){{
  var p = $('terminalPrompt');
  if(p) p.textContent = user+'@'+host+':'+shortPath(_terminalCwd)+'$ ';
}}
function shortPath(p){{
  if(!p) return '~';
  var home = '/root';
  if(p.startsWith(home)) return '~'+p.substring(home.length);
  return p;
}}
function execTerm(cmd){{
  appendTerm(promptText()+cmd+'\\n');
  if(cmd==='clear'||cmd==='cls'){{ clearTerminal(); return; }}
  fetch('/api/terminal/exec?cmd='+encodeURIComponent(cmd)+'&cwd='+encodeURIComponent(_terminalCwd))
    .then(r=>r.json()).then(d=>{{
      if(d.error){{ appendTerm(d.error+'\\n','error'); return; }}
      if(d.output && d.output!=='__CLEAR__'){{
        appendTerm(d.output + (d.output.endsWith('\\n')?'':'\\n'));
      }}
      if(d.cwd){{ _terminalCwd = d.cwd; updateTermPrompt('user','fengxiling'); }}
    }}).catch(e=>{{ appendTerm('执行失败: '+e.message+'\\n','error'); }});
}}
function promptText(){{ var p=$('terminalPrompt'); return p?p.textContent:'$ '; }}
function appendTerm(text, type){{
  var body = $('terminalBody');
  if(!body) return;
  var s = document.createElement('span');
  if(type==='error') s.style.color='#f85149';
  else if(type==='success') s.style.color='#3fb950';
  else if(type==='warning') s.style.color='#d29922';
  else if(type==='info') s.style.color='#8b949e';
  s.textContent = text;
  body.appendChild(s);
  body.scrollTop = body.scrollHeight;
}}
function clearTerminal(){{ var b=$('terminalBody'); if(b) b.innerHTML=''; }}
function runQuickCmd(cmd){{
  var inp = $('terminalInput');
  if(inp){{ inp.value=cmd; }}
  execTerm(cmd);
}}

// ========== 一键部署 Harness ==========
var _deploying = false;
function oneClickDeploy(){{
  if(_deploying){{ alert('部署正在进行中，请稍候...'); return; }}
  _deploying = true;
  appendTerm(promptText() + '🚀 one-click-deploy\\n', 'info');
  appendTerm('═══════════════════════════════════════\\n', 'success');
  appendTerm('  枫溪铃 · 一键部署助手\\n', 'success');
  appendTerm('═══════════════════════════════════════\\n\\n', 'success');
  
  fetch('/api/dsh/deploy').then(r=>r.json()).then(async d=>{{
    if(d.error){{ appendTerm('❌ 部署失败: '+d.error+'\\n', 'error'); _deploying=false; return; }}
    
    appendTerm(`📋 共 ${{d.total}} 个部署步骤，开始执行...\\n\\n`, 'info');
    
    var allOk = true;
    for(var i=0;i<d.steps.length;i++){{
      var step = d.steps[i];
      appendTerm(`━━━ 步骤 ${{step.step}}/${{d.total}}: ${{step.name}} ━━━\\n`, 'warning');
      appendTerm(`💡 ${{step.desc}}\\n`, 'info');
      appendTerm(`$ ${{step.cmd}}\\n`);
      
      // 执行步骤
      try{{
        var res = await fetch('/api/dsh/deploy_step?step='+step.step+'&cmd='+encodeURIComponent(step.cmd));
        var sd = await res.json();
        if(sd.output) appendTerm(sd.output + (sd.output.endsWith('\\n')?'':'\\n'));
        if(sd.exit_code === 0){{
          appendTerm(`✅ 步骤 ${{step.step}} 完成\\n\\n`, 'success');
        }}else{{
          appendTerm(`⚠️ 步骤 ${{step.step}} 完成 (退出码: ${{sd.exit_code}})\\n\\n`, 'warning');
        }}
      }}catch(e){{
        appendTerm(`❌ 步骤 ${{step.step}} 失败: ${{e.message}}\\n\\n`, 'error');
        allOk = false;
      }}
      
      // 小延迟让用户看清
      await new Promise(r=>setTimeout(r, 500));
    }}
    
    appendTerm('═══════════════════════════════════════\\n', allOk ? 'success' : 'warning');
    if(allOk){{
      appendTerm('🎉 部署完成！\\n', 'success');
      appendTerm('📱 AI助手页面已添加 Agent 操作端\\n', 'success');
      appendTerm('👉 点击「AI助手」→「Agent」开始使用\\n', 'success');
    }}else{{
      appendTerm('⚠️ 部署部分完成，请检查日志\\n', 'warning');
    }}
    appendTerm('═══════════════════════════════════════\\n\\n', allOk ? 'success' : 'warning');
    _deploying = false;
  }}).catch(e=>{{
    appendTerm('❌ 部署失败: '+e.message+'\\n', 'error');
    _deploying = false;
  }});
}}

// ========== AI助手子标签切换 ==========
// 切换经典版UI
var _classicUIMode = false;
function toggleClassicUI(){{
  // 【V3.1.9】经典对话已经独立成 AI 助手页，旧的双模式切换不再需要
  goAiClassic();
  return;

  _classicUIMode = !_classicUIMode;
  var btn = document.getElementById('uiSwitchBtn');
  var chatArea = document.getElementById('agiChatArea');
  var inputArea = document.querySelector('.agi-input-area');
  var classicPage = document.getElementById('aiSubPage-classic');
  
  if(_classicUIMode){{
    // 切换到经典版
    if(chatArea) chatArea.style.display = 'none';
    if(inputArea) inputArea.style.display = 'none';
    if(btn) btn.style.display = 'none';  // 隐藏新版的切换按钮
    if(classicPage){{
      classicPage.style.display = 'flex';
      classicPage.style.position = 'absolute';
      classicPage.style.top = '80px';  // 留出子Tab栏的高度
      classicPage.style.left = '0';
      classicPage.style.right = '0';
      classicPage.style.bottom = '90px';  // 留出底部播放器的高度
      classicPage.style.zIndex = '10';
      classicPage.style.background = 'var(--card)';
      classicPage.style.borderRadius = '12px';
      classicPage.style.overflow = 'hidden';
    }}
    if(btn) btn.innerHTML = '<i class="fa-solid fa-paint-roller"></i> 切回新版';
    // 加载旧版对话历史
    if(typeof S !== 'undefined' && S.mem){{
      var chat = document.getElementById('aichat');
      if(chat){{
        chat.innerHTML = '';
        S.mem.forEach(function(m){{
          var d = document.createElement('div');
          d.className = 'msg ' + (m.role === 'user' ? 'user' : 'ai');
          d.innerHTML = (m.content || '').replace(/\\n/g, '<br>');
          chat.appendChild(d);
        }});
        chat.scrollTop = chat.scrollHeight;
      }}
    }}
  }}else{{
    // 切回新版
    if(chatArea) chatArea.style.display = '';
    if(inputArea) inputArea.style.display = '';
    if(btn) btn.style.display = '';  // 显示新版的切换按钮
    if(classicPage){{
      classicPage.style.display = 'none';
      classicPage.style.position = '';
      classicPage.style.top = '';
      classicPage.style.left = '';
      classicPage.style.right = '';
      classicPage.style.bottom = '';
      classicPage.style.zIndex = '';
      classicPage.style.background = '';
    }}
    if(btn) btn.innerHTML = '<i class="fa-solid fa-paintbrush"></i> 切换经典版';
  }}
}}

// 【V3.1.9】新版对话已迁入 DeepSeek Harness 页面；AI 助手页只保留经典对话
function goHarnessChat(){{
  document.querySelectorAll('.tab').forEach(function(x){{x.classList.remove('on');}});
  document.querySelectorAll('.page').forEach(function(x){{x.classList.remove('on');}});
  var t = document.querySelector('.tab[data-p="harness"]'); if(t) t.classList.add('on');
  var pg = document.getElementById('p-harness'); if(pg) pg.classList.add('on');
  if(typeof switchAiSubTab === 'function') switchAiSubTab('chat');
}}
function goAiClassic(){{
  document.querySelectorAll('.tab').forEach(function(x){{x.classList.remove('on');}});
  document.querySelectorAll('.page').forEach(function(x){{x.classList.remove('on');}});
  var t = document.querySelector('.tab[data-p="ai"]'); if(t) t.classList.add('on');
  var pg = document.getElementById('p-ai'); if(pg) pg.classList.add('on');
}}

function switchAiSubTab(tab){{
  // 按钮样式
  document.querySelectorAll('.ai-subtab').forEach(b=>{{
    b.style.background = 'transparent';
    b.style.borderColor = 'transparent';
    b.style.opacity = '.7';
    b.style.color = 'var(--text)';
  }});
  var btn = document.getElementById('aiSubTab-'+tab);
  if(btn){{
    btn.style.background = 'rgba(199,146,234,.2)';
    btn.style.borderColor = 'var(--accent)';
    btn.style.color = 'var(--accent)';
    btn.style.opacity = '1';
  }}
  // 页面切换
  // 【V3.1.9】classic 面板在 AI 助手页，归页内常显，不参与 Harness 的 Tab 切换
  var tabs = ['chat','image','memory','settings','terminal'];
  tabs.forEach(function(t){{
    var pg = document.getElementById('aiSubPage-'+t);
    if(pg) pg.style.display = (t===tab) ? 'flex' : 'none';
  }});
  // 离开时清理
  if(typeof AGI!=='undefined' && AGI.stopAllFetches && tab!=='chat'){{
    try{{AGI.hideContextMenu();AGI.exitMultiSelect();}}catch(e){{}}
  }}
  // 首次加载Agent列表
  if(tab==='chat' && !window._dshAgentsLoaded){{
    window._dshAgentsLoaded = true;
    loadDshAgents();
  }}
  // 终端：首次进入才初始化，之后只聚焦输入框
  if(tab==='terminal'){{
    try{{
      if(!window._terminal2Inited) initTerminal2();
      setTimeout(function(){{ var ti=document.getElementById('terminalInput'); if(ti) ti.focus(); }},80);
    }}catch(e){{}}
  }}
  // 记忆库刷新
  if(tab==='memory' && typeof AGI!=='undefined'){{
    setTimeout(function(){{try{{AGI.refreshMemory();}}catch(e){{}}}},100);
  }}
}}

function saveAiKeys(){{
  function _val(id1,id2){{var e=document.getElementById(id1);if(e&&e.value.trim())return e.value.trim();e=document.getElementById(id2);return e?e.value.trim():'';}}
  // 保留之前保存的模型选择，不要覆盖
  var oldModel = (S.keys && S.keys.model) ? S.keys.model : '';
  S.keys={{deepseek:_val('agiDsKey','dskey'),doubao:_val('agiDbKey','dbkey'),openclaw:_val('agiOckKey','ockey'),model:oldModel}};
  sv('keys',S.keys);
  var el=document.getElementById('agiSetStatus');
  if(el) el.textContent='API密钥已保存';
}}

// ========== Agent 列表 ==========
var _curDshAgent = 'default';
function loadDshAgents(){{
  try{{
    var h = '';
    Object.keys(HARNESS_AGENTS).forEach(function(id){{
      var a = HARNESS_AGENTS[id];
      h += '<div style="padding:10px 12px;cursor:pointer;border-radius:8px;margin-bottom:4px;display:flex;align-items:center;gap:10px" id="dshAgent-'+id+'" onclick="selectDshAgent(\\''+id+'\\')" onmouseover="this.style.background=\\'rgba(255,255,255,.08)\\'" onmouseout="this.style.background=\\'\\'">';
      h += '<div style="font-size:1.3rem">'+a.icon+'</div>';
      h += '<div style="flex:1;min-width:0"><div style="font-size:13px;font-weight:500">'+a.name+'</div><div style="font-size:11px;opacity:.6;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">'+a.desc+'</div></div>';
      h += '</div>';
    }});
    $('dshAgentList').innerHTML = h;
  }}catch(e){{}}
}}

function selectDshAgent(id){{
  var a = HARNESS_AGENTS[id] || HARNESS_AGENTS['default'];
  _curDshAgent = id;
  // 更新列表选中状态
  document.querySelectorAll('[id^=dshAgent-]').forEach(el=>el.style.background='');
  var sel = document.getElementById('dshAgent-'+id);
  if(sel) sel.style.background = 'rgba(199,146,234,.2)';
  // 更新顶部信息
  $('dshCurAgentIcon').textContent = a.icon;
  $('dshCurAgentName').textContent = a.name;
  $('dshCurAgentDesc').textContent = a.desc;
  // 添加系统消息
  appendDshMsg('system', '已切换到「'+a.name+'」，我现在是'+a.desc);
}}

// ========== Harness 聊天 ==========
// ========== Agent 配置 ==========
var HARNESS_AGENTS = {{
  'default': {{
    name: '默认助手',
    icon: '🤖',
    desc: '通用 AI 助手',
    system: '你是 默认智能助手，基于 DeepSeek Harness 构建。请用中文友好地回答用户的问题，帮助用户处理各种任务。回答要简洁明了，必要时可以分点说明。'
  }},
  'coder': {{
    name: '代码专家',
    icon: '💻',
    desc: '写代码、改代码、修 Bug',
    system: '你是 代码专家 Agent，基于 DeepSeek Harness 构建的专业程序员。你精通各种编程语言和框架。回答代码问题时：1. 先分析需求 2. 给出完整可运行的代码 3. 用```包裹代码块 4. 简要说明关键逻辑。请用中文回答。'
  }},
  'writer': {{
    name: '写作助手',
    icon: '✍️',
    desc: '写文章、文案创作',
    system: '你是 写作助手 Agent，基于 DeepSeek Harness 构建的专业写作顾问。你擅长各类文体创作：文章、文案、邮件、报告、故事等。写作时要注重结构清晰、语言优美、富有感染力。请用中文回答。'
  }},
  'researcher': {{
    name: '研究员',
    icon: '🔬',
    desc: '信息调研、数据分析',
    system: '你是 研究员 Agent，基于 DeepSeek Harness 构建的专业研究分析师。你擅长信息搜集、数据分析、深度调研。回答问题时：1. 从多个角度分析 2. 给出结构化的结论 3. 有数据支撑更好。请用中文回答。'
  }},
  'translator': {{
    name: '翻译官',
    icon: '🌐',
    desc: '多语言翻译',
    system: '你是 翻译官 Agent，基于 DeepSeek Harness 构建的专业翻译专家。你精通中英日韩法德等多种语言的互译。翻译时要准确、自然、地道，保持原文的语气和风格。请根据用户需求进行翻译。'
  }},
  'designer': {{
    name: '创意设计',
    icon: '🎨',
    desc: '创意构思、设计建议',
    system: '你是 创意设计 Agent，基于 DeepSeek Harness 构建的创意设计师。你擅长UI设计、品牌设计、创意构思、视觉表达。给出设计建议时要具体、有创意、可落地。请用中文回答。'
  }}
}};

// Harness 对话历史（每个 Agent 独立）
var _dshChatHistory = {{}};

function sendDshMsg(){{
  var inp = $('dshChatInput');
  var msg = inp.value.trim();
  if(!msg) return;
  inp.value = '';
  
  appendDshMsg('user', msg);
  
  // 获取当前 Agent 的 API Key（用 deepseek 的）
  var key = S.keys.deepseek;
  if(!key){{
    appendDshMsg('ai', '❌ 请先在「设置」中配置 DeepSeek API 密钥！\\n\\n💡 操作步骤：\\n1. 点击底部「设置」标签\\n2. 找到「AI模型设置」\\n3. 填入 DeepSeek API Key 并保存');
    return;
  }}
  
  // 初始化当前 Agent 的对话历史
  if(!_dshChatHistory[_curDshAgent]){{
    _dshChatHistory[_curDshAgent] = [];
  }}
  var hist = _dshChatHistory[_curDshAgent];
  
  // 加入用户消息
  hist.push({{role:'user', content:msg}});
  // 保留最近 20 条
  if(hist.length > 20) hist = hist.slice(-20);
  
  // 显示正在输入
  var loadingId = 'dsh-loading-'+Date.now();
  appendDshMsg('loading', '', loadingId);
  
  // 构建消息
  var agentCfg = HARNESS_AGENTS[_curDshAgent] || HARNESS_AGENTS['default'];
  var messages = [
    {{role:'system', content: agentCfg.system}},
    ...hist.slice(-10).map(m=>({{role:m.role, content:m.content}}))
  ];
  
  // 调用 DeepSeek API
  var mc = C.AI_MODELS.deepseek;
  fetch(mc.api_url, {{
    method: 'POST',
    headers: {{
      'Content-Type': 'application/json',
      'Authorization': 'Bearer ' + key
    }},
    body: JSON.stringify({{
      model: mc.model,
      messages: messages,
      max_tokens: mc.max_tokens,
      temperature: mc.temperature
    }})
  }}).then(r=>{{
    if(!r.ok){{
      return r.json().then(e=>{{ throw new Error(e.error?.message || 'API错误:'+r.status); }});
    }}
    return r.json();
  }}).then(d=>{{
    // 移除 loading
    var ld = document.getElementById(loadingId);
    if(ld) ld.remove();
    
    var reply = d.choices[0].message.content;
    
    // 加入历史
    hist.push({{role:'assistant', content:reply}});
    _dshChatHistory[_curDshAgent] = hist;
    
    appendDshMsg('ai', reply);
  }}).catch(e=>{{
    var ld = document.getElementById(loadingId);
    if(ld) ld.remove();
    appendDshMsg('ai', '❌ ' + e.message);
  }});
}}

function appendDshMsg(type, text, id){{
  var area = $('dshChatArea');
  if(!area) return;
  
  var wrap = document.createElement('div');
  if(id) wrap.id = id;
  wrap.style.display = 'flex';
  wrap.style.gap = '10px';
  wrap.style.flexDirection = type==='user' ? 'row-reverse' : 'row';
  
  var avatar = document.createElement('div');
  avatar.style.fontSize = '1.3rem';
  avatar.textContent = type==='user' ? '🧑' : (type==='system' ? '⚙️' : '🤖');
  wrap.appendChild(avatar);
  
  var msg = document.createElement('div');
  msg.className = 'msg ' + (type==='user' ? 'user' : 'ai');
  msg.style.maxWidth = '75%';
  msg.style.whiteSpace = 'pre-wrap';
  
  if(type==='loading'){{
    msg.innerHTML = '<span style="display:inline-block;animation:blink 1s infinite">●</span><span style="display:inline-block;animation:blink 1s infinite .2s">●</span><span style="display:inline-block;animation:blink 1s infinite .4s">●</span>';
  }}else if(type==='system'){{
    msg.style.fontSize = '12px';
    msg.style.opacity = '.7';
    msg.style.fontStyle = 'italic';
    msg.textContent = text;
  }}else{{
    msg.textContent = text;
  }}
  
  wrap.appendChild(msg);
  area.appendChild(wrap);
  area.scrollTop = area.scrollHeight;
}}

function clearDshChat(){{
  var area = $('dshChatArea');
  if(area){{
    area.innerHTML = '<div style="display:flex;gap:10px"><div style="font-size:1.5rem">🤖</div><div class="msg ai" style="max-width:80%">👋 对话已清空，我们重新开始吧！<br><br><span style="opacity:.6;font-size:12px">💡 选择左侧不同的 Agent 体验不同能力</span></div></div>';
  }}
  // 清空当前 Agent 的对话历史
  if(_dshChatHistory[_curDshAgent]){{
    _dshChatHistory[_curDshAgent] = [];
  }}
}}

function showDshPlugins(){{
  alert('🧩 Harness 插件系统\\n\\n已加载插件:\\n• @dsh/core - 核心引擎\\n• @dsh/agent - Agent 框架\\n• @dsh/memory - 记忆系统\\n• @dsh/tools - 工具调用\\n• @dsh/ui - 界面组件\\n\\n完整插件列表请在终端运行: harness plugin list');
}}

// ========== 文件上传 ==========
var _dshAttachments = [];
function onDshFileSelected(inp){{
  var files = inp.files;
  if(!files || !files.length) return;
  for(var i=0;i<files.length;i++){{
    (function(file){{
      // 文件大小检查
      if(file.size > MAX_FILE_SIZE){{
        alert('文件「' + file.name + '」超过 10MB 限制，请上传更小的文件');
        return;
      }}
      
      var isImage = file.type && file.type.startsWith('image/');
      var isText = /\\.(txt|md|py|js|ts|html|css|json|csv|xml|yml|yaml|sh|bat|c|cpp|java|go|rs|php|rb|swift|kt)$/i.test(file.name);
      
      var reader = new FileReader();
      
      if(isImage){{
        reader.onload = function(e){{
          _dshAttachments.push({{name:file.name, size:file.size, type:file.type, isImage:true, isText:false, data:e.target.result}});
          renderDshAttachPreview();
        }};
        reader.readAsDataURL(file);
      }}else if(isText){{
        reader.onload = function(e){{
          _dshAttachments.push({{name:file.name, size:file.size, type:file.type, isImage:false, isText:true, data:e.target.result}});
          renderDshAttachPreview();
        }};
        reader.readAsText(file);
      }}else{{
        reader.onload = function(){{
          _dshAttachments.push({{name:file.name, size:file.size, type:file.type, isImage:false, isText:false, data:null}});
          renderDshAttachPreview();
        }};
        reader.readAsDataURL(file);
      }}
    }})(files[i]);
  }}
  inp.value = '';
}}

function renderDshAttachPreview(){{
  var preview = $('dshAttachPreview');
  if(!_dshAttachments.length){{ preview.style.display='none'; return; }}
  preview.style.display = 'flex';
  var h = '';
  _dshAttachments.forEach(function(f, idx){{
    if(f.type && f.type.startsWith('image/')){{
      h += '<div class="attach-thumb" title="'+f.name+'">';
      h += '<img src="'+f.data+'">';
      h += '<button class="attach-remove" onclick="removeDshAttach('+idx+')">×</button>';
      h += '</div>';
    }}else{{
      var icon = '📄';
      if(/\\.(pdf)$/i.test(f.name)) icon = '📕';
      else if(/\\.(doc|docx)$/i.test(f.name)) icon = '📘';
      else if(/\\.(txt|md)$/i.test(f.name)) icon = '📝';
      else if(/\\.(zip|rar|7z)$/i.test(f.name)) icon = '🗜️';
      else if(/\\.(py|js|html|css|json)$/i.test(f.name)) icon = '💻';
      else if(/\\.(csv|xls|xlsx)$/i.test(f.name)) icon = '📊';
      h += '<div class="attach-thumb" title="'+f.name+'">';
      h += '<span class="attach-icon">'+icon+'</span>';
      h += '<button class="attach-remove" onclick="removeDshAttach('+idx+')">×</button>';
      h += '</div>';
    }}
  }});
  preview.innerHTML = h;
}}

function removeDshAttach(idx){{
  _dshAttachments.splice(idx,1);
  renderDshAttachPreview();
}}

// ========== +号菜单 ==========
function toggleDshPlusMenu(){{
  var menu = $('dshPlusMenu');
  if(menu.style.display === 'none' || !menu.style.display){{
    menu.style.display = 'block';
    setTimeout(function(){{
      document.addEventListener('click', closeDshPlusMenuOutside);
    }}, 10);
  }}else{{
    menu.style.display = 'none';
    document.removeEventListener('click', closeDshPlusMenuOutside);
  }}
}}

function closeDshPlusMenuOutside(e){{
  var menu = $('dshPlusMenu');
  var btn = e.target.closest('.plus-btn');
  if(!menu.contains(e.target) && !btn){{
    menu.style.display = 'none';
    document.removeEventListener('click', closeDshPlusMenuOutside);
  }}
}}

function dshMenuAction(type){{
  $('dshPlusMenu').style.display = 'none';
  document.removeEventListener('click', closeDshPlusMenuOutside);
  
  switch(type){{
    case 'upload':
      $('dshFileInput').click();
      break;
    case 'image':
      $('dshImgInput').click();
      break;
    case 'project':
      alert('📂 当前项目文件\\n\\n列出当前 Harness 项目中的所有文件，\\n可直接发送给 Agent 处理。\\n\\n🚧 开发中...');
      break;
    case 'artifacts':
      alert('🏗️ 我的产物\\n\\n查看 Agent 生成的所有产物文件。\\n\\n🚧 开发中...');
      break;
    case 'commands':
      alert('⚡ 命令\\n\\nHarness 快捷命令面板。\\n\\n🚧 开发中...');
      break;
    case 'plugins':
      showDshPlugins();
      break;
    case 'skills':
      alert('🎯 技能\\n\\nAgent 技能系统。\\n\\n🚧 开发中...');
      break;
  }}
}}

// ========== 发送消息（带附件） ==========
function sendDshMsgWithAttach(){{
  var inp = $('dshChatInput');
  var msg = inp.value.trim();
  if(!msg && !_dshAttachments.length) return;
  inp.value = '';
  
  // 检查是否有图片
  var hasImage = _dshAttachments.some(f => f.isImage);
  
  // 构建消息内容
  var msgHtml = '';
  var textContent = '';
  var visionContent = [];
  
  // 附件
  if(_dshAttachments.length){{
    msgHtml += '<div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px">';
    textContent += '【附件】\\n';
    _dshAttachments.forEach(function(f){{
      if(f.isImage){{
        msgHtml += '<img src="'+f.data+'" style="max-width:200px;max-height:150px;border-radius:6px;border:1px solid var(--border)">';
        textContent += '  [图片] '+f.name+'\\n';
        visionContent.push({{ type: 'image_url', image_url: {{ url: f.data }} }});
      }}else{{
        var icon = /\\.(pdf)$/i.test(f.name)?'📕':/\\.(doc|docx)$/i.test(f.name)?'📘':/\\.(txt|md)$/i.test(f.name)?'📝':/\\.(zip|rar|7z)$/i.test(f.name)?'🗜️':/\\.(py|js|html|css|json)$/i.test(f.name)?'💻':'📄';
        msgHtml += '<div style="display:inline-flex;align-items:center;gap:6px;padding:6px 10px;background:rgba(255,255,255,.1);border-radius:6px;font-size:12px">'+icon+' '+f.name+' ('+formatFileSize(f.size)+')</div>';
        textContent += '  [文件] '+f.name+' ('+formatFileSize(f.size)+')\\n';
        // 文本文件 - 读取完整内容
        if(f.isText && f.data){{
          var fileContent = f.data;
          var truncated = fileContent.length > 8000;
          if(truncated) fileContent = fileContent.substring(0,8000) + '\\n...(文件过大，已截断前8000字符)';
          textContent += '    内容:\\n```\\n' + fileContent + '\\n```\\n';
        }}
      }}
    }});
    msgHtml += '</div>';
  }}
  
  if(msg){{
    msgHtml += msg.replace(/\\n/g,'<br>');
    textContent += '\\n' + msg;
    visionContent.push({{ type: 'text', text: msg || '请描述这张图片' }});
  }}else if(hasImage){{
    visionContent.push({{ type: 'text', text: '请详细描述这张图片的内容' }});
    textContent += '\\n请描述图片内容';
  }}
  
  appendDshMsg('user', msgHtml);
  
  // Key 检查
  var key = S.keys.deepseek;
  if(!key){{
    appendDshMsg('ai', '❌ 请先在「设置」中配置 DeepSeek API 密钥！\\n\\n💡 操作步骤：\\n1. 点击底部「设置」标签\\n2. 找到「AI模型设置」\\n3. 填入 DeepSeek API Key 并保存');
    _dshAttachments = [];
    renderDshAttachPreview();
    return;
  }}
  
  // 初始化历史
  if(!_dshChatHistory[_curDshAgent]){{
    _dshChatHistory[_curDshAgent] = [];
  }}
  var hist = _dshChatHistory[_curDshAgent];
  hist.push({{role:'user', content:textContent}});
  if(hist.length > 20) hist = hist.slice(-20);
  
  // loading
  var loadingId = 'dsh-loading-'+Date.now();
  appendDshMsg('loading', '', loadingId);
  
  // 构建消息
  var agentCfg = HARNESS_AGENTS[_curDshAgent] || HARNESS_AGENTS['default'];
  var mc = C.AI_MODELS.deepseek;
  var useVision = hasImage;
  var modelName = useVision ? 'deepseek-v4-flash-vision-exp' : mc.model;
  
  var messages;
  if(useVision){{
    // 视觉模式 - 最新一条用数组形式带图片
    messages = [
      {{role:'system', content: agentCfg.system}},
      ...hist.slice(-6).map(m=>({{role:m.role, content:m.content}})).slice(0,-1), // 除最后一条外的历史
      {{role:'user', content: visionContent}}
    ];
  }}else{{
    messages = [
      {{role:'system', content: agentCfg.system}},
      ...hist.slice(-10).map(m=>({{role:m.role, content:m.content}}))
    ];
  }}
  
  fetch(mc.api_url, {{
    method: 'POST',
    headers: {{
      'Content-Type': 'application/json',
      'Authorization': 'Bearer ' + key
    }},
    body: JSON.stringify({{
      model: modelName,
      messages: messages,
      max_tokens: mc.max_tokens,
      temperature: mc.temperature
    }})
  }}).then(r=>{{
    if(!r.ok){{
      return r.json().then(e=>{{
        if(useVision && e.error?.message?.includes('model')){{
          throw new Error('视觉模型暂不可用，请稍后再试');
        }}
        throw new Error(e.error?.message || 'API错误:'+r.status);
      }});
    }}
    return r.json();
  }}).then(d=>{{
    var ld = document.getElementById(loadingId);
    if(ld) ld.remove();
    
    var reply = d.choices[0].message.content;
    hist.push({{role:'assistant', content:reply}});
    _dshChatHistory[_curDshAgent] = hist;
    
    appendDshMsg('ai', reply);
  }}).catch(e=>{{
    var ld = document.getElementById(loadingId);
    if(ld) ld.remove();
    appendDshMsg('ai', '❌ ' + e.message);
  }});
  
  _dshAttachments = [];
  renderDshAttachPreview();
}}

// 更新 Agent 选择时同步更新 badge
var _origSelectDshAgent = selectDshAgent;
selectDshAgent = function(id){{
  _origSelectDshAgent(id);
  var a = HARNESS_AGENTS[id] || HARNESS_AGENTS['default'];
  var badge = $('dshCurAgentText');
  if(badge) badge.textContent = a.name;
}};

// 一键部署页面跳转浏览器
function navDeploy(u){{
  document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on'));
  document.querySelectorAll('.page').forEach(x=>x.classList.remove('on'));
  document.querySelector('.tab[data-p="browser"]').classList.add('on');
  $('p-browser').classList.add('on');
  nav(u);
}}

// 复制命令到剪贴板
function copyCmd(cmd){{
  if(navigator.clipboard){{
    navigator.clipboard.writeText(cmd).then(()=>{{
      alert('✅ 命令已复制：\\n' + cmd);
    }}).catch(()=>{{
      alert('复制失败，请手动复制：\\n' + cmd);
    }});
  }}else{{
    var ta = document.createElement('textarea');
    ta.value = cmd;
    document.body.appendChild(ta);
    ta.select();
    try{{
      document.execCommand('copy');
      alert('✅ 命令已复制：\\n' + cmd);
    }}catch(e){{
      alert('复制失败，请手动复制：\\n' + cmd);
    }}
    document.body.removeChild(ta);
  }}
}}
function bwSearch(){{var q=$('bw-search').value.trim();if(!q)return;if(/^https?:\\/\\//i.test(q)||/^[\\w-]+(\\.[\\w-]+)+\\/?/.test(q)&&!q.includes(' '))nav(q);else nav(C.BROWSER_SEARCH+encodeURIComponent(q))}}
function updateTime(){{var now=new Date();$('bw-time').textContent=now.toLocaleTimeString('zh-CN',{{hour:'2-digit',minute:'2-digit'}});var days=['星期日','星期一','星期二','星期三','星期四','星期五','星期六'];$('bw-date').textContent=`${{now.getFullYear()}}年${{now.getMonth()+1}}月${{now.getDate()}}日 ${{days[now.getDay()]}}`}}
setInterval(updateTime,1000);updateTime();
// 书签功能
var B=JSON.parse(localStorage.browserBookmarks||'[]');
function addBookmark(url,title){{if(B.find(b=>b.url===url)){{alert('已在书签中');return}}B.unshift({{url:url,title:title||url,time:Date.now()}});localStorage.browserBookmarks=JSON.stringify(B);alert('已添加书签')}}
function removeBookmark(i){{B.splice(i,1);localStorage.browserBookmarks=JSON.stringify(B);renderBookmarks()}}
function renderBookmarks(){{var c=$('bw-bookmarks');if(!c)return;c.innerHTML=B.length?B.map((b,i)=>`\u003cdiv class="glass" style="padding:12px;border-radius:12px;cursor:pointer;display:flex;justify-content:space-between;align-items:center" onclick="nav('${{b.url.replace(/'/g,"\\\\'")}}')">\u003cdiv style="display:flex;align-items:center;gap:10px">\u003ci class="fa-solid fa-star" style="color:var(--accent)"\u003e\u003c/i\u003e\u003cspan style="font-size:14px" \u003e${{b.title.substring(0,30)}}\u003c/span\u003e\u003c/div\u003e\u003cbutton onclick="event.stopPropagation();removeBookmark(${{i}})" style="background:none;border:none;color:#f44;cursor:pointer;font-size:12px"\u003e删除\u003c/button\u003e\u003c/div\u003e`).join(''):'\u003cdiv style="text-align:center;opacity:.5;padding:20px;font-size:13px"\u003e暂无书签\u003c/div\u003e'}}
// 历史记录功能
var BH=JSON.parse(localStorage.browserHistory||'[]');
function addHistory(url,title){{BH=BH.filter(h=>h.url!==url);BH.unshift({{url:url,title:title||url,time:Date.now()}});if(BH.length\u003e100)BH=BH.slice(0,100);localStorage.browserHistory=JSON.stringify(BH);renderHistory()}}
function clearHistory(){{if(!confirm('确定清除所有历史记录？'))return;BH=[];localStorage.removeItem('browserHistory');renderHistory()}}
function renderHistory(){{var c=$('bw-history');if(!c)return;c.innerHTML=BH.length?BH.slice(0,20).map((h,i)=>`\u003cdiv style="padding:8px 12px;cursor:pointer;border-radius:8px;font-size:13px;display:flex;justify-content:space-between;align-items:center" onmouseover="this.style.background='rgba(255,255,255,.1)'" onmouseout="this.style.background=''" onclick="nav('${{h.url.replace(/'/g,"\\\\'")}}')">\u003cspan style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1"\u003e${{h.title.substring(0,40)}}\u003c/span\u003e\u003cspan style="font-size:11px;opacity:.5;margin-left:10px"\u003e${{new Date(h.time).toLocaleDateString('zh-CN')}}\u003c/span\u003e\u003c/div\u003e`).join(''):'\u003cdiv style="text-align:center;opacity:.5;padding:20px;font-size:13px"\u003e暂无历史记录\u003c/div\u003e'}}
function toggleBookmarkPanel(){{var p=$('bw-bookmarks-panel');if(!p)return;p.style.display=p.style.display==='none'?'block':'none';$('bw-history-panel').style.display='none';if(p.style.display!=='none')renderBookmarks()}}
function toggleHistoryPanel(){{var p=$('bw-history-panel');if(!p)return;p.style.display=p.style.display==='none'?'block':'none';$('bw-bookmarks-panel').style.display='none';if(p.style.display!=='none')renderHistory()}}
async function handleMusicCommand(cmd){{var c=cmd.toLowerCase().trim();if(cmd.startsWith('导入歌词')){{var lc=cmd.substring(4).trim();if(!lc){{am('📝 请在「导入歌词」后面粘贴完整的LRC歌词内容（带时间标签）','ai');return true}}if(S.ci<0){{am('⚠️ 请先播放要导入歌词的歌曲~','ai');return true}}try{{plr(lc);if(S.ly.length){{localStorage['lyric_'+ML[S.ci]]=lc;$('ltext').textContent='♪ 歌词已加载';am('✅ 成功导入 '+S.ly.length+' 句歌词，已自动保存，下次播放直接显示~','ai')}}else{{am('❌ 没有解析到有效歌词，请检查格式是否正确（需要带[mm:ss.xx]时间标签的LRC格式）','ai')}}}}catch(e){{am('❌ 歌词解析失败','ai')}}return true}}
if(/^(播放|暂停|继续|停一下|开始)$/.test(c)||/^(播放|暂停)音乐$/.test(c)){{tp();am($('audio').paused?'⏸️ 已暂停播放':'▶️ 开始播放','ai');return true}}
if(/^(上一首|上一曲|前一首|切到上一首)$/.test(c)||/^播放上一/.test(c)){{pp();am('⏮️ 已切换到上一首：'+TL[S.ci],'ai');return true}}
if(/^(下一首|下一曲|后一首|切歌|换一首)$/.test(c)||/^播放下一/.test(c)){{pn();am('⏭️ 已切换到下一首：'+TL[S.ci],'ai');return true}}
if(/^(音量大|音量加|声音大|声音加|调大音量|大点声|大声点)/.test(c)){{var d=/一点|稍微|些/.test(c)?5:10;var v=Math.min(100,parseInt($('vol').value)+d);$('vol').value=v;$('audio').volume=v/100;am('🔊 音量已调至 '+v+'%','ai');return true}}
if(/^(音量小|音量减|声音小|声音减|调小音量|小点声|小声点)/.test(c)){{var d=/一点|稍微|些/.test(c)?5:10;var v=Math.max(0,parseInt($('vol').value)-d);$('vol').value=v;$('audio').volume=v/100;am('🔉 音量已调至 '+v+'%','ai');return true}}
if(/^(静音|取消静音)$/.test(c)){{if($('audio').muted){{$('audio').muted=false;am('🔊 已取消静音','ai')}}else{{$('audio').muted=true;am('🔇 已静音','ai')}}return true}}
if(/^(收藏|喜欢|我喜欢)$/.test(c)){{if(S.ci<0){{am('⚠️ 请先播放音乐','ai');return true}}tf();am(S.fav.includes(S.ci)?'❤️ 已添加到收藏':'💔 已取消收藏','ai');return true}}
if(/^(单曲循环|单曲播放)$/.test(c)){{S.pm='single';am('🔂 已切换到单曲循环','ai');return true}}
if(/^(列表循环|顺序播放)$/.test(c)){{S.pm='order';am('🔁 已切换到列表循环','ai');return true}}
if(/^(随机播放|随机)$/.test(c)){{S.pm='shuffle';am('🔀 已切换到随机播放','ai');return true}}
if(/^(现在播放什么|当前歌曲|放的什么|什么歌|这是什么歌)$/.test(c)){{if(S.ci<0){{am('🎵 当前没有播放音乐','ai');return true}}am('🎵 当前播放：'+TL[S.ci]+'\\n⏱️ '+ft($('audio').currentTime)+' / '+ft($('audio').duration),'ai');return true}}
var m=c.match(/^播放第(\d+)首$/);if(m){{var idx=parseInt(m[1])-1;if(idx>=0&&idx<ML.length){{pm(idx);am('▶️ 正在播放第'+(idx+1)+'首：'+TL[idx],'ai')}}else{{am('⚠️ 超出范围，共'+ML.length+'首歌','ai')}}return true}}
var sm=c.match(/^搜索(.+)$/);if(sm){{var kw=sm[1].trim();$('search').value=kw;um();document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on'));document.querySelectorAll('.page').forEach(x=>x.classList.remove('on'));document.querySelector('[data-p="music"]').classList.add('on');$('p-music').classList.add('on');am('🔍 已搜索"'+kw+'"，已切换到音乐页面','ai');return true}}
if(/^(打开音乐|切换到音乐|去音乐页面)$/.test(c)){{document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on'));document.querySelectorAll('.page').forEach(x=>x.classList.remove('on'));document.querySelector('[data-p="music"]').classList.add('on');$('p-music').classList.add('on');am('🎵 已切换到音乐页面','ai');return true}}
var pMatch=c.match(/^播放(.+)$/);if(pMatch){{var kw=pMatch[1].trim();if(!kw){{am('⚠️ 请输入要播放的歌曲名','ai');return true}}var matches=[];TL.forEach((t,i)=>{{if(t.toLowerCase().includes(kw.toLowerCase()))matches.push({{title:t,idx:i}})}});if(matches.length>0){{if(matches.length===1){{pm(matches[0].idx);am('▶️ 正在播放：'+matches[0].title,'ai');return true}}var html='🔍 本地找到'+matches.length+'首相关歌曲，点击播放：<br><br>';matches.slice(0,10).forEach((m,i)=>{{html+='<button class="song-opt-btn" onclick="pm('+m.idx+')">🎵 '+m.title+'</button>'}});if(matches.length>10)html+='<br><span style="opacity:.5;font-size:12px">...还有'+(matches.length-10)+'首</span>';am(html,'ai');return true}}am('🔍 本地没有找到，正在搜索在线音乐...','ai');try{{var r=await fetch('/api/search_music?keyword='+encodeURIComponent(kw));var d=await r.json();onlineSongs=d.songs||[];if(onlineSongs.length===0){{am('😔 在线也没有找到相关歌曲','ai');return true}}var html='🌐 在线找到'+onlineSongs.length+'首相关歌曲，点击播放：<br><br>';onlineSongs.slice(0,10).forEach((s,i)=>{{html+='<button class="song-opt-btn" onclick="playOnlineSong('+i+')">🌐 '+s.name+' - '+s.artist+'</button>'}});if(onlineSongs.length>10)html+='<br><span style="opacity:.5;font-size:12px">...还有'+(onlineSongs.length-10)+'首</span>';html+='<br><span style="opacity:.6;font-size:12px">💡 已自动切换到音乐页面的「在线」标签</span>';am(html,'ai');document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on'));document.querySelectorAll('.page').forEach(x=>x.classList.remove('on'));document.querySelector('[data-p="music"]').classList.add('on');$('p-music').classList.add('on');switchPlaylistTab('online');um();}}catch(e){{am('❌ 在线搜索失败：'+e.message,'ai');}}return true}}


if(/^(音乐帮助|音乐指令|音乐命令|怎么控制音乐)$/.test(c)){{am('🎵 音乐控制指令：\\n\\n▶️ 播放控制：播放、暂停、上一首、下一首\\n🔊 音量控制：音量大/小、大点声、小点声、静音\\n❤️ 收藏管理：收藏、喜欢\\n🔁 播放模式：单曲循环、列表循环、随机播放\\n🔍 搜索播放：搜索+关键词、播放第N首、播放+歌曲名\\n🌐 AI点歌：播放+歌曲名，本地没有自动搜索在线音乐\\nℹ️ 信息查询：现在播放什么、当前歌曲\\n\\n直接对我说指令即可控制音乐~\\\\n📝 歌词控制：歌词、全屏歌词、生成歌词、导入歌词','ai');return true}}
if(/^(歌词|显示歌词|查看歌词|什么歌词)$/.test(c)){{if(S.ci<0){{am('⚠️ 请先播放音乐','ai');return true}}if(!S.ly.length){{am('📝 当前歌曲暂无本地歌词，你可以说「生成歌词」让AI帮你生成~','ai');return true}}var lt=S.ly.map(l=>l.text).join('\\\\n');am('📝 《'+TL[S.ci]+'》歌词：\\\\n\\\\n'+lt,'ai');return true}}
if(/^(全屏歌词|大字歌词|大字体歌词)$/.test(c)){{if(S.ci<0){{am('⚠️ 请先播放音乐','ai');return true}}toggleFullLyric();am('🎤 已切换全屏歌词模式','ai');return true}}
return false}}
async function sai(){{var m=$('aiin').value.trim();if(!m||S.gen)return;$('aiin').value='';am(m,'user');if(await handleMusicCommand(m))return;S.gen=!0;$('aisend').style.display='none';$('aistop').style.display='flex';var mc=C.AI_MODELS[S.cm],key=S.keys[S.cm];if(!key){{am('❌ 请先在设置配置API密钥！','ai');S.gen=!1;$('aisend').style.display='flex';$('aistop').style.display='none';return}}var _um=m;if(/^(生成歌词|帮我生成歌词|写歌词|歌词生成)$/.test(m.toLowerCase().trim())&&S.ci>=0){{_um=`请生成歌曲《${{TL[S.ci]}}》的完整LRC格式歌词，每行带[mm:ss.xx]时间标签。`}}var ms=[{{role:'system',content:'你是枫溪铃AI助手，请用中文回答。'}},...S.mem.slice(-20).map(x=>({{role:x.role,content:x.content}})),{{role:'user',content:_um}}];try{{S.ac=new AbortController();var r=await fetch(mc.api_url,{{method:'POST',headers:{{'Content-Type':'application/json',Authorization:`Bearer ${{key}}`}},body:JSON.stringify({{model:mc.model,messages:ms,max_tokens:parseInt($('mtok').value),temperature:parseFloat($('temp').value)}}),signal:S.ac.signal}});if(!r.ok){{var e=await r.json().catch(()=>({{}}));throw new Error(e.error?.message||`API错误:${{r.status}}`)}}var d=await r.json(),rp=d.choices[0].message.content;am(rp,'ai');if(/^(生成歌词|帮我生成歌词|写歌词|歌词生成)$/.test(m.toLowerCase().trim())&&S.ci>=0){{try{{plr(rp);if(S.ly.length){{localStorage['lyric_'+ML[S.ci]]=rp;$('ltext').textContent='♪ 歌词已加载';am('✅ 歌词已自动保存，下次播放直接显示~','ai')}}}}catch(e){{}}}}S.mem.push({{role:'user',content:m,time:Date.now()}});S.mem.push({{role:'assistant',content:rp,time:Date.now()}});if(S.mem.length>500)S.mem=S.mem.slice(-500);sv('mem',S.mem);ump()}}catch(e){{if(e.name=='AbortError')am('⏹已停止','ai');else am(`❌ ${{e.message}}`,'ai')}}finally{{S.gen=!1;S.ac=null;$('aisend').style.display='flex';$('aistop').style.display='none'}}}}
function am(c,r){{var d=document.createElement('div');d.className=`msg ${{r}}`;d.innerHTML=c.replace(/\\n/g,'<br>');$('aichat').appendChild(d);$('aichat').scrollTop=$('aichat').scrollHeight}}

// ========== 普通聊天文件上传 ==========
var _aiAttachments = [];
var MAX_FILE_SIZE = 10 * 1024 * 1024; // 10MB

function onAiFileSelected(inp){{
  var files = inp.files;
  if(!files || !files.length) return;
  
  for(var i=0;i<files.length;i++){{
    (function(file){{
      // 文件大小检查
      if(file.size > MAX_FILE_SIZE){{
        alert('文件「' + file.name + '」超过 10MB 限制，请上传更小的文件');
        return;
      }}
      
      var isImage = file.type && file.type.startsWith('image/');
      var isText = /\\.(txt|md|py|js|ts|html|css|json|csv|xml|yml|yaml|sh|bat|c|cpp|java|go|rs|php|rb|swift|kt)$/i.test(file.name);
      
      var reader = new FileReader();
      reader.onload = function(e){{
        var attach = {{
          name: file.name,
          size: file.size,
          type: file.type,
          isImage: isImage,
          isText: isText,
          data: e.target.result  // dataURL(for image) or text(for text)
        }};
        _aiAttachments.push(attach);
        renderAiAttachPreview();
      }};
      
      if(isImage){{
        reader.readAsDataURL(file);
      }}else if(isText){{
        reader.readAsText(file);
      }}else{{
        // 其他文件只存文件名和大小，不读内容
        reader.onload = function(){{
          _aiAttachments.push({{
            name: file.name,
            size: file.size,
            type: file.type,
            isImage: false,
            isText: false,
            data: null
          }});
          renderAiAttachPreview();
        }};
        reader.readAsDataURL(file); // 触发一下即可
      }}
    }})(files[i]);
  }}
  inp.value = '';
}}

function renderAiAttachPreview(){{
  var preview = $('aiAttachPreview');
  if(!_aiAttachments.length){{ preview.style.display='none'; return; }}
  preview.style.display = 'flex';
  var h = '';
  _aiAttachments.forEach(function(f, idx){{
    if(f.type && f.type.startsWith('image/')){{
      h += '<div class="attach-thumb" title="'+f.name+'">';
      h += '<img src="'+f.data+'">';
      h += '<button class="attach-remove" onclick="removeAiAttach('+idx+')">×</button>';
      h += '</div>';
    }}else{{
      var icon = '📄';
      if(/\\.(pdf)$/i.test(f.name)) icon = '📕';
      else if(/\\.(doc|docx)$/i.test(f.name)) icon = '📘';
      else if(/\\.(txt|md)$/i.test(f.name)) icon = '📝';
      else if(/\\.(zip|rar|7z)$/i.test(f.name)) icon = '🗜️';
      else if(/\\.(py|js|html|css|json)$/i.test(f.name)) icon = '💻';
      else if(/\\.(csv|xls|xlsx)$/i.test(f.name)) icon = '📊';
      h += '<div class="attach-thumb" title="'+f.name+'">';
      h += '<span class="attach-icon">'+icon+'</span>';
      h += '<button class="attach-remove" onclick="removeAiAttach('+idx+')">×</button>';
      h += '</div>';
    }}
  }});
  preview.innerHTML = h;
}}

// ========== +号菜单 ==========
function toggleAiPlusMenu(){{
  var menu = $('aiPlusMenu');
  if(menu.style.display === 'none' || !menu.style.display){{
    menu.style.display = 'block';
    // 点击其他地方关闭
    setTimeout(function(){{
      document.addEventListener('click', closeAiPlusMenuOutside);
    }}, 10);
  }}else{{
    menu.style.display = 'none';
    document.removeEventListener('click', closeAiPlusMenuOutside);
  }}
}}

function closeAiPlusMenuOutside(e){{
  var menu = $('aiPlusMenu');
  var btn = e.target.closest('.plus-btn');
  if(!menu.contains(e.target) && !btn){{
    menu.style.display = 'none';
    document.removeEventListener('click', closeAiPlusMenuOutside);
  }}
}}

function aiMenuAction(type){{
  $('aiPlusMenu').style.display = 'none';
  document.removeEventListener('click', closeAiPlusMenuOutside);
  
  switch(type){{
    case 'upload':
      $('aiFileInput').click();
      break;
    case 'image':
      $('aiImgInput').click();
      break;
    case 'project':
      alert('📂 当前项目文件\\n\\n此功能将列出当前项目中的所有文件，\\n选择后可直接发送给 AI 分析。\\n\\n🚧 开发中...');
      break;
    case 'artifacts':
      alert('🏗️ 我的产物\\n\\n查看 AI 生成的所有产物文件，\\n包括代码、文档、图片等。\\n\\n🚧 开发中...');
      break;
    case 'commands':
      alert('⚡ 命令\\n\\n快捷命令面板，可快速执行常用指令。\\n\\n🚧 开发中...');
      break;
    case 'plugins':
      alert('🧩 插件\\n\\n管理和启用 AI 插件，扩展更多能力。\\n\\n🚧 开发中...');
      break;
    case 'skills':
      alert('🎯 技能\\n\\n查看和管理 AI 技能，解锁专属能力。\\n\\n🚧 开发中...');
      break;
  }}
}}

function removeAiAttach(idx){{
  _aiAttachments.splice(idx,1);
  renderAiAttachPreview();
}}

function formatFileSize(bytes){{
  if(bytes<1024) return bytes+'B';
  if(bytes<1024*1024) return (bytes/1024).toFixed(1)+'KB';
  return (bytes/1024/1024).toFixed(1)+'MB';
}}

// 修改 sai 函数支持附件
async function saiWithAttach(){{
  var m=$('aiin').value.trim();
  if(!m && !_aiAttachments.length) return;
  if(S.gen) return;
  $('aiin').value='';
  
  // 检查是否有图片
  var hasImage = _aiAttachments.some(f => f.isImage);
  
  // 构建用户消息（带附件）- 用于显示
  var msgHtml = '';
  // 构建纯文本内容 - 用于记忆和非视觉模型
  var textContent = '';
  // 构建视觉消息内容 - 用于视觉模型（数组形式）
  var visionContent = [];
  
  // 附件部分
  if(_aiAttachments.length){{
    msgHtml += '<div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px">';
    textContent += '【附件】\\n';
    
    _aiAttachments.forEach(function(f){{
      if(f.isImage){{
        // 图片显示
        msgHtml += '<img src="'+f.data+'" style="max-width:200px;max-height:150px;border-radius:6px;border:1px solid var(--border)">';
        textContent += '  [图片] '+f.name+'\\n';
        // 视觉模型用
        visionContent.push({{
          type: 'image_url',
          image_url: {{ url: f.data }}
        }});
      }}else{{
        var icon = /\\.(pdf)$/i.test(f.name)?'📕':/\\.(doc|docx)$/i.test(f.name)?'📘':/\\.(txt|md)$/i.test(f.name)?'📝':/\\.(zip|rar|7z)$/i.test(f.name)?'🗜️':/\\.(py|js|html|css|json)$/i.test(f.name)?'💻':'📄';
        msgHtml += '<div style="display:inline-flex;align-items:center;gap:6px;padding:6px 10px;background:rgba(255,255,255,.1);border-radius:6px;font-size:12px">'+icon+' '+f.name+' ('+formatFileSize(f.size)+')</div>';
        textContent += '  [文件] '+f.name+' ('+formatFileSize(f.size)+')\\n';
        
        // 文本文件 - 读取完整内容
        if(f.isText && f.data){{
          var fileContent = f.data;
          var truncated = fileContent.length > 8000;
          if(truncated) fileContent = fileContent.substring(0,8000) + '\\n...(文件过大，已截断前8000字符)';
          textContent += '    内容:\\n```\\n' + fileContent + '\\n```\\n';
        }}
      }}
    }});
    msgHtml += '</div>';
  }}
  
  // 文字部分
  if(m){{
    msgHtml += m.replace(/\\n/g,'<br>');
    textContent += '\\n' + m;
    visionContent.push({{ type: 'text', text: m || '请描述这张图片' }});
  }}else if(hasImage){{
    visionContent.push({{ type: 'text', text: '请详细描述这张图片的内容' }});
    textContent += '\\n请描述图片内容';
  }}
  
  // 显示用户消息
  am(msgHtml,'user');
  
  // 音乐指令检查
  if(await handleMusicCommand(m)){{ _aiAttachments=[]; renderAiAttachPreview(); return; }}
  
  S.gen=!0;
  $('aisend').style.display='none';
  $('aistop').style.display='flex';
  
  var mc=C.AI_MODELS[S.cm],key=S.keys[S.cm];
  if(!key){{
    am('❌ 请先在设置配置API密钥！','ai');
    S.gen=!1;$('aisend').style.display='flex';$('aistop').style.display='none';
    _aiAttachments=[]; renderAiAttachPreview();
    return;
  }}
  
  // 歌词生成特殊处理
  var _um = textContent;
  if(/^(生成歌词|帮我生成歌词|写歌词|歌词生成)$/.test(m.toLowerCase().trim())&&S.ci>=0){{
    _um=`请生成歌曲《${{TL[S.ci]}}》的完整LRC格式歌词，每行带[mm:ss.xx]时间标签。`;
  }}
  
  // 构建消息
  var ms;
  var useVision = hasImage && S.cm === 'deepseek';
  var modelName = mc.model;
  
  if(useVision){{
    // 使用视觉模型
    modelName = 'deepseek-v4-flash-vision-exp';
    ms = [
      {{role:'system',content:'你是枫溪铃AI助手，请用中文回答。'}},
      {{role:'user', content: visionContent}}
    ];
    am('👁️ 正在使用视觉模型分析图片...', 'ai');
  }}else{{
    ms = [
      {{role:'system',content:'你是枫溪铃AI助手，请用中文回答。'}},
      ...S.mem.slice(-20).map(x=>({{role:x.role,content:x.content}})),
      {{role:'user',content:_um}}
    ];
  }}
  
  try{{
    S.ac=new AbortController();
    var r=await fetch(mc.api_url,{{
      method:'POST',
      headers:{{'Content-Type':'application/json',Authorization:`Bearer ${{key}}`}},
      body:JSON.stringify({{
        model: modelName,
        messages: ms,
        max_tokens: parseInt($('mtok').value),
        temperature: parseFloat($('temp').value)
      }}),
      signal:S.ac.signal
    }});
    if(!r.ok){{
      var e=await r.json().catch(()=>({{}}));
      // 如果视觉模型失败，提示用户
      if(useVision && e.error?.message?.includes('model')){{
        throw new Error('视觉模型暂不可用，请稍后再试');
      }}
      throw new Error(e.error?.message||`API错误:${{r.status}}`);
    }}
    var d=await r.json(),rp=d.choices[0].message.content;
    
    // 如果是视觉模式，先移除前面的"正在分析"提示
    if(useVision){{
      var chatArea = $('aichat');
      if(chatArea && chatArea.lastChild) chatArea.removeChild(chatArea.lastChild);
    }}
    
    am(rp,'ai');
    if(/^(生成歌词|帮我生成歌词|写歌词|歌词生成)$/.test(m.toLowerCase().trim())&&S.ci>=0){{
      try{{plr(rp);if(S.ly.length){{localStorage['lyric_'+ML[S.ci]]=rp;$('ltext').textContent='♪ 歌词已加载';am('✅ 歌词已自动保存，下次播放直接显示~','ai')}}}}catch(e){{}}
    }}
    S.mem.push({{role:'user',content:textContent,time:Date.now()}});
    S.mem.push({{role:'assistant',content:rp,time:Date.now()}});
    if(S.mem.length>500)S.mem=S.mem.slice(-500);
    sv('mem',S.mem);ump();
  }}catch(e){{
    if(e.name=='AbortError')am('⏹已停止','ai');
    else am(`❌ ${{e.message}}`,'ai');
  }}finally{{
    S.gen=!1;S.ac=null;
    $('aisend').style.display='flex';$('aistop').style.display='none';
    _aiAttachments=[]; renderAiAttachPreview();
  }}
}}
function ump(){{var ms=S.mem.slice(-30);$('memoryp').innerHTML=ms.length?ms.map((m,i)=>`<div onclick="$('aiin').value='${{m.content.replace(/'/g,"\\'").substring(0,50)}}...'" style="padding:6px;cursor:pointer;border-radius:4px;font-size:12px;opacity:${{1-i*.02}}"><span>${{m.role=='user'?'👤':'🤖'}}</span> ${{m.content.substring(0,35)}}...</div>`).join(''):'<div style="text-align:center;opacity:.5;padding:20px">暂无记忆</div>'}}
function rc(){{var c=$('ceditor').value,l=$('clang').value,o=$('output');if(l=='javascript'){{try{{var lg='',ol=console.log;console.log=(...a)=>lg+=a.join(' ')+'\\n';var r=eval(c);console.log=ol;o.textContent=lg+(r!==undefined?'=> '+JSON.stringify(r):'执行完成')}}catch(e){{o.textContent='❌ '+e.message}}}}else if(l=='html'){{var w=window.open('','_blank');w.document.write(c)}}else{{o.textContent=`${{l}}需AI支持，复制代码到AI助手运行`}}}}
function ssc(){{var c=$('ceditor').value.trim();if(!c)return;var n=prompt('名称：');if(!n)return;S.snip.push({{name:n,code:c,lang:$('clang').value,time:Date.now()}});sv('snip',S.snip);uss()}}
function uss(){{$('snippets').innerHTML=S.snip.map((s,i)=>`<div style="display:flex;justify-content:space-between;padding:6px 8px;cursor:pointer;border-radius:4px;font-size:13px"><span onclick="ls(${{i}})">💾 ${{s.name}} (${{s.lang}})</span><button onclick="event.stopPropagation();ds(${{i}})" style="color:#f44;background:none;border:none">×</button></div>`).join('')||'<div style="text-align:center;opacity:.5">暂无</div>'}}
function ls(i){{var s=S.snip[i];$('ceditor').value=s.code;$('clang').value=s.lang}}
function ds(i){{S.snip.splice(i,1);sv('snip',S.snip);uss()}}
function aeq(p){{if(C.EQ_PRESETS[p]){{var ss=document.querySelectorAll('#eqs input');C.EQ_PRESETS[p].forEach((v,i)=>{{if(ss[i])ss[i].value=v;ss[i].nextElementSibling.textContent=(v>0?'+':'')+v+'dB'}})}}}}
function applyCustomBg(imgData){{if(!imgData){{document.body.classList.remove('custom-bg-active');return}}document.documentElement.style.setProperty('--custom-bg-image',`url(${{imgData}})`);document.body.classList.add('custom-bg-active')}}
function setCustomBg(imgData){{S.customBg=imgData;applyCustomBg(imgData);localStorage.customBg=imgData}}

function resetTheme(){{S.dark=!0;S.blur=20;S.sat=180;S.bgBlur=0;S.bgMaskOpacity=0;S.cardGlow=0;S.glowOpacity=.5;S.customBg=null;document.body.classList.add('dark');document.documentElement.style.setProperty('--blur','20px');document.documentElement.style.setProperty('--sat','180%');document.documentElement.style.setProperty('--bg-blur','0px');document.documentElement.style.setProperty('--bg-mask-opacity','0');document.documentElement.style.setProperty('--card-glow','0px');document.documentElement.style.setProperty('--card-glow-opacity','.5');document.body.classList.remove('custom-bg-active');$('dmode').textContent='🌙 已开启';$('bv').textContent='20px';$('blur').value=20;$('sv').textContent='180%';$('sat').value=180;$('bgblurv').textContent='0px';$('bgblur').value=0;$('bgmaskv').textContent='0%';$('bgmask').value=0;$('cardglowv').textContent='0px';$('cardglow').value=0;$('glowopacityv').textContent='50%';$('glowopacity').value=50;localStorage.removeItem('customBg');localStorage.dark='true';localStorage.blur=20;localStorage.sat=180;localStorage.bgBlur=0;localStorage.bgMaskOpacity=0;localStorage.cardGlow=0;localStorage.glowOpacity=.5;S.playerSize=0;$('playersize').value=0;updatePlayerSize()}}

// 更新播放器大小
function updatePlayerSize(){{
  var size = S.playerSize || 0;
  
  // 计算侧边栏宽度
  var sideWidth = 400 * (1 - size / 100);
  document.documentElement.style.setProperty('--side-width', sideWidth + 'px');
  
  // 计算封面大小
  var coverSize = 120 + size * 1.6; // 120px -> 280px
  document.documentElement.style.setProperty('--cover-size', coverSize + 'px');
  
  // 最大模式判断
  if(size >= 95){{
    document.body.classList.add('player-max-mode');
  }}else{{
    document.body.classList.remove('player-max-mode');
    document.body.classList.remove('show-max-playlist');
  }}
  
  // 更新标签文字
  var labels = ['标准', '略大', '较大', '很大', '最大'];
  var idx = Math.min(Math.floor(size / 25), 4);
  if($('psv')){{
    $('psv').textContent = labels[idx];
  }}
  
  // 保存
  localStorage.playerSize = size;
}}

// 切换最大模式下的歌曲列表显示
function toggleMaxPlaylist(){{
  document.body.classList.toggle('show-max-playlist');
}}
function toggleAiCode(){{var p=$('ai-code-panel');p.style.display=p.style.display==='none'?'flex':'none'}}
function extractCode(text){{var m=text.match(/```[\\s\\S]*?```/g);if(m){{return m.map(b=>b.replace(/```\\w*\\n?/g,'').trim()).join('\\n\\n')}}return text.trim()}}
async function aiCodeRun(){{var mode=$('ai-code-mode').value,prompt=$('ai-code-prompt').value.trim(),code=$('ceditor').value,lang=$('clang').value;if(!prompt&&mode!=='explain'&&mode!=='optimize'&&mode!=='fix'){{alert('请输入需求描述');return}}if((mode==='modify'||mode==='explain'||mode==='fix'||mode==='optimize')&&!code.trim()){{alert('请先在编辑器中写入代码');return}}var mc=C.AI_MODELS[S.cm],key=S.keys[S.cm];if(!key){{$('ai-code-status').textContent='❌ 请先在设置配置API密钥！';return}}var sysPrompt='',userMsg='';switch(mode){{case'generate':sysPrompt=`你是专业的${{lang}}程序员，请直接输出完整可运行的代码，不要多余解释。代码用\\`\\`\\`包裹。`;userMsg=`请用${{lang}}编写以下功能的代码：\\n${{prompt}}`;break;case'modify':sysPrompt=`你是专业的${{lang}}程序员，请根据用户需求修改代码，直接输出修改后的完整代码，不要多余解释。代码用\\`\\`\\`包裹。`;userMsg=`原始代码：\\n\\`\\`\\`${{lang}}\\n${{code}}\\n\\`\\`\\`\\n\\n修改需求：${{prompt}}`;break;case'explain':sysPrompt=`你是专业的编程老师，请用中文详细解释这段${{lang}}代码的功能、逻辑和关键点。`;userMsg=`请解释以下${{lang}}代码：\\n\\`\\`\\`${{lang}}\\n${{code}}\\n\\`\\`\\`\\n\\n${{prompt?'补充说明：'+prompt:''}}`;break;case'fix':sysPrompt=`你是专业的${{lang}}程序员，请分析代码中的Bug并修复，直接输出修复后的完整代码，用\\`\\`\\`包裹，并简要说明修复了什么。`;userMsg=`请修复以下${{lang}}代码中的Bug：\\n\\`\\`\\`${{lang}}\\n${{code}}\\n\\`\\`\\`\\n\\n${{prompt?'问题描述：'+prompt:'请自行查找并修复Bug'}}`;break;case'optimize':sysPrompt=`你是专业的${{lang}}程序员，请优化这段代码的性能和可读性，直接输出优化后的完整代码，用\\`\\`\\`包裹，并简要说明优化点。`;userMsg=`请优化以下${{lang}}代码：\\n\\`\\`\\`${{lang}}\\n${{code}}\\n\\`\\`\\`\\n\\n${{prompt?'优化方向：'+prompt:'请综合优化性能和可读性'}}`;break}}S.gen=!0;$('ai-code-run').style.display='none';$('ai-code-stop').style.display='flex';$('ai-code-status').textContent='⏳ AI思考中...';try{{S.ac=new AbortController();var r=await fetch(mc.api_url,{{method:'POST',headers:{{'Content-Type':'application/json',Authorization:`Bearer ${{key}}`}},body:JSON.stringify({{model:mc.model,messages:[{{role:'system',content:sysPrompt}},{{role:'user',content:userMsg}}],max_tokens:4096,temperature:0.7}}),signal:S.ac.signal}});if(!r.ok){{var e=await r.json().catch(()=>({{}}));throw new Error(e.error?.message||`API错误:${{r.status}}`)}}var d=await r.json(),rp=d.choices[0].message.content;if(mode==='explain'){{$('output').textContent=rp;$('ai-code-status').textContent='✅ 解释完成，结果在输出区'}}else{{var newCode=extractCode(rp);if(newCode){{$('ceditor').value=newCode;$('ai-code-status').textContent='✅ 完成！代码已写入编辑器'}}else{{$('output').textContent=rp;$('ai-code-status').textContent='⚠️ 未提取到代码，结果在输出区'}}}}}}catch(e){{if(e.name==='AbortError')$('ai-code-status').textContent='⏹ 已停止';else $('ai-code-status').textContent='❌ '+e.message}}finally{{S.gen=!1;S.ac=null;$('ai-code-run').style.display='flex';$('ai-code-stop').style.display='none'}}}}
document.addEventListener('DOMContentLoaded',()=>{{
  if(localStorage.getItem('focusMode')==='true'){{
    document.body.classList.add('focus-mode');
    var btn=$('focusBtn');
    if(btn){{btn.innerHTML='<i class="fa-solid fa-compress"></i> 退出';}}
  }}
document.querySelectorAll('.tab').forEach(t=>t.addEventListener('click',()=>{{
  document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on'));
  document.querySelectorAll('.page').forEach(x=>x.classList.remove('on'));
  t.classList.add('on');
  $('p-'+t.dataset.p).classList.add('on');
  if(t.dataset.p==='play'){{updatePlayList();syncPlayPage();}}
  // 切换到在线影视页面时，不再自动搜索热门推荐，保留预制占位卡片
  // if(t.dataset.p==='online-video' && !currentSearchKeyword){{
  //   setTimeout(function(){{ searchOnlineVideo('热门电影'); }}, 300);
  // }}
}}));
$('play').addEventListener('click',tp);$('prev').addEventListener('click',pp);$('next').addEventListener('click',pn);
  // 初始化视频分类
  if(typeof initVideoCategories === 'function') {{ initVideoCategories(); }}
$('loop').addEventListener('click',()=>{{S.pm='order';alert('列表循环')}});$('single').addEventListener('click',()=>{{S.pm='single';alert('单曲循环')}});$('shuffle').addEventListener('click',()=>{{S.pm='shuffle';alert('随机播放')}});
$('fav').addEventListener('click',tf);$('albumMenuBtn').addEventListener('click',function(e){{e.stopPropagation();var m=document.getElementById('albumDropdown');m.style.display=m.style.display==='none'?'block':'none'}});document.addEventListener('click',function(){{document.getElementById('albumDropdown').style.display='none'}});$('lrcfull').addEventListener('click',toggleFullLyric);$('vol').addEventListener('input',function(){{$('audio').volume=this.value/100}});
$('speed').addEventListener('click',()=>{{var ss=[.5,.75,1,1.25,1.5,2],i=ss.indexOf(S.spd);S.spd=ss[(i+1)%ss.length];$('audio').playbackRate=S.spd;$('spd').textContent=S.spd.toFixed(2)+'x'}});
$('sleep').addEventListener('click',()=>{{var ts=[0,5,10,15,20,30,45,60,90,120,-1],i=ts.indexOf(S.sleepM);S.sleepM=ts[(i+1)%ts.length];if(S.sleepT)clearTimeout(S.sleepT);if(S.sleepM>0)S.sleepT=setTimeout(()=>{{$('audio').pause();S.sleepM=0}},S.sleepM*60000);alert(S.sleepM==-1?'播完关闭':S.sleepM==0?'取消定时':`${{S.sleepM}}分钟后关闭`)}});
var _drag=false;function _up(e){{var r=$('pbar').getBoundingClientRect(),p=Math.max(0,Math.min(1,(e.clientX-r.left)/r.width));$('pfill').style.width=p*100+'%';$('pthumb').style.left=p*100+'%'}}function _sk(e){{if(isNaN($('audio').duration))return;var r=$('pbar').getBoundingClientRect(),p=Math.max(0,Math.min(1,(e.clientX-r.left)/r.width));$('audio').currentTime=p*$('audio').duration}}$('pbar').addEventListener('mousedown',function(e){{_drag=true;_up(e);e.preventDefault()}});
document.addEventListener('mousemove',function(e){{if(_drag)_up(e)}});document.addEventListener('mouseup',function(e){{if(_drag){{_drag=false;_sk(e)}}}});
$('audio').addEventListener('timeupdate',()=>{{if(isNaN($('audio').duration))return;if(!_drag){{var p=$('audio').currentTime/$('audio').duration*100;$('pfill').style.width=p+'%';$('pthumb').style.left=p+'%';if($('play-pfill')){{$('play-pfill').style.width=p+'%';$('play-pthumb').style.left=p+'%'}}}};$('ctime').textContent=ft($('audio').currentTime);$('ttime').textContent=ft($('audio').duration);if($('play-curtime')){{$('play-curtime').textContent=ft($('audio').currentTime);$('play-tottime').textContent=ft($('audio').duration)}};if(S.ly.length){{var a=S.ly[0];for(var i=0;i<S.ly.length;i++){{if($('audio').currentTime>=S.ly[i].time)a=S.ly[i];else break}}$('ltext').textContent=a.content;if($('play-ltext'))$('play-ltext').textContent=a.content;updateFullLyric()}}}});
$('audio').addEventListener('ended',pn);$('search').addEventListener('input',um);$('sort').addEventListener('change',um);
$('search').addEventListener('keydown',function(e){{if(e.key==='Enter'&&currentPlaylistTab==='online')searchOnlineMusic(this.value.trim());}});
$('clrhist').addEventListener('click',()=>{{S.hist=[];sv('hist',[]);uh()}});
$('newpl').addEventListener('click',()=>{{var n=prompt('专辑名称：');if(n){{S.pl.push({{name:n,songs:[]}});sv('pl',S.pl);upl()}}}});$('aisortalb').addEventListener('click',aiSortAlbums);
$('loadv').addEventListener('click',()=>{{var u=$('vurl').value.trim();if(u)lv(u)}});$('vsearch').addEventListener('input',uv);
$('bgo').addEventListener('click',()=>nav($('burl').value));$('burl').addEventListener('keydown',e=>{{if(e.key=='Enter')nav($('burl').value)}});
$('bopen').addEventListener('click',()=>{{var u=$('burl').value;if(!u.startsWith('http'))u='https://'+u;window.open(u,'_blank')}});
$('bback').addEventListener('click',()=>{{try{{$('biframe').contentWindow.history.back()}}catch(e){{}}}});
$('bfwd').addEventListener('click',()=>{{try{{$('biframe').contentWindow.history.forward()}}catch(e){{}}}});
$('bref').addEventListener('click',()=>$('biframe').src=$('biframe').src);
$('bhome').addEventListener('click',()=>{{$('biframe').style.display='none';$('bwelcome').style.display='flex'}});
$('bbookmark').addEventListener('click',()=>{{var u=$('burl').value;if(u&&u!=='https://www.baidu.com')addBookmark(u,u);else alert('请先访问网页再添加书签');toggleBookmarkPanel()}});
$('bhistory').addEventListener('click',toggleHistoryPanel);
// 旧版AI助手元素已在AGI重构中移除，跳过绑定（防止null.addEventListener报错）
if($('aisend'))$('aisend').addEventListener('click',saiWithAttach);
if($('aiin'))$('aiin').addEventListener('keydown',e=>{{if(e.key=='Enter'&&!e.shiftKey){{e.preventDefault();saiWithAttach()}}}});
if($('aistop'))$('aistop').addEventListener('click',()=>{{if(S.ac)S.ac.abort()}});
if($('clrmem'))$('clrmem').addEventListener('click',()=>{{S.mem=[];sv('mem',[]);ump()}});
if($('temp'))$('temp').addEventListener('input',function(){{if($('tval'))$('tval').textContent=this.value}});
if($('mtok'))$('mtok').addEventListener('input',function(){{if($('mtval'))$('mtval').textContent=this.value}});
$('run').addEventListener('click',rc);$('savecode').addEventListener('click',ssc);
$('clearcode').addEventListener('click',()=>$('ceditor').value='');$('clrout').addEventListener('click',()=>$('output').textContent='');
$('code-upload').addEventListener('change',function(e){{var file=e.target.files[0];if(!file)return;var ext=file.name.split('.').pop().toLowerCase();var langMap={{'js':'javascript','py':'python','html':'html','css':'css','txt':'javascript','json':'javascript'}};if(langMap[ext])$('clang').value=langMap[ext];var reader=new FileReader();reader.onload=function(ev){{$('ceditor').value=ev.target.result}};reader.readAsText(file)}});
// AI编程功能
$('aicoding').addEventListener('click',()=>{{var p=$('ai-code-panel');p.style.display=p.style.display==='none'?'flex':'none'}});
$('ai-code-close').addEventListener('click',()=>{{$('ai-code-panel').style.display='none'}});
$('ai-code-run').addEventListener('click',aiCodeRun);
$('ai-code-stop').addEventListener('click',()=>{{if(S.ac)S.ac.abort()}});
$('clrsnip').addEventListener('click',()=>{{S.snip=[];sv('snip',[]);uss()}});
$('dmode').addEventListener('click',()=>{{S.dark=!S.dark;document.body.classList.toggle('dark',S.dark);$('dmode').textContent=S.dark?'🌙 已开启':'☀️ 已关闭';localStorage.dark=S.dark}});
$('blur').addEventListener('input',function(){{S.blur=this.value;document.documentElement.style.setProperty('--blur',S.blur+'px');$('bv').textContent=S.blur+'px'}});
$('sat').addEventListener('input',function(){{S.sat=this.value;document.documentElement.style.setProperty('--sat',S.sat+'%');$('sv').textContent=S.sat+'%';localStorage.sat=S.sat}});
$('bgblur').addEventListener('input',function(){{S.bgBlur=this.value;document.documentElement.style.setProperty('--bg-blur',S.bgBlur+'px');$('bgblurv').textContent=S.bgBlur+'px';localStorage.bgBlur=S.bgBlur}});
$('bgmask').addEventListener('input',function(){{S.bgMaskOpacity=this.value/100;document.documentElement.style.setProperty('--bg-mask-opacity',S.bgMaskOpacity);$('bgmaskv').textContent=this.value+'%';localStorage.bgMaskOpacity=S.bgMaskOpacity}});
$('cardglow').addEventListener('input',function(){{S.cardGlow=this.value;document.documentElement.style.setProperty('--card-glow',S.cardGlow+'px');$('cardglowv').textContent=S.cardGlow+'px';localStorage.cardGlow=S.cardGlow}});
$('glowopacity').addEventListener('input',function(){{S.glowOpacity=this.value/100;document.documentElement.style.setProperty('--card-glow-opacity',S.glowOpacity);$('glowopacityv').textContent=this.value+'%';localStorage.glowOpacity=S.glowOpacity}});
  $('playersize').addEventListener('input',function(){{
    S.playerSize=parseInt(this.value);
    var sideWidth=400*(1-S.playerSize/100);
    document.documentElement.style.setProperty('--side-width',sideWidth+'px');
    if(S.playerSize>=95){{
      document.querySelector('.side').style.opacity='0';
      document.querySelector('.side').style.pointerEvents='none';
    }}else{{
      document.querySelector('.side').style.opacity='1';
      document.querySelector('.side').style.pointerEvents='auto';
    }}
    var labels=['标准','略大','较大','很大','最大'];
    var idx=Math.min(Math.floor(S.playerSize/25),4);
    $('psv').textContent=labels[idx];
    sv('playerSize',S.playerSize);
  }});
$('bg-upload').addEventListener('change',function(e){{var file=e.target.files[0];if(file&&file.type.startsWith('image/')){{var reader=new FileReader();reader.onload=function(ev){{setCustomBg(ev.target.result)}};reader.readAsDataURL(file)}}}});

$('resettheme').addEventListener('click',function(){{if(confirm('确定要重置所有外观设置吗？')){{resetTheme()}}}});
// 播放器大小初始化
if($('playersize')){{
  $('playersize').value = S.playerSize || 0;
  $('playersize').addEventListener('input',function(){{
    S.playerSize = parseInt(this.value);
    updatePlayerSize();
  }});
}}
updatePlayerSize();
$('savekeys').addEventListener('click',()=>{{
  var modelVal = $('modelSelect').value;
  if(modelVal === 'custom' && $('customModel')) modelVal = $('customModel').value.trim() || 'deepseek-chat';
  S.keys={{deepseek:$('dskey').value.trim(),doubao:$('dbkey').value.trim(),openclaw:$('ockey').value.trim(),model:modelVal}};
  sv('keys',S.keys);
  // 同步到AI助手设置
  try{{
    if(typeof AGI!=='undefined' && AGI.settings){{
      AGI.settings.model = modelVal;
      AGI.currentProvider = 'deepseek';
      AGI.saveSettings();
      // 更新对话页下拉框显示
      var pSel = document.getElementById('agiProviderSelect');
      var mSel = document.getElementById('agiModelSelect');
      if(pSel) pSel.value = 'deepseek';
      if(mSel && typeof AGI._updateModelOptions === 'function'){{
        AGI._updateModelOptions('deepseek');
        mSel.value = modelVal;
      }}
    }}
  }}catch(e){{}}
  alert('API密钥和模型已保存！');
}});
// 模型选择变化时显示/隐藏自定义输入框
if($('modelSelect')){{$('modelSelect').addEventListener('change',function(){{
  var row=$('customModelRow');
  if(row) row.style.display = this.value === 'custom' ? 'block' : 'none';
}});}}
// 模型选择（旧版AI助手元素已移除，加空值保护防止TypeError）
var mc=['deepseek','doubao','openclaw'];if($('models')){{mc.forEach(m=>{{var b=document.createElement('div');b.className='model-btn'+(m===S.cm?' on':'');b.style.borderColor=C.AI_MODELS[m].color;b.innerHTML=`${{C.AI_MODELS[m].name}}`;b.addEventListener('click',()=>{{document.querySelectorAll('.model-btn').forEach(x=>x.classList.remove('on'));b.classList.add('on');S.cm=m}});$('models').appendChild(b)}})}}
// 均衡器预设
Object.keys(C.EQ_PRESETS).slice(0,8).forEach(p=>{{var b=document.createElement('button');b.className='gbtn';b.style.cssText='font-size:11px;padding:4px 8px';b.textContent=p;b.addEventListener('click',()=>aeq(p));$('eqp').appendChild(b)}});
// 均衡器滑块
['32','64','125','250','500','1k','2k','4k','8k','16k'].forEach((f,i)=>{{var d=document.createElement('div');d.style.cssText='display:flex;align-items:center;gap:4px;margin-bottom:4px';d.innerHTML=`<span style="font-size:10px;width:24px">${{f}}</span><input type="range" min="-12" max="12" value="0" style="flex:1"><span style="font-size:10px;width:36px">0dB</span>`;$('eqs').appendChild(d)}});
// 恢复深色模式
if(localStorage.dark!==undefined){{S.dark=localStorage.dark==='true';document.body.classList.toggle('dark',S.dark);$('dmode').textContent=S.dark?'🌙 已开启':'☀️ 已关闭'}}
// 恢复虚化
if(localStorage.blur){{S.blur=parseInt(localStorage.blur);$('blur').value=S.blur;$('bv').textContent=S.blur+'px';document.documentElement.style.setProperty('--blur',S.blur+'px')}}
// 恢复饱和度
if(localStorage.sat){{S.sat=parseInt(localStorage.sat);$('sat').value=S.sat;$('sv').textContent=S.sat+'%';document.documentElement.style.setProperty('--sat',S.sat+'%')}}
// 恢复背景模糊
if(localStorage.bgBlur){{S.bgBlur=parseInt(localStorage.bgBlur);$('bgblur').value=S.bgBlur;$('bgblurv').textContent=S.bgBlur+'px';document.documentElement.style.setProperty('--bg-blur',S.bgBlur+'px')}}
// 恢复背景遮罩
if(localStorage.bgMaskOpacity){{S.bgMaskOpacity=parseFloat(localStorage.bgMaskOpacity);$('bgmask').value=S.bgMaskOpacity*100;$('bgmaskv').textContent=Math.round(S.bgMaskOpacity*100)+'%';document.documentElement.style.setProperty('--bg-mask-opacity',S.bgMaskOpacity)}}
// 恢复卡片光晕
if(localStorage.cardGlow){{S.cardGlow=parseInt(localStorage.cardGlow);$('cardglow').value=S.cardGlow;$('cardglowv').textContent=S.cardGlow+'px';document.documentElement.style.setProperty('--card-glow',S.cardGlow+'px')}}
// 恢复光晕透明度
if(localStorage.glowOpacity){{S.glowOpacity=parseFloat(localStorage.glowOpacity);$('glowopacity').value=S.glowOpacity*100;$('glowopacityv').textContent=Math.round(S.glowOpacity*100)+'%';document.documentElement.style.setProperty('--card-glow-opacity',S.glowOpacity)}}
  // 恢复播放器大小
  if(localStorage.playerSize!==undefined){{
    S.playerSize=parseInt(localStorage.playerSize);
    $('playersize').value=S.playerSize;
    var sideWidth=400*(1-S.playerSize/100);
    document.documentElement.style.setProperty('--side-width',sideWidth+'px');
    if(S.playerSize>=95){{
      document.querySelector('.side').style.opacity='0';
      document.querySelector('.side').style.pointerEvents='none';
    }}
    var labels=['标准','略大','较大','很大','最大'];
    var idx=Math.min(Math.floor(S.playerSize/25),4);
    $('psv').textContent=labels[idx];
  }}
// 恢复自定义背景
if(localStorage.customBg){{S.customBg=localStorage.customBg;applyCustomBg(S.customBg)}}
// 加载API密钥
if(S.keys.deepseek)$('dskey').value=S.keys.deepseek;if(S.keys.doubao)$('dbkey').value=S.keys.doubao;if(S.keys.openclaw)$('ockey').value=S.keys.openclaw;
// 恢复模型选择
if($('modelSelect') && S.keys.model){{
  var savedModel = S.keys.model;
  var found = false;
  for(var i=0;i<$('modelSelect').options.length;i++){{
    if($('modelSelect').options[i].value === savedModel){{ found = true; break; }}
  }}
  if(found){{
    $('modelSelect').value = savedModel;
  }}else{{
    $('modelSelect').value = 'custom';
    if($('customModel')) $('customModel').value = savedModel;
    if($('customModelRow')) $('customModelRow').style.display = 'block';
  }}
}}
// 初始化模型选择器
if($('aiModelSel')){{
  // 填充选项
  var sel = $('aiModelSel');
  sel.innerHTML = '';
  var models = C.AI_MODELS;
  for(var key in models){{
    var opt = document.createElement('option');
    opt.value = key;
    opt.textContent = models[key].name;
    sel.appendChild(opt);
  }}
  if(S.cm) sel.value = S.cm;
  // 切换模型时保存
  sel.onchange = function(){{
    S.cm = this.value;
    sv('cm', S.cm);
  }};
}}
// 恢复专注模式状态
if(localStorage.focusMode === 'true'){{
  document.body.classList.add('focus-mode');
  var btn=$('focusBtn');
  if(btn){{
    btn.innerHTML='<i class="fa-solid fa-compress"></i> 退出';
  }}
}}
// 恢复播放列表显示状态
if(localStorage.showPlaylist === 'true'){{
  document.body.classList.add('show-playlist');
}}
// 初始渲染
um();uh();upl();uss();ump();updateFavCount();

// ESC键支持
document.addEventListener('keydown', function(e){{
  if(e.key === 'Escape'){{
    // 如果播放列表开着，先关播放列表
    if(document.body.classList.contains('show-playlist')){{
      document.body.classList.remove('show-playlist');
      localStorage.setItem('showPlaylist', 'false');
      return;
    }}
    // 如果专注模式开着，退出专注模式
    if(document.body.classList.contains('focus-mode')){{
      toggleFocusMode();
    }}
  }}
}});
// 恢复API密钥显示
}});

// 初始化在线音乐页面
setTimeout(function(){{
  if(typeof initOnlinePage === 'function') {{
    initOnlinePage();
  }}
}}, 500);


// 播放页同步初始化
if($('p-play')){{
  startPlayPageSync();
}}
// 在线音乐页面初始化
if($('p-online')){{
  loadOnlineAlbums();
  startOnlinePlayerSync();
}}


// ========== 在线音乐独立页面完整功能 ==========

var onlineSyncTimer = null;
var onlineAlbums = [];
var currentOnlineAlbum = -1;

// ========== 推荐专辑（网易云风格） ==========
var recommendedAlbums = [
  {{ id: 1, name: '每日推荐', desc: '每日更新', gradient: 'album-gradient-1', icon: 'fa-calendar-day', keyword: '每日推荐歌曲' }},
  {{ id: 2, name: '热门榜单', desc: '全网最热', gradient: 'album-gradient-2', icon: 'fa-fire', keyword: '热门歌曲排行榜' }},
  {{ id: 3, name: '新歌速递', desc: '最新上线', gradient: 'album-gradient-3', icon: 'fa-bolt', keyword: '最新歌曲' }},
  {{ id: 4, name: '华语金曲', desc: '经典华语', gradient: 'album-gradient-4', icon: 'fa-star', keyword: '华语经典歌曲' }},
  {{ id: 5, name: '欧美精选', desc: '欧美流行', gradient: 'album-gradient-5', icon: 'fa-globe', keyword: '欧美流行歌曲' }},
  {{ id: 6, name: '日语流行', desc: '日语精选', gradient: 'album-gradient-6', icon: 'fa-music', keyword: '日语流行歌曲' }},
  {{ id: 7, name: '韩语流行', desc: '韩语精选', gradient: 'album-gradient-7', icon: 'fa-heart', keyword: '韩语流行歌曲' }},
  {{ id: 8, name: '古风歌曲', desc: '古风精选', gradient: 'album-gradient-8', icon: 'fa-leaf', keyword: '古风歌曲' }},
  {{ id: 9, name: '民谣精选', desc: '民谣歌曲', gradient: 'album-gradient-9', icon: 'fa-guitar', keyword: '民谣歌曲' }},
  {{ id: 10, name: '轻音乐', desc: '放松心情', gradient: 'album-gradient-10', icon: 'fa-headphones', keyword: '轻音乐' }},
  {{ id: 11, name: '晚苏', desc: '精选歌曲', gradient: 'album-gradient-6', icon: 'fa-microphone', keyword: '晚苏' }},
  {{ id: 12, name: '碗叔', desc: '精选歌曲', gradient: 'album-gradient-7', icon: 'fa-user', keyword: '碗叔' }}
]

// ========== 专辑缓存功能 ==========
function getTodayStr() {{
  var d = new Date();
  return d.getFullYear() + '-' + (d.getMonth()+1) + '-' + d.getDate();
}}

function getAlbumCache(keyword) {{
  try {{
    var data = localStorage.getItem('album_cache_' + keyword);
    if (!data) return null;
    var obj = JSON.parse(data);
    if (obj.date === getTodayStr()) {{
      return obj.songs;
    }}
    return null;
  }} catch(e) {{
    return null;
  }}
}}

function setAlbumCache(keyword, songs) {{
  try {{
    var obj = {{
      date: getTodayStr(),
      songs: songs
    }};
    localStorage.setItem('album_cache_' + keyword, JSON.stringify(obj));
  }} catch(e) {{}}
}}

// ========== 每日自动更新 ==========
function checkDailyUpdate() {{
  try {{
    var today = getTodayStr();
    var lastUpdate = localStorage.getItem('last_album_update_date');
    if (lastUpdate === today) return;
    
    localStorage.setItem('last_album_update_date', today);
    
    // 后台静默更新前5个热门专辑
    var topAlbums = recommendedAlbums.slice(0, 5);
    var index = 0;
    
    function updateNextAlbum() {{
      if (index >= topAlbums.length) return;
      var album = topAlbums[index];
      index++;
      
      if (getAlbumCache(album.keyword)) {{
        setTimeout(updateNextAlbum, 100);
        return;
      }}
      
      try {{
        fetch('/api/search_music?keyword=' + encodeURIComponent(album.keyword))
          .then(function(r) {{ return r.json(); }})
          .then(function(d) {{
            if (d.songs && d.songs.length > 0) {{
              setAlbumCache(album.keyword, d.songs);
            }}
          }})
          .catch(function(e) {{ console.error('更新专辑失败:', e); }})
          .finally(function() {{
            setTimeout(updateNextAlbum, 800);
          }});
      }} catch(e) {{
        setTimeout(updateNextAlbum, 800);
      }}
    }}
    
    setTimeout(updateNextAlbum, 2000);
  }} catch(e) {{}}
}}

if (document.readyState === 'loading') {{
  document.addEventListener('DOMContentLoaded', checkDailyUpdate);
}} else {{
  checkDailyUpdate();
}};

// 渲染推荐专辑网格
function renderRecommendedAlbums() {{
  var grid = $('online-album-grid');
  if(!grid) return;
  var html = '';
  for(var i = 0; i < recommendedAlbums.length; i++) {{
    var album = recommendedAlbums[i];
    html += '<div class="album-card" onclick="playRecommendedAlbum(' + i + ')" ondblclick="refreshAlbumCover(' + i + ')" title="双击更换封面">';
    html += '<div class="album-cover ' + album.gradient + '">';
    html += '<i class="fa-solid ' + album.icon + ' album-icon"></i>';
    html += '<div class="album-play-btn"><i class="fa-solid fa-play"></i></div>';
    html += '</div>';
    html += '<div class="album-info">';
    html += '<div class="album-name">' + album.name + '</div>';
    html += '<div class="album-desc">' + album.desc + '</div>';
    html += '</div>';
    html += '</div>';
  }}
  grid.innerHTML = html;
}}

// 播放推荐专辑（搜索相关歌曲）
function playRecommendedAlbum(index) {{
  var album = recommendedAlbums[index];
  $('online-songs-title').textContent = album.name;
  $('online-search-input').value = album.keyword;
  currentOnlineAlbum = index;
  
  // 先看有没有今天的缓存，秒开
  var cachedSongs = getAlbumCache(album.keyword);
  if (cachedSongs && cachedSongs.length > 0) {{
    onlineSongs = cachedSongs;
    currentSearchOffset = cachedSongs.length;
    hasMoreSongs = true; // 先假设还有更多，滚动时会验证
    updateOnlineSongsList2();
    
    // 添加滚动监听（只加一次）
    if(!scrollListenerAdded) {{
      var listEl = $('online-songs-list');
      if(listEl && listEl.parentElement) {{
        var scrollContainer = listEl.parentElement;
        scrollContainer.addEventListener('scroll', function() {{
          if(scrollContainer.scrollTop + scrollContainer.clientHeight >= scrollContainer.scrollHeight - 50) {{
            loadMoreSongs();
          }}
        }});
        scrollListenerAdded = true;
      }}
    }}
    return;
  }}
  
  // 没有缓存就搜索，并且自动缓存
  searchOnlineMusic2(album.keyword, album.keyword);
}}

// 更新专辑封面（随机更换渐变色）
function refreshAlbumCover(index) {{
  var gradients = [
    'album-gradient-1', 'album-gradient-2', 'album-gradient-3', 'album-gradient-4',
    'album-gradient-5', 'album-gradient-6', 'album-gradient-7', 'album-gradient-8',
    'album-gradient-9', 'album-gradient-10'
  ];
  var randomGradient = gradients[Math.floor(Math.random() * gradients.length)];
  recommendedAlbums[index].gradient = randomGradient;
  renderRecommendedAlbums();
}}

// ========== 迷你播放条同步 ==========
var miniPlayerTimer = null;

function updateMiniPlayer() {{
  var audio = $('audio');
  if(!audio) return;
  
  // 更新播放/暂停按钮
  var picon = $('mini-picon');
  if(picon) {{
    if(audio.paused) {{
      picon.className = 'fa-solid fa-play';
    }} else {{
      picon.className = 'fa-solid fa-pause';
    }}
  }}
  
  // 更新进度条
  var pfill = $('mini-pfill');
  if(pfill && audio.duration) {{
    var percent = (audio.currentTime / audio.duration) * 100;
    pfill.style.width = percent + '%';
  }}
  
  // 更新歌曲信息
  var titleEl = $('mini-title');
  var artistEl = $('mini-artist');
  var coverEl = $('mini-cover');
  
  if(titleEl && TL && TL[S.ci]) {{
    var fullTitle = TL[S.ci];
    var parts = fullTitle.split(' - ');
    if(parts.length >= 2) {{
      titleEl.textContent = parts[0];
      artistEl.textContent = parts.slice(1).join(' - ');
    }} else {{
      titleEl.textContent = fullTitle;
      artistEl.textContent = '未知歌手';
    }}
  }}
  
  // 更新封面
  if(coverEl) {{
    var mainCover = $('cover');
    if(mainCover && mainCover.style.backgroundImage) {{
      coverEl.style.backgroundImage = mainCover.style.backgroundImage;
      coverEl.innerHTML = '';
    }}
  }}
}}

function startMiniPlayerSync() {{
  if(miniPlayerTimer) return;
  updateMiniPlayer();
  miniPlayerTimer = setInterval(updateMiniPlayer, 500);
}}

// ========== 搜索历史和热门搜索 ==========
var hotSearches = ['周杰伦', '林俊杰', '陈奕迅', '薛之谦', '邓紫棋', '许嵩', '毛不易', '周深', '轻音乐', '古风'];

var searchHistory = [];
// 热门搜索关键词
var hotSearchKeywords = ['周杰伦', '林俊杰', '陈奕迅', '薛之谦', '毛不易', '邓紫棋', '许嵩', '李荣浩', '周深', '华晨宇', '轻音乐', '古风', '民谣', '电子', '摇滚'];


function loadSearchHistory() {{
  try {{
    var saved = localStorage.getItem('searchHistory');
    if(saved) {{
      searchHistory = JSON.parse(saved);
    }}
  }} catch(e) {{
    searchHistory = [];
  }}
}}

function saveSearchHistory() {{
  try {{
    localStorage.setItem('searchHistory', JSON.stringify(searchHistory));
  }} catch(e) {{}}
}}

function addToSearchHistory(keyword) {{
  if(!keyword || keyword.trim() === '') return;
  keyword = keyword.trim();
  var idx = searchHistory.indexOf(keyword);
  if(idx > -1) {{
    searchHistory.splice(idx, 1);
  }}
  searchHistory.unshift(keyword);
  if(searchHistory.length > 10) {{
    searchHistory = searchHistory.slice(0, 10);
  }}
  saveSearchHistory();
}}

function clearSearchHistory() {{
  searchHistory = [];
  saveSearchHistory();
  renderSearchHistory();
}}


function renderHotSearch() {{
  var container = $('search-hot-tags');
  if(!container) return;
  
  var html = '';
  for(var i = 0; i < hotSearchKeywords.length; i++) {{
    html += '<div class="hot-tag" onclick="searchByTag(this.textContent)">' + hotSearchKeywords[i] + '</div>';
  }}
  container.innerHTML = html;
}}

function renderSearchHistory() {{
  var historyEl = $('search-history-tags');
  var sectionEl = $('search-history-section');
  
  if(!historyEl) return;
  
  if(searchHistory.length === 0) {{
    if(sectionEl) sectionEl.style.display = 'none';
    return;
  }}
  
  if(sectionEl) sectionEl.style.display = 'block';
  
  var html = '';
  for(var i = 0; i < searchHistory.length; i++) {{
    html += '<div class="hot-tag" onclick="searchByTag(this.textContent)">' + searchHistory[i] + '</div>';
  }}
  historyEl.innerHTML = html;
}}
function searchByTag(keyword) {{
  $('online-search-input').value = keyword;
  searchOnlineMusic2(keyword);
  hideSearchHistoryPanel();
}}


// ========== 音质选择 ==========
var currentQuality = 'standard';


// ========== 右侧面板标签切换 ==========
function switchOnlineTab(tab) {{
  // 切换标签按钮
  var tabs = document.querySelectorAll('.online-tab');
  tabs.forEach(function(t) {{
    t.classList.remove('active');
    if(t.dataset.tab === tab) {{
      t.classList.add('active');
    }}
  }});
  
  // 切换内容
  var contents = document.querySelectorAll('.online-tab-content');
  contents.forEach(function(c) {{
    c.classList.remove('active');
  }});
  
  var content = document.getElementById('online-' + tab + '-content');
  if(content) {{
    content.classList.add('active');
  }}
}}

// ========== 在线歌词面板 ==========
var onlineLyricTimer = null;

function updateOnlineLyricPanel() {{
  var panel = $('online-lyric-panel');
  if(!panel) return;
  
  // 如果没有歌词，显示空状态
  if(!S.ly || S.ly.length === 0) {{
    panel.innerHTML = '<div class="online-lyric-empty"><i class="fa-solid fa-music" style="font-size:32px;opacity:.3"></i><p style="opacity:.5;font-size:.85rem">暂无歌词</p></div>';
    return;
  }}
  
  // 获取当前歌词索引
  var audio = $('audio');
  if(!audio || !audio.currentTime) return;
  
  var currentTime = audio.currentTime;
  var curIdx = 0;
  
  for(var i = 0; i < S.ly.length; i++) {{
    if(currentTime >= S.ly[i].time) {{
      curIdx = i;
    }} else {{
      break;
    }}
  }}
  
  // 渲染歌词
  var html = '';
  for(var i = 0; i < S.ly.length; i++) {{
    var activeClass = (i === curIdx) ? ' active' : '';
    html += '<div class="online-lyric-line' + activeClass + '" id="online-lyric-' + i + '">' + S.ly[i].content + '</div>';
  }}
  
  panel.innerHTML = html;
  
  // 滚动到当前行
  var currentLine = document.getElementById('online-lyric-' + curIdx);
  if(currentLine) {{
    currentLine.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
  }}
}}

function startOnlineLyricSync() {{
  if(onlineLyricTimer) return;
  onlineLyricTimer = setInterval(function() {{
    // 只在歌词面板可见时更新
    var tabContent = $('online-lyric-content');
    if(tabContent && tabContent.classList.contains('active')) {{
      updateOnlineLyricPanel();
    }}
  }}, 500);
}}


function toggleQualityMenu() {{
  var menu = $('quality-menu');
  if(menu) {{
    menu.classList.toggle('show');
  }}
}}

function setQuality(quality, label) {{
  currentQuality = quality;
  var labelEl = $('current-quality');
  if(labelEl) {{
    labelEl.textContent = label;
  }}
  
  // 保存到localStorage
  try {{
    localStorage.setItem('musicQuality', quality);
  }} catch(e) {{}}
  
  // 关闭菜单
  var menu = $('quality-menu');
  if(menu) {{
    menu.classList.remove('show');
  }}
}}

// 加载保存的音质设置
function loadQualitySetting() {{
  try {{
    var saved = localStorage.getItem('musicQuality');
    if(saved) {{
      currentQuality = saved;
      var labelEl = $('current-quality');
      if(labelEl) {{
        var labels = {{
          'standard': '标准',
          'higher': '较高',
          'highest': '极高'
        }};
        labelEl.textContent = labels[saved] || '标准';
      }}
    }}
  }} catch(e) {{}}
}}

// 点击页面其他地方关闭音质菜单
document.addEventListener('click', function(e) {{
  var selector = document.querySelector('.quality-selector');
  if(selector && !selector.contains(e.target)) {{
    var menu = $('quality-menu');
    if(menu) {{
      menu.classList.remove('show');
    }}
  }}
}});


function showSearchHistoryPanel() {{
  var panel = $('search-history-panel');
  if(panel) {{
    renderSearchHistory();
    panel.style.display = 'block';
  }}
}}

function hideSearchHistoryPanel() {{
  var panel = $('search-history-panel');
  if(panel) {{
    panel.style.display = 'none';
  }}
}}

// ========== 双击播放（单击选中） ==========
function selectOnlineSong(i) {{
  var items = document.querySelectorAll('.online-song-item');
  for(var j = 0; j < items.length; j++) {{
    items[j].classList.remove('selected');
  }}
  var item = $('online-song-' + i);
  if(item) {{
    item.classList.add('selected');
  }}
}}



// AI推荐关键词库


function updateOnlineSongsList2(){{
  // 在线搜索模式
  if(true){{
    $('online-songs-count').innerHTML=onlineSongs.length+' 首 <button onclick="aiRecommendSongs2()" style="margin-left:8px;padding:3px 10px;font-size:11px;background:linear-gradient(135deg,var(--accent),#a855f7);color:#fff;border:none;border-radius:6px;cursor:pointer;">✨ 换一批</button>';
    if(onlineSongs.length===0){{
      $('online-songs-list').innerHTML='<div style="text-align:center;padding:40px;"><i class="fa-solid fa-wand-magic-sparkles" style="font-size:48px;margin-bottom:16px;display:block;color:var(--accent);"></i><p style="font-size:14px;opacity:.8;margin-bottom:20px;">不知道听什么？让AI给你推荐吧~</p><button class="gbtn" onclick="aiRecommendSongs2()" style="background:linear-gradient(135deg,var(--accent),#a855f7);padding:10px 24px;font-size:14px;"><i class="fa-solid fa-sparkles"></i> AI推荐歌曲</button></div>';
    }}else{{
      $('online-songs-list').innerHTML=onlineSongs.map((s,i)=>`
        <div class="song-item" onclick="playOnlineSong(${{i}})">
          <div class="song-info">
            <span class="song-idx">${{i+1}}</span>
            <span class="song-title">🌐 ${{s.name}} - ${{s.artist}}</span>
          </div>
          <button class="song-fav" onclick="event.stopPropagation();addOnlineToFav(${{i}})">
            <i class="fa-regular fa-heart"></i>
          </button>
        </div>
      `).join('');
    }}
    return;
  }}
  // 更新歌单标题
  if(currentPlaylist>=0 && currentPlaylist<S.pl.length){{
    $('playlist-title').style.display='flex';
    $('main-tabs').style.display='none';
    $('current-pl-name').textContent=S.pl[currentPlaylist].name;
  }}else{{
    $('playlist-title').style.display='none';
    $('main-tabs').style.display='flex';
  }}
  var f=($('search').value||'').toLowerCase(),sb=$('sort').value;
  var songs=ML.map((s,i)=>({{src:s,title:TL[i],idx:i}}));
  // 歌单筛选
  if(currentPlaylist>=0 && currentPlaylist<S.pl.length){{
    var plSongs=S.pl[currentPlaylist].songs;
    songs=songs.filter(s=>plSongs.includes(s.idx));
  }}
  // 收藏筛选
  if(currentPlaylistTab==='fav')songs=songs.filter(s=>S.fav.includes(s.idx));
  // 搜索筛选
  if(f)songs=songs.filter(s=>s.title.toLowerCase().includes(f));
  if(sb=='名称')songs.sort((a,b)=>a.title.localeCompare(b.title));
  else if(sb=='最近')songs.sort((a,b)=>{{var ai=S.hist.indexOf(a.idx),bi=S.hist.indexOf(b.idx);return(ai==-1?999:ai)-(bi==-1?999:bi)}});
  $('online-songs-count').textContent=songs.length;
  $('online-songs-list').innerHTML=songs.map(s=>`
    <div class="song-item ${{s.idx===S.ci?'active':''}}" onclick="pm(${{s.idx}})">
      <div class="song-info">
        <span class="song-idx">${{s.idx+1}}</span>
        <span class="song-title">${{s.src.startsWith('http')?'🌐':'🎵'}} ${{s.title}}</span>
      </div>
      <button class="song-fav ${{S.fav.includes(s.idx)?'faved':''}}" onclick="event.stopPropagation();tfi(${{s.idx}})">
        <i class="fa-${{S.fav.includes(s.idx)?'solid':'regular'}} fa-heart"></i>
      </button>
    </div>
  `).join('')}}

// 分页相关变量
var currentSearchOffset = 0;
var hasMoreSongs = false;
var isLoadingMore = false;
var scrollListenerAdded = false;

async function searchOnlineMusic2(keyword, cacheKey){{
  if(!keyword||isSearching)return;
  isSearching=true;
  $('online-songs-list').innerHTML='<div style="text-align:center;padding:40px;opacity:.6;"><i class="fa-solid fa-spinner fa-spin" style="font-size:32px;margin-bottom:16px;display:block;"></i><p>搜索中...</p></div>';
  try{{
    var r=await fetch('/api/search_music?keyword='+encodeURIComponent(keyword));
    var d=await r.json();
    onlineSongs=d.songs||[];
    currentSearchOffset = 0;
    hasMoreSongs = d.hasMore || false;
    isLoadingMore = false;
    if(cacheKey) setAlbumCache(cacheKey, onlineSongs);
    updateOnlineSongsList2();
    
    // 添加滚动监听（只加一次）
    if(!scrollListenerAdded) {{
      var listEl = $('online-songs-list');
      if(listEl && listEl.parentElement) {{
        var scrollContainer = listEl.parentElement;
        scrollContainer.addEventListener('scroll', function() {{
          // 滚动到底部附近时加载更多
          if(scrollContainer.scrollTop + scrollContainer.clientHeight >= scrollContainer.scrollHeight - 50) {{
            loadMoreSongs();
          }}
        }});
        scrollListenerAdded = true;
      }}
    }}
  }}catch(e){{
    $('online-songs-list').innerHTML='<div style="text-align:center;padding:40px;opacity:.6;"><i class="fa-solid fa-exclamation-triangle" style="font-size:32px;margin-bottom:16px;display:block;"></i><p>搜索失败，请稍后重试</p></div>';
    console.error('搜索失败:',e);
  }}finally{{
    isSearching=false;
  }}
}}

// 加载更多歌曲
async function loadMoreSongs() {{
  if(isLoadingMore || !hasMoreSongs) return;
  
  var keyword = $('online-search-input').value;
  if(!keyword) return;
  
  isLoadingMore = true;
  
  // 在列表底部加加载提示
  var listEl = $('online-songs-list');
  if(listEl) {{
    var loadingDiv = document.createElement('div');
    loadingDiv.className = 'load-more-loading';
    loadingDiv.style.cssText = 'text-align:center;padding:20px;opacity:.6;';
    loadingDiv.innerHTML = '<i class="fa-solid fa-spinner fa-spin" style="margin-right:8px;"></i>加载中...';
    listEl.appendChild(loadingDiv);
  }}
  
  try {{
    var nextOffset = onlineSongs.length;
    var r = await fetch('/api/search_music?keyword=' + encodeURIComponent(keyword) + '&offset=' + nextOffset);
    var d = await r.json();
    
    if(d.songs && d.songs.length > 0) {{
      onlineSongs = onlineSongs.concat(d.songs);
      currentSearchOffset = nextOffset;
      hasMoreSongs = d.hasMore || false;
      updateOnlineSongsList2();
    }} else {{
      hasMoreSongs = false;
    }}
  }} catch(e) {{
    console.error('加载更多失败:', e);
  }} finally {{
    isLoadingMore = false;
    // 移除加载提示
    var loadingEl = document.querySelector('.load-more-loading');
    if(loadingEl) loadingEl.remove();
    
    // 如果没有更多了，显示没有更多了
    if(!hasMoreSongs) {{
      var listEl = $('online-songs-list');
      if(listEl && !document.querySelector('.no-more')) {{
        var noMoreDiv = document.createElement('div');
        noMoreDiv.className = 'no-more';
        noMoreDiv.style.cssText = 'text-align:center;padding:20px;opacity:.4;font-size:12px;';
        noMoreDiv.textContent = '—— 没有更多了 ——';
        listEl.appendChild(noMoreDiv);
      }}
    }}
  }}
}}


// ========== 播放历史与AI推荐 ==========
function getPlayHistory() {{
  try {{
    var data = localStorage.getItem('play_history');
    return data ? JSON.parse(data) : [];
  }} catch(e) {{
    return [];
  }}
}}

function savePlayHistory(song) {{
  try {{
    var history = getPlayHistory();
    // 去重：如果已经有这首歌了，就删掉旧的，加到最前面
    history = history.filter(function(s) {{ return s.id !== song.id; }});
    // 加到最前面
    history.unshift({{
      id: song.id,
      name: song.name,
      artist: song.artist,
      time: Date.now()
    }});
    // 最多保留100首
    if (history.length > 100) {{
      history = history.slice(0, 100);
    }}
    localStorage.setItem('play_history', JSON.stringify(history));
  }} catch(e) {{}}
}}

function getAIRecommendKeyword() {{
  var history = getPlayHistory();
  if (history.length === 0) {{
    // 没有播放历史，用随机关键词
    return aiKeywords[Math.floor(Math.random() * aiKeywords.length)];
  }}
  
  // 统计每个歌手的播放次数
  var artistCount = {{}};
  for (var i = 0; i < history.length; i++) {{
    var artist = history[i].artist;
    if (artist && artist !== '未知歌手') {{
      artistCount[artist] = (artistCount[artist] || 0) + 1;
    }}
  }}
  
  // 转换成数组，按次数排序
  var artists = [];
  for (var a in artistCount) {{
    artists.push({{ name: a, count: artistCount[a] }});
  }}
  
  if (artists.length === 0) {{
    return aiKeywords[Math.floor(Math.random() * aiKeywords.length)];
  }}
  
  // 按播放次数排序
  artists.sort(function(a, b) {{ return b.count - a.count; }});
  
  // 70%概率选前3个歌手之一，30%概率随机选
  if (Math.random() < 0.7 && artists.length >= 3) {{
    var topArtists = artists.slice(0, 3);
    var chosen = topArtists[Math.floor(Math.random() * topArtists.length)];
    return chosen.name;
  }} else {{
    // 随机选一个歌手
    var chosen = artists[Math.floor(Math.random() * artists.length)];
    return chosen.name;
  }}
}}

function aiRecommendSongs2(){{
  // 根据播放历史智能推荐
  var keyword = getAIRecommendKeyword();
  $('online-search-input').value = keyword;
  searchOnlineMusic2(keyword);
}}


// ===== 视频页面相关 =====
var onlineVideos = [];
var isVideoSearching = false;
var categoryCache = {{}}; // 缓存各个标签页的资源
var currentOnlineIndex = -1;
var currentSearchKeyword = '';
var currentVideoPage = 1;
var totalVideos = 0;
var isLoadingMore = false;

// ===== 视频源设置 =====
var defaultVideoSources = [
  {{ name: '猫眼资源', url: 'https://api.maoyanapi.top/api.php/provide/vod', enabled: true }},
  {{ name: '非凡资源', url: 'https://cj.ffzyapi.com/api.php/provide/vod/from/ffm3u8/', enabled: true }},
  {{ name: '暴风资源', url: 'https://bfzyapi.com/api.php/provide/vod/from/bfzym3u8/', enabled: true }},
  {{ name: '光速资源', url: 'https://api.guangsuapi.com/api.php/provide/vod', enabled: true }},
  {{ name: '无尽资源', url: 'https://api.wujinapi.com/api.php/provide/vod/', enabled: false }},
  {{ name: '红牛资源', url: 'https://api.hongniuzy.com/api.php/provide/vod', enabled: false }},
  {{ name: '量子资源', url: 'https://api.lziapi.com/api.php/provide/vod', enabled: false }},
  {{ name: '非凡资源2', url: 'https://cj.ffzyapi.com/api.php/provide/vod', enabled: false }}
];

var videoSettings = {{
  sources: [],
  timeout: 5,
  concurrency: 5,
  pageSize: 20
}};

// 加载视频源设置（读取后端配置，搜索按它执行）
function loadVideoSettings() {{
  fetch('/api/video/settings')
    .then(function(r) {{ return r.json(); }})
    .then(function(d) {{
      if (d && d.success && d.settings) {{
        var s = d.settings;
        if (Array.isArray(s.sources) && s.sources.length > 0) {{
          videoSettings.sources = s.sources;
        }} else {{
          videoSettings.sources = JSON.parse(JSON.stringify(defaultVideoSources));
        }}
        if (s.timeout) videoSettings.timeout = s.timeout;
        if (s.concurrency) videoSettings.concurrency = s.concurrency;
        if (s.pageSize) videoSettings.pageSize = s.pageSize;
      }} else {{
        videoSettings.sources = JSON.parse(JSON.stringify(defaultVideoSources));
      }}
      renderVideoSourcesList();
      updateVideoSettingsUI();
    }})
    .catch(function(e) {{
      // 后端不可用时退回默认列表，不影响页面
      videoSettings.sources = JSON.parse(JSON.stringify(defaultVideoSources));
      renderVideoSourcesList();
      updateVideoSettingsUI();
    }});
}}

// 保存视频源设置（提交到后端，搜索会立即按此设置执行）
function saveVideoSettings() {{
  fetch('/api/video/settings', {{
    method: 'POST',
    headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify(videoSettings)
  }})
    .then(function(r) {{ return r.json(); }})
    .then(function(d) {{
      if (d && d.success) {{
        alert('视频源设置已保存，搜索将按此设置执行！');
      }} else {{
        alert('保存失败：' + ((d && d.error) || '未知错误'));
      }}
    }})
    .catch(function(e) {{
      alert('保存失败：' + e);
    }});
}}

// 渲染视频源列表
function renderVideoSourcesList() {{
  var container = document.getElementById('videoSourcesList');
  if (!container) return;
  
  container.innerHTML = videoSettings.sources.map(function(src, i) {{
    return '<div class="video-source-item">' +
      '<div class="source-info">' +
        '<div class="source-name">' + src.name + '</div>' +
        '<div class="source-url">' + src.url + '</div>' +
      '</div>' +
      '<span class="source-status ' + (src.status || 'unknown') + '">' + (src.statusText || '未测试') + '</span>' +
      '<input type="checkbox" ' + (src.enabled ? 'checked' : '') + ' onchange="toggleVideoSource(' + i + ', this.checked)">' +
    '</div>';
  }}).join('');
}}

// 切换视频源启用状态
function toggleVideoSource(index, enabled) {{
  if (videoSettings.sources[index]) {{
    videoSettings.sources[index].enabled = enabled;
  }}
}}

// 更新设置UI
function updateVideoSettingsUI() {{
  var timeoutEl = document.getElementById('videoTimeout');
  var timeoutV = document.getElementById('videoTimeoutV');
  if (timeoutEl) timeoutEl.value = videoSettings.timeout;
  if (timeoutV) timeoutV.textContent = videoSettings.timeout + '秒';
  
  var concurrencyEl = document.getElementById('videoConcurrency');
  var concurrencyV = document.getElementById('videoConcurrencyV');
  if (concurrencyEl) concurrencyEl.value = videoSettings.concurrency;
  if (concurrencyV) concurrencyV.textContent = videoSettings.concurrency + '个';
  
  var pageSizeEl = document.getElementById('videoPageSize');
  var pageSizeV = document.getElementById('videoPageSizeV');
  if (pageSizeEl) pageSizeEl.value = videoSettings.pageSize;
  if (pageSizeV) pageSizeV.textContent = videoSettings.pageSize + '个';
}}

// 测试所有视频源
function testVideoSources() {{
  videoSettings.sources.forEach(function(src, i) {{
    src.status = 'testing';
    src.statusText = '测试中...';
  }});
  renderVideoSourcesList();
  
  videoSettings.sources.forEach(function(src, i) {{
    var start = Date.now();
    // 由后端代为请求：浏览器直连第三方采集源会被 CORS 拦截
    fetch('/api/video/test_source?url=' + encodeURIComponent(src.url))
      .then(function(r) {{ return r.json(); }})
      .then(function(d) {{
        var elapsed = Date.now() - start;
        if (d && d.online) {{
          src.status = 'online';
          src.statusText = '可用 (' + elapsed + 'ms, ' + (d.count || 0) + '条)';
        }} else {{
          src.status = 'offline';
          src.statusText = '不可用/超时' + ((d && d.error) ? '：' + d.error : '');
        }}
      }})
      .catch(function(e) {{
        src.status = 'offline';
        src.statusText = '测试请求失败';
      }})
      .finally(function() {{
        renderVideoSourcesList();
      }});
  }});
}}

// 初始化视频源设置事件
function initVideoSourceSettings() {{
  loadVideoSettings();
  
  // 绑定滑块事件
  var timeoutEl = document.getElementById('videoTimeout');
  if (timeoutEl) {{
    timeoutEl.addEventListener('input', function() {{
      videoSettings.timeout = parseInt(this.value);
      document.getElementById('videoTimeoutV').textContent = this.value + '秒';
    }});
  }}
  
  var concurrencyEl = document.getElementById('videoConcurrency');
  if (concurrencyEl) {{
    concurrencyEl.addEventListener('input', function() {{
      videoSettings.concurrency = parseInt(this.value);
      document.getElementById('videoConcurrencyV').textContent = this.value + '个';
    }});
  }}
  
  var pageSizeEl = document.getElementById('videoPageSize');
  if (pageSizeEl) {{
    pageSizeEl.addEventListener('input', function() {{
      videoSettings.pageSize = parseInt(this.value);
      document.getElementById('videoPageSizeV').textContent = this.value + '个';
    }});
  }}
  
  // 绑定按钮事件
  var testBtn = document.getElementById('testVideoSources');
  if (testBtn) testBtn.addEventListener('click', testVideoSources);
  
  var saveBtn = document.getElementById('saveVideoSources');
  if (saveBtn) saveBtn.addEventListener('click', saveVideoSettings);
  
  // AI智能找源按钮
  var aiBtn = document.getElementById('aiFindSources');
  if (aiBtn) aiBtn.addEventListener('click', aiFindVideoSources);
}}

// AI智能寻找可用视频源
function aiFindVideoSources() {{
  var apiKeyInput = document.getElementById('deepseekApiKey');
  var resultDiv = document.getElementById('aiFindResult');
  var apiKey = apiKeyInput ? apiKeyInput.value.trim() : '';
  
  if (!apiKey) {{
    if (resultDiv) resultDiv.innerHTML = '<span style="color:#ff6b6b">请先输入DeepSeek API密钥</span>';
    return;
  }}
  
  if (resultDiv) resultDiv.innerHTML = '正在让AI寻找可用的视频源...';
  
  // 调用DeepSeek API
  fetch('https://api.deepseek.com/v1/chat/completions', {{
    method: 'POST',
    headers: {{
      'Content-Type': 'application/json',
      'Authorization': 'Bearer ' + apiKey
    }},
    body: JSON.stringify({{
      model: 'deepseek-chat',
      messages: [{{
        role: 'user',
        content: '请给我推荐10个目前可用的苹果CMS V10视频采集源API地址，格式为完整的URL，每个地址一行，只要URL不要其他文字。这些源应该是目前比较稳定的，用于电影电视剧搜索。'
      }}],
      temperature: 0.7,
      max_tokens: 500
    }})
  }})
  .then(function(r) {{ return r.json(); }})
  .then(function(data) {{
    if (data.error) {{
      if (resultDiv) resultDiv.innerHTML = '<span style="color:#ff6b6b">AI调用失败: ' + data.error.message + '</span>';
      return;
    }}
    
    var content = data.choices && data.choices[0] && data.choices[0].message && data.choices[0].message.content;
    if (!content) {{
      if (resultDiv) resultDiv.innerHTML = '<span style="color:#ff6b6b">AI返回内容为空</span>';
      return;
    }}
    
    // 解析AI返回的URL
    var urls = content.match(/https?:\/\/[^\s<>"']+/g) || [];
    
    if (urls.length === 0) {{
      if (resultDiv) resultDiv.innerHTML = '<span style="color:#ff6b6b">AI没有找到可用的URL</span>';
      return;
    }}
    
    // 自动添加到视频源列表
    var container = document.getElementById('videoSourcesList');
    if (container && typeof videoSettings !== 'undefined') {{
      var added = 0;
      urls.forEach(function(url) {{
        // 去掉末尾的斜杠，避免重复
        var normalizedUrl = url.replace(/\/$/, '');
        
        // 检查是否已经存在
        var exists = videoSettings.sources.some(function(s) {{
          return s.url.replace(/\/$/, '') === normalizedUrl;
        }});
        
        if (!exists) {{
          videoSettings.sources.push({{
            url: normalizedUrl,
            enabled: true,
            name: 'AI推荐: ' + normalizedUrl.split('//')[1].split('/')[0]
          }});
          added++;
        }}
      }});
      
      // 重新渲染列表
      if (typeof renderVideoSourcesList === 'function') {{
        renderVideoSourcesList();
      }}
      
      // 更新结果显示
      if (resultDiv) {{
        resultDiv.innerHTML = '<span style="color:#51cf66">✅ AI找到了' + urls.length + '个源，其中' + added + '个新源已自动添加到列表！</span><br>';
        resultDiv.innerHTML += '<small style="opacity:0.7">已添加的源已默认启用，你可以在上面的列表中看到。</small>';
      }}
    }} else {{
      // 只显示结果
      if (resultDiv) {{
        resultDiv.innerHTML = '<span style="color:#51cf66">AI找到了' + urls.length + '个可能可用的源：</span><br>';
        urls.slice(0, 5).forEach(function(url) {{
          resultDiv.innerHTML += '<small style="opacity:0.7">' + url + '</small><br>';
        }});
      }}
    }}
  }})
  .catch(function(e) {{
    if (resultDiv) resultDiv.innerHTML = '<span style="color:#ff6b6b">请求失败: ' + e.message + '</span>';
  }});
}}

// 收藏切换函数
function tfi(idx) {{
  if(idx<0||idx>=ML.length) return;
  if(S.fav.includes(idx)) S.fav=S.fav.filter(i=>i!==idx);
  else S.fav.push(idx);
  sv('fav', S.fav);
  if(idx===S.ci) uf();
  um();
}}

// 更新在线歌曲高亮
function updateOnlineSongHighlight() {{
  var list = $('online-songs-list');
  if(!list) return;
  list.querySelectorAll('.song-item').forEach(el=>el.classList.remove('active'));
  if(currentOnlineIndex>=0 && list.querySelectorAll('.song-item')[currentOnlineIndex]) {{
    list.querySelectorAll('.song-item')[currentOnlineIndex].classList.add('active');
    list.querySelectorAll('.song-item')[currentOnlineIndex].scrollIntoView({{behavior:'smooth',block:'nearest'}});
  }}
}}

// 视频分类数据
var videoCategories = [
  {{ icon: 'fa-film', name: '热门电影', keyword: '热门电影', color: 'gradient-1' }},
  {{ icon: 'fa-tv', name: '电视剧', keyword: '热门电视剧', color: 'gradient-2' }},
  {{ icon: 'fa-star', name: '动漫', keyword: '热门动漫', color: 'gradient-3' }},
  {{ icon: 'fa-masks-theater', name: '综艺', keyword: '热门综艺', color: 'gradient-4' }},
  {{ icon: 'fa-globe', name: '美剧', keyword: '热门美剧', color: 'gradient-5' }},
  {{ icon: 'fa-heart', name: '韩剧', keyword: '热门韩剧', color: 'gradient-6' }},
  {{ icon: 'fa-torii-gate', name: '日剧', keyword: '热门日剧', color: 'gradient-7' }},
  {{ icon: 'fa-flag', name: '国产剧', keyword: '国产热门剧', color: 'gradient-8' }},
  {{ icon: 'fa-book', name: '纪录片', keyword: '热门纪录片', color: 'gradient-9' }},
  {{ icon: 'fa-child', name: '动画片', keyword: '热门动画片', color: 'gradient-10' }},
  {{ icon: 'fa-microphone', name: '音乐MV', keyword: '热门MV', color: 'gradient-6' }},
  {{ icon: 'fa-gamepad', name: '游戏视频', keyword: '游戏解说', color: 'gradient-7' }}
];

// 初始化视频分类
function initVideoCategories() {{
  var grid = $('video-category-grid');
  if(!grid) return;
  
  var html = '';
  for(var i=0; i<videoCategories.length; i++) {{
    var cat = videoCategories[i];
    html += '<div class="video-category-card ' + cat.color + '" data-keyword="' + cat.keyword + '" onclick="searchVideoByCategory(this.dataset.keyword)">';
    html += '<div class="video-category-icon"><i class="fa-solid ' + cat.icon + '"></i></div>';
    html += '<div class="video-category-name">' + cat.name + '</div>';
    html += '</div>';
  }}
  grid.innerHTML = html;
}}

// 切换视频标签
function switchVideoTab(tab) {{
  var tabs = document.querySelectorAll('#p-video .online-tab');
  for(var i=0; i<tabs.length; i++) {{
    tabs[i].classList.remove('active');
    if(tabs[i].getAttribute('data-tab') === tab) {{
      tabs[i].classList.add('active');
    }}
  }}
  
  var contents = document.querySelectorAll('#p-video .online-tab-content');
  for(var i=0; i<contents.length; i++) {{
    contents[i].classList.remove('active');
  }}
  $('video-tab-' + tab).classList.add('active');
}}

// 按分类搜索视频
function searchVideoByCategory(keyword) {{
  $('video-search-input').value = keyword;
  searchOnlineVideo();
  switchVideoTab('online');
}}

// 搜索在线视频
function searchOnlineVideo(keyword) {{
  var kw = keyword || document.getElementById('ov-search').value.trim();
  if (!kw) return;
  if (isVideoSearching) return;
  isVideoSearching = true;
  
  // 重置分页状态
  currentSearchKeyword = kw;
  currentVideoPage = 1;
  totalVideos = 0;
  onlineVideos = [];
  
  // 隐藏所有区块，显示独立的视频网格页面
  var hotSections = document.querySelectorAll('.danmu-hot-section');
  hotSections.forEach(function(s) {{ s.style.display = 'none'; }});
  var videoGrid = $('danmu-video-grid');
  if (videoGrid) videoGrid.style.display = 'block';
  var recommendCards = $('danmu-recommend-cards');
  if (recommendCards) recommendCards.style.display = 'none';
  var yearBanner = $('danmu-year-banner');
  if (yearBanner) yearBanner.style.display = 'none';
  
  var videoList = document.getElementById('ov-video-list');
  if (videoList) videoList.innerHTML = '<div style="text-align:center;padding:40px;opacity:.6"><i class="fa-solid fa-spinner fa-spin" style="font-size:32px;margin-bottom:16px;display:block"></i><p>探索资源中...</p></div>';

  // 前端强制 40 秒超时，给后端足够时间并发请求多个源
  var controller = new AbortController();
  var timeoutId = setTimeout(function() {{ controller.abort(); }}, 40000);

  fetch('/api/search_video?keyword=' + encodeURIComponent(kw) + '&page=1&limit=20', {{ signal: controller.signal }})
    .then(function(r) {{ return r.json(); }})
    .then(function(d) {{
      var videos = (d && d.videos) ? d.videos : [];
      totalVideos = (d && d.total) ? d.total : 0;
      if (videos.length === 0) {{
        if (videoList) videoList.innerHTML = '<div style="text-align:center;padding:40px;opacity:.6"><p>暂无相关视频</p></div>';
        return;
      }}
      onlineVideos = videos;
      renderSearchResults(videos, false);
      
      // 把搜索结果保存到缓存里，方便下次切换时直接显示
      var keywordMap = {{
        '电视剧': 'tv',
        '电影': 'movie',
        '综艺': 'variety',
        '动漫': 'anime',
        '纪录片': 'documentary'
      }};
      if (keywordMap[kw]) {{
        categoryCache[keywordMap[kw]] = videos;
      }}
      
      // 显示底部加载提示
      showLoadMoreHint();
    }})
    .catch(function(e) {{
      // 搜索失败，显示重试按钮
      if (videoList) {{
        videoList.innerHTML = '<div style="text-align:center;padding:40px;opacity:.7">' +
          '<i class="fa-solid fa-triangle-exclamation" style="font-size:32px;margin-bottom:16px;display:block;color:#f59e0b"></i>' +
          '<p style="margin-bottom:16px">探索超时或失败</p>' +
          '<button id="retrySearchBtn" style="padding:8px 20px;background:var(--accent);color:#fff;border:none;border-radius:8px;cursor:pointer">' +
          '点击重试</button>' +
        '</div>';
        // 用addEventListener绑定事件，比内联onclick更可靠
        var retryBtn = document.getElementById('retrySearchBtn');
        if (retryBtn) {{
          retryBtn.addEventListener('click', function() {{
            // 用全局变量保存的关键词，而不是从搜索框读取
            if (currentSearchKeyword) {{
              searchOnlineVideo(currentSearchKeyword);
            }}
          }});
        }}
      }}
    }})
    .finally(function() {{
      clearTimeout(timeoutId);
      isVideoSearching = false;
    }});
}}

// 渲染搜索结果到独立的视频网格页面
function renderSearchResults(videos, append) {{
  var videoList = document.getElementById('ov-video-list');
  if (!videoList) return;
  
  if (!videos || videos.length === 0) {{
    if (!append) {{
      videoList.innerHTML = '<div style="text-align:center;padding:40px;opacity:.5">没有找到相关视频</div>';
    }}
    return;
  }}
  
  var html = videos.map(v => {{
    var epText = v.remarks || (v.total ? '共' + v.total + '集' : '');
    var metaParts = [v.year, v.area, v.author].filter(Boolean);
    var metaText = metaParts.join(' · ');
    return `
    <div class="danmu-video-card" data-video-id="${{v.id}}">
      <div class="danmu-video-cover">
        <img src="${{v.cover || ''}}" loading="lazy" onerror="this.style.display='none';this.parentElement.style.background='linear-gradient(135deg,#667eea,#764ba2)'">
        <div class="danmu-video-rating">${{v.rating || '暂无'}}</div>
        ${{epText ? `<div class="danmu-video-epbadge">${{epText}}</div>` : ''}}
      </div>
      <div class="danmu-video-title">${{v.title}}</div>
      ${{metaText ? `<div class="danmu-video-meta">${{metaText}}</div>` : ''}}
    </div>`;
  }}).join('');
  
  if (append) {{
    // 追加模式
    videoList.insertAdjacentHTML('beforeend', html);
  }} else {{
    // 覆盖模式
    videoList.innerHTML = html;
  }}
  
  // 为卡片绑定点击事件（追加模式只绑定本次新增的卡片，避免覆盖已有卡片的绑定）
  var allCards = Array.prototype.slice.call(videoList.querySelectorAll('.danmu-video-card'));
  var targetCards = append ? allCards.slice(Math.max(0, allCards.length - videos.length)) : allCards;
  targetCards.forEach(card => {{
    card.addEventListener('click', () => {{
      const video = videos.find(v => String(v.id) === card.dataset.videoId);
      if (video) playOnlineVideo(video);
    }});
  }});
}}

// 重试搜索
function retrySearch() {{
  var kw = document.getElementById('ov-search').value.trim();
  if (kw) {{
    searchOnlineVideo(kw);
  }}
}}

// 加载更多视频（懒加载）
function loadMoreVideos() {{
  if (isLoadingMore || isVideoSearching) return;
  if (onlineVideos.length >= totalVideos) return; // 已经加载完了
  
  isLoadingMore = true;
  currentVideoPage++;
  
  // 注意：搜索结果渲染在 ov-video-list 里，提示也要加在同一个容器
  var videoList = document.getElementById('ov-video-list');
  if (videoList) {{
    var oldHint = videoList.querySelector('.load-more-hint');
    if (oldHint) oldHint.remove();
    
    var loadingDiv = document.createElement('div');
    loadingDiv.className = 'load-more-loading';
    loadingDiv.style.cssText = 'text-align:center;padding:20px;opacity:.6';
    loadingDiv.innerHTML = '<i class="fa-solid fa-spinner fa-spin" style="margin-right:8px"></i>正在加载第 ' + currentVideoPage + ' 页...';
    videoList.appendChild(loadingDiv);
  }}
  
  fetch('/api/search_video?keyword=' + encodeURIComponent(currentSearchKeyword) + '&page=' + currentVideoPage + '&limit=20')
    .then(function(r) {{ return r.json(); }})
    .then(function(d) {{
      var videos = (d && d.videos) ? d.videos : [];
      totalVideos = (d && d.total) ? d.total : totalVideos;
      
      // 移除加载提示
      var loadingEl = document.querySelector('.load-more-loading');
      if (loadingEl) loadingEl.remove();
      
      if (videos.length > 0) {{
        onlineVideos = onlineVideos.concat(videos);
        renderSearchResults(videos, true); // 追加到当前搜索结果列表
      }}
      
      // 更新底部提示
      showLoadMoreHint();
    }})
    .catch(function(e) {{
      // 加载失败，显示重试按钮
      var loadingEl = document.querySelector('.load-more-loading');
      if (loadingEl) loadingEl.remove();
      currentVideoPage--; // 回退页码
      
      var videoList = document.getElementById('ov-video-list');
      if (videoList) {{
        var errorDiv = document.createElement('div');
        errorDiv.className = 'load-more-error';
        errorDiv.style.cssText = 'text-align:center;padding:20px;opacity:.7';
        errorDiv.innerHTML = '<i class="fa-solid fa-triangle-exclamation" style="margin-right:8px;color:#f59e0b"></i>' +
          '加载失败 <button onclick="loadMoreVideos()" style="margin-left:12px;padding:4px 12px;background:var(--accent);color:#fff;border:none;border-radius:6px;cursor:pointer;font-size:12px">重试</button>';
        videoList.appendChild(errorDiv);
      }}
    }})
    .finally(function() {{
      isLoadingMore = false;
    }});
}}

// 显示底部加载提示
function showLoadMoreHint() {{
  var videoList = document.getElementById('ov-video-list');
  if (!videoList) return;
  
  // 移除旧的提示
  var oldHint = videoList.querySelector('.load-more-hint');
  if (oldHint) oldHint.remove();
  
  if (onlineVideos.length >= totalVideos && totalVideos > 0) {{
    // 已经加载完了
    var endHint = document.createElement('div');
    endHint.className = 'load-more-hint';
    endHint.style.cssText = 'text-align:center;padding:20px;opacity:.4;font-size:13px';
    endHint.textContent = '—— 已经到底啦（共 ' + totalVideos + ' 条）——';
    videoList.appendChild(endHint);
  }} else if (totalVideos > 0) {{
    // 还有更多
    var hint = document.createElement('div');
    hint.className = 'load-more-hint';
    hint.style.cssText = 'text-align:center;padding:20px;opacity:.5;font-size:13px;cursor:pointer';
    hint.innerHTML = '下滑加载更多（已显示 ' + onlineVideos.length + ' / ' + totalVideos + '）';
    hint.onclick = function() {{ loadMoreVideos(); }};
    videoList.appendChild(hint);
  }}
}}

// 渲染视频卡片
function renderVideoCards(videos, append) {{
  const grid = document.getElementById('danmu-hot-grid');
  if (!grid) return;
  if (!videos || videos.length === 0) {{
    if (!append) {{
      grid.innerHTML = '<div style="grid-column:1/-1;text-align:center;padding:60px;opacity:.5">没有找到相关视频</div>';
    }}
    return;
  }}
  
  var html = videos.map(v => {{
    var epText = v.remarks || (v.total ? '共' + v.total + '集' : '');
    var metaParts = [v.year, v.area, v.author].filter(Boolean);
    var metaText = metaParts.join(' · ');
    return `
    <div class="danmu-video-card" data-video-id="${{v.id}}">
      <div class="danmu-video-cover">
        <img src="${{v.cover || ''}}" loading="lazy" onerror="this.style.display='none';this.parentElement.style.background='linear-gradient(135deg,#667eea,#764ba2)'">
        <div class="danmu-video-rating">${{v.rating || '暂无'}}</div>
        ${{epText ? `<div class="danmu-video-epbadge">${{epText}}</div>` : ''}}
      </div>
      <div class="danmu-video-title">${{v.title}}</div>
      ${{metaText ? `<div class="danmu-video-meta">${{metaText}}</div>` : ''}}
    </div>`;
  }}).join('');
  
  if (append) {{
    // 追加模式：移除底部提示，然后追加新卡片
    var oldHint = document.querySelector('.load-more-hint');
    if (oldHint) oldHint.remove();
    grid.insertAdjacentHTML('beforeend', html);
  }} else {{
    // 覆盖模式：清空后重新渲染
    grid.innerHTML = html;
  }}
  
  // 为新卡片绑定点击事件
  var newCards = append ? grid.querySelectorAll('.danmu-video-card:not([data-bound])') : grid.querySelectorAll('.danmu-video-card');
  newCards.forEach(card => {{
    card.setAttribute('data-bound', 'true');
    card.addEventListener('click', () => {{
      const video = videos.find(v => String(v.id) === card.dataset.videoId);
      if (video) playOnlineVideo(video);
    }});
  }});
}}

// 渲染到指定的grid（用于多个区块自动扫描）
function renderVideoCardsToGrid(videos, gridId) {{
  const grid = document.getElementById(gridId);
  if (!grid) return;
  if (!videos || videos.length === 0) {{
    grid.innerHTML = '<div style="grid-column:1/-1;text-align:center;padding:20px;opacity:.5">暂无资源</div>';
    return;
  }}
  
  // 只取前10个，避免太多
  var limitedVideos = videos.slice(0, 10);
  
  var html = limitedVideos.map(v => {{
    var epText = v.remarks || (v.total ? '共' + v.total + '集' : '');
    var metaParts = [v.year, v.area, v.author].filter(Boolean);
    var metaText = metaParts.join(' · ');
    return `
    <div class="danmu-video-card" data-video-id="${{v.id}}">
      <div class="danmu-video-cover">
        <img src="${{v.cover || ''}}" loading="lazy" onerror="this.style.display='none';this.parentElement.style.background='linear-gradient(135deg,#667eea,#764ba2)'">
        <div class="danmu-video-rating">${{v.rating || '暂无'}}</div>
        ${{epText ? `<div class="danmu-video-epbadge">${{epText}}</div>` : ''}}
      </div>
      <div class="danmu-video-title">${{v.title}}</div>
      ${{metaText ? `<div class="danmu-video-meta">${{metaText}}</div>` : ''}}
    </div>`;
  }}).join('');
  
  grid.innerHTML = html;
  
  // 为卡片绑定点击事件
  var cards = grid.querySelectorAll('.danmu-video-card');
  cards.forEach(card => {{
    card.addEventListener('click', () => {{
      const video = limitedVideos.find(v => String(v.id) === card.dataset.videoId);
      if (video) playOnlineVideo(video);
    }});
  }});
}}

// 自动扫描某个分类的资源，渲染到指定的grid
function autoScanSection(keyword, gridId) {{
  const grid = document.getElementById(gridId);
  if (!grid) return;
  
  // 显示加载中
  grid.innerHTML = '<div style="grid-column:1/-1;text-align:center;padding:20px;opacity:.6"><i class="fa-solid fa-spinner fa-spin"></i><p>探索资源中...</p></div>';
  
  // 前端40秒超时
  var controller = new AbortController();
  var timeoutId = setTimeout(function() {{ controller.abort(); }}, 40000);
  
  fetch('/api/search_video?keyword=' + encodeURIComponent(keyword) + '&page=1&limit=10', {{ signal: controller.signal }})
    .then(function(r) {{ return r.json(); }})
    .then(function(d) {{
      clearTimeout(timeoutId);
      var videos = (d && d.videos) ? d.videos : [];
      renderVideoCardsToGrid(videos, gridId);
    }})
    .catch(function(e) {{
      clearTimeout(timeoutId);
      grid.innerHTML = '<div style="grid-column:1/-1;text-align:center;padding:20px;opacity:.6">探索失败</div>';
    }});
}}

// 通用：搜索视频并返回Promise
function fetchVideos(keyword, limit) {{
  limit = limit || 10;
  var controller = new AbortController();
  var timeoutId = setTimeout(function() {{ controller.abort(); }}, 40000);
  return fetch('/api/search_video?keyword=' + encodeURIComponent(keyword) + '&page=1&limit=' + limit, {{ signal: controller.signal }})
    .then(function(r) {{ return r.json(); }})
    .then(function(d) {{
      clearTimeout(timeoutId);
      return (d && d.videos) ? d.videos : [];
    }})
    .catch(function(e) {{
      clearTimeout(timeoutId);
      return [];
    }});
}}

// 懒加载区块：滚到视口内才扫描
var lazyScanList = [];
function registerLazyScan(keyword, gridId) {{
  var grid = document.getElementById(gridId);
  if (!grid || grid.dataset._scanned) return;
  lazyScanList.push({{ keyword: keyword, gridId: gridId }});
}}
function checkLazyScans() {{
  if (lazyScanList.length === 0) return;
  var vh = window.innerHeight;
  for (var i = lazyScanList.length - 1; i >= 0; i--) {{
    var item = lazyScanList[i];
    var grid = document.getElementById(item.gridId);
    if (!grid || grid.dataset._scanned) {{ lazyScanList.splice(i, 1); continue; }}
    var rect = grid.getBoundingClientRect();
    if (rect.top < vh) {{  // 区块顶部已进入视口
      grid.dataset._scanned = '1';
      lazyScanList.splice(i, 1);
      autoScanSection(item.keyword, item.gridId);
    }}
  }}
}}

// 自动扫描推荐三卡片（国产剧/综艺/美剧）
function autoScanRecommendCards() {{
  var container = document.getElementById('danmu-recommend-cards');
  if (!container) return;
  
  var categories = [
    {{ title: '国产剧', keyword: '国产剧', icon: 'fa-tv' }},
    {{ title: '综艺', keyword: '综艺', icon: 'fa-star' }},
    {{ title: '美剧', keyword: '美剧', icon: 'fa-film' }}
  ];
  
  // 先渲染骨架
  container.innerHTML = categories.map(function(cat) {{
    return '<div class="danmu-recommend-card" data-keyword="' + cat.keyword + '">' +
      '<div class="danmu-recommend-title"><span><i class="fa-solid ' + cat.icon + '" style="color:var(--accent);margin-right:6px"></i>' + cat.title + '</span>' +
      '<span class="danmu-recommend-more" onclick="searchOnlineVideo(\\'' + cat.keyword + '\\')">更多 <i class="fa-solid fa-chevron-right" style="font-size:10px"></i></span></div>' +
      '<div class="danmu-recommend-list" id="rec-list-' + cat.keyword + '">' +
      '<div style="text-align:center;padding:20px;opacity:.5"><i class="fa-solid fa-spinner fa-spin"></i><p style="margin-top:8px;font-size:12px">探索中...</p></div>' +
      '</div></div>';
  }}).join('');
  
  // 并发扫描每个分类
  categories.forEach(function(cat) {{
    fetchVideos(cat.keyword, 4).then(function(videos) {{
      var list = document.getElementById('rec-list-' + cat.keyword);
      if (!list) return;
      if (!videos || videos.length === 0) {{
        list.innerHTML = '<div style="text-align:center;padding:20px;opacity:.4;font-size:12px">暂无资源</div>';
        return;
      }}
      list.innerHTML = videos.slice(0, 4).map(function(v) {{
        return '<div class="danmu-recommend-item" data-video-id="' + v.id + '">' +
          '<div class="danmu-recommend-img">' + (v.cover ? '<img src="' + v.cover + '" onerror="this.style.display=\\'none\\'">' : '') + '</div>' +
          '<div class="danmu-recommend-info">' +
          '<div class="danmu-recommend-name">' + v.title + '</div>' +
          '<div class="danmu-recommend-rating">' + (v.rating || '暂无') + '分 · ' + (v.year || '') + '</div>' +
          '</div></div>';
      }}).join('');
      // 绑定点击
      list.querySelectorAll('.danmu-recommend-item').forEach(function(el) {{
        el.addEventListener('click', function() {{
          var video = videos.find(function(v) {{ return String(v.id) === el.dataset.videoId; }});
          if (video) playOnlineVideo(video);
        }});
      }});
    }});
  }});
}}

// 自动扫描年度榜单（2025/2024/2023）
function autoScanYearBanner() {{
  var container = document.getElementById('danmu-year-banner');
  if (!container) return;
  
  var years = ['2025', '2024', '2023'];
  
  container.innerHTML = years.map(function(year) {{
    return '<div class="danmu-year-item" data-year="' + year + '" onclick="searchOnlineVideo(\\'' + year + '年电影\\')">' +
      '<div style="font-size:28px;font-weight:700;color:var(--accent);letter-spacing:1px">' + year + '</div>' +
      '<div style="font-size:12px;opacity:.7;margin-top:4px" id="year-sub-' + year + '">探索中...</div>' +
      '<div style="position:absolute;right:14px;top:50%;transform:translateY(-50%);font-size:24px;opacity:.3"><i class="fa-solid fa-trophy"></i></div>' +
      '</div>';
  }}).join('');
  
  years.forEach(function(year) {{
    fetchVideos(year + '年电影', 1).then(function(videos) {{
      var sub = document.getElementById('year-sub-' + year);
      if (!sub) return;
      if (videos && videos.length > 0) {{
        sub.textContent = '热门：' + videos[0].title;
      }} else {{
        sub.textContent = '暂无年度数据';
      }}
    }});
  }});
}}

// 渲染首页继续观看条
function renderHomeContinueStrip() {{
  var strip = document.getElementById('danmu-continue-strip');
  if (!strip) return;
  
  // 找到有进度的记录
  var continueList = watchHistory.filter(function(r) {{ return r.progress > 0 && r.progress < 100; }});
  
  if (continueList.length === 0) {{
    strip.style.display = 'none';
    return;
  }}
  
  strip.style.display = 'block';
  var item = continueList[0];
  
  strip.innerHTML = '<div class="danmu-continue-item" onclick="playFromHistory(\\'' + item.id + '\\')">' +
    '<div class="danmu-continue-cover">' + (item.cover ? '<img src="' + item.cover + '">' : '') + '</div>' +
    '<div class="danmu-continue-info">' +
    '<div class="danmu-continue-label">继续观看</div>' +
    '<div class="danmu-continue-title">' + item.title + '</div>' +
    '<div class="danmu-continue-episode">' + item.episode + ' · 已看 ' + item.progress + '%</div>' +
    '<div class="danmu-progress-bar"><div class="danmu-progress-fill" style="width:' + item.progress + '%"></div></div>' +
    '</div>' +
    '<button class="danmu-continue-play"><i class="fa-solid fa-play"></i></button>' +
    '</div>';
}}

// 从历史记录播放
function playFromHistory(id) {{
  var record = watchHistory.find(function(r) {{ return String(r.id) === String(id); }});
  if (!record) return;
  // 构造video对象
  var video = {{
    id: record.id,
    title: record.title,
    cover: record.cover,
    episodes: [{{ name: record.episode, url: '' }}],
    rating: '',
    year: '',
    area: '',
    author: '',
    lang: '',
    remarks: '',
    total: 0,
    actor: '',
    desc: ''
  }};
  playOnlineVideo(video);
}}

// 播放在线视频
function playOnlineVideo(video) {{
  if(!video) return;
  
  // 自动保存观看记录
  try {{
    saveWatchRecord(video, '第1集', 0, '默认');
  }} catch(e) {{ console.warn('保存观看记录失败:', e); }}
  
  // 关闭搜索弹窗（如果在搜索弹窗里点开的卡片），保证播放器关闭后直接回主页
  try {{
    var sm = document.getElementById('danmu-search-modal');
    if (sm) sm.style.display = 'none';
  }} catch(e) {{}}
  
  // 显示播放器弹窗
  document.getElementById('danmu-player-modal').style.display = 'flex';
  
  // 记录当前剧集标题，加载全部播放源资源库
  window._currentVideoTitle = video.title || '';
  fetchSourceLibrary(window._currentVideoTitle);
  setupLibraryScroll();
  
  // 设置视频信息
  document.getElementById('ov-title').textContent = video.title || '未知视频';
  document.getElementById('ov-desc').textContent = video.desc || '';
  document.getElementById('ov-year').textContent = video.year || '-';
  document.getElementById('ov-region').textContent = video.area || '-';
  document.getElementById('ov-type').textContent = video.author || '-';
  document.getElementById('ov-lang').textContent = video.lang || '-';
  document.getElementById('ov-update').textContent = video.remarks || '-';
  document.getElementById('ov-rating').textContent = '评分 ' + (video.rating || '暂无');
  document.getElementById('ov-episodes').textContent = (video.total || video.episodes.length) + '集';
  
  // 渲染演员
  const actorsGrid = document.getElementById('ov-actors');
  if (actorsGrid && video.actor) {{
    const actors = video.actor.split(',').slice(0, 6);
    actorsGrid.innerHTML = actors.map(actor => {{
      const name = actor.trim();
      return `
        <div class="danmu-actor-card">
          <div class="danmu-actor-avatar">${{name.charAt(0)}}</div>
          <div class="danmu-actor-name">${{name}}</div>
          <div class="danmu-actor-role">演员</div>
        </div>
      `;
    }}).join('');
  }} else if (actorsGrid) {{
    actorsGrid.innerHTML = '<div style="opacity:.5">暂无演员信息</div>';
  }}
  
  // 渲染剧照：采集源不提供独立剧照，这里汇总各播放源的海报（去重后最多 4 张）
  const screenshotsGrid = document.getElementById('ov-screenshots');
  if (screenshotsGrid) {{
    var shots = [];
    var pushShot = function(u) {{
      if (!u) return;
      var s = String(u).trim();
      if (s.indexOf('http://') !== 0 && s.indexOf('https://') !== 0) return;
      if (shots.indexOf(s) === -1) shots.push(s);
    }};
    pushShot(video.cover);
    try {{
      var lib = window._sourceLibrary || [];
      for (var li = 0; li < lib.length; li++) {{
        var one = lib[li];
        if (!one) continue;
        pushShot(one.cover);
        if (one.meta) pushShot(one.meta.cover);
      }}
    }} catch (e) {{}}
    if (shots.length > 0) {{
      shots = shots.slice(0, 4);
      var shotHtml = shots.map(function(u) {{
        return '<div class="danmu-screenshot-item" style="background-image:url(' + u + ');background-size:cover;background-position:center;min-height:80px;border-radius:8px"></div>';
      }}).join('');
      if (shots.length < 4) {{
        shotHtml += '<div class="danmu-screenshot-item" style="display:flex;align-items:center;justify-content:center;opacity:.45;font-size:11px;text-align:center;padding:6px">采集源仅提供海报，暂无剧照</div>';
      }}
      screenshotsGrid.innerHTML = shotHtml;
    }} else {{
      screenshotsGrid.innerHTML = '<div style="grid-column:1/-1;text-align:center;padding:16px;opacity:.4;font-size:12px">暂无剧照</div>';
    }}
  }}
  
  // 渲染播放源（点击实际切换播放地址）
  const sourceGrid = document.querySelector('.danmu-source-grid');
  if (sourceGrid && video.episodes && video.episodes.length > 0) {{
    // 检查是否有多源数据（episodes里带source字段）
    var sourceList = [];
    if (video.sources && video.sources.length > 0) {{
      sourceList = video.sources;
    }} else {{
      // 单源情况：默认源用原始地址，备用源用解析接口包裹
      sourceList = [
        {{ name: '默认源', url: video.episodes[0].url }},
        {{ name: '备用源', url: 'https://jx.jsonplayer.com/?url=' + encodeURIComponent(video.episodes[0].url) }}
      ];
    }}
    
    window._currentVideoSources = sourceList;
    window._currentVideoEpisodes = video.episodes;
    
    sourceGrid.innerHTML = sourceList.map((src, i) =>
      `<div class="danmu-source-item ${{i === 0 ? 'active' : ''}}" data-source-index="${{i}}">${{src.name}}</div>`
    ).join('');
    
    sourceGrid.querySelectorAll('.danmu-source-item').forEach(el => {{
      el.addEventListener('click', () => {{
        sourceGrid.querySelectorAll('.danmu-source-item').forEach(x => x.classList.remove('active'));
        el.classList.add('active');
        var srcIdx = parseInt(el.dataset.sourceIndex);
        var epIdx = window._currentEpisodeIndex || 0;
        var eps = window._currentVideoEpisodes;
        if (eps && eps[epIdx]) {{
          // 多源时切换源地址，单源时备用源用解析接口
          var playUrl = sourceList[srcIdx].url;
          if (video.sources && video.sources.length > 0) {{
            // 多源模式：源里有完整episodes
            playUrl = sourceList[srcIdx].episodes ? (sourceList[srcIdx].episodes[epIdx] || {{}}).url || eps[epIdx].url : eps[epIdx].url;
          }}
          loadAndPlayVideo(playUrl);
        }}
      }});
    }});
  }} else if (sourceGrid) {{
    sourceGrid.innerHTML = '<div style="opacity:.5;grid-column:1/-1;text-align:center">暂无播放源</div>';
  }}
  
  // 渲染选集
  const epGrid = document.querySelector('.danmu-episode-grid');
  if (epGrid && video.episodes && video.episodes.length > 0) {{
    epGrid.innerHTML = video.episodes.map((ep, i) =>
      `<div class="danmu-episode-item ${{i === 0 ? 'active' : ''}}" data-ep-index="${{i}}">${{ep.name}}</div>`
    ).join('');
    epGrid.querySelectorAll('.danmu-episode-item').forEach(el => {{
      el.addEventListener('click', () => {{
        epGrid.querySelectorAll('.danmu-episode-item').forEach(x => x.classList.remove('active'));
        el.classList.add('active');
        var epIdx = parseInt(el.dataset.epIndex);
        window._currentEpisodeIndex = epIdx;
        document.getElementById('danmu-current-episode').textContent = video.episodes[epIdx].name;
        if (video.episodes[epIdx].url) {{
          loadAndPlayVideo(video.episodes[epIdx].url);
        }} else {{
          showPlayerLoading('该集暂无播放地址，正在探索可用源...');
        }}
        // 更新观看记录的集数
        try {{ saveWatchRecord(video, video.episodes[epIdx].name, 0, '默认'); }} catch(e) {{}}
      }});
    }});
    window._currentEpisodeIndex = 0;
    document.getElementById('danmu-current-episode').textContent = video.episodes[0].name;
    // 记录默认源地址：资源库加载完成后不抢默认源的播放
    window._defaultSourceUrl = (video.episodes && video.episodes[0]) ? (video.episodes[0].url || '') : '';
    if (window._defaultSourceUrl) {{
      loadAndPlayVideo(video.episodes[0].url);
    }} else {{
      // 默认源无地址（如从历史打开）→ 静默等待资源库加载完成后自动播放
      showPlayerLoading('正在探索可用的播放源...');
    }}
    
    // 播放进度保存：每5秒更新一次progress
    var vid = document.getElementById('ov-player');
    if (vid) {{
      vid.ontimeupdate = null;
      var lastSave = 0;
      vid.ontimeupdate = function() {{
        var now = Date.now();
        if (now - lastSave < 5000) return; // 5秒存一次
        lastSave = now;
        if (vid.duration && vid.duration > 0) {{
          var progress = Math.round((vid.currentTime / vid.duration) * 100);
          if (progress > 0 && progress < 100) {{
            try {{
              var epName = video.episodes[window._currentEpisodeIndex || 0].name;
              saveWatchRecord(video, epName, progress, '默认');
              renderHomeContinueStrip(); // 同步更新首页继续观看条
            }} catch(e) {{}}
          }}
        }}
      }};
    }}
  }} else {{
    epGrid.innerHTML = '<div style="opacity:.5;grid-column:1/-1;text-align:center">暂无选集</div>';
  }}
}}

// ===== 播放源资源库（多源切换 + 下滑懒加载）=====
var sourceLibraryBatchSize = 3;   // 每批渲染源数量
var sourceLibraryScrolled = false; // 资源库滚动监听是否已绑定

// 拉取某部剧的全部播放源资源库
// 用资源库返回的元信息补全播放器标签（只补缺，不覆盖已有值）
function applyVideoMeta(meta, epCount) {{
  if (!meta) return;
  function fill(id, val) {{
    var el = document.getElementById(id);
    if (!el) return;
    var cur = el.textContent;
    if (!val) return;
    if (!cur || cur === '-' || cur === '暂无' || cur === '评分 暂无') {{
      el.textContent = val;
    }}
  }}
  if (meta.year) fill('ov-year', meta.year);
  if (meta.area) fill('ov-region', meta.area);
  if (meta.type) fill('ov-type', meta.type);
  if (meta.lang) fill('ov-lang', meta.lang);
  if (meta.remarks) fill('ov-update', meta.remarks);
  if (meta.score) fill('ov-rating', '评分 ' + meta.score);
  if (meta.desc) fill('ov-desc', meta.desc);
  // 集数：优先资源库实际集数，其次 meta.total；历史打开时初始为1集也要补全
  var epEl = document.getElementById('ov-episodes');
  if (epEl) {{
    var curEp = epEl.textContent || '';
    var curEpNum = parseInt(curEp, 10);
    var targetCount = 0;
    if (epCount && epCount > 0) {{
      targetCount = epCount;
    }} else {{
      var totalNum = parseInt(meta.total || '', 10);
      if (!isNaN(totalNum) && totalNum > 0) targetCount = totalNum;
    }}
    if (targetCount > 0) {{
      if (!curEp || isNaN(curEpNum) || curEpNum < targetCount || curEp.indexOf('全') >= 0) {{
        epEl.textContent = targetCount + '集';
      }}
    }}
  }}
  // 演员：从历史打开时无演员信息，资源库补全
  if (meta.actor) {{
    var actorsGrid = document.getElementById('ov-actors');
    if (actorsGrid) {{
      var curActors = actorsGrid.textContent;
      if (!curActors || curActors.indexOf('暂无演员信息') >= 0) {{
        var actors = meta.actor.split(',').slice(0, 6);
        actorsGrid.innerHTML = actors.map(function(actor) {{
          var name = actor.trim();
          return '<div class="danmu-actor-card"><div class="danmu-actor-avatar">' + name.charAt(0) + '</div><div class="danmu-actor-name">' + name + '</div><div class="danmu-actor-role">演员</div></div>';
        }}).join('');
      }}
    }}
  }}
  // 封面：资源库返回的封面更权威
  if (meta.cover) {{
    window._currentVideoCover = meta.cover;
  }}
}}

// 加载播放源资源库
function fetchSourceLibrary(title, force) {{
  var libEl = document.getElementById('danmu-source-library');
  var countEl = document.getElementById('ov-library-count');
  if (!title) {{
    if (libEl) libEl.innerHTML = '<div class="danmu-library-loading">未找到可用的播放源</div>';
    return;
  }}
  if (libEl) libEl.innerHTML = '<div class="danmu-library-loading"><i class="fa-solid fa-spinner fa-spin"></i> 正在探索全部播放源...</div>';
  var url = '/api/video_sources?keyword=' + encodeURIComponent(title);
  if (force) url += '&force=1';
  fetch(url)
    .then(function(r) {{ return r.json(); }})
    .then(function(d) {{
      window._sourceLibrary = (d && d.sources) ? d.sources : [];
      window._libraryRenderCount = 0;
      window._currentLibrarySourceIdx = -1;
      if (countEl) {{
        var ok = window._sourceLibrary.filter(function(s) {{ return s.status === 'ok'; }}).length;
        countEl.textContent = ok + '/' + window._sourceLibrary.length + ' 源';
      }}
      renderSourceLibraryBatch();
      // 用资源库元信息补全播放器标签（年份/地区/类型/语言/评分/简介/演员）
      var firstOkCount = 0;
      for (var i = 0; i < window._sourceLibrary.length; i++) {{
        var s = window._sourceLibrary[i];
        if (s.status === 'ok' && s.episodes && s.episodes.length > 0) {{
          firstOkCount = s.episodes.length;
          break;
        }}
      }}
      applyVideoMeta(d.meta, firstOkCount);
      // 自动补播条件（不抢默认源）：
      // 1. 默认源没有地址（如从历史打开，url 为空）→ 资源库加载后自动播放第一个可用源
      // 2. 默认源播放失败且当前显示错误层（如历史保存的旧地址失效）→ 自动用可用源补播
      // 默认源有地址且在正常尝试播放 → 不自动切换，让默认源播，失败时容错链自己会降级
      var errLayer = document.getElementById('ov-player-error');
      var errVisible = errLayer && errLayer.style.display === 'flex';
      var needAutoPlay = !window._defaultSourceUrl || errVisible;
      if (needAutoPlay) {{
        var firstOk = null;
        for (var i = 0; i < window._sourceLibrary.length; i++) {{
          var s = window._sourceLibrary[i];
          if (s.status === 'ok' && s.episodes && s.episodes.length > 0) {{
            firstOk = s;
            window._currentLibrarySourceIdx = i;
            _lastPlaySrcIdx = i;
            break;
          }}
        }}
        if (firstOk) {{
          var epIdx = window._currentEpisodeIndex || 0;
          if (!firstOk.episodes[epIdx]) epIdx = 0;
          renderEpisodesFromSource(firstOk, epIdx);
        }}
      }}
    }})
    .catch(function(e) {{
      console.warn('资源库加载失败:', e);
      if (libEl) libEl.innerHTML = '<div class="danmu-library-loading">资源探索失败，点击右上角刷新重试</div>';
    }});
}}

// 分批渲染资源库，下滑到底追加下一批
function renderSourceLibraryBatch() {{
  var libEl = document.getElementById('danmu-source-library');
  if (!libEl) return;
  var total = window._sourceLibrary.length;
  var next = Math.min(window._libraryRenderCount + sourceLibraryBatchSize, total);
  var html = '';
  for (var i = 0; i < next; i++) {{
    var s = window._sourceLibrary[i];
    var icon = s.status === 'ok' ? 'fa-check' : (s.status === 'empty' ? 'fa-ban' : 'fa-xmark');
    var statusText = s.status === 'ok' ? '可用' : (s.status === 'empty' ? '暂无' : '失效');
    var epsText = (s.status === 'ok' && s.episodes) ? (s.episodes.length + '集') : '';
    html += '<div class="danmu-library-item ' + s.status + (i === window._currentLibrarySourceIdx ? ' active' : '') + '" data-lib-idx="' + i + '">'
      + '<div class="lib-icon"><i class="fa-solid ' + icon + '"></i></div>'
      + '<div class="lib-name">' + (s.name || '未知源') + '</div>'
      + (epsText ? '<div class="lib-eps">' + epsText + '</div>' : '')
      + '<div class="lib-status">' + statusText + '</div>'
      + '</div>';
  }}
  if (next < total) {{
    html += '<div class="danmu-library-loading" id="lib-more-loading"><i class="fa-solid fa-spinner fa-spin"></i> 下滑加载更多源...</div>';
  }} else if (total === 0) {{
    html += '<div class="danmu-library-loading">未找到可用的播放源</div>';
  }}
  libEl.innerHTML = html;
  window._libraryRenderCount = next;
  // 绑定点击切换
  libEl.querySelectorAll('.danmu-library-item').forEach(function(el) {{
    el.addEventListener('click', function() {{
      var idx = parseInt(el.dataset.libIdx);
      selectSourceLibrary(idx);
    }});
  }});
}}

// 点击资源库某个源，切换到该源的选集并播放
function selectSourceLibrary(idx) {{
  var s = window._sourceLibrary[idx];
  if (!s || s.status !== 'ok') return;
  window._currentLibrarySourceIdx = idx;
  var libEl = document.getElementById('danmu-source-library');
  if (libEl) {{
    libEl.querySelectorAll('.danmu-library-item').forEach(function(x) {{
      var xi = parseInt(x.dataset.libIdx);
      x.classList.toggle('active', xi === idx);
    }});
  }}
  // 尽量保持当前集号，不存在则切第1集
  var epIdx = window._currentEpisodeIndex || 0;
  if (!s.episodes || !s.episodes[epIdx]) epIdx = 0;
  renderEpisodesFromSource(s, epIdx);
}}

// 用指定源的集数渲染选集并播放
function renderEpisodesFromSource(src, epIdx) {{
  var epGrid = document.querySelector('.danmu-episode-grid');
  if (!epGrid || !src.episodes || src.episodes.length === 0) return;
  epGrid.innerHTML = src.episodes.map(function(ep, i) {{
    return '<div class="danmu-episode-item ' + (i === epIdx ? 'active' : '') + '" data-ep-index="' + i + '">' + (ep.name || ('第' + (i+1) + '集')) + '</div>';
  }}).join('');
  epGrid.querySelectorAll('.danmu-episode-item').forEach(function(el) {{
    el.addEventListener('click', function() {{
      epGrid.querySelectorAll('.danmu-episode-item').forEach(function(x) {{ x.classList.remove('active'); }});
      el.classList.add('active');
      var ei = parseInt(el.dataset.epIndex);
      window._currentEpisodeIndex = ei;
      var epNameEl = document.getElementById('danmu-current-episode');
      if (epNameEl) epNameEl.textContent = src.episodes[ei].name || ('第' + (ei+1) + '集');
      loadAndPlayVideo(src.episodes[ei].url);
    }});
  }});
  window._currentEpisodeIndex = epIdx;
  var epNameEl = document.getElementById('danmu-current-episode');
  if (epNameEl) epNameEl.textContent = src.episodes[epIdx].name || ('第' + (epIdx+1) + '集');
  loadAndPlayVideo(src.episodes[epIdx].url);
}}

// 刷新全部播放源（绕过缓存重新拉取）
function refreshSourceLibrary() {{
  var title = window._currentVideoTitle || '';
  if (title) fetchSourceLibrary(title, true);
}}

// 绑定资源库滚动懒加载
function setupLibraryScroll() {{
  if (sourceLibraryScrolled) return;
  var libEl = document.getElementById('danmu-source-library');
  if (!libEl) return;
  sourceLibraryScrolled = true;
  libEl.addEventListener('scroll', function() {{
    if (libEl.scrollTop + libEl.clientHeight >= libEl.scrollHeight - 20) {{
      var total = window._sourceLibrary.length;
      if (window._libraryRenderCount < total) {{
        renderSourceLibraryBatch();
      }}
    }}
  }});
}}

// 加载并播放视频（带加载/错误提示 + 自动降级切换备用源）
var _lastPlaySrcIdx = -1;   // 当前播放的源索引（资源库）
var _lastPlayEpIdx = 0;     // 当前播放的集号
var _lastPlayUrl = '';      // 当前播放地址（重试用）
var _ovHls = null;          // 当前 hls 实例

// 加载并播放视频（三级容错：直接地址 -> 解析接口 -> 自动降级下一源）
var _lastPlayMode = 'direct'; // 当前尝试模式：direct 直接地址 / jx 解析接口
var _loadTimer = null;        // 加载超时定时器

function loadAndPlayVideo(url, srcIdx, mode) {{
  const vid = document.getElementById('ov-player');
  if (!vid) return;
  // 记录当前源和集号
  if (typeof srcIdx === 'number' && srcIdx >= 0) _lastPlaySrcIdx = srcIdx;
  _lastPlayEpIdx = window._currentEpisodeIndex || 0;
  _lastPlayUrl = url;
  _lastPlayMode = mode || 'direct';
  
  // 构造最终播放地址：jx 模式用解析接口包裹
  var finalUrl = url;
  var srcName = '当前源';
  if (_lastPlaySrcIdx >= 0 && window._sourceLibrary && window._sourceLibrary[_lastPlaySrcIdx]) {{
    srcName = window._sourceLibrary[_lastPlaySrcIdx].name;
  }}
  if (_lastPlayMode === 'jx') {{
    finalUrl = 'https://jx.jsonplayer.com/?url=' + encodeURIComponent(url);
    srcName = srcName + '（解析）';
  }}
  
  // 清理旧的 hls 实例和事件
  if (_ovHls) {{ try {{ _ovHls.destroy(); }} catch(e) {{}} _ovHls = null; }}
  if (_loadTimer) {{ clearTimeout(_loadTimer); _loadTimer = null; }}
  hidePlayerError();  // 换源或重试开始时，先清掉上一次的失败提示
  vid.onerror = null;
  vid.onplaying = null;
  vid.oncanplay = null;
  var started = false;
  // 播放成功（开始播放/可播放）时隐藏加载层
  vid.onplaying = function() {{ started = true; hidePlayerLoading(); hidePlayerError(); }};
  vid.oncanplay = function() {{ started = true; hidePlayerLoading(); hidePlayerError(); }};
  showPlayerLoading('正在加载 ' + srcName + ' 的视频...');
  // 画面真的动起来（有进度）时，把之前的失败/防盗链提示也一并清掉
  if (vid._ovErrorWatch) {{ try {{ vid.removeEventListener('timeupdate', vid._ovErrorWatch); }} catch(e2) {{}} }}
  vid._ovErrorWatch = function() {{ if (vid.currentTime > 0.3) hidePlayerError(); }};
  try {{ vid.addEventListener('timeupdate', vid._ovErrorWatch); }} catch(e2) {{}}
  
  var failed = false;
  // 10 秒内不能开始播放 → 判定加载超时
  _loadTimer = setTimeout(function() {{
    if (!started) onPlayFail('加载超时');
  }}, 10000);
  
  function onPlayFail(reason) {{
    if (failed) return;
    failed = true;
    if (_loadTimer) {{ clearTimeout(_loadTimer); _loadTimer = null; }}
    hidePlayerLoading();
    // 第一级：直接地址失败 → 用解析接口重试同一地址
    if (_lastPlayMode === 'direct') {{
      showPlayerError('源加载失败：' + reason + '，正在尝试解析播放...');
      setTimeout(function() {{ loadAndPlayVideo(url, _lastPlaySrcIdx, 'jx'); }}, 700);
      return;
    }}
    // 第二级：解析也失败 → 自动降级下一个可用源（直接模式）
    if (autoFallbackSource(reason)) return;
    // 全部失败
    showPlayerError('全部播放源不可用', reason + '，请点击重试或稍后再试');
  }}
  
  if (finalUrl.includes('.m3u8')) {{
    if (vid.canPlayType('application/vnd.apple.mpegurl')) {{
      vid.src = finalUrl;
      vid.onerror = function() {{ onPlayFail('源失效或防盗链'); }};
    }} else if (window.Hls && Hls.isSupported()) {{
      const hls = new Hls();
      _ovHls = hls;
      hls.loadSource(finalUrl);
      hls.attachMedia(vid);
      hls.on(Hls.Events.ERROR, function(e, data) {{
        if (data && data.fatal) {{
          var reason = '分片加载失败';
          if (data.type === 'networkError') reason = '网络错误';
          else if (data.type === 'mediaError') reason = '媒体格式错误';
          onPlayFail(reason);
        }}
      }});
    }} else {{
      showPlayerError('浏览器不支持 m3u8 播放', '请更换浏览器或设备');
      return;
    }}
  }} else {{
    vid.src = finalUrl;
    vid.onerror = function() {{ onPlayFail('源失效或防盗链'); }};
  }}
  vid.play().catch(function(e) {{ onPlayFail('播放启动失败'); }});
}}

// 自动降级：从当前源往后找下一个可用源（同集号）
function autoFallbackSource(reason) {{
  var lib = (window._sourceLibrary || []);
  if (lib.length === 0) return false;
  var epIdx = window._currentEpisodeIndex || 0;
  var startIdx = (_lastPlaySrcIdx >= 0) ? _lastPlaySrcIdx : -1;
  for (var step = 1; step <= lib.length; step++) {{
    var idx = (startIdx + step) % lib.length;
    var s = lib[idx];
    if (s && s.status === 'ok' && s.episodes && s.episodes[epIdx]) {{
      showPlayerError('源加载失败：' + reason + '，自动切换 ' + s.name + '...');
      // 切换到新源，同步选集和资源库高亮
      window._currentLibrarySourceIdx = idx;
      _lastPlaySrcIdx = idx;
      var libEl = document.getElementById('danmu-source-library');
      if (libEl) {{
        libEl.querySelectorAll('.danmu-library-item').forEach(function(x) {{
          var xi = parseInt(x.dataset.libIdx);
          x.classList.toggle('active', xi === idx);
        }});
      }}
      setTimeout(function() {{
        renderEpisodesFromSource(s, epIdx);
      }}, 700);
      return true;
    }}
  }}
  return false;
}}

// 重试当前源
function retryPlay() {{
  hidePlayerError();
  loadAndPlayVideo(_lastPlayUrl, _lastPlaySrcIdx);
}}

function showPlayerLoading(text) {{
  var el = document.getElementById('ov-player-loading');
  if (!el) return;
  el.style.display = 'flex';
  var t = document.getElementById('ov-player-loading-text');
  if (t && text) t.textContent = text;
}}
function hidePlayerLoading() {{
  var el = document.getElementById('ov-player-loading');
  if (el) el.style.display = 'none';
}}
function showPlayerError(text, sub) {{
  var el = document.getElementById('ov-player-error');
  if (!el) return;
  el.style.display = 'flex';
  var t = document.getElementById('ov-player-error-text');
  if (t) t.textContent = text + (sub ? '（' + sub + '）' : '');
}}
function hidePlayerError() {{
  var el = document.getElementById('ov-player-error');
  if (el) el.style.display = 'none';
}}

// 关闭视频播放器
function closeVideoPlayer() {{
  $('danmu-player-modal').style.display = 'none';
  var vid = $('ov-player');
  vid.pause();
  vid.src = '';
}}

// 切换视频分类
function switchVideoCategory(cat) {{
  // 更新标签状态
  var tabs = document.querySelectorAll('.danmu-tab');
  for(var i=0; i<tabs.length; i++) {{
    tabs[i].classList.remove('active');
  }}
  event.target.classList.add('active');
  
  // 根据分类搜索视频
  var keywordMap = {{
    'recommend': '热门电影',
    'tv': '电视剧',
    'movie': '电影',
    'variety': '综艺',
    'anime': '动漫',
    'documentary': '纪录片'
  }};
  
  var keyword = keywordMap[cat] || '热门电影';
  var searchInput = document.getElementById('ov-search');
  if(searchInput) searchInput.value = ''; // 清空搜索框，杜绝污染
  
  // 如果是推荐标签，显示所有区块
  if (cat === 'recommend') {{
    // 显示所有的区块
    var hotSections = document.querySelectorAll('.danmu-hot-section');
    hotSections.forEach(function(s) {{ s.style.display = 'block'; }});
    // 隐藏搜索结果网格
    var videoGrid = document.getElementById('danmu-video-grid');
    if (videoGrid) videoGrid.style.display = 'none';
    return;
  }}
  
  // 其他标签：隐藏所有区块，显示搜索结果
  var hotSections = document.querySelectorAll('.danmu-hot-section');
  hotSections.forEach(function(s) {{ s.style.display = 'none'; }});
  var videoGrid = document.getElementById('danmu-video-grid');
  if (videoGrid) videoGrid.style.display = 'block';
  
  // 先从缓存里取，如果有就直接显示
  if (categoryCache[cat] && categoryCache[cat].length > 0) {{
    console.log('使用缓存:', cat);
    renderSearchResults(categoryCache[cat], false);
    return;
  }}
  
  // 缓存没有，才搜索
  console.log('缓存没有，搜索:', cat);
  searchOnlineVideo(keyword);
}}

// 导航到页面
function navigateTo(page) {{
  // 隐藏所有内容区域
  var recommendCards = document.getElementById('danmu-recommend-cards');
  var yearBanner = document.querySelector('.danmu-year-banner');
  var hotSections = document.querySelectorAll('.danmu-hot-section');
  var videoGrid = document.getElementById('danmu-video-grid');
  var myPage = document.getElementById('danmu-my-page');
  var tvPage = document.getElementById('danmu-tv-page');
  var shortPage = document.getElementById('danmu-short-page');
  
  if (recommendCards) recommendCards.style.display = 'none';
  if (yearBanner) yearBanner.style.display = 'none';
  hotSections.forEach(function(s) {{ s.style.display = 'none'; }});
  if (videoGrid) videoGrid.style.display = 'none';
  if (myPage) myPage.style.display = 'none';
  if (tvPage) tvPage.style.display = 'none';
  if (shortPage) shortPage.style.display = 'none';
  
  // 更新侧边栏选中状态
  document.querySelectorAll('.danmu-sidebar-item').forEach(item => {{
    item.classList.remove('active');
  }});
  event.currentTarget.classList.add('active');
  
  if(page === 'home') {{
    // 显示首页推荐区域
    if (recommendCards) recommendCards.style.display = 'grid';
    if (yearBanner) yearBanner.style.display = 'grid';
    hotSections.forEach(function(s) {{ s.style.display = 'block'; }});
  }} else if(page === 'tv') {{
    // 显示电视剧页面
    if (tvPage) tvPage.style.display = 'block';
  }} else if(page === 'short') {{
    // 显示短剧页面
    if (shortPage) shortPage.style.display = 'block';
  }} else if(page === 'my') {{
    // 显示我的页面
    if (myPage) myPage.style.display = 'block';
  }}
}}

// ========== 搜索页面功能 ==========

// 搜索历史数据
var searchHistory = JSON.parse(localStorage.getItem('fxl_search_history') || '[]');

// 热门推荐数据（动态，由AI/扫描填充；不再内置固定标题）
var hotRecommendList = [];

// 打开搜索页面
function openSearchPage() {{
  $('danmu-search-modal').style.display = 'flex';
  // 每次打开都回到搜索前视图
  backToSearchHome();
  setTimeout(function() {{
    var input = document.getElementById('danmu-search-input');
    if (input) input.focus();
  }}, 100);
}}

// 返回搜索前视图（最近搜索+热门推荐）
function backToSearchHome() {{
  var before = document.getElementById('danmu-search-before');
  var after = document.getElementById('danmu-search-after');
  if (before) before.style.display = 'block';
  if (after) after.style.display = 'none';
  // 清空搜索框
  var input = document.getElementById('danmu-search-input');
  if (input) input.value = '';
  renderSearchHistory();
  renderHotRecommend();
}}

// 关闭搜索页面
function closeSearchPage() {{
  $('danmu-search-modal').style.display = 'none';
  backToSearchHome();
}}

// 从搜索页面执行搜索（不关闭弹窗，在弹窗内显示结果）
function doSearchFromModal() {{
  var input = document.getElementById('danmu-search-input');
  var kw = input ? input.value.trim() : '';
  if (!kw) return;
  
  // 保存到搜索历史
  saveSearchHistory(kw);
  
  // 切换到搜索后视图
  var before = document.getElementById('danmu-search-before');
  var after = document.getElementById('danmu-search-after');
  if (before) before.style.display = 'none';
  if (after) after.style.display = 'block';
  
  // 显示加载中
  var resultsEl = document.getElementById('danmu-search-results');
  var titleEl = document.getElementById('danmu-search-result-title');
  if (titleEl) titleEl.textContent = '搜索中...';
  if (resultsEl) resultsEl.innerHTML = '<div style="text-align:center;padding:40px;opacity:.6"><i class="fa-solid fa-spinner fa-spin" style="font-size:28px;margin-bottom:12px;display:block"></i><p>探索资源中...</p></div>';
  
  // 隐藏播放源提示
  var warning = document.getElementById('danmu-source-warning');
  if (warning) warning.style.display = 'none';
  
  // 前端40秒超时
  var controller = new AbortController();
  var timeoutId = setTimeout(function() {{ controller.abort(); }}, 40000);
  
  fetch('/api/search_video?keyword=' + encodeURIComponent(kw) + '&page=1&limit=20', {{ signal: controller.signal }})
    .then(function(r) {{ return r.json(); }})
    .then(function(d) {{
      clearTimeout(timeoutId);
      var videos = (d && d.videos) ? d.videos : [];
      if (titleEl) titleEl.textContent = '找到 ' + videos.length + ' 部相关内容';
      renderSearchResultsInModal(videos);
      // 显示播放源提示（如果后端返回了失败源信息）
      var failed = (d && d.failed_sources) ? d.failed_sources : 0;
      if (failed > 0) {{
        if (warning) {{
          warning.style.display = 'flex';
          var wtext = document.getElementById('danmu-source-warning-text');
          if (wtext) wtext.textContent = failed + ' 个播放源暂不可用，已有结果不受影响';
        }}
      }}
    }})
    .catch(function(e) {{
      clearTimeout(timeoutId);
      if (titleEl) titleEl.textContent = '搜索失败';
      if (resultsEl) resultsEl.innerHTML = '<div style="text-align:center;padding:40px;opacity:.6"><i class="fa-solid fa-triangle-exclamation" style="font-size:28px;margin-bottom:12px;display:block;color:var(--accent)"></i><p>搜索超时或失败，请稍后重试</p><button onclick="retrySearchInModal()" style="margin-top:12px;padding:8px 24px;background:var(--accent);color:#000;border:none;border-radius:8px;cursor:pointer;font-weight:600;">重试</button></div>';
    }});
}}

// 在弹窗内渲染搜索结果（卡片样式对标蛋蛋不语）
function renderSearchResultsInModal(videos) {{
  var resultsEl = document.getElementById('danmu-search-results');
  if (!resultsEl) return;
  
  if (!videos || videos.length === 0) {{
    resultsEl.innerHTML = '<div style="text-align:center;padding:40px;opacity:.5"><i class="fa-regular fa-circle-frown" style="font-size:32px;margin-bottom:12px;display:block"></i><p>没有找到相关内容</p></div>';
    return;
  }}
  
  resultsEl.innerHTML = videos.map(function(v) {{
    var epText = v.remarks || (v.total ? '共' + v.total + '集' : '');
    var tags = [v.year, v.area, v.author].filter(Boolean);
    var tagHtml = tags.map(function(t) {{ return '<span style="display:inline-block;padding:2px 8px;background:rgba(255,255,255,0.06);border-radius:4px;font-size:11px;color:var(--text-secondary);margin-right:6px;">' + t + '</span>'; }}).join('');
    var sourceCount = v.episodes ? v.episodes.length : 1;
    
    return '<div style="display:flex;gap:14px;background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.07);border-radius:14px;padding:14px;cursor:pointer;transition:all .2s;" onmouseover="this.style.background=\\'rgba(255,255,255,0.07)\\'" onmouseout="this.style.background=\\'rgba(255,255,255,0.04)\\'" data-video-id="' + v.id + '">' +
      '<div style="width:110px;height:150px;border-radius:10px;overflow:hidden;flex-shrink:0;background:linear-gradient(135deg,rgba(226,175,107,.3),rgba(255,198,0,.1));display:flex;align-items:center;justify-content:center;">' +
        (v.cover ? '<img src="' + v.cover + '" style="width:100%;height:100%;object-fit:cover;" onerror="this.style.display=\\'none\\'">' : '<i class="fa-solid fa-film" style="font-size:24px;opacity:.4"></i>') +
      '</div>' +
      '<div style="flex:1;min-width:0;display:flex;flex-direction:column;gap:6px;">' +
        '<div style="font-size:17px;font-weight:600;color:var(--text);">' + v.title + '</div>' +
        (epText ? '<div style="font-size:13px;color:#4caf50;font-weight:500;">' + epText + '</div>' : '') +
        '<div style="margin-top:4px;">' + tagHtml + '</div>' +
        '<div style="margin-top:auto;padding-top:8px;font-size:12px;color:var(--text-secondary);display:flex;align-items:center;gap:6px;"><i class="fa-solid fa-circle-play"></i> ' + sourceCount + ' 个播放源 <i class="fa-solid fa-chevron-right" style="margin-left:auto;font-size:10px;opacity:.5"></i></div>' +
      '</div>' +
    '</div>';
  }}).join('');
  
  // 绑定点击
  resultsEl.querySelectorAll('[data-video-id]').forEach(function(el) {{
    el.addEventListener('click', function() {{
      var video = videos.find(function(v) {{ return String(v.id) === el.dataset.videoId; }});
      if (video) playOnlineVideo(video);
    }});
  }});
}}

// 在弹窗内重试搜索
function retrySearchInModal() {{
  var input = document.getElementById('danmu-search-input');
  var kw = input ? input.value.trim() : '';
  if (kw) doSearchFromModal();
}}

// 保存搜索历史
function saveSearchHistory(keyword) {{
  // 去重
  searchHistory = searchHistory.filter(function(k) {{ return k !== keyword; }});
  // 加到最前面
  searchHistory.unshift(keyword);
  // 最多保存20条
  if (searchHistory.length > 20) {{
    searchHistory = searchHistory.slice(0, 20);
  }}
  // 保存到localStorage
  localStorage.setItem('fxl_search_history', JSON.stringify(searchHistory));
}}

// 渲染搜索历史
function renderSearchHistory() {{
  var container = document.getElementById('danmu-search-history');
  if (!container) return;
  
  if (searchHistory.length === 0) {{
    container.innerHTML = '<div style="opacity:0.5;font-size:13px;padding:8px 0">暂无搜索历史</div>';
    return;
  }}
  
  container.innerHTML = searchHistory.map(function(kw, i) {{
    return '<div class="danmu-history-tag" onclick="searchFromHistory(\\'' + kw.replace(/'/g, "\\\\'") + '\\')">' +
      '<i class="fa-regular fa-clock"></i>' +
      '<span>' + kw + '</span>' +
      '<i class="fa-solid fa-xmark" onclick="event.stopPropagation();removeSearchHistory(' + i + ')"></i>' +
    '</div>';
  }}).join('');
}}

// 从历史搜索
function searchFromHistory(keyword) {{
  var input = document.getElementById('danmu-search-input');
  if (input) input.value = keyword;
  doSearchFromModal();
}}

// 删除单条搜索历史
function removeSearchHistory(index) {{
  searchHistory.splice(index, 1);
  localStorage.setItem('fxl_search_history', JSON.stringify(searchHistory));
  renderSearchHistory();
}}

// 清空搜索历史
function clearSearchHistory() {{
  searchHistory = [];
  localStorage.setItem('fxl_search_history', JSON.stringify(searchHistory));
  renderSearchHistory();
}}

// 渲染热门推荐
function renderHotRecommend() {{
  var container = document.getElementById('danmu-hot-list');
  if (!container) return;
  
  if (!hotRecommendList || hotRecommendList.length === 0) {{
    container.innerHTML = '<div class="danmu-hot-empty" style="padding:30px;text-align:center;opacity:.5;grid-column:1/-1">探索资源后可在这里看到热门推荐</div>';
    return;
  }}
  
  container.innerHTML = hotRecommendList.map(function(item, i) {{
    var rank = i + 1;
    return '<div class="danmu-hot-item" onclick="searchFromHot(\\'' + item.title.replace(/'/g, "\\\\'") + '\\')">' +
      '<div class="danmu-hot-rank">' + rank + '</div>' +
      '<div class="danmu-hot-cover">' + (item.cover ? '<img src="' + item.cover + '">' : '') + '</div>' +
      '<div class="danmu-hot-title">' + item.title + '</div>' +
      '<i class="fa-solid fa-arrow-up-right-from-square danmu-hot-arrow"></i>' +
    '</div>';
  }}).join('');
}}

// 从热门推荐搜索
function searchFromHot(keyword) {{
  var input = document.getElementById('danmu-search-input');
  if (input) input.value = keyword;
  doSearchFromModal();
}}

// ========== 观看记录功能 ==========

// 观看记录数据
var watchHistory = JSON.parse(localStorage.getItem('fxl_watch_history') || '[]');

// 显示视频历史（打开观看记录页面）
function showVideoHistory() {{
  $('danmu-history-modal').style.display = 'flex';
  renderWatchHistory();
}}

// 关闭观看记录页面
function closeHistoryPage() {{
  $('danmu-history-modal').style.display = 'none';
}}

// 保存观看记录
function saveWatchRecord(video, episode, progress, source) {{
  var record = {{
    id: video.id,
    title: video.title,
    cover: video.cover || '',
    episode: episode || '第1集',
    progress: progress || 0,
    source: source || '默认',
    time: Date.now(),
    // 保存完整元信息，历史打开时标签/简介/演员才能显示
    year: video.year || '',
    area: video.area || '',
    author: video.author || '',
    lang: video.lang || '',
    rating: video.rating || '',
    remarks: video.remarks || '',
    total: video.total || '',
    desc: video.desc || '',
    actor: video.actor || '',
    director: video.director || ''
  }};
  
  // 去重（同一部剧只保留最新的）
  watchHistory = watchHistory.filter(function(r) {{ return r.id !== video.id; }});
  // 加到最前面
  watchHistory.unshift(record);
  // 最多保存1000条
  if (watchHistory.length > 1000) {{
    watchHistory = watchHistory.slice(0, 1000);
  }}
  // 保存到localStorage
  localStorage.setItem('fxl_watch_history', JSON.stringify(watchHistory));
  // 【修补】写完本地后：best-effort 同步服务器 + 立刻刷新观看记录面板
  try {{ if (typeof fxlSaveHistoryToServer === 'function') fxlSaveHistoryToServer(video, episode, progress); }} catch (e) {{}}
  try {{ if (typeof renderWatchHistory === 'function') renderWatchHistory(); }} catch (e) {{}}
}}

// 渲染观看记录
function renderWatchHistory() {{
  // 渲染继续观看
  renderContinueWatch();
  // 渲染全部记录
  renderAllHistory();
}}

// 渲染继续观看
function renderContinueWatch() {{
  var container = document.getElementById('danmu-continue-watch');
  if (!container) return;
  
  // 找到有进度的记录
  var continueList = watchHistory.filter(function(r) {{ return r.progress > 0 && r.progress < 100; }});
  
  if (continueList.length === 0) {{
    container.style.display = 'none';
    return;
  }}
  
  container.style.display = 'block';
  var item = continueList[0]; // 只显示最新的一条
  
  container.innerHTML = '<div class="danmu-continue-item" onclick="playFromHistory(\\'' + item.id + '\\')">' +
    '<div class="danmu-continue-cover">' + (item.cover ? '<img src="' + item.cover + '">' : '') + '</div>' +
    '<div class="danmu-continue-info">' +
      '<div class="danmu-continue-label">继续观看</div>' +
      '<div class="danmu-continue-title">' + item.title + '</div>' +
      '<div class="danmu-continue-episode">' + item.episode + ' · 已看 ' + item.progress + '%</div>' +
      '<div class="danmu-progress-bar"><div class="danmu-progress-fill" style="width:' + item.progress + '%"></div></div>' +
    '</div>' +
    '<button class="danmu-continue-play"><i class="fa-solid fa-play"></i></button>' +
  '</div>';
}}

// 渲染全部记录
function renderAllHistory() {{
  var container = document.getElementById('danmu-history-list');
  var countEl = document.getElementById('danmu-history-count');
  if (!container) return;
  
  if (countEl) countEl.textContent = watchHistory.length + ' 部';
  
  if (watchHistory.length === 0) {{
    container.innerHTML = '<div style="text-align:center;padding:40px;opacity:0.5"><i class="fa-regular fa-clock" style="font-size:32px;margin-bottom:12px;display:block"></i><p>暂无观看记录</p></div>';
    return;
  }}
  
  container.innerHTML = watchHistory.map(function(item, i) {{
    var timeStr = formatTime(item.time);
    return '<div class="danmu-history-item">' +
      '<div class="danmu-history-cover" onclick="playFromHistory(\\'' + item.id + '\\')">' + (item.cover ? '<img src="' + item.cover + '">' : '') + '</div>' +
      '<div class="danmu-history-info" onclick="playFromHistory(\\'' + item.id + '\\')">' +
        '<div class="danmu-history-title-item">' + item.title + '</div>' +
        '<div class="danmu-history-episode">' + item.episode + '</div>' +
        '<div class="danmu-history-meta">' +
          '<span class="danmu-source-tag">' + item.source + '</span>' +
          '<div class="danmu-history-progress">' +
            '<div class="danmu-progress-bar"><div class="danmu-progress-fill" style="width:' + item.progress + '%"></div></div>' +
            '<span class="danmu-history-progress-text">已看 ' + item.progress + '%</span>' +
          '</div>' +
        '</div>' +
      '</div>' +
      '<div class="danmu-history-right">' +
        '<span class="danmu-history-time">' + timeStr + '</span>' +
        '<button class="danmu-history-delete" onclick="deleteWatchRecord(' + i + ')"><i class="fa-regular fa-trash-can"></i></button>' +
      '</div>' +
    '</div>';
  }}).join('');
}}

// 格式化时间
function formatTime(timestamp) {{
  var now = Date.now();
  var diff = now - timestamp;
  var minutes = Math.floor(diff / 60000);
  var hours = Math.floor(diff / 3600000);
  var days = Math.floor(diff / 86400000);
  
  if (minutes < 1) return '刚刚';
  if (minutes < 60) return minutes + '分钟前看过';
  if (hours < 24) return hours + '小时前看过';
  if (days < 30) return days + '天前看过';
  
  var date = new Date(timestamp);
  return (date.getMonth() + 1) + '/' + date.getDate() + ' 看过';
}}

// 从历史播放
function playFromHistory(id) {{
  // 找到对应的记录
  var record = watchHistory.find(function(r) {{ return r.id === id; }});
  if (!record) return;
  
  // 关闭历史页面
  closeHistoryPage();
  
  // 构造video对象（带完整元信息，标签/简介/演员立即显示；选集等资源库加载）
  var video = {{
    id: record.id,
    title: record.title,
    cover: record.cover,
    year: record.year || '',
    area: record.area || '',
    author: record.author || '',
    lang: record.lang || '',
    rating: record.rating || '',
    remarks: record.remarks || '',
    total: record.total || '',
    desc: record.desc || '',
    actor: record.actor || '',
    director: record.director || '',
    episodes: [{{ name: record.episode, url: '' }}]
  }};
  
  // 播放
  playOnlineVideo(video);
}}

// 删除单条观看记录
function deleteWatchRecord(index) {{
  watchHistory.splice(index, 1);
  localStorage.setItem('fxl_watch_history', JSON.stringify(watchHistory));
  renderWatchHistory();
}}

// 清空所有观看记录（显示确认弹窗）
function clearAllHistory() {{
  $('danmu-confirm-modal').style.display = 'flex';
}}

// 关闭确认弹窗
function closeConfirmModal() {{
  $('danmu-confirm-modal').style.display = 'none';
}}

// 确认清空
function confirmClearHistory() {{
  watchHistory = [];
  localStorage.setItem('fxl_watch_history', JSON.stringify(watchHistory));
  closeConfirmModal();
  renderWatchHistory();
}}

// ========== 观影分析功能 ==========

// 当前分析时间段
var currentAnalysisPeriod = 7;

// 显示观影分析
function showWatchAnalysis() {{
  // 关闭历史页面
  closeHistoryPage();
  // 打开分析页面
  $('danmu-analysis-modal').style.display = 'flex';
  // 渲染分析数据
  renderAnalysisData();
}}

// 关闭分析页面
function closeAnalysisPage() {{
  $('danmu-analysis-modal').style.display = 'none';
}}

// 切换分析时间段
function switchAnalysisPeriod(el) {{
  // 更新选中状态
  document.querySelectorAll('.danmu-time-tab').forEach(function(tab) {{
    tab.classList.remove('active');
  }});
  el.classList.add('active');
  
  // 更新当前时间段
  currentAnalysisPeriod = parseInt(el.dataset.period);
  
  // 重新渲染
  renderAnalysisData();
}}

// 渲染分析数据
function renderAnalysisData() {{
  // 筛选数据
  var filtered = filterHistoryByPeriod(currentAnalysisPeriod);
  
  // 更新概览
  var periodText = getPeriodText(currentAnalysisPeriod);
  var continueCount = filtered.filter(function(r) {{ return r.progress > 0 && r.progress < 100; }}).length;
  var finishedCount = filtered.filter(function(r) {{ return r.progress >= 100; }}).length;
  var types = new Set(filtered.map(function(r) {{ return r.source; }}));
  
  document.getElementById('danmu-overview-desc').textContent = 
    periodText + '有 ' + filtered.length + ' 部作品的最近观看记录，' + 
    (continueCount > 0 ? continueCount + ' 部可继续播放' : '暂无可继续播放');
  
  // 更新统计卡片
  document.getElementById('danmu-stat-total').textContent = filtered.length;
  document.getElementById('danmu-stat-continue').textContent = continueCount;
  document.getElementById('danmu-stat-finished').textContent = finishedCount;
  document.getElementById('danmu-stat-types').textContent = types.size;
  
  // 渲染趋势图
  renderTrendChart(filtered);
}}

// 按时间段筛选
function filterHistoryByPeriod(period) {{
  if (period === 'all' || period === 0) return watchHistory;
  
  var now = Date.now();
  var cutoff = now - period * 24 * 60 * 60 * 1000;
  
  return watchHistory.filter(function(r) {{ return r.time >= cutoff; }});
}}

// 获取时间段文字
function getPeriodText(period) {{
  if (period === 7) return '近 7 天';
  if (period === 30) return '近 30 天';
  if (period === 365) return '近 12 个月';
  return '全部';
}}

// 渲染趋势图（简单的柱状图）
function renderTrendChart(data) {{
  var container = document.getElementById('danmu-trend-chart');
  if (!container) return;
  
  if (data.length === 0) {{
    container.innerHTML = '<div style="text-align:center;padding:40px;opacity:0.5">暂无数据</div>';
    return;
  }}
  
  // 按日期分组
  var dateMap = {{}};
  data.forEach(function(r) {{
    var date = new Date(r.time);
    var key = (date.getMonth() + 1) + '/' + date.getDate();
    if (!dateMap[key]) dateMap[key] = 0;
    dateMap[key]++;
  }});
  
  // 转换为数组并排序
  var dates = Object.keys(dateMap).sort(function(a, b) {{
    var da = a.split('/');
    var db = b.split('/');
    return (parseInt(da[0]) * 31 + parseInt(da[1])) - (parseInt(db[0]) * 31 + parseInt(db[1]));
  }});
  
  var maxCount = Math.max.apply(null, dates.map(function(d) {{ return dateMap[d]; }}));
  
  // 生成柱状图HTML
  var chartHtml = '<div style="display:flex;align-items:flex-end;justify-content:space-around;height:160px;padding:0 10px;border-bottom:1px solid rgba(255,255,255,0.1);">';
  
  dates.forEach(function(date) {{
    var count = dateMap[date];
    var height = (count / maxCount) * 140;
    chartHtml += '<div style="display:flex;flex-direction:column;align-items:center;gap:4px;flex:1;">' +
      '<div style="width:20px;height:' + height + 'px;background:linear-gradient(180deg,#4a9eff,#2a7adf);border-radius:4px 4px 0 0;cursor:pointer;" title="' + date + ': ' + count + '部"></div>' +
      '<span style="font-size:10px;color:rgba(255,255,255,0.5);">' + date + '</span>' +
    '</div>';
  }});
  
  chartHtml += '</div>';
  
  // Y轴刻度
  chartHtml = '<div style="position:absolute;left:0;top:0;bottom:20px;display:flex;flex-direction:column;justify-content:space-between;font-size:10px;color:rgba(255,255,255,0.3);padding:0 4px;">' +
    '<span>' + maxCount + '</span>' +
    '<span>' + Math.floor(maxCount / 2) + '</span>' +
    '<span>0</span>' +
  '</div>' + chartHtml;
  
  container.innerHTML = chartHtml;
}}

// 显示视频筛选
function showVideoFilter() {{
  $('danmu-filter-page').style.display = 'flex';
  initFilterTags();
}}

// 初始化筛选标签点击事件
function initFilterTags() {{
  const filterPage = document.getElementById('danmu-filter-page');
  if (!filterPage) return;
  
  filterPage.querySelectorAll('.danmu-filter-row').forEach(row => {{
    const tags = row.querySelectorAll('.danmu-filter-tag');
    tags.forEach(tag => {{
      tag.addEventListener('click', () => {{
        tags.forEach(t => t.classList.remove('active'));
        tag.classList.add('active');
      }});
    }});
  }});
}}

// 关闭视频筛选
function closeVideoFilter() {{
  $('danmu-filter-page').style.display = 'none';
}}

// 根据筛选条件搜索
function searchByFilter() {{
  // 获取选中的筛选条件
  var filterPage = document.getElementById('danmu-filter-page');
  if (!filterPage) return;
  
  var keywordParts = [];
  
  // 获取类型
  var typeRow = filterPage.querySelector('.danmu-filter-row:nth-child(1)');
  if (typeRow) {{
    var activeTag = typeRow.querySelector('.danmu-filter-tag.active');
    if (activeTag && activeTag.textContent !== '全部') {{
      keywordParts.push(activeTag.textContent);
    }}
  }}
  
  // 获取题材
  var genreRow = filterPage.querySelector('.danmu-filter-row:nth-child(2)');
  if (genreRow) {{
    var activeTag = genreRow.querySelector('.danmu-filter-tag.active');
    if (activeTag && activeTag.textContent !== '全部') {{
      keywordParts.push(activeTag.textContent);
    }}
  }}
  
  // 获取地区
  var areaRow = filterPage.querySelector('.danmu-filter-row:nth-child(3)');
  if (areaRow) {{
    var activeTag = areaRow.querySelector('.danmu-filter-tag.active');
    if (activeTag && activeTag.textContent !== '全部') {{
      keywordParts.push(activeTag.textContent);
    }}
  }}
  
  // 获取年份
  var yearRow = filterPage.querySelector('.danmu-filter-row:nth-child(4)');
  if (yearRow) {{
    var activeTag = yearRow.querySelector('.danmu-filter-tag.active');
    if (activeTag && activeTag.textContent !== '全部') {{
      keywordParts.push(activeTag.textContent);
    }}
  }}
  
  // 组合成搜索关键词
  var keyword = keywordParts.join(' ');
  if (!keyword) keyword = '热门电影';
  
  // 关闭筛选页面
  closeVideoFilter();
  
  // 搜索
  searchOnlineVideo(keyword);
}}

// 关闭视频播放器
function closeVideoPlayer() {{
  $('danmu-player-modal').style.display = 'none';
  var vid = $('ov-player');
  vid.pause();
  vid.src = '';
}}

// 打开全屏播放
function openFullscreenPlayer() {{
  $('danmu-player-modal').style.display = 'none';
  $('danmu-fullscreen-player').style.display = 'flex';
  var vid = $('ov-fullscreen-player');
  vid.src = $('ov-player').src;
  vid.load();
  vid.play();
}}

// 关闭全屏播放
function closeFullscreenPlayer() {{
  $('danmu-fullscreen-player').style.display = 'none';
  var vid = $('ov-fullscreen-player');
  vid.pause();
  vid.src = '';
  $('danmu-player-modal').style.display = 'flex';
}}

// 切换播放/暂停
function togglePlayPause() {{
  var vid = $('ov-fullscreen-player');
  if(vid.paused) {{
    vid.play();
  }} else {{
    vid.pause();
  }}
}}

// 显示选集菜单
function showEpisodeMenu() {{
  hideAllPopupMenus();
  $('danmu-episode-menu').style.display = 'block';
}}

// 显示播放倍速菜单
function showSpeedMenu() {{
  hideAllPopupMenus();
  $('danmu-speed-menu').style.display = 'block';
}}

// 显示拉伸模式菜单
function showStretchMenu() {{
  hideAllPopupMenus();
  $('danmu-stretch-menu').style.display = 'block';
}}

// 显示发送弹幕面板
function showDanmuPanel() {{
  hideAllPopupMenus();
  $('danmu-danmu-panel').style.display = 'block';
}}

// 切换全屏
function toggleFullscreen() {{
  var box = document.getElementById('danmu-player-modal') || document.documentElement;
  try {{
    if (document.fullscreenElement || document.webkitFullscreenElement) {{
      (document.exitFullscreen || document.webkitExitFullscreen).call(document);
      return;
    }}
    if (box.requestFullscreen) {{ box.requestFullscreen(); return; }}
    if (box.webkitRequestFullscreen) {{ box.webkitRequestFullscreen(); return; }}
  }} catch (e) {{}}
  // 设备 / WebView 不支持系统全屏时，改用整页放大（样式放大），保证按钮一定有点得动的效果
  if (typeof fxlToggleVideoZoom === 'function') fxlToggleVideoZoom();
}}

// 隐藏所有弹出菜单
function hideAllPopupMenus() {{
  var menus = document.querySelectorAll('.danmu-popup-menu, .danmu-popup-panel');
  for(var i=0; i<menus.length; i++) {{
    menus[i].style.display = 'none';
  }}
}}

// 点击其他地方关闭弹出菜单
document.addEventListener('click', function(e) {{
  if(!e.target.closest('.danmu-popup-menu') && !e.target.closest('.danmu-popup-panel') && !e.target.closest('.danmu-control-btn')) {{
    hideAllPopupMenus();
  }}
}});

// AI推荐视频
function aiRecommendVideos() {{
  $('video-search-input').value = 'AI推荐';
  searchOnlineVideo();
}}

// 加载视频URL
function loadVideoUrl() {{
  var url = $('vurl').value.trim();
  if(!url) return;
  
  var vid = $('vid');
  vid.src = url;
  vid.play();
  $('video-title').textContent = 'URL播放';
  $('video-desc').textContent = url;
}}

// 页面加载完成后初始化视频分类
document.addEventListener('DOMContentLoaded', function() {{
  setTimeout(initVideoCategories, 500);
  setTimeout(initVideoSourceSettings, 800);
  
  // 自动扫描各个区块的资源（增量加载，避免一次性打太多请求）
  setTimeout(function() {{
    autoScanRecommendCards();
    autoScanYearBanner();
    renderHomeContinueStrip();
    // 先扫顶部两个核心区块，其余滚到才扫
    autoScanSection('热门电影', 'danmu-hot-grid');
    autoScanSection('最新电影', 'new-hot-grid');
    registerLazyScan('豆瓣高分电影', 'douban-hot-grid');
    registerLazyScan('华语电影', 'china-hot-grid');
    registerLazyScan('欧美电影', 'western-hot-grid');
    
    // 预加载各个标签页的资源，缓存起来，切换时直接显示
    preloadCategoryResources();
  }}, 1000);
  
  // 预加载各个标签页的资源
  function preloadCategoryResources() {{
    var categories = {{
      'tv': '电视剧',
      'movie': '电影',
      'variety': '综艺',
      'anime': '动漫',
      'documentary': '纪录片'
    }};
    
    Object.keys(categories).forEach(function(cat) {{
      var keyword = categories[cat];
      fetch('/api/search_video?keyword=' + encodeURIComponent(keyword) + '&page=1&limit=20')
        .then(function(r) {{ return r.json(); }})
        .then(function(d) {{
          if (d && d.videos) {{
            categoryCache[cat] = d.videos;
            console.log('预加载完成:', cat, d.videos.length + '条');
          }}
        }})
        .catch(function(e) {{
          console.warn('预加载失败:', cat, e);
        }});
    }});
  }}
  
  // 添加滚动事件监听，实现懒加载
  window.addEventListener('scroll', function() {{
    // 检查是否在在线影视页面
    var videoPage = document.getElementById('p-online-video');
    if (!videoPage || videoPage.style.display === 'none') return;
    
    // 检查是否滚动到底部附近（距离底部 200px）
    var scrollTop = window.pageYOffset || document.documentElement.scrollTop;
    var windowHeight = window.innerHeight;
    var documentHeight = document.documentElement.scrollHeight;
    
    // 检查懒加载区块（豆瓣/华语/欧美）
    checkLazyScans();
    
    if (scrollTop + windowHeight >= documentHeight - 200) {{
      // 滚动到底部了，加载更多
      if (currentSearchKeyword && onlineVideos.length < totalVideos) {{
        loadMoreVideos();
      }}
    }}
  }});
}});
function playOnlineSong(i) {{
  var s = onlineSongs[i];
  
  // 自动收藏播放过的在线歌曲
  try {{ addOnlineToFav(i); }} catch(e) {{}}
  
  // 记录到播放历史，用于AI推荐
  try {{ savePlayHistory(s); }} catch(e) {{}}
  
  // 检查是否已经添加过
  var idx = ML.indexOf(s.url);
  if(idx !== -1) {{
    currentPlaylistTab = 'online';
    pm(idx);
    return;
  }}
  // 添加到列表末尾
  ML.push(s.url);
  TL.push(s.name + ' - ' + s.artist);
  $('all-count').textContent = ML.length;
  // 设置当前播放列表为在线模式
  currentPlaylistTab = 'online';
  currentOnlineIndex = i;
  // 切换到在线播放列表
  currentPlaylistTab = 'online';
  // 播放
  pm(ML.length - 1);
  // 更新高亮
  updateOnlineSongHighlight();
  // 更新封面
  if(s.pic) {{
    $('cover').style.backgroundImage = 'url(' + s.pic + ')';
    $('cover').style.backgroundSize = 'cover';
    $('cover').innerHTML = '';
  }}

  // 更新在线音乐页面的高亮和滚动
  setTimeout(function() {{
    var list = $('online-songs-list');
    if(list) {{
      var items = list.querySelectorAll('.online-song-item');
      for(var j = 0; j < items.length; j++) {{
        items[j].classList.remove('active');
      }}
      var currentItem = $('online-song-' + i);
      if(currentItem) {{
        currentItem.classList.add('active');
        currentItem.scrollIntoView({{ behavior: 'smooth', block: 'nearest' }});
      }}
    }}
  }}, 100);
}}

function addOnlineToFav(i) {{
  var s = onlineSongs[i];
  var idx = ML.indexOf(s.url);
  if(idx === -1) {{
    // 先添加到列表
    ML.push(s.url);
    TL.push(s.name + ' - ' + s.artist);
    $('all-count').textContent = ML.length;
    idx = ML.length - 1;
  }}
  if(!S.fav.includes(idx)) {{
    S.fav.push(idx);
    sv('fav', S.fav);
    uf();
  }}
}}

// 播放器同步

function seekOnlineProgress(e){{
  var bar=$('online-pbar');
  var audio=$('audio');
  if(!bar||!audio||isNaN(audio.duration))return;
  var rect=bar.getBoundingClientRect();
  var pct=(e.clientX-rect.left)/rect.width;
  if(pct<0)pct=0;if(pct>1)pct=1;
  audio.currentTime=audio.duration*pct;
}}

// ========== 播放页播放器同步 ==========
var playSyncTimer = null;
function startPlayPageSync() {{
  if(playSyncTimer) return;
  playSyncTimer = setInterval(function() {{
    if(!$('p-play') || $('p-play').style.display === 'none') return;
    var audio = $('audio');
    if(!audio) return;
    var picon = $('play-picon');
    if(picon) picon.className = audio.paused ? 'fa-solid fa-play' : 'fa-solid fa-pause';
    var ctime = $('play-curtime');
    var ttime = $('play-tottime');
    if(ctime && ttime && !isNaN(audio.duration)) {{
      ctime.textContent = ft(audio.currentTime);
      ttime.textContent = ft(audio.duration);
    }}
    var pfill = $('play-pfill');
    var pthumb = $('play-pthumb');
    if(pfill && pthumb && !isNaN(audio.duration) && audio.duration > 0) {{
      var pct = audio.currentTime / audio.duration * 100;
      pfill.style.width = pct + '%';
      pthumb.style.left = pct + '%';
    }}
    var cover = $('play-cover');
    var mainCover = $('cover');
    if(cover && mainCover) {{
      cover.style.backgroundImage = mainCover.style.backgroundImage;
      cover.style.backgroundSize = mainCover.style.backgroundSize || 'cover';
      if(mainCover.style.backgroundImage && mainCover.style.backgroundImage !== 'none') {{
        cover.innerHTML = '';
      }} else {{
        cover.innerHTML = '<i class="fa-solid fa-music"></i>';
      }}
    }}
    var mtitle = $('play-title');
    var martist = $('play-artist');
    if(mtitle && martist && TL[S.ci]) {{
      var t = TL[S.ci];
      var parts = t.split(' - ');
      if(parts.length >= 2) {{
        mtitle.textContent = parts[0];
        martist.textContent = parts[1];
      }} else {{
        mtitle.textContent = t;
        martist.textContent = '';
      }}
    }}
    var ltext = $('play-ltext');
    if(ltext) {{
      var lyric = getCurLyric();
      ltext.textContent = lyric || '—— 歌词加载中 ——';
    }}
  }}, 500);
}}

function startOnlinePlayerSync() {{
  if(onlineSyncTimer) return;
  onlineSyncTimer = setInterval(function() {{
    if(!$('p-online') || $('p-online').style.display === 'none') return;
    var audio = $('audio');
    if(!audio) return;
    var picon = $('online-picon');
    if(picon) picon.className = audio.paused ? 'fa-solid fa-play' : 'fa-solid fa-pause';
    var ctime = $('online-ctime');
    var ttime = $('online-ttime');
    if(ctime && ttime && !isNaN(audio.duration)) {{
      ctime.textContent = ft(audio.currentTime);
      ttime.textContent = ft(audio.duration);
    }}
    var pfill = $('online-pfill');
    var pthumb = $('online-pthumb');
    if(pfill && pthumb && !isNaN(audio.duration) && audio.duration > 0) {{
      var pct = audio.currentTime / audio.duration * 100;
      pfill.style.width = pct + '%';
      pthumb.style.left = pct + '%';
    }}
    var cover = $('online-cover');
    var mainCover = $('cover');
    if(cover && mainCover) {{
      cover.style.backgroundImage = mainCover.style.backgroundImage;
      cover.style.backgroundSize = mainCover.style.backgroundSize || 'cover';
      if(mainCover.style.backgroundImage && mainCover.style.backgroundImage !== 'none') {{
        cover.innerHTML = '';
      }} else {{
        cover.innerHTML = '<i class="fa-solid fa-music"></i>';
      }}
    }}
    var mtitle = $('online-mtitle');
    var martist = $('online-martist');
    if(mtitle && TL[S.ci]) {{
      var t = TL[S.ci];
      var parts = t.split(' - ');
      if(parts.length >= 2) {{
        mtitle.textContent = parts[0];
        martist.textContent = parts[1];
      }} else {{
        mtitle.textContent = t;
        martist.textContent = '';
      }}
    }}
    var ltext = $('online-ltext');
    if(ltext) {{
      var lyric = getCurLyric();
      ltext.textContent = lyric || '—— 歌词加载中 ——';
    }}
    var favi = $('online-favi');
    if(favi) {{
      favi.className = S.fav.includes(S.ci) ? 'fa-solid fa-heart' : 'fa-regular fa-heart';
    }}
    var volSlider = $('online-vol');
    if(volSlider && !volSlider.matches(':active')) {{
      volSlider.value = Math.round((S.vol || 0.8) * 100);
    }}
  }}, 500);
}}

// 在线音乐页面进度条拖动
(function(){{
  var pbar=$('online-pbar');
  if(!pbar)return;
  var dragging=false;
  pbar.addEventListener('mousedown',function(e){{
    dragging=true;
    updateOnlineProgress(e);
  }});
  document.addEventListener('mousemove',function(e){{
    if(dragging)updateOnlineProgress(e);
  }});
  document.addEventListener('mouseup',function(e){{
    if(dragging){{
      dragging=false;
      var a=$('audio');
      if(a.duration){{
        var rect=pbar.getBoundingClientRect();
        var pct=(e.clientX-rect.left)/rect.width;
        pct=Math.max(0,Math.min(1,pct));
        a.currentTime=pct*a.duration;
      }}
    }}
  }});
  function updateOnlineProgress(e){{
    var rect=pbar.getBoundingClientRect();
    var pct=(e.clientX-rect.left)/rect.width;
    pct=Math.max(0,Math.min(1,pct));
    $('online-pfill').style.width=pct*100+'%';
    $('online-pthumb').style.left=pct*100+'%';
  }}
}})();

// ========== 在线专辑功能 ==========

function loadOnlineAlbums() {{
  try {{
    var saved = localStorage.getItem('onlineAlbums');
    if(saved) onlineAlbums = JSON.parse(saved);
  }} catch(e) {{ console.error('加载在线专辑失败:', e); onlineAlbums = []; }}
  renderOnlineAlbums();
}}

function saveOnlineAlbums() {{
  try {{ localStorage.setItem('onlineAlbums', JSON.stringify(onlineAlbums)); }}
  catch(e) {{ console.error('保存在线专辑失败:', e); }}
}}

function createOnlineAlbum() {{
  var name = prompt('请输入专辑名称：');
  if(!name || !name.trim()) return;
  name = name.trim();
  if(onlineAlbums.some(function(a) {{ return a.name === name; }})) {{ alert('该专辑名称已存在！'); return; }}
  onlineAlbums.push({{ id: Date.now(), name: name, songs: [] }});
  saveOnlineAlbums();
  renderOnlineAlbums();
}}

function deleteOnlineAlbum(index) {{
  if(!confirm('确定要删除专辑「' + onlineAlbums[index].name + '」吗？')) return;
  onlineAlbums.splice(index, 1);
  if(currentOnlineAlbum === index) {{
    currentOnlineAlbum = -1;
    updateOnlineSongsList2();
  }} else if(currentOnlineAlbum > index) {{
    currentOnlineAlbum--;
  }}
  saveOnlineAlbums();
  renderOnlineAlbums();
}}

function renderOnlineAlbums() {{
  var container = $('online-album-list');
  var countEl = $('online-album-count');
  if(countEl) countEl.textContent = onlineAlbums.length;
  if(!container) return;
  if(onlineAlbums.length === 0) {{
    container.innerHTML = '<div style="text-align:center;padding:20px;opacity:.5;font-size:12px">暂无专辑</div>';
    return;
  }}
  var html = '';
  for(var i = 0; i < onlineAlbums.length; i++) {{
    var a = onlineAlbums[i];
    var active = currentOnlineAlbum === i ? 'active' : '';
    html += '<div class="playlist-item ' + active + '" onclick="showOnlineAlbum(' + i + ')">';
    html += '<i class="fa-solid fa-compact-disc"></i>';
    html += '<span class="playlist-name">' + a.name + '</span>';
    html += '<span class="playlist-count">' + a.songs.length + '</span>';
    html += '<button class="playlist-del-btn" onclick="event.stopPropagation();deleteOnlineAlbum(' + i + ')"><i class="fa-solid fa-times"></i></button>';
    html += '</div>';
  }}
  container.innerHTML = html;
}}

function showOnlineAlbum(index) {{
  currentOnlineAlbum = index;
  renderOnlineAlbums();
  var album = onlineAlbums[index];
  $('online-songs-title').textContent = album.name;
  $('online-songs-count').textContent = album.songs.length;
  var container = $('online-songs-list');
  if(album.songs.length === 0) {{
    container.innerHTML = '<div style="text-align:center;padding:40px;opacity:.5"><i class="fa-solid fa-compact-disc" style="font-size:48px;margin-bottom:12px;display:block"></i><p>专辑里还没有歌曲</p><p style="font-size:12px;margin-top:8px">搜索歌曲后点击「+」添加</p></div>';
    return;
  }}
  var html = '';
  for(var i = 0; i < album.songs.length; i++) {{
    var s = album.songs[i];
    html += '<div class="song-item" onclick="playOnlineAlbumSong(' + index + ',' + i + ')">';
    html += '<div class="song-info">';
    html += '<span class="song-idx">' + (i+1) + '</span>';
    html += '<span class="song-title">' + s.name + ' - ' + s.artist + '</span>';
    html += '</div>';
    html += '<button class="song-fav" onclick="event.stopPropagation();removeSongFromOnlineAlbum(' + index + ',' + i + ')"><i class="fa-solid fa-minus"></i></button>';
    html += '</div>';
  }}
  container.innerHTML = html;
}}

function playOnlineAlbumSong(albumIndex, songIndex) {{
  var s = onlineAlbums[albumIndex].songs[songIndex];
  var idx = ML.indexOf(s.url);
  if(idx !== -1) {{ pm(idx); return; }}
  ML.push(s.url);
  TL.push(s.name + ' - ' + s.artist);
  $('all-count').textContent = ML.length;
  pm(ML.length - 1);
  if(s.pic) {{
    $('cover').style.backgroundImage = 'url(' + s.pic + ')';
    $('cover').style.backgroundSize = 'cover';
    $('cover').innerHTML = '';
  }}
}}

function removeSongFromOnlineAlbum(albumIndex, songIndex) {{
  onlineAlbums[albumIndex].songs.splice(songIndex, 1);
  saveOnlineAlbums();
  renderOnlineAlbums();
  showOnlineAlbum(albumIndex);
}}

function addSongToOnlineAlbum(songIndex) {{
  if(onlineAlbums.length === 0) {{
    if(confirm('还没有专辑，是否创建一个新专辑？')) {{ createOnlineAlbum(); }}
    return;
  }}
  var list = '';
  for(var i = 0; i < onlineAlbums.length; i++) {{
    list += (i+1) + '. ' + onlineAlbums[i].name + '\\n';
  }}
  var input = prompt('请输入要添加到的专辑序号：\\n\\n' + list + '\\n（输入数字，或输入新专辑名来创建）');
  if(!input || !input.trim()) return;
  input = input.trim();
  var albumIndex = -1;
  if(/^\d+$/.test(input)) {{
    var num = parseInt(input) - 1;
    if(num >= 0 && num < onlineAlbums.length) albumIndex = num;
  }}
  if(albumIndex === -1) {{
    albumIndex = onlineAlbums.findIndex(function(a) {{ return a.name === input; }});
  }}
  if(albumIndex === -1) {{
    if(confirm('专辑「' + input + '」不存在，是否创建？')) {{
      onlineAlbums.push({{ id: Date.now(), name: input, songs: [] }});
      albumIndex = onlineAlbums.length - 1;
      saveOnlineAlbums();
      renderOnlineAlbums();
    }} else return;
  }}
  var s = onlineSongs[songIndex];
  if(onlineAlbums[albumIndex].songs.some(function(song) {{ return song.url === s.url; }})) {{
    alert('该歌曲已在专辑中！');
    return;
  }}
  onlineAlbums[albumIndex].songs.push({{
    name: s.name, artist: s.artist, url: s.url, pic: s.pic || '', duration: s.duration || ''
  }});
  saveOnlineAlbums();
  renderOnlineAlbums();
  alert('已添加到「' + onlineAlbums[albumIndex].name + '」！');
}}

// 初始化
window.addEventListener('load', function() {{
  startOnlinePlayerSync();
  loadOnlineAlbums();
  renderRecommendedAlbums();
  startMiniPlayerSync();
  loadSearchHistory();

}});

</script>
<div class="online-mini-player">
    <div class="mini-player-progress">
      <div class="mini-player-progress-fill" id="mini-pfill" style="width:0%"></div>
    </div>
    <div class="mini-player-content">
      <div class="mini-cover" id="mini-cover">
        <i class="fa-solid fa-music" style="font-size:1rem;opacity:.5"></i>
      </div>
      <div class="mini-info">
        <div class="mini-title" id="mini-title">未播放音乐</div>
        <div class="mini-artist" id="mini-artist">点击歌曲开始播放</div>
      </div>
      <div class="mini-controls">
        <button class="mini-btn" onclick="pp()" title="上一首">
          <i class="fa-solid fa-backward-step"></i>
        </button>
        <button class="mini-btn mini-play-btn" id="mini-play-btn" onclick="tp()" title="播放/暂停">
          <i class="fa-solid fa-play" id="mini-picon"></i>
        </button>
        <button class="mini-btn" onclick="pn()" title="下一首">
          <i class="fa-solid fa-forward-step"></i>
        </button>
      </div>
    </div>
  </div>

<script>
// 设置页面拖拽滚动功能
(function() {{
  function initDragScroll() {{
    var container = document.querySelector('#p-settings > div:first-of-type');
    if (!container) return;
    
    var isDragging = false;
    var startY = 0;
    var startScrollTop = 0;
    
    // 鼠标事件
    container.addEventListener('mousedown', function(e) {{
      // 点击输入框、按钮等可交互元素时不触发拖拽
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'BUTTON' || 
          e.target.closest('button') || e.target.closest('input')) {{
        return;
      }}
      isDragging = true;
      startY = e.pageY;
      startScrollTop = container.scrollTop;
      container.style.cursor = 'grabbing';
      e.preventDefault();
    }});
    
    document.addEventListener('mousemove', function(e) {{
      if (!isDragging) return;
      var dy = e.pageY - startY;
      container.scrollTop = startScrollTop - dy;
      e.preventDefault();
    }});
    
    document.addEventListener('mouseup', function() {{
      if (isDragging) {{
        isDragging = false;
        container.style.cursor = 'grab';
      }}
    }});
    
    document.addEventListener('mouseleave', function() {{
      if (isDragging) {{
        isDragging = false;
        container.style.cursor = 'grab';
      }}
    }});
    
    // 触摸事件
    container.addEventListener('touchstart', function(e) {{
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'BUTTON' ||
          e.target.closest('button') || e.target.closest('input')) {{
        return;
      }}
      isDragging = true;
      startY = e.touches[0].pageY;
      startScrollTop = container.scrollTop;
    }}, {{ passive: true }});
    
    container.addEventListener('touchmove', function(e) {{
      if (!isDragging) return;
      var dy = e.touches[0].pageY - startY;
      container.scrollTop = startScrollTop - dy;
    }}, {{ passive: true }});
    
    container.addEventListener('touchend', function() {{
      isDragging = false;
    }});
  }}
  
  // 页面加载后初始化
  if (document.readyState === 'loading') {{
    document.addEventListener('DOMContentLoaded', initDragScroll);
  }} else {{
    initDragScroll();
  }}
}})();

</body></html>'''
    
    # ========== 注入 Web 终端功能 ==========
    terminal_css = '''
<style>
.harness-tabs{display:flex;gap:4px;padding:10px 16px;border-bottom:1px solid var(--border);background:rgba(0,0,0,0.1)}
.harness-tab{background:transparent;border:1px solid transparent;border-radius:8px;padding:8px 16px;color:var(--text);opacity:.7;cursor:pointer;font-size:13px;transition:all .2s}
.harness-tab:hover{opacity:1;background:rgba(255,255,255,.05)}
.harness-tab.active{background:rgba(199,146,234,.2);border-color:var(--accent);color:var(--accent);opacity:1}
.harness-tab-content{display:none;flex-direction:column;flex:1;overflow:hidden}
.harness-tab-content.active{display:flex}
.terminal-container{flex:1;display:flex;flex-direction:column;background:#0d1117;border-radius:0;overflow:hidden}
.terminal-header{padding:8px 14px;background:#161b22;border-bottom:1px solid #30363d;display:flex;align-items:center;gap:10px}
.terminal-header .dot{width:12px;height:12px;border-radius:50%}
.terminal-body{flex:1;overflow-y:auto;padding:12px;font-family:Consolas,Monaco,"Courier New",monospace;font-size:13px;line-height:1.5;color:#c9d1d9;white-space:pre-wrap;word-break:break-all}
.terminal-input-line{display:flex;align-items:center;padding:8px 12px;background:#161b22;border-top:1px solid #30363d}
.terminal-prompt{color:#58a6ff;font-weight:bold;margin-right:8px;white-space:nowrap}
.terminal-input{flex:1;background:transparent;border:none;outline:none;color:#c9d1d9;font-family:Consolas,Monaco,monospace;font-size:13px}
.terminal-log-info{color:#8b949e}
.terminal-log-error{color:#f85149}
.terminal-log-success{color:#3fb950}
.terminal-log-warning{color:#d29922}
.terminal-quick-cmds{display:flex;flex-wrap:wrap;gap:6px;padding:8px 12px;background:#161b22;border-bottom:1px solid #30363d}
.terminal-quick-cmd{background:#21262d;border:1px solid #30363d;border-radius:6px;padding:4px 10px;font-size:11px;color:#c9d1d9;cursor:pointer;transition:all .2s}
.terminal-quick-cmd:hover{background:#30363d;border-color:#58a6ff;color:#58a6ff}
</style>
'''
    
    terminal_js = '''
<script>
// ========== 枫溪铃 Web 终端 ==========
var _terminalCwd = '';
var _terminalHistory = [];
var _historyIdx = -1;

function initHarnessTerminal() {
  if(window._dshInited) return;
  window._dshInited = true;
  // Render agent sidebar
  renderDshSidebar();
  // Initialize terminal（Harness 外壳已移除：没有终端容器就不再初始化）
  if(document.getElementById('terminalBody')) initTerminal2();
}

function renderDshSidebar() {
  var container = document.getElementById('dshSidebarAgents');
  if(!container || typeof HARNESS_AGENTS === 'undefined') return;
  var html = '';
  Object.keys(HARNESS_AGENTS).forEach(function(id) {
    var a = HARNESS_AGENTS[id];
    var active = (id === (window._dshSidebarAgent || 'default')) ? 'background:rgba(103,158,254,0.1);border-color:rgba(103,158,254,0.3);' : 'background:transparent;border-color:transparent;';
    html += '<div onclick="selectDshSidebarAgent(\\''+id+'\\')" style="padding:8px 10px;cursor:pointer;border-radius:6px;margin-bottom:2px;display:flex;align-items:center;gap:8px;border:1px solid transparent;'+active+'">' +
      '<span style="font-size:16px">'+a.icon+'</span>' +
      '<div style="min-width:0"><div style="font-size:12px;color:#e4e4e7;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">'+a.name+'</div>' +
      '<div style="font-size:10px;opacity:.4;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">'+a.desc+'</div></div></div>';
  });
  container.innerHTML = html;
}

function selectDshSidebarAgent(id) {
  window._dshSidebarAgent = id;
  if(typeof HARNESS_AGENTS !== 'undefined') {
    var a = HARNESS_AGENTS[id];
    if(a) {
      var title = document.getElementById('dshChatTitle');
      if(title) title.textContent = a.icon + ' ' + a.name;
    }
  }
  renderDshSidebar();
}

function dshSwitchView(view) {
  // Hide all views
  ['chat','overview','source','terminal'].forEach(function(v) {
    var el = document.getElementById('dshView-' + v);
    if(el) el.style.display = (v === view) ? 'flex' : 'none';
  });
  // Update nav active state
  ['overview','source','terminal'].forEach(function(v) {
    var nav = document.getElementById('dshNav-' + v);
    if(nav) {
      if(v === view) {
        nav.style.background = 'rgba(103,158,254,0.1)';
        nav.style.color = '#679efe';
      } else {
        nav.style.background = 'transparent';
        nav.style.color = '#a1a1aa';
      }
    }
  });
  // Lazy load source tree
  if(view === 'source' && !window._dshSrcLoaded) {
    window._dshSrcLoaded = true;
    loadDshDir2('');
  }
  if(view === 'terminal') {
    setTimeout(function(){ var inp = document.getElementById('terminalInput'); if(inp) inp.focus(); }, 100);
  }
}

function dshNewChat() {
  dshClearChat();
  dshSwitchView('chat');
}

function dshClearChat() {
  var area = document.getElementById('dshChatMessages');
  if(area) {
    area.innerHTML = '<div style="display:flex;gap:10px;max-width:85%"><div style="width:28px;height:28px;border-radius:6px;background:rgba(103,158,254,0.15);display:flex;align-items:center;justify-content:center;font-size:14px;flex-shrink:0">🤖</div><div style="background:#2c2c2e;padding:12px 16px;border-radius:12px;font-size:14px;line-height:1.6;color:#e4e4e7">对话已清空</div></div>';
  }
  window._dshChatHist = [];
}

function dshSendMsg() {
  var inp = document.getElementById('dshChatInput');
  if(!inp) return;
  var msg = inp.value.trim();
  if(!msg) return;
  inp.value = '';
  var area = document.getElementById('dshChatMessages');
  // Add user message
  area.innerHTML += '<div style="display:flex;gap:10px;max-width:85%;align-self:flex-end;flex-direction:row-reverse"><div style="width:28px;height:28px;border-radius:6px;background:#679efe;display:flex;align-items:center;justify-content:center;font-size:14px;flex-shrink:0">👤</div><div style="background:#679efe;padding:12px 16px;border-radius:12px;font-size:14px;line-height:1.6;color:#fff">' + msg.replace(/</g,'&lt;') + '</div></div>';
  area.scrollTop = area.scrollHeight;
  // 获取API Key（回退到顶部设置页的DeepSeek Key）
  var apiKey = '';
  var apiUrl = 'https://api.deepseek.com/v1/chat/completions';
  var model = 'deepseek-chat';
  if(typeof AGI!=='undefined' && AGI.settings){
    if(AGI.settings.apiKey) apiKey = AGI.settings.apiKey;
    if(AGI.settings.apiUrl) apiUrl = AGI.settings.apiUrl;
    if(AGI.settings.model) model = AGI.settings.model;
  }
  // 优先用设置页选择的模型
  if(typeof S!=='undefined' && S.keys && S.keys.model) model = S.keys.model;
  if(!apiKey && typeof S!=='undefined' && S.keys && S.keys.deepseek){
    apiKey = S.keys.deepseek;
  }
  if(!apiKey){
    area.innerHTML += '<div style="display:flex;gap:10px;max-width:85%"><div style="width:28px;height:28px;border-radius:6px;background:rgba(239,68,68,0.15);display:flex;align-items:center;justify-content:center;font-size:14px;flex-shrink:0">❌</div><div style="background:#2c2c2e;padding:12px 16px;border-radius:12px;font-size:14px;color:#ef4444">请先在顶部「设置」页配置 DeepSeek API Key</div></div>';
    area.scrollTop = area.scrollHeight;
    return;
  }
  // Add loading
  var loadingId = 'dsh-loading-' + Date.now();
  area.innerHTML += '<div id="' + loadingId + '" style="display:flex;gap:10px;max-width:85%"><div style="width:28px;height:28px;border-radius:6px;background:rgba(103,158,254,0.15);display:flex;align-items:center;justify-content:center;font-size:14px;flex-shrink:0">🤖</div><div style="background:#2c2c2e;padding:12px 16px;border-radius:12px;font-size:14px;color:#a1a1aa"><span class="fa-solid fa-circle-notch fa-spin"></span> 思考中...</div></div>';
  area.scrollTop = area.scrollHeight;
  // 构建消息（包含Agent系统提示词）
  var agent = window._dshSidebarAgent || 'default';
  var agentSystems = {
    'default': '你是一个通用AI助手，可以帮用户处理各种任务。',
    'coder': '你是一个专业的代码专家，擅长编写、调试和优化代码。回答时请提供清晰的代码和解释。',
    'writer': '你是一个专业的写作助手，擅长文章创作、文案撰写和内容优化。',
    'researcher': '你是一个专业的研究员，擅长信息调研、数据分析和深度分析。',
    'translator': '你是一个专业的翻译官，擅长多语言翻译和本地化。',
    'designer': '你是一个创意设计师，擅长创意构思、设计建议和视觉表达。'
  };
  var systemPrompt = agentSystems[agent] || agentSystems['default'];
  var messages = [
    {role: 'system', content: systemPrompt},
    {role: 'user', content: msg}
  ];
  // 真正调用DeepSeek API（通过后端代理，避免CORS问题）
  fetch('/api/agi/chat', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      message: msg,
      history: [{role:'system', content: systemPrompt}],
      settings: {apiUrl: apiUrl, apiKey: apiKey, model: model, contextLength: 2048},
      attachments: [],
      params: {temperature: 0.7, maxTokens: 2048}
    })
  }).then(function(r){return r.json();}).then(function(data){
    var ld = document.getElementById(loadingId);
    if(ld) ld.remove();
    var reply = '';
    if(data.error){
      reply = '错误: ' + data.error;
    }else if(data.reply){
      reply = data.reply;
    }else{
      reply = JSON.stringify(data);
    }
    area.innerHTML += '<div style="display:flex;gap:10px;max-width:85%"><div style="width:28px;height:28px;border-radius:6px;background:rgba(103,158,254,0.15);display:flex;align-items:center;justify-content:center;font-size:14px;flex-shrink:0">🤖</div><div style="background:#2c2c2e;padding:12px 16px;border-radius:12px;font-size:14px;line-height:1.6;color:#e4e4e7;white-space:pre-wrap">' + reply.replace(/</g,'&lt;') + '</div></div>';
    area.scrollTop = area.scrollHeight;
  }).catch(function(e){
    var ld = document.getElementById(loadingId);
    if(ld) ld.remove();
    area.innerHTML += '<div style="display:flex;gap:10px;max-width:85%"><div style="width:28px;height:28px;border-radius:6px;background:rgba(239,68,68,0.15);display:flex;align-items:center;justify-content:center;font-size:14px;flex-shrink:0">❌</div><div style="background:#2c2c2e;padding:12px 16px;border-radius:12px;font-size:14px;color:#ef4444">错误: ' + e.message + '</div></div>';
    area.scrollTop = area.scrollHeight;
  });
}

// ========== 终端功能 ==========
function initTerminal2() {
  if(window._terminal2Inited) return;
  window._terminal2Inited = true;
  fetch('/api/terminal/init').then(r=>r.json()).then(data=>{
    if(data.error) return;
    _terminalCwd = data.cwd;
    updatePrompt2(data.user, data.host);
    appendTerminal2(data.welcome, 'info');
  }).catch(()=>{
    appendTerminal2('无法连接终端服务\\n', 'error');
  });
  
  var input = document.getElementById('terminalInput');
  if(input) {
    input.addEventListener('keydown', function(e) {
      if(e.key === 'Enter') {
        var cmd = this.value.trim();
        if(cmd) {
          _terminalHistory.push(cmd);
          _historyIdx = _terminalHistory.length;
          executeTerminal2(cmd);
        }
        this.value = '';
      } else if(e.key === 'ArrowUp') {
        e.preventDefault();
        if(_historyIdx > 0) {
          _historyIdx--;
          this.value = _terminalHistory[_historyIdx];
        }
      } else if(e.key === 'ArrowDown') {
        e.preventDefault();
        if(_historyIdx < _terminalHistory.length - 1) {
          _historyIdx++;
          this.value = _terminalHistory[_historyIdx];
        } else {
          _historyIdx = _terminalHistory.length;
          this.value = '';
        }
      }
    });
  }
}

function updatePrompt2(user, host) {
  var p = document.getElementById('terminalPrompt');
  if(p) p.textContent = user + '@' + host + ':' + getShortPath(_terminalCwd) + '$ ';
  var chip = document.getElementById('termCwdChip');
  if(chip) chip.textContent = getShortPath(_terminalCwd);
}

function getShortPath(p) {
  if(!p) return '~';
  var home = '/root';
  if(p.startsWith(home)) return '~' + p.substring(home.length);
  return p;
}

function executeTerminal2(cmd) {
  appendTerminal2(getPromptText() + cmd + '\\n');
  if(cmd === 'clear' || cmd === 'cls') {
    clearTerminal2();
    return;
  }
  
  fetch('/api/terminal/exec?cmd=' + encodeURIComponent(cmd) + '&cwd=' + encodeURIComponent(_terminalCwd))
    .then(r=>r.json())
    .then(data=>{
      if(data.error) {
        appendTerminal2(data.error + '\\n', 'error');
        return;
      }
      if(data.output && data.output !== '__CLEAR__') {
        appendTerminal2(data.output + (data.output.endsWith('\\n') ? '' : '\\n'));
      }
      if(data.cwd) {
        _terminalCwd = data.cwd;
        updatePrompt2('user', 'fengxiling');
      }
    })
    .catch(e=>{
      appendTerminal2('执行失败: ' + e.message + '\\n', 'error');
    });
}

function getPromptText() {
  var p = document.getElementById('terminalPrompt');
  return p ? p.textContent : '$ ';
}

function appendTerminal2(text, type) {
  var body = document.getElementById('terminalBody');
  if(!body) return;
  var span = document.createElement('span');
  if(type === 'error') span.style.color = '#f85149';
  else if(type === 'success') span.style.color = '#3fb950';
  else if(type === 'warning') span.style.color = '#d29922';
  else if(type === 'info') span.style.color = '#8b949e';
  span.textContent = text;
  body.appendChild(span);
  body.scrollTop = body.scrollHeight;
}

function termCopyAll() {{
  var body = document.getElementById('terminalBody');
  if(!body) return;
  var txt = body.innerText || body.textContent || '';
  if(!txt) return;
  try {{ navigator.clipboard.writeText(txt); }} catch(e) {{}}
  var ta = document.createElement('textarea');
  ta.value = txt;
  ta.style.position = 'fixed'; ta.style.opacity = '0';
  document.body.appendChild(ta); ta.select();
  try {{ document.execCommand('copy'); }} catch(e) {{}}
  document.body.removeChild(ta);
  appendTerminal2('[已复制 ' + txt.length + ' 个字符]\n', 'info');
}}

function clearTerminal2() {
  var body = document.getElementById('terminalBody');
  if(body) body.innerHTML = '';
}

function runQuickCmd(cmd) {
  var input = document.getElementById('terminalInput');
  if(input) { input.value = cmd; input.focus(); }
  executeTerminal2(cmd);
}

// ========== 任务 ==========
var _currentDshTask2 = null;
async function loadDshTasks2() {
  try {
    var res = await fetch('/api/dsh/tasks');
    var data = await res.json();
    if(data.error) { document.getElementById('dshTaskList2').innerHTML = '<div style="color:#f44;padding:10px">加载失败</div>'; return; }
    var html = '';
    (data.tasks || []).forEach(function(t) {
      var icon = t.type === 'example' ? 'fa-flask' : 'fa-robot';
      html += '<div style="padding:8px 10px;cursor:pointer;border-radius:6px;margin-bottom:4px;font-size:12px" onmouseover="this.style.background=\\'rgba(255,255,255,.08)\\'" onmouseout="this.style.background=\\'\\'" onclick="selectDshTask2(\\'' + t.id.replace(/'/g,"\\\\\'") + '\\',\\'' + t.name.replace(/'/g,"\\\\\'") + '\\',\\'' + t.path.replace(/'/g,"\\\\\'") + '\\')">' +
        '<div style="display:flex;align-items:center;gap:6px"><i class="fa-solid ' + icon + '" style="color:var(--accent);font-size:11px"></i><span>' + t.name + '</span></div>' +
        '</div>';
    });
    document.getElementById('dshTaskList2').innerHTML = html || '<div style="text-align:center;opacity:.5;padding:20px">暂无任务</div>';
  } catch(e) {
    document.getElementById('dshTaskList2').innerHTML = '<div style="color:#f44;padding:10px">加载失败</div>';
  }
}

function selectDshTask2(id, name, path) {
  _currentDshTask2 = {id: id, name: name, path: path};
  document.getElementById('dshTaskInfo2').innerHTML = 
    '<div style="font-weight:600;font-size:13px">' + name + '</div>' +
    '<div style="font-size:11px;opacity:.6;margin-top:2px">路径: ' + path + '</div>';
  document.getElementById('dshRunPanel2').style.display = 'flex';
}

async function runDshTask2() {
  if(!_currentDshTask2) return;
  var log = document.getElementById('dshLog2');
  log.textContent += '▶ 正在启动: ' + _currentDshTask2.name + '\\n';
  try {
    var res = await fetch('/api/dsh/run?task=' + encodeURIComponent(_currentDshTask2.id) + '&path=' + encodeURIComponent(_currentDshTask2.path));
    var data = await res.json();
    if(data.error) { log.textContent += '❌ ' + data.error + '\\n'; return; }
    log.textContent += data.log + '\\n';
    log.textContent += '✅ 任务完成 (ID: ' + data.run_id + ')\\n';
  } catch(e) {
    log.textContent += '❌ 运行失败: ' + e.message + '\\n';
  }
  log.scrollTop = log.scrollHeight;
}

// ========== 源码浏览 ==========
async function loadDshDir2(path) {
  try {
    var res = await fetch('/api/dsh/list?path=' + encodeURIComponent(path));
    var data = await res.json();
    if(data.error) return;
    var html = '';
    (data.items || []).forEach(function(item) {
      var icon = item.type === 'dir' ? 'fa-folder' : 'fa-file-lines';
      var color = item.type === 'dir' ? 'color:var(--accent)' : '';
      var click = item.type === 'dir' 
        ? "loadDshDir2('" + item.path.replace(/'/g,"\\\\'") + "')" 
        : "loadDshFile2('" + item.path.replace(/'/g,"\\\\'") + "')";
      html += '<div style="padding:5px 8px;cursor:pointer;border-radius:4px;display:flex;align-items:center;gap:6px" onmouseover="this.style.background=\\'rgba(255,255,255,.08)\\'" onmouseout="this.style.background=\\'\\'" onclick="' + click + '">' +
        '<i class="fa-solid ' + icon + '" style="font-size:11px;' + color + '"></i>' +
        '<span style="flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:11px">' + item.name + '</span>' +
        (item.type === 'file' && item.size ? '<span style="font-size:10px;opacity:.4">' + formatSize2(item.size) + '</span>' : '') +
        '</div>';
    });
    document.getElementById('dshFileTreeNew').innerHTML = html || '<div style="text-align:center;opacity:.5;padding:20px">空目录</div>';
  } catch(e) {}
}

async function loadDshFile2(path) {
  document.getElementById('dshFilePathNew').innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> 加载中...';
  document.getElementById('dshFileContentNew').innerHTML = '<div style="text-align:center;opacity:.5;padding:20px">加载中...</div>';
  try {
    var res = await fetch('/api/dsh/file?path=' + encodeURIComponent(path));
    var data = await res.json();
    if(data.error) {
      document.getElementById('dshFilePathNew').textContent = path;
      document.getElementById('dshFileContentNew').innerHTML = '<div style="color:#f59e0b;padding:20px">' + data.error + '</div>';
      return;
    }
    document.getElementById('dshFilePathNew').innerHTML = '<i class="fa-solid fa-file-lines"></i> ' + path + '<span style="margin-left:auto;opacity:.5">' + formatSize2(data.size) + '</span>';
    if(data.ext === '.md' || data.ext === '.mdx') {
      document.getElementById('dshFileContentNew').innerHTML = '<div style="max-width:800px">' + simpleMd2(data.content) + '</div>';
    } else {
      document.getElementById('dshFileContentNew').innerHTML = '<pre style="margin:0;padding:12px;background:rgba(0,0,0,0.2);border-radius:8px;overflow:auto;font-size:11px;line-height:1.5"><code>' + escapeHtml2(data.content) + '</code></pre>';
    }
  } catch(e) {
    document.getElementById('dshFileContentNew').innerHTML = '<div style="color:#f44;padding:20px">加载失败</div>';
  }
}

function formatSize2(b) {
  if(b < 1024) return b + 'B';
  if(b < 1024*1024) return (b/1024).toFixed(1) + 'KB';
  return (b/1024/1024).toFixed(1) + 'MB';
}

function escapeHtml2(s) {
  var d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}

function simpleMd2(md) {
  var lines = md.split('\\n');
  var html = '';
  var inCode = false, codeBuf = [];
  for(var i=0;i<lines.length;i++) {
    var line = lines[i];
    if(line.startsWith('```')) {
      if(!inCode) { inCode = true; codeBuf = []; }
      else { inCode = false; html += '<pre style="background:rgba(0,0,0,.3);padding:10px;border-radius:6px;font-size:11px;overflow:auto;border:1px solid var(--border)"><code>' + escapeHtml2(codeBuf.join('\\n')) + '</code></pre>'; }
      continue;
    }
    if(inCode) { codeBuf.push(line); continue; }
    if(!line.trim()) { html += '<br>'; continue; }
    if(line.startsWith('# ')) { html += '<h1 style="font-size:1.3rem;margin:12px 0 6px">' + line.substring(2) + '</h1>'; continue; }
    if(line.startsWith('## ')) { html += '<h2 style="font-size:1.1rem;margin:10px 0 5px">' + line.substring(3) + '</h2>'; continue; }
    if(line.startsWith('### ')) { html += '<h3 style="font-size:1rem;margin:8px 0 4px">' + line.substring(4) + '</h3>'; continue; }
    if(/^[-*]\\s+/.test(line)) { html += '<div style="padding:4px 0 4px 16px">• ' + line.replace(/^[-*]\\s+/,'') + '</div>'; continue; }
    if(line.startsWith('> ')) { html += '<blockquote style="border-left:3px solid var(--accent);padding-left:10px;margin:6px 0;opacity:.8">' + line.substring(2) + '</blockquote>'; continue; }
    html += '<p style="margin:4px 0;line-height:1.6;font-size:13px">' + line + '</p>';
  }
  return html;
}

// 页面加载后自动初始化
document.addEventListener('DOMContentLoaded', function() {
  setTimeout(initHarnessTerminal, 500);
});
// 兜底：2秒后再检查一次
setTimeout(initHarnessTerminal, 2000);
</script>
'''
    
    # AGI CSS/JS 定义（非f-string，避免花括号转义）
    agi_css = '''
/* ========== AGI 模块样式 ========== */
.agi-chat-area{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px;min-height:200px}
.agi-msg{display:flex;max-width:80%;position:relative}
.agi-msg-user{align-self:flex-end;flex-direction:row}
.agi-msg-ai{align-self:flex-start;flex-direction:row}
.agi-msg-bubble{padding:10px 14px;border-radius:14px;font-size:14px;line-height:1.55;word-break:break-word;position:relative}
.agi-msg-user .agi-msg-bubble{background:var(--accent);color:#fff;border-bottom-right-radius:4px}
.agi-msg-ai .agi-msg-bubble{background:var(--input);color:var(--text);border-bottom-left-radius:4px}
.agi-msg-time{font-size:10px;opacity:.5;margin-top:4px}
.agi-msg-checkbox{display:none;align-items:center;justify-content:center;margin-right:8px;align-self:center}
.agi-msg-checkbox input{width:18px;height:18px;cursor:pointer}
.agi-multi-select .agi-msg-checkbox{display:flex}
.agi-context-menu{position:fixed;background:var(--card);border:1px solid var(--border);border-radius:10px;box-shadow:0 8px 30px rgba(0,0,0,.4);z-index:999999;min-width:140px;overflow:hidden;display:none}
.agi-context-menu.visible{display:block}
.agi-ctx-item{padding:10px 16px;font-size:13px;cursor:pointer;color:var(--text);display:flex;align-items:center;gap:8px;transition:background .15s}
.agi-ctx-item:hover{background:rgba(199,146,234,.15)}
.agi-ctx-item.danger{color:#ef4444}
.agi-ctx-item.danger:hover{background:rgba(239,68,68,.12)}
.agi-multi-bar{display:none;position:fixed;bottom:0;left:0;right:0;background:var(--card);border-top:1px solid var(--border);padding:12px 16px;z-index:99999;justify-content:space-between;align-items:center;box-shadow:0 -4px 20px rgba(0,0,0,.3)}
.agi-multi-bar.visible{display:flex}
.agi-input-area{padding:12px 16px;border-top:1px solid var(--border);display:flex;gap:8px;align-items:flex-end;flex-shrink:0;background:rgba(0,0,0,.1);flex-wrap:wrap}
.agi-input-area textarea{flex:1;min-height:40px;max-height:120px;padding:10px 14px;border:1px solid var(--border);border-radius:10px;background:var(--input);color:var(--text);font-size:14px;resize:none;outline:none}
.agi-input-area textarea:focus{border-color:var(--accent)}
.agi-btn{padding:8px 14px;border:none;border-radius:8px;cursor:pointer;font-size:13px;display:flex;align-items:center;gap:5px;transition:all .2s;white-space:nowrap}
.agi-btn-primary{background:var(--accent);color:#fff}
.agi-btn-primary:hover{opacity:.88}
.agi-btn-secondary{background:var(--input);color:var(--text);border:1px solid var(--border)}
.agi-btn-secondary:hover{border-color:var(--accent)}
.agi-btn-danger{background:rgba(239,68,68,.15);color:#ef4444;border:1px solid rgba(239,68,68,.3)}
.agi-btn-danger:hover{background:rgba(239,68,68,.25)}
.agi-btn:disabled{opacity:.4;cursor:not-allowed}
.agi-btn-sm{padding:5px 10px;font-size:11px}
.agi-img-preview{margin:12px 16px;background:var(--input);border:1px solid var(--border);border-radius:12px;padding:12px;display:none;text-align:center}
.agi-img-preview.visible{display:block}
.agi-img-preview img{max-width:100%;max-height:400px;border-radius:8px}
.agi-img-history{max-height:200px;overflow-y:auto;padding:8px 16px}
.agi-img-history-item{display:flex;gap:10px;padding:8px;background:var(--input);border:1px solid var(--border);border-radius:8px;margin-bottom:6px;cursor:pointer;align-items:center}
.agi-img-history-item:hover{border-color:var(--accent)}
.agi-img-history-item img{width:60px;height:60px;object-fit:cover;border-radius:6px;flex-shrink:0}
.agi-img-history-item .agi-hist-info{flex:1;min-width:0}
.agi-img-history-item .agi-hist-prompt{font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.agi-img-history-item .agi-hist-time{font-size:11px;opacity:.5;margin-top:2px}
.agi-memory-layout{display:flex;flex:1;overflow:hidden}
.agi-memory-tree{width:180px;border-right:1px solid var(--border);padding:10px;overflow-y:auto;flex-shrink:0;background:rgba(0,0,0,.1)}
.agi-memory-filelist{flex:1;overflow-y:auto;padding:10px}
.agi-memory-folder{padding:6px 10px;cursor:pointer;border-radius:6px;font-size:13px;display:flex;align-items:center;gap:6px;color:var(--text)}
.agi-memory-folder:hover{background:rgba(199,146,234,.15)}
.agi-memory-folder.active{background:rgba(199,146,234,.25)}
.agi-memory-file-item{display:flex;align-items:center;gap:10px;padding:10px 12px;background:var(--input);border:1px solid var(--border);border-radius:8px;margin-bottom:6px}
.agi-memory-file-item .agi-file-icon{font-size:20px;flex-shrink:0;width:30px;text-align:center}
.agi-memory-file-item .agi-file-info{flex:1;min-width:0}
.agi-memory-file-item .agi-file-name{font-size:13px;word-break:break-all}
.agi-memory-file-item .agi-file-meta{font-size:11px;opacity:.5;margin-top:2px}
.agi-memory-toolbar{display:flex;gap:8px;padding:8px 16px;border-bottom:1px solid var(--border);align-items:center;flex-wrap:wrap}
.agi-setting-row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 0;border-bottom:1px solid rgba(255,255,255,.06)}
.agi-setting-row:last-child{border-bottom:none}
.agi-setting-label{font-size:13px;color:var(--text);flex-shrink:0;min-width:100px}
.agi-setting-input{flex:1;padding:8px 12px;border:1px solid var(--border);border-radius:8px;background:var(--input);color:var(--text);font-size:13px;outline:none}
.agi-setting-input:focus{border-color:var(--accent)}
.agi-modal-overlay{display:none;position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(0,0,0,.6);z-index:999998;align-items:center;justify-content:center}
.agi-modal-overlay.visible{display:flex}
.agi-modal{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:20px;max-width:90vw;max-height:85vh;overflow-y:auto;min-width:320px}
.agi-modal img{max-width:100%;border-radius:8px}
.agi-modal pre{white-space:pre-wrap;word-break:break-all;font-size:13px;max-height:400px;overflow-y:auto}
.agi-modal audio{width:100%;margin-top:10px}
'''
    agi_js = '''
<script>
var AGI = {
  settings: {apiUrl:'', apiKey:'', model:'', contextLength:2048, imgApiUrl:'', imgApiKey:'', memoryMode:'normal', visionApiUrl:'', visionApiKey:'', visionModel:''},
  messages: [],
  selectedIds: new Set(),
  multiSelect: false,
  imgHistory: [],
  memoryCurrentPath: '/',
  abortController: null,
  currentImageUrl: '',
  currentImageData: '',
  autoSpeak: true,
  selectedAttachments: [],
  chatParams: {temperature: 0.7, maxTokens: 4096},
  currentProvider: 'deepseek',
  providerModels: {
    deepseek: ['deepseek-chat','deepseek-flash','deepseek-v4-flash','deepseek-v4.1-flash'],
    doubao: ['doubao-pro-32k','doubao-lite-32k','doubao-1.5-pro-32k','doubao-1.5-lite-32k'],
    openclaw: ['openclaw-v1','openclaw-v1-lite'],
    custom: ['custom']
  },
  providerConfig: {
    deepseek: {apiUrl:'https://api.deepseek.com/v1/chat/completions', keyField:'deepseek'},
    doubao: {apiUrl:'https://ark.cn-beijing.volces.com/api/v3/chat/completions', keyField:'doubao'},
    openclaw: {apiUrl:'https://api.openclaw.ai/v1/chat/completions', keyField:'openclaw'},
    custom: {apiUrl:'', keyField:''}
  },

  init: function(){
    this.loadSettings();
    // 同步顶部设置页的模型选择到AI助手设置（仅当AI助手设置为空时）
    try{
      if(typeof S!=='undefined' && S.keys && S.keys.model && !this.settings.model){
        this.settings.model = S.keys.model;
      }
    }catch(e){}
    this.renderSettings();
    this.renderMessages();
    this.renderImgHistory();
    this.refreshMemory();
    this.updateImgGenBtn();
    this._bindContextMenu();
    this._bindLongPress();
    this._restoreKeyFields();
    this._restoreChatParams();
    this._restoreProviderSelect();
    this._restoreModelSelect();
    this.refreshAttachList();
    // 记忆库定时刷新：每5秒自动刷新附件列表，在记忆库Tab时刷新文件列表
    var self = this;
    setInterval(function(){
      try{ self.refreshAttachList(); }catch(e){}
      var activeTab = document.querySelector('.ai-subtab.active');
      if(activeTab && activeTab.getAttribute('id') === 'aiSubTab-memory'){
        try{ self.refreshMemory(); }catch(e){}
      }
    }, 5000);
  },

  _restoreKeyFields: function(){
    try{
      if(typeof S!=='undefined' && S.keys){
        var pairs=[['dskey','agiDsKey',S.keys.deepseek||''],['dbkey','agiDbKey',S.keys.doubao||''],['ockey','agiOckKey',S.keys.openclaw||'']];
        pairs.forEach(function(p){
          var e1=document.getElementById(p[0]); if(e1) e1.value=p[2];
          var e2=document.getElementById(p[1]); if(e2) e2.value=p[2];
        });
      }
    }catch(e){}
  },

  _restoreChatParams: function(){
    try{
      var p = localStorage.getItem('agi_chat_params');
      if(p){ this.chatParams = Object.assign(this.chatParams, JSON.parse(p)); }
      var t=document.getElementById('agiTempSlider'); if(t) t.value=this.chatParams.temperature;
      var tv=document.getElementById('agiTempVal'); if(tv) tv.textContent=this.chatParams.temperature;
      var m=document.getElementById('agiMaxTokSlider'); if(m) m.value=this.chatParams.maxTokens;
      var mv=document.getElementById('agiMaxTokVal'); if(mv) mv.textContent=this.chatParams.maxTokens;
    }catch(e){}
  },

  _saveChatParams: function(){
    try{ localStorage.setItem('agi_chat_params', JSON.stringify(this.chatParams)); }catch(e){}
  },

  toggleAttachPanel: function(){
    var p=document.getElementById('agiAttachPanel');
    var c=document.getElementById('agiAttachChevron');
    if(!p) return;
    if(p.style.display==='none'||p.style.display===''){
      p.style.display='block';
      if(c) c.style.transform='rotate(180deg)';
      this.refreshAttachList();
    }else{
      p.style.display='none';
      if(c) c.style.transform='rotate(0deg)';
    }
  },

  toggleParamPanel: function(){
    var p=document.getElementById('agiParamPanel');
    var c=document.getElementById('agiParamChevron');
    if(!p) return;
    if(p.style.display==='none'||p.style.display===''){
      p.style.display='flex';
      if(c) c.style.transform='rotate(180deg)';
    }else{
      p.style.display='none';
      if(c) c.style.transform='rotate(0deg)';
    }
  },

  onTempChange: function(v){
    this.chatParams.temperature = parseFloat(v);
    var el=document.getElementById('agiTempVal'); if(el) el.textContent=v;
    this._saveChatParams();
  },

  onMaxTokChange: function(v){
    this.chatParams.maxTokens = parseInt(v);
    var el=document.getElementById('agiMaxTokVal'); if(el) el.textContent=v;
    this._saveChatParams();
  },

  onProviderChange: function(v){
    this.currentProvider = v;
    this.settings.provider = v;
    this._updateModelOptions(v);
    // 自动选择该提供商的第一个模型
    var models = this.providerModels[v] || [];
    if(models.length > 0){
      var firstModel = models[0];
      this.settings.model = firstModel;
      var sel = document.getElementById('agiModelSelect');
      if(sel) sel.value = firstModel;
    }
    this.saveSettings();
  },

  _updateModelOptions: function(provider){
    var sel = document.getElementById('agiModelSelect');
    if(!sel) return;
    var models = this.providerModels[provider] || [];
    sel.innerHTML = '';
    for(var i=0;i<models.length;i++){
      var opt = document.createElement('option');
      opt.value = models[i];
      if(provider === 'custom'){
        opt.textContent = '使用设置页配置';
      }else if(models[i].indexOf('vision') >= 0){
        opt.textContent = models[i] + '（视觉模型，支持图片分析）';
      }else{
        opt.textContent = models[i];
      }
      sel.appendChild(opt);
    }
  },

  _restoreProviderSelect: function(){
    try{
      var sel = document.getElementById('agiProviderSelect');
      if(sel){
        // 优先从设置中恢复提供商
        var provider = this.settings.provider || '';
        var savedModel = this.settings.model || '';
        if(!provider){
          // 从保存的模型名推断提供商
          if(savedModel === 'custom'){
            provider = 'custom';
          }else if(savedModel.indexOf('doubao') === 0){
            provider = 'doubao';
          }else if(savedModel.indexOf('openclaw') === 0){
            provider = 'openclaw';
          }else{
            provider = 'deepseek';
            if(!savedModel || savedModel.indexOf('deepseek') !== 0){
              savedModel = 'deepseek-chat';
              this.settings.model = savedModel;
            }
          }
        }
        this.currentProvider = provider;
        sel.value = provider;
        this._updateModelOptions(provider);
      }
    }catch(e){}
  },

  onModelChange: function(v){
    this.settings.model = v;
    this.saveSettings();
  },

  _restoreModelSelect: function(){
    try{
      var sel=document.getElementById('agiModelSelect');
      if(sel && sel.options.length > 0){
        var savedModel = this.settings.model || '';
        if(savedModel){
          var found=false;
          for(var i=0;i<sel.options.length;i++){
            if(sel.options[i].value===savedModel){ found=true; break; }
          }
          if(found){
            sel.value=savedModel;
          }else{
            sel.value = sel.options[0].value;
            this.settings.model = sel.options[0].value;
            this.saveSettings();
          }
        }else{
          sel.value = sel.options[0].value;
          this.settings.model = sel.options[0].value;
          this.saveSettings();
        }
      }
    }catch(e){}
  },

  refreshAttachList: function(){
    var list=document.getElementById('agiAttachList');
    var empty=document.getElementById('agiAttachEmpty');
    if(!list) return;
    var self=this;
    // 从记忆库根目录、/images/、/files/ 三个地方读取图片和文件
    var dirs = ['/', '/images/', '/files/'];
    var promises = dirs.map(function(dir){
      return fetch('/api/agi/memory/list?path='+encodeURIComponent(dir)).then(function(r){return r.json();}).then(function(data){
        var items = [];
        // 【修补】后端 /api/agi/memory/list 返回的是 {items:[...]}，原来读的 data.files 永远为空
        var raw = (data && (data.items || data.files)) || [];
        raw.forEach(function(f){
          if(!f || f.isDir) return; // 跳过文件夹
          var nm = f.name || '';
          var fullPath = f.path || (dir + nm);
          var isImg = f.type==='image' || /\.(png|jpg|jpeg|gif|webp|bmp)$/i.test(nm);
          items.push({
            name: nm,
            path: fullPath,
            type: isImg ? 'image' : 'file',
            url: isImg ? '/api/agi/memory/file?path='+encodeURIComponent(fullPath) : null
          });
        });
        return items;
      }).catch(function(){ return []; });
    });
    Promise.all(promises).then(function(results){
      var allItems = [];
      results.forEach(function(items){ allItems = allItems.concat(items); });
      self._renderAttachList(allItems);
    });
  },

  _renderAttachList: function(items){
    var list=document.getElementById('agiAttachList');
    var empty=document.getElementById('agiAttachEmpty');
    if(!list) return;
    if(!items || items.length===0){
      if(empty) empty.style.display='block';
      list.innerHTML='';
      return;
    }
    if(empty) empty.style.display='none';
    this._attachItems = items;
    var self=this;
    var h='';
    items.forEach(function(item, idx){
      var checked = self.selectedAttachments.some(function(a){return a.path===item.path;});
      var icon = item.type==='image' ? 'fa-image' : 'fa-file';
      var thumb = '';
      if(item.type==='image' && item.url){
        thumb = '<img src="'+item.url+'" style="width:24px;height:24px;object-fit:cover;border-radius:4px" onerror="this.style.display=&quot;none&quot;">';
      }else{
        thumb = '<i class="fa-solid '+icon+'" style="width:24px;text-align:center;font-size:14px"></i>';
      }
      var bgStyle = checked ? 'background:rgba(199,146,234,.2);border:1px solid var(--accent)' : 'border:1px solid transparent';
      h += '<div style="display:flex;align-items:center;gap:6px;padding:4px 6px;border-radius:6px;cursor:pointer;'+bgStyle+'" onclick="AGI.toggleAttachmentByIdx('+idx+')">';
      h += '<input type="checkbox" '+(checked?'checked':'')+' style="accent-color:var(--accent);width:14px;height:14px;flex-shrink:0" onclick="event.stopPropagation()">';
      h += thumb;
      h += '<span style="font-size:11px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1" title="'+item.name+'">'+item.name+'</span>';
      h += '</div>';
    });
    list.innerHTML=h;
  },

  toggleAttachmentByIdx: function(idx){
    if(!this._attachItems || !this._attachItems[idx]) return;
    var item = this._attachItems[idx];
    this.toggleAttachment(item.path, item.name, item.type, item.url);
  },

  togglePlusMenu: function(ev){
    if(ev) ev.stopPropagation();
    var menu = document.getElementById('agiPlusMenu');
    if(!menu) return;
    if(menu.style.display==='none'||menu.style.display===''){
      menu.style.display='block';
      // 点击外部关闭
      var self = this;
      setTimeout(function(){
        document.addEventListener('click', function closeHandler(e){
          if(!menu.contains(e.target)){
            menu.style.display='none';
            document.removeEventListener('click', closeHandler);
          }
        });
      }, 10);
    }else{
      menu.style.display='none';
    }
  },

  hidePlusMenu: function(){
    var menu = document.getElementById('agiPlusMenu');
    if(menu) menu.style.display='none';
  },

  quickUploadAttachment: function(acceptType){
    // 【修补】图片不再拦截：先存进记忆库并作为附件，是否支持看图在发送时再判断
    var self = this;
    var input = document.createElement('input');
    input.type = 'file';
    if(acceptType === 'image'){
      input.accept = 'image/*';
    }else if(acceptType === 'file'){
      input.accept = '.pdf,.txt,.doc,.docx,.md,.json,.csv,.zip,.rar,.7z,.mp3,.mp4,.wav,.ogg';
    }else{
      input.accept = 'image/*,.pdf,.txt,.doc,.docx,.md,.json,.csv,.zip';
    }
    input.multiple = true;
    input.onchange = function(ev){
      var files = ev.target.files;
      if(!files || files.length === 0) return;
      var remaining = files.length;
      Array.prototype.forEach.call(files, function(file){
        var isImage = file.type.startsWith('image/') || /\.(png|jpg|jpeg|gif|webp|bmp)$/i.test(file.name);
        var uploadPath = isImage ? '/images/' : '/files/';
        var fd = new FormData();
        fd.append('file', file);
        fd.append('path', uploadPath);
        fetch('/api/agi/memory/upload', {method:'POST', body:fd})
          .then(function(r){return r.json();})
          .then(function(data){
            remaining--;
            if(!data.error){
              // 自动添加为附件（用服务端保存后的真实文件名，避免 Android 选图带出的包名字符串）
              var savedName = (data.files && data.files[0]) || file.name;
              var itemPath = uploadPath + savedName;
              var itemUrl = '/api/agi/memory/file?path=' + encodeURIComponent(itemPath);
              self.selectedAttachments.push({
                path: itemPath,
                name: savedName,
                type: isImage ? 'image' : 'file',
                url: isImage ? itemUrl : null
              });
            }
            if(remaining <= 0){
              self.refreshAttachList();
              self.renderSelectedAttachments();
              // 自动展开附件面板
              var panel = document.getElementById('agiAttachPanel');
              var chev = document.getElementById('agiAttachChevron');
              if(panel && (panel.style.display==='none'||panel.style.display==='')){
                panel.style.display='block';
                if(chev) chev.style.transform='rotate(180deg)';
              }
            }
          }).catch(function(){
            remaining--;
            if(remaining <= 0) self.refreshAttachList();
          });
      });
      ev.target.value = '';
    };
    input.click();
  },

  toggleAttachment: function(path, name, type, url){
    var idx = this.selectedAttachments.findIndex(function(a){return a.path===path;});
    if(idx>=0){
      this.selectedAttachments.splice(idx,1);
    }else{
      this.selectedAttachments.push({path:path, name:name, type:type, url:url});
    }
    this.refreshAttachList();
    this.renderSelectedAttachments();
  },

  clearAttachments: function(){
    this.selectedAttachments=[];
    this.refreshAttachList();
    this.renderSelectedAttachments();
  },

  renderSelectedAttachments: function(){
    var container = document.getElementById('agiSelectedAttachments');
    if(!container) return;
    if(!this.selectedAttachments || this.selectedAttachments.length===0){
      container.style.display='none';
      container.innerHTML='';
      return;
    }
    container.style.display='flex';
    var self=this;
    var h='';
    this.selectedAttachments.forEach(function(a, idx){
      if(a.type==='image' && a.url){
        h += '<div style="position:relative;width:60px;height:60px;border-radius:8px;overflow:hidden;border:1px solid var(--border);background:rgba(255,255,255,.06)">';
        h += '<i class="fa-solid fa-image" style="position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);opacity:.45"></i>';
        h += '<img src="'+a.url+'" style="position:relative;z-index:1;width:100%;height:100%;object-fit:cover" title="'+a.name+'" onerror="this.remove()">';
        h += '<button style="position:absolute;top:2px;right:2px;width:18px;height:18px;border-radius:50%;background:rgba(0,0,0,.7);color:#fff;border:none;font-size:10px;cursor:pointer;display:flex;align-items:center;justify-content:center;padding:0" onclick="AGI.removeAttachment('+idx+')" title="移除"><i class="fa-solid fa-xmark"></i></button>';
        h += '</div>';
      }else{
        h += '<div style="position:relative;display:flex;align-items:center;gap:4px;padding:4px 8px;padding-right:24px;background:rgba(0,0,0,.2);border-radius:6px;font-size:11px;max-width:150px">';
        h += '<i class="fa-solid fa-file" style="flex-shrink:0"></i>';
        h += '<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="'+a.name+'">'+a.name+'</span>';
        h += '<button style="position:absolute;top:2px;right:2px;width:16px;height:16px;border-radius:50%;background:rgba(0,0,0,.5);color:#fff;border:none;font-size:9px;cursor:pointer;display:flex;align-items:center;justify-content:center;padding:0" onclick="AGI.removeAttachment('+idx+')" title="移除"><i class="fa-solid fa-xmark"></i></button>';
        h += '</div>';
      }
    });
    container.innerHTML=h;
  },

  removeAttachment: function(idx){
    if(idx<0 || idx>=this.selectedAttachments.length) return;
    this.selectedAttachments.splice(idx,1);
    this.renderSelectedAttachments();
    this.refreshAttachList();
  },

  loadSettings: function(){
    try{
      var s = localStorage.getItem('agi_settings');
      if(s){ this.settings = Object.assign(this.settings, JSON.parse(s)); }
    }catch(e){ console.warn('AGI settings load failed', e); }
  },

  saveSettings: function(){
    try{
      this.collectSettings();
      localStorage.setItem('agi_settings', JSON.stringify(this.settings));
      // 同步deepseek模型到顶部设置页
      if(this.currentProvider === 'deepseek' && this.settings.model && typeof S!=='undefined'){
        if(!S.keys) S.keys = {};
        S.keys.model = this.settings.model;
        sv('keys', S.keys);
        // 更新顶部设置页下拉框显示
        var topSel = document.getElementById('modelSelect');
        if(topSel){
          var found = false;
          for(var i=0;i<topSel.options.length;i++){
            if(topSel.options[i].value === this.settings.model){ found = true; break; }
          }
          if(found) topSel.value = this.settings.model;
        }
      }
      var el = document.getElementById('agiSetStatus');
      if(el) el.textContent = '设置已保存';
      this.updateImgGenBtn();
      this.refreshMemory();
    }catch(e){ console.warn('AGI settings save failed', e); }
  },

  renderSettings: function(){
    var s = this.settings;
    var el;
    if((el=document.getElementById('agiSetApiUrl'))) el.value = s.apiUrl;
    if((el=document.getElementById('agiSetApiKey'))) el.value = s.apiKey;
    if((el=document.getElementById('agiSetModel'))) el.value = s.model;
    if((el=document.getElementById('agiSetContextLen'))) el.value = s.contextLength;
    if((el=document.getElementById('agiSetImgApiUrl'))) el.value = s.imgApiUrl;
    if((el=document.getElementById('agiSetImgApiKey'))) el.value = s.imgApiKey;
    if((el=document.getElementById('agiSetVisionUrl'))) el.value = s.visionApiUrl || '';
    if((el=document.getElementById('agiSetVisionModel'))) el.value = s.visionModel || '';
    if((el=document.getElementById('agiSetVisionKey'))) el.value = s.visionApiKey || '';
    var toggle = document.getElementById('agiSetMemMode');
    if(toggle) toggle.classList.toggle('on', s.memoryMode === 'pro');
  },

  collectSettings: function(){
    var s = this.settings;
    var el;
    if((el=document.getElementById('agiSetApiUrl'))) s.apiUrl = el.value.trim();
    if((el=document.getElementById('agiSetApiKey'))) s.apiKey = el.value.trim();
    // model 由底部下拉框(agiModelSelect)管理，不在此处覆盖
    if((el=document.getElementById('agiSetContextLen'))) s.contextLength = parseInt(el.value) || 2048;
    if((el=document.getElementById('agiSetImgApiUrl'))) s.imgApiUrl = el.value.trim();
    if((el=document.getElementById('agiSetImgApiKey'))) s.imgApiKey = el.value.trim();
    if((el=document.getElementById('agiSetVisionUrl'))) s.visionApiUrl = el.value.trim();
    if((el=document.getElementById('agiSetVisionModel'))) s.visionModel = el.value.trim();
    if((el=document.getElementById('agiSetVisionKey'))) s.visionApiKey = el.value.trim();
  },

  toggleMemoryMode: function(){
    this.collectSettings();
    this.settings.memoryMode = (this.settings.memoryMode === 'pro') ? 'normal' : 'pro';
    this.saveSettings();
    var el = document.getElementById('agiMemMode');
    if(el) el.textContent = this.settings.memoryMode === 'pro' ? '专业模式' : '普通模式';
  },

  updateImgGenBtn: function(){
    var btn = document.getElementById('agiImgGenBtn');
    if(!btn) return;
    var hasImgApi = this.settings.imgApiUrl && this.settings.imgApiKey;
    var hasDeepSeek = (typeof S!=='undefined' && S.keys && S.keys.deepseek) || (typeof AGI!=='undefined' && AGI.settings && AGI.settings.apiKey);
    if(hasImgApi){
      btn.disabled = false;
      btn.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles"></i> 生成图片';
    }else if(hasDeepSeek){
      btn.disabled = false;
      btn.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles"></i> 生成图片（兼容模式）';
    }else{
      btn.disabled = true;
      btn.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> 请先配置API密钥';
    }
  },

  sendMessage: function(){
    var input = document.getElementById('agiInput');
    var text = input.value.trim();
    var self = this;
    var imgAttachments = this.selectedAttachments.filter(function(a){return a.type==='image';});
    var fileAttachments = this.selectedAttachments.filter(function(a){return a.type!=='image';});
    if(!text && this.selectedAttachments.length===0) return;
    // 获取模型（根据当前提供商）
    var useModel = this.settings.model || 'deepseek-chat';
    var provider = this.currentProvider || 'deepseek';
    if(provider === 'deepseek' && typeof S!=='undefined' && S.keys && S.keys.model) useModel = S.keys.model;
    // 检测是否支持图片：只有自定义API支持多模态，DeepSeek官方API不支持视觉模型
    var _v = this.settings || {};
    var hasVisionCfg = !!(_v.visionApiUrl && _v.visionModel);
    var modelSupportsImage = hasVisionCfg || provider === 'custom';
    if(imgAttachments.length > 0 && !modelSupportsImage){
      this.messages.push({id: Date.now()+''+Math.random(), role:'ai',
        content:'[提示] 当前模型不支持看图，这次只发送文字。图片已经保存到记忆库，可以到「记忆库」里查看或下载。\\n想让 AI 看图：在 AI助手「设置」里填一个支持多模态的 API（兼容 OpenAI 格式），再把底部提供商切到「自定义」。',
        timestamp: Date.now()});
      this.renderMessages();
      imgAttachments = [];
    }
    input.value = '';
    // 支持的文本文件扩展名
    var textExts = ['md','txt','json','csv','py','js','ts','html','css','xml','yaml','yml','ini','conf','log','sql','sh','bat','java','c','cpp','h','go','rs','php','rb','pl','lua','r','m','swift','kt','vue','jsx','tsx','scss','less','toml','cfg','env'];
    // 读取文本文件内容
    var filePromises = fileAttachments.map(function(a){
      var ext = a.name.split('.').pop().toLowerCase();
      if(textExts.indexOf(ext) >= 0){
        return fetch(a.url).then(function(r){return r.text();}).then(function(content){
          return {name:a.name, content:content, unsupported:false};
        }).catch(function(){return {name:a.name, content:null, unsupported:false};});
      }else{
        return Promise.resolve({name:a.name, content:null, unsupported:true});
      }
    });
    // 图片转base64
    var imgPromises = imgAttachments.map(function(a){
      return fetch(a.url).then(function(r){return r.blob();}).then(function(blob){
        return new Promise(function(resolve){
          var reader = new FileReader();
          reader.onloadend = function(){ resolve({name:a.name, data:reader.result}); };
          reader.readAsDataURL(blob);
        });
      }).catch(function(){ return null; });
    });
    Promise.all([Promise.all(filePromises), Promise.all(imgPromises)]).then(function(results){
      var fileResults = results[0];
      var imgResults = results[1];
      // 检查不支持的文件类型
      var unsupported = fileResults.filter(function(r){return r && r.unsupported;});
      if(unsupported.length > 0){
        alert('以下文件类型暂不支持自动读取：\\n' + unsupported.map(function(f){return '- '+f.name;}).join('\\n') + '\\n\\n请先转换为文本格式（.md/.txt/.json等）后再上传。');
      }
      // 构建最终消息文本（用户输入 + 文件内容）
      var finalText = text;
      var supportedFiles = fileResults.filter(function(r){return r && r.content !== null && !r.unsupported;});
      if(supportedFiles.length > 0){
        var fc = supportedFiles.map(function(f){return '===== 文件：' + f.name + ' =====\\n' + f.content;}).join('\\n\\n');
        finalText = finalText ? (finalText + '\\n\\n' + fc) : fc;
      }
      var validImgs = imgResults.filter(function(r){return r;});
      // 如果最终文本和图片都为空，提示
      if(!finalText && validImgs.length === 0){
        self.messages.push({id: Date.now()+''+Math.random(), role:'ai', content:'[提示] 请输入文字，或上传支持的文本文件/图片。', timestamp:Date.now()});
        self.renderMessages();
        return;
      }
      // 构建用户消息
      var userMsg = {id: Date.now()+''+Math.random(), role:'user', content:finalText, timestamp:Date.now(), attachments: self.selectedAttachments.map(function(a){return {name:a.name, type:a.type, url:a.url};})};
      self.messages.push(userMsg);
      self.renderMessages();
      // 根据当前提供商选择API配置
      var useUrl = self.settings.apiUrl;
      var useKey = self.settings.apiKey;
      var useModelFinal = self.settings.model;
      var useCtx = self.settings.contextLength;
      var provider = self.currentProvider || 'deepseek';
      // 优先用设置页选择的模型（仅对deepseek提供商生效）
      if(provider === 'deepseek' && typeof S!=='undefined' && S.keys && S.keys.model) useModelFinal = S.keys.model;
      // 如果用户在AI助手设置页配置了自定义API地址和密钥，优先使用自定义的
      var hasCustomApi = useUrl && useKey;
      if(!hasCustomApi && provider !== 'custom'){
        var pc = self.providerConfig[provider];
        if(pc){
          useUrl = pc.apiUrl;
          if(typeof S!=='undefined' && S.keys && S.keys[pc.keyField]){
            useKey = S.keys[pc.keyField];
          }
        }
      }
      // 自定义模式下如果没配置，回退到DeepSeek
      if((provider === 'custom' || hasCustomApi) && (!useUrl || !useKey)){
        if(typeof S!=='undefined' && S.keys && S.keys.deepseek){
          useKey = S.keys.deepseek;
          useUrl = useUrl || 'https://api.deepseek.com/v1/chat/completions';
          useModelFinal = useModelFinal || 'deepseek-chat';
        }
      }
      // 有图片且配置了视觉模型 → 改走视觉接口
      if(validImgs.length > 0 && self.settings.visionApiUrl && self.settings.visionModel){
        useUrl = self.settings.visionApiUrl;
        useKey = self.settings.visionApiKey || self.settings.apiKey;
        useModelFinal = self.settings.visionModel;
      }
      if(!useUrl || !useKey){
        var providerName = provider === 'deepseek' ? 'DeepSeek' : (provider === 'doubao' ? '豆包AI' : (provider === 'openclaw' ? 'OpenClaw' : '自定义'));
        self.messages.push({id: Date.now()+''+Math.random(), role:'ai', content:'[提示] 请在顶部「设置」页配置 '+providerName+' API Key，或在 AI助手「设置」页配置对话API地址和密钥。', timestamp:Date.now()});
        self.renderMessages();
        return;
      }
      // 构建历史
      var history = self.messages.slice(-20).map(function(m){return {role: m.role, content: m.content};});
      if(typeof HARNESS_AGENTS!=='undefined' && typeof _curDshAgent!=='undefined' && _curDshAgent!=='default'){
        var ag = HARNESS_AGENTS[_curDshAgent];
        if(ag && ag.system){ history.unshift({role:'system', content:ag.system}); }
      }
      var attachBase64 = [];
      validImgs.forEach(function(r){ attachBase64.push(r); });
      // 发送请求
      self.abortController = new AbortController();
      fetch('/api/agi/chat', {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({
          message: finalText,
          history: history,
          settings:{apiUrl:useUrl, apiKey:useKey, model:useModelFinal, contextLength:useCtx||2048},
          attachments: attachBase64,
          params: {temperature: self.chatParams.temperature, maxTokens: self.chatParams.maxTokens}
        }),
        signal: self.abortController.signal
      }).then(function(r){return r.json();}).then(function(data){
        if(data.error){
          self.messages.push({id: Date.now()+''+Math.random(), role:'ai', content:'[错误] '+data.error, timestamp:Date.now()});
        }else{
          self.messages.push({id: Date.now()+''+Math.random(), role:'ai', content:data.reply||'(无回复)', timestamp:Date.now()});
        }
        self.renderMessages();
        self.selectedAttachments=[];
        self.renderSelectedAttachments();
        self.refreshAttachList();
        if(self.autoSpeak !== false && typeof FX!=='undefined' && FX.VoiceEngine){
          setTimeout(function(){ self.speakLastMessage(); }, 300);
        }
      }).catch(function(e){
        if(e.name !== 'AbortError'){
          self.messages.push({id: Date.now()+''+Math.random(), role:'ai', content:'[网络错误] '+e.message, timestamp:Date.now()});
          self.renderMessages();
        }
      });
    });
  },

  renderMessages: function(){
    var area = document.getElementById('agiChatArea');
    if(!area) return;
    if(this.messages.length === 0){
      area.innerHTML = '<div style="text-align:center;padding:40px 20px;opacity:.4"><i class="fa-solid fa-comments" style="font-size:36px"></i><div style="margin-top:8px">开始对话吧</div></div>';
      return;
    }
    var self = this;
    var html = '';
    this.messages.forEach(function(m){
      var cls = m.role === 'user' ? 'agi-msg agi-msg-user' : 'agi-msg agi-msg-ai';
      var timeStr = new Date(m.timestamp).toLocaleTimeString();
      var checked = self.selectedIds.has(m.id) ? 'checked' : '';
      // 附件缩略图
      var attachHtml = '';
      if(m.attachments && m.attachments.length>0){
        attachHtml += '<div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px">';
        m.attachments.forEach(function(a){
          if(a.type==='image' && a.url){
            attachHtml += '<a href="'+a.url+'" target="_blank" title="'+a.name+'"><img src="'+a.url+'" style="max-width:120px;max-height:120px;border-radius:8px;object-fit:cover;border:1px solid var(--border)"></a>';
          }else{
            attachHtml += '<div style="display:flex;align-items:center;gap:4px;padding:4px 8px;background:rgba(0,0,0,.2);border-radius:6px;font-size:11px"><i class="fa-solid fa-file"></i>'+a.name+'</div>';
          }
        });
        attachHtml += '</div>';
      }
      html += '<div class="'+cls+'" data-msgid="'+m.id+'" style="cursor:pointer">';
      html += '<div class="agi-msg-checkbox"><input type="checkbox" '+checked+' onchange="AGI.toggleSelect(\\''+m.id+'\\')"></div>';
      html += '<div><div class="agi-msg-bubble">'+self._escHtml(m.content)+attachHtml+'</div>';
      html += '<div class="agi-msg-time">'+timeStr+'</div></div>';
      html += '</div>';
    });
    area.innerHTML = html;
    area.scrollTop = area.scrollHeight;
    area.classList.toggle('agi-multi-select', this.multiSelect);
    var bar = document.getElementById('agiMultiBar');
    if(bar) bar.classList.toggle('visible', this.multiSelect);
  },

  _escHtml: function(s){
    var div = document.createElement('div');
    div.textContent = s;
    return div.innerHTML;
  },

  clearMessages: function(){
    if(this.messages.length === 0) return;
    if(!confirm('确定清空所有对话消息？')) return;
    this.messages = [];
    this.selectedIds.clear();
    this.multiSelect = false;
    this.renderMessages();
  },

  speakMessage: function(id){
    var msg = null;
    for(var i=0;i<this.messages.length;i++){
      if(this.messages[i].id === id){ msg = this.messages[i]; break; }
    }
    if(!msg) return;
    if(typeof FX === 'undefined' || !FX.VoiceEngine){
      console.warn('语音引擎未就绪');
      return;
    }
    var self = this;
    FX.Snapshot.list().then(function(snaps){
      if(!snaps || snaps.length === 0){ console.warn('请先在人声字库创建快照和词条'); return; }
      return FX.VoiceEngine.textToVoice(msg.content, snaps[0].id, 'innerPage', {});
    }).then(function(result){
      if(result && result.code === -1){
        console.warn('朗读失败: ' + (result.errorMsg || '未知错误'));
      }
    }).catch(function(e){
      console.warn('朗读出错: ' + e.message);
    });
  },

  speakLastMessage: function(){
    for(var i=this.messages.length-1;i>=0;i--){
      if(this.messages[i].role === 'ai'){ this.speakMessage(this.messages[i].id); return; }
    }
    alert('没有AI消息可朗读');
  },

  saveAsWordItem: function(id){
    var msg = null;
    for(var i=0;i<this.messages.length;i++){
      if(this.messages[i].id === id){ msg = this.messages[i]; break; }
    }
    if(!msg) return;
    var self = this;
    if(typeof FX === 'undefined' || !FX.Snapshot){ alert('快照系统未就绪'); return; }
    FX.Snapshot.list().then(function(snaps){
      if(!snaps || snaps.length === 0){ alert('请先在快照页创建快照'); return; }
      var pick = prompt('保存到哪个快照？输入序号:\\n'+snaps.map(function(s,i){return (i+1)+'. '+s.name;}).join('\\n'));
      var idx = parseInt(pick)-1;
      if(isNaN(idx) || idx<0 || idx>=snaps.length) return;
      FX.WordItem.create(snaps[idx].id, {word: msg.content, pinyin:'', sourceType:'local_self', audioBlob:null}).then(function(){
        alert('已保存为词条: '+msg.content.substring(0,20));
      });
    });
  },

  saveLastAsWordItem: function(){
    for(var i=this.messages.length-1;i>=0;i--){
      if(this.messages[i].role === 'ai'){ this.saveAsWordItem(this.messages[i].id); return; }
    }
    alert('没有AI消息可保存');
  },

  _bindContextMenu: function(){
    var self = this;
    document.addEventListener('click', function(e){
      if(!e.target.closest('.agi-context-menu')) self.hideContextMenu();
    });
    document.addEventListener('scroll', function(){ self.hideContextMenu(); }, true);
  },

  _bindLongPress: function(){
    var self = this;
    var touchTimer = null;
    document.addEventListener('touchstart', function(e){
      var msgEl = e.target.closest('.agi-msg');
      if(!msgEl) return;
      var msgId = msgEl.getAttribute('data-msgid');
      if(!msgId) return;
      touchTimer = setTimeout(function(){
        touchTimer = null;
        self.showContextMenu({clientX: e.touches[0].clientX, clientY: e.touches[0].clientY}, msgId);
      }, 500);
    }, {passive:true});
    document.addEventListener('touchend', function(){ clearTimeout(touchTimer); touchTimer=null; });
    document.addEventListener('touchmove', function(){ clearTimeout(touchTimer); touchTimer=null; }, {passive:true});
    var chatArea = document.getElementById('agiChatArea');
    if(chatArea){
      chatArea.addEventListener('contextmenu', function(e){
        var msgEl = e.target.closest('.agi-msg');
        if(msgEl){
          e.preventDefault();
          var msgId = msgEl.getAttribute('data-msgid');
          self.showContextMenu({clientX:e.clientX, clientY:e.clientY}, msgId);
        }
      });
    }
  },

  showContextMenu: function(e, msgId){
    this.hideContextMenu();
    var self = this;
    var menu = document.createElement('div');
    menu.className = 'agi-context-menu visible';
    menu.id = 'agiCtxMenu';
    menu.innerHTML =
      '<div class="agi-ctx-item" data-action="copy"><i class="fa-solid fa-copy"></i> 复制</div>' +
      '<div class="agi-ctx-item" data-action="speak"><i class="fa-solid fa-volume-up"></i> 朗读</div>' +
      '<div class="agi-ctx-item" data-action="save"><i class="fa-solid fa-bookmark"></i> 存为词条</div>' +
      '<div class="agi-ctx-item" data-action="multi"><i class="fa-solid fa-check-square"></i> 多选</div>' +
      '<div class="agi-ctx-item danger" data-action="delete"><i class="fa-solid fa-trash"></i> 删除</div>';
    document.body.appendChild(menu);
    var x = e.clientX, y = e.clientY;
    var mw = menu.offsetWidth, mh = menu.offsetHeight;
    if(x + mw > window.innerWidth - 10) x = window.innerWidth - mw - 10;
    if(y + mh > window.innerHeight - 10) y = window.innerHeight - mh - 10;
    menu.style.left = x + 'px';
    menu.style.top = y + 'px';
    menu.addEventListener('click', function(ev){
      var item = ev.target.closest('.agi-ctx-item');
      if(!item) return;
      var action = item.getAttribute('data-action');
      self.hideContextMenu();
      if(action === 'copy') self.copyMessage(msgId);
      else if(action === 'speak') self.speakMessage(msgId);
      else if(action === 'save') self.saveAsWordItem(msgId);
      else if(action === 'multi') self.enterMultiSelect(msgId);
      else if(action === 'delete') self.deleteMessage(msgId);
    });
  },

  hideContextMenu: function(){
    var m = document.getElementById('agiCtxMenu');
    if(m) m.remove();
  },

  copyMessage: function(id){
    var msg = null;
    for(var i=0;i<this.messages.length;i++){
      if(this.messages[i].id === id){ msg = this.messages[i]; break; }
    }
    if(!msg) return;
    var ta = document.createElement('textarea');
    ta.value = msg.content;
    document.body.appendChild(ta);
    ta.select();
    try{ document.execCommand('copy'); }catch(e){}
    ta.remove();
  },

  deleteMessage: function(id){
    this.messages = this.messages.filter(function(m){ return m.id !== id; });
    this.selectedIds.delete(id);
    this.renderMessages();
  },

  enterMultiSelect: function(startId){
    this.multiSelect = true;
    this.selectedIds.clear();
    if(startId) this.selectedIds.add(startId);
    this.renderMessages();
  },

  toggleSelect: function(id){
    if(this.selectedIds.has(id)) this.selectedIds.delete(id);
    else this.selectedIds.add(id);
    this.renderMessages();
  },

  deleteSelected: function(){
    if(this.selectedIds.size === 0) return;
    if(!confirm('确定删除选中的 '+this.selectedIds.size+' 条消息？')) return;
    var self = this;
    this.messages = this.messages.filter(function(m){ return !self.selectedIds.has(m.id); });
    this.selectedIds.clear();
    this.multiSelect = false;
    this.renderMessages();
  },

  exitMultiSelect: function(){
    this.multiSelect = false;
    this.selectedIds.clear();
    this.renderMessages();
  },

  generateImage: function(){
    var prompt = document.getElementById('agiImgPrompt').value.trim();
    if(!prompt){ alert('请输入提示词'); return; }
    // 回退：如果没配图片API，用DeepSeek Key尝试兼容模式
    var useImgUrl = this.settings.imgApiUrl;
    var useImgKey = this.settings.imgApiKey;
    if(!useImgUrl || !useImgKey){
      if(typeof S!=='undefined' && S.keys && S.keys.deepseek){
        useImgKey = S.keys.deepseek;
        useImgUrl = useImgUrl || 'https://api.deepseek.com/v1/images/generations';
      }else if(typeof AGI!=='undefined' && AGI.settings && AGI.settings.apiKey){
        useImgKey = AGI.settings.apiKey;
        useImgUrl = useImgUrl || AGI.settings.apiUrl.replace('/chat/completions','/images/generations');
      }
    }
    if(!useImgUrl || !useImgKey){
      alert('请先在顶部「设置」页配置 DeepSeek API Key，或在 AI助手「设置」页配置图片生成API');
      return;
    }
    var style = document.getElementById('agiImgStyle').value;
    var size = document.getElementById('agiImgSize').value;
    var self = this;
    var useSettings = Object.assign({}, this.settings, {imgApiUrl: useImgUrl, imgApiKey: useImgKey});
    this.abortController = new AbortController();
    fetch('/api/agi/image', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({prompt:prompt, style:style, size:size, settings:useSettings}),
      signal: this.abortController.signal
    }).then(function(r){return r.json();}).then(function(data){
      if(data.error){ alert('生成失败: '+data.error+'\\n\\n提示：DeepSeek可能不支持图片生成，请在AI助手「设置」页配置兼容的图片生成API'); return; }
      if(data.imageData){
        self.currentImageData = data.imageData;
        self.currentImageUrl = 'data:image/png;base64,'+data.imageData;
        var prev = document.getElementById('agiImgPreview');
        var img = document.getElementById('agiImgPreviewImg');
        img.src = self.currentImageUrl;
        prev.classList.add('visible');
        self.imgHistory.unshift({prompt:prompt, style:style, size:size, data:data.imageData, time:Date.now()});
        if(self.imgHistory.length > 20) self.imgHistory = self.imgHistory.slice(0,20);
        self.renderImgHistory();
      }else if(data.imageUrl){
        self.currentImageUrl = data.imageUrl;
        self.currentImageData = '';
        var prev2 = document.getElementById('agiImgPreview');
        var img2 = document.getElementById('agiImgPreviewImg');
        img2.src = self.currentImageUrl;
        prev2.classList.add('visible');
      }
    }).catch(function(e){
      if(e.name !== 'AbortError') alert('请求失败: '+e.message);
    });
  },

  downloadCurrentImage: function(){
    if(!this.currentImageUrl){ alert('没有图片可下载'); return; }
    var a = document.createElement('a');
    a.href = this.currentImageUrl;
    a.download = 'agi_image_'+Date.now()+'.png';
    a.click();
  },

  renderImgHistory: function(){
    var c = document.getElementById('agiImgHistory');
    if(!c) return;
    if(this.imgHistory.length === 0){
      c.innerHTML = '<div style="text-align:center;padding:20px;opacity:.4;font-size:12px">暂无生成记录</div>';
      return;
    }
    var self = this;
    var html = '';
    this.imgHistory.forEach(function(item){
      var thumb = 'data:image/png;base64,'+item.data;
      var timeStr = new Date(item.time).toLocaleString();
      html += '<div class="agi-img-history-item" onclick="AGI.showHistImage(\\''+item.time+'\\')">';
      html += '<img src="'+thumb+'" alt="">';
      html += '<div class="agi-hist-info"><div class="agi-hist-prompt">'+self._escHtml(item.prompt)+'</div>';
      html += '<div class="agi-hist-time">'+timeStr+' · '+item.style+' · '+item.size+'</div></div>';
      html += '</div>';
    });
    c.innerHTML = html;
  },

  showHistImage: function(timeStr){
    var t = parseInt(timeStr);
    for(var i=0;i<this.imgHistory.length;i++){
      if(this.imgHistory[i].time === t){
        this.currentImageData = this.imgHistory[i].data;
        this.currentImageUrl = 'data:image/png;base64,'+this.imgHistory[i].data;
        var prev = document.getElementById('agiImgPreview');
        var img = document.getElementById('agiImgPreviewImg');
        img.src = this.currentImageUrl;
        prev.classList.add('visible');
        return;
      }
    }
  },

  organizeMemory: function(){
    if(!confirm('整理记忆库：\\n将把根目录的图片自动移到 images/，文件移到 files/。\\n确定执行？')) return;
    var self = this;
    fetch('/api/agi/memory/organize')
      .then(function(r){return r.json();})
      .then(function(data){
        if(data.success){
          alert('整理完成！\\n移动图片: '+data.moved_images+' 张\\n移动文件: '+data.moved_files+' 个');
          self.refreshMemory();
          self.refreshAttachList();
        }else{
          alert('整理失败: '+(data.error || '未知错误'));
        }
      }).catch(function(e){
        alert('整理出错: '+e.message);
      });
  },

  refreshMemory: function(){
    var self = this;
    fetch('/api/agi/memory/list?path='+encodeURIComponent(this.memoryCurrentPath))
      .then(function(r){return r.json();})
      .then(function(data){
        if(data.error){ console.warn('memory list error', data.error); return; }
        self.renderMemoryTree();
        self.renderMemoryFiles(data.items||[]);
        var stats = document.getElementById('agiMemStats');
        if(stats) stats.textContent = (data.items||[]).length + ' 项';
        var modeEl = document.getElementById('agiMemMode');
        if(modeEl) modeEl.textContent = self.settings.memoryMode === 'pro' ? '专业模式' : '普通模式';
      }).catch(function(e){ console.warn('memory refresh failed', e); });
  },

  renderMemoryTree: function(){
    var tree = document.getElementById('agiMemTree');
    if(!tree) return;
    var html = '';
    html += '<div class="agi-memory-folder'+(this.memoryCurrentPath==='/'?' active':'')+'" onclick="AGI.navigateFolder(\\'/\\')"><i class="fa-solid fa-hdd"></i> 根目录</div>';
    html += '<div class="agi-memory-folder'+(this.memoryCurrentPath==='/files'?' active':'')+'" onclick="AGI.navigateFolder(\\'/files\\')"><i class="fa-solid fa-folder"></i> files/</div>';
    html += '<div class="agi-memory-folder'+(this.memoryCurrentPath==='/images'?' active':'')+'" onclick="AGI.navigateFolder(\\'/images\\')"><i class="fa-solid fa-folder"></i> images/</div>';
    tree.innerHTML = html;
  },

  renderMemoryFiles: function(items){
    var list = document.getElementById('agiMemFileList');
    if(!list) return;
    if(items.length === 0){
      list.innerHTML = '<div style="text-align:center;padding:40px;opacity:.4;font-size:13px"><i class="fa-solid fa-folder-open" style="font-size:32px"></i><div style="margin-top:8px">空文件夹</div></div>';
      return;
    }
    var self = this;
    var html = '';
    items.sort(function(a,b){
      if(a.isDir !== b.isDir) return a.isDir ? -1 : 1;
      return (a.name||'').localeCompare(b.name||'');
    }).forEach(function(item){
      var icon = item.isDir ? '<i class="fa-solid fa-folder" style="color:#f59e0b"></i>' : self._fileIcon(item.name);
      var sizeStr = item.isDir ? '--' : (Math.round(item.size/1024*10)/10)+'KB';
      var mtimeStr = '';
      if(item.mtime){
        var d = new Date(item.mtime);
        var y = d.getFullYear();
        var mo = String(d.getMonth()+1).padStart(2,'0');
        var da = String(d.getDate()).padStart(2,'0');
        var h = String(d.getHours()).padStart(2,'0');
        var mi = String(d.getMinutes()).padStart(2,'0');
        mtimeStr = y+'-'+mo+'-'+da+' '+h+':'+mi;
      }
      html += '<div class="agi-memory-file-item">';
      html += '<div class="agi-file-icon">'+icon+'</div>';
      html += '<div class="agi-file-info"><div class="agi-file-name">'+self._escHtml(item.name)+'</div>';
      html += '<div class="agi-file-meta">'+sizeStr+' · '+mtimeStr+'</div></div>';
      html += '<div style="display:flex;gap:4px;flex-shrink:0">';
      if(item.isDir){
        html += '<button class="agi-btn agi-btn-secondary agi-btn-sm" onclick="AGI.navigateFolder(\\''+item.path+'\\')"><i class="fa-solid fa-arrow-right"></i></button>';
      }else{
        var ext = (item.name||'').split('.').pop().toLowerCase();
        var isImg = ['png','jpg','jpeg','gif','webp','bmp'].indexOf(ext) >= 0;
        if(isImg){
          html += '<button class="agi-btn agi-btn-secondary agi-btn-sm" title="发送到对话" onclick="AGI.sendImageToChat(\\''+item.path+'\\',\\''+self._escHtml(item.name)+'\\')"><i class="fa-solid fa-paper-plane"></i></button>';
        }
        html += '<button class="agi-btn agi-btn-secondary agi-btn-sm" onclick="AGI.previewFile(\\''+item.path+'\\')"><i class="fa-solid fa-eye"></i></button>';
        html += '<button class="agi-btn agi-btn-secondary agi-btn-sm" onclick="AGI.exportFile(\\''+item.path+'\\')"><i class="fa-solid fa-download"></i></button>';
      }
      html += '<button class="agi-btn agi-btn-danger agi-btn-sm" onclick="AGI.deleteFile(\\''+item.path+'\\')"><i class="fa-solid fa-trash"></i></button>';
      html += '</div></div>';
    });
    list.innerHTML = html;
  },

  _fileIcon: function(name){
    var ext = (name||'').split('.').pop().toLowerCase();
    if(['png','jpg','jpeg','gif','webp','bmp'].indexOf(ext) >= 0) return '<i class="fa-solid fa-file-image" style="color:#00b0ff"></i>';
    if(['mp3','wav','ogg','flac','m4a','aac'].indexOf(ext) >= 0) return '<i class="fa-solid fa-file-audio" style="color:#00d4aa"></i>';
    if(['mp4','webm','mov','avi'].indexOf(ext) >= 0) return '<i class="fa-solid fa-file-video" style="color:#ef4444"></i>';
    if(['txt','md','json','js','py','html','css','xml'].indexOf(ext) >= 0) return '<i class="fa-solid fa-file-code" style="color:#c792ea"></i>';
    return '<i class="fa-solid fa-file" style="color:#888"></i>';
  },

  navigateFolder: function(path){
    this.memoryCurrentPath = path;
    this.refreshMemory();
  },

  createFolder: function(){
    var name = prompt('新建文件夹名称:');
    if(!name || !name.trim()) return;
    var fullPath = (this.memoryCurrentPath === '/' ? '' : this.memoryCurrentPath) + '/' + name.trim();
    var self = this;
    fetch('/api/agi/memory/mkdir?path='+encodeURIComponent(fullPath))
      .then(function(r){return r.json();})
      .then(function(data){
        if(data.error){ alert('创建失败: '+data.error); return; }
        self.refreshMemory();
      }).catch(function(e){ alert('请求失败: '+e.message); });
  },

  uploadSelectedFiles: function(ev){
    var files = ev.target.files;
    if(!files || files.length === 0) return;
    var self = this;
    var remaining = files.length;
    Array.prototype.forEach.call(files, function(file){
      var fd = new FormData();
      fd.append('file', file);
      fd.append('path', self.memoryCurrentPath);
      fetch('/api/agi/memory/upload', {method:'POST', body:fd})
        .then(function(r){return r.json();})
        .then(function(data){
          remaining--;
          if(data.error) console.warn('upload failed', data.error);
          if(remaining <= 0) self.refreshMemory();
        }).catch(function(e){
          remaining--;
          if(remaining <= 0) self.refreshMemory();
        });
    });
    ev.target.value = '';
  },

  deleteFile: function(path){
    if(!confirm('确定删除？此操作不可恢复。')) return;
    var self = this;
    fetch('/api/agi/memory/delete?path='+encodeURIComponent(path))
      .then(function(r){return r.json();})
      .then(function(data){
        if(data.error){ alert('删除失败: '+data.error); return; }
        self.refreshMemory();
      }).catch(function(e){ alert('请求失败: '+e.message); });
  },

  sendImageToChat: function(path, name){
    // 从记忆库把图片作为附件添加到对话输入框
    var imgUrl = '/api/agi/memory/file?path=' + encodeURIComponent(path);
    // 检查是否已存在
    for(var i=0; i<selectedAttachments.length; i++){
      if(selectedAttachments[i].url === imgUrl){
        alert('这张图已经在输入框里了');
        return;
      }
    }
    selectedAttachments.push({
      file: null,
      name: name,
      size: 0,
      type: 'image',
      url: imgUrl,
      previewUrl: imgUrl
    });
    this.renderSelectedAttachments();
    // 切到对话 Tab
    var chatTab = document.querySelector('.agi-tab[data-tab="chat"]');
    if(chatTab) chatTab.click();
    // 滚动到输入框
    var input = document.getElementById('agiInput');
    if(input) input.scrollIntoView({behavior:'smooth', block:'center'});
  },

  previewFile: function(path){
    var ext = (path||'').split('.').pop().toLowerCase();
    var isImage = ['png','jpg','jpeg','gif','webp','bmp'].indexOf(ext) >= 0;
    var isAudio = ['mp3','wav','ogg','flac','m4a','aac'].indexOf(ext) >= 0;
    var isText = ['txt','md','json','js','py','html','css','xml','log'].indexOf(ext) >= 0;
    var overlay = document.getElementById('agiModalOverlay');
    var modal = document.getElementById('agiModalContent');
    if(!overlay || !modal) return;
    var self = this;
    if(isImage){
      modal.innerHTML = '<img src="/api/agi/memory/download?path='+encodeURIComponent(path)+'" alt="preview">';
      overlay.classList.add('visible');
    }else if(isAudio){
      modal.innerHTML = '<div style="font-size:14px;margin-bottom:10px">'+this._escHtml(path.split('/').pop())+'</div><audio controls src="/api/agi/memory/download?path='+encodeURIComponent(path)+'"></audio>';
      overlay.classList.add('visible');
    }else if(isText){
      fetch('/api/agi/memory/read?path='+encodeURIComponent(path))
        .then(function(r){return r.json();})
        .then(function(data){
          if(data.error){ modal.innerHTML = '<div>读取失败: '+data.error+'</div>'; }
          else{ modal.innerHTML = '<div style="font-size:14px;margin-bottom:10px">'+self._escHtml(path.split('/').pop())+'</div><pre>'+self._escHtml(data.content||'')+'</pre>'; }
          overlay.classList.add('visible');
        });
    }else{
      alert('此文件类型不支持在线预览');
    }
  },

  exportFile: function(path){
    var a = document.createElement('a');
    a.href = '/api/agi/memory/download?path='+encodeURIComponent(path);
    a.download = path.split('/').pop();
    a.click();
  },

  stopAllFetches: function(){
    if(this.abortController){
      try{ this.abortController.abort(); }catch(e){}
      this.abortController = null;
    }
    this.hideContextMenu();
    this.exitMultiSelect();
  }
};

// AGI多选操作栏 + 模态框
(function(){
  if(document.getElementById('agiMultiBar')) return;
  var bar = document.createElement('div');
  bar.className = 'agi-multi-bar';
  bar.id = 'agiMultiBar';
  bar.innerHTML = '<span style="font-size:13px" id="agiMultiCount">已选 0 项</span><div style="display:flex;gap:8px"><button class="agi-btn agi-btn-danger" onclick="AGI.deleteSelected()"><i class="fa-solid fa-trash"></i> 删除选中</button><button class="agi-btn agi-btn-secondary" onclick="AGI.exitMultiSelect()"><i class="fa-solid fa-xmark"></i> 取消多选</button></div>';
  document.body.appendChild(bar);
  var overlay = document.createElement('div');
  overlay.className = 'agi-modal-overlay';
  overlay.id = 'agiModalOverlay';
  overlay.onclick = function(e){ if(e.target === overlay) overlay.classList.remove('visible'); };
  overlay.innerHTML = '<div class="agi-modal" id="agiModalContent"></div>';
  document.body.appendChild(overlay);
})();

// 初始化AGI
setTimeout(function(){ try{ AGI.init(); }catch(e){ console.warn('AGI init failed', e); } }, 800);
</script>
'''

    # 注入CSS和JS
    html = html.replace('</style>', agi_css + '\n</style>')
    html = html.replace('</head>', terminal_css + '</head>')
    html = html.replace('</body>', terminal_js + '\n' + agi_js + '</body>')

    # ===== 功能模块注入 =====
    try:
        from features import get_all_css, get_all_js, get_all_html
        features_css = get_all_css()
        features_js = get_all_js()
        features_html = get_all_html()
        # CSS要用<style>标签包起来，JS要用<script>标签包起来
        html = html.replace("</style>", "<style>" + features_css + "</style>\n</style>")
        html = html.replace("</body>", features_html + "\n<script>" + features_js + "</script>\n</body>")
        print("✅ 功能模块已注入")
    except Exception as _feat_err:
        print(f"⚠️ 功能模块注入失败: {_feat_err}")
    
    # ===== 统一语音交互系统注入 =====
    try:
        import voice_system_inject as _vs
        html = html.replace('</head>', _vs.voice_system_css + '\n</head>')
        html = html.replace('</body>', _vs.voice_system_html + '\n' + _vs.voice_system_js + '\n</body>')
        print("✅ 语音交互系统已注入")
    except Exception as _vs_err:
        print(f"❌ 语音系统注入失败: {_vs_err}")
        print("❌ 语音系统是核心功能，无法继续生成。请检查 voice_system_inject.py 是否存在。")
        import sys
        sys.exit(1)
    
    with open(CONFIG["HTML_FILE"], 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"✅ 已生成 {CONFIG['HTML_FILE']} ({len(html)} 字符)")


# ====================== 功能模块（features）加载与路由 ======================
_features_parent = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.nomedia')
if os.path.isdir(os.path.join(_features_parent, 'features')) and _features_parent not in sys.path:
    sys.path.insert(0, _features_parent)


class _FeatureApp:
    """功能模块运行容器：提供 routes 与 config"""
    def __init__(self):
        self.routes = []
        self.config = {
            'DATA_DIR': os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data'),
            'BASE_DIR': os.path.dirname(os.path.abspath(__file__)),
        }


feature_app = _FeatureApp()
_feature_loaded = []
try:
    import features as _features_pkg
    _feature_loaded = _features_pkg.load_all_features(feature_app)
    print('✅ 功能模块加载 %d 个: %s' % (len(_feature_loaded), ', '.join(_feature_loaded)))
except Exception as _fe:
    print('⚠️ 功能模块加载失败: %s' % _fe)


# ===== 极速缓存：本地缓存文件与分片服务（由 video_cache 功能模块写入） =====
_VC_BAD = set('/' + chr(92) + ':*?' + chr(34) + '<>|' + chr(13) + chr(10) + chr(9) + ' ')


def _vc_cache_root():
    base = None
    try:
        base = (getattr(app, 'config', {}) or {}).get('DATA_DIR')
    except Exception:
        base = None
    if not base:
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
    return os.path.join(base, 'video_cache')


def _vc_safe_name(s):
    s = (s or '').strip()
    out = ''.join((c if c not in _VC_BAD else '_') for c in s)
    out = out.strip('. _')
    return (out[:60] or 'x')


def _vc_send_file(handler, path, ctype):
    """带 Range 支持的本机文件响应（本地缓存播放/拖动需要）"""
    size = os.path.getsize(path)
    start = 0
    end = size - 1
    code = 200
    rng = handler.headers.get('Range')
    if rng and rng.startswith('bytes='):
        try:
            part = rng.split('=', 1)[1].split(',')[0].strip()
            a, _, b = part.partition('-')
            if a:
                start = int(a)
                if b:
                    end = int(b)
            elif b:
                start = max(0, size - int(b))
            if start > end or start >= size:
                handler.send_response(416)
                handler.send_header('Content-Range', 'bytes */%d' % size)
                handler.end_headers()
                return
            end = min(end, size - 1)
            code = 206
        except Exception:
            start, end, code = 0, size - 1, 200
    length = end - start + 1
    handler.send_response(code)
    handler.send_header('Content-Type', ctype)
    handler.send_header('Accept-Ranges', 'bytes')
    handler.send_header('Content-Length', str(length))
    if code == 206:
        handler.send_header('Content-Range', 'bytes %d-%d/%d' % (start, end, size))
    handler.end_headers()
    with open(path, 'rb') as f:
        f.seek(start)
        left = length
        while left > 0:
            chunk = f.read(min(256 * 1024, left))
            if not chunk:
                break
            try:
                handler.wfile.write(chunk)
            except Exception:
                break
            left -= len(chunk)


def _vc_media_serve(handler):
    """GET /api/video_cache/seg|media|playlist ... 本地缓存文件的播放出口"""
    from urllib.parse import urlparse, parse_qs
    try:
        u = urlparse(handler.path)
        qs = parse_qs(u.query)
        title = _vc_safe_name(qs.get('t', [''])[0])
        ep = _vc_safe_name(qs.get('e', [''])[0])
        root = os.path.realpath(_vc_cache_root())
        base = os.path.realpath(os.path.join(root, title, ep))
        if not base.startswith(root + os.sep):
            handler._send_json({'success': False, 'error': '路径不合法'}, 400)
            return
        if u.path.startswith('/api/video_cache/playlist'):
            pl = os.path.join(base, 'local.m3u8')
            if not os.path.isfile(pl):
                handler._send_json({'success': False, 'error': '本地播放列表不存在'}, 404)
                return
            _vc_send_file(handler, pl, 'application/vnd.apple.mpegurl')
            return
        if u.path.startswith('/api/video_cache/seg'):
            try:
                i = int(qs.get('i', ['0'])[0])
            except Exception:
                i = 0
            seg = os.path.join(base, 'seg_%05d.ts' % i)
            if not os.path.isfile(seg):
                handler.send_response(404)
                handler.end_headers()
                return
            _vc_send_file(handler, seg, 'video/mp2t')
            return
        # /api/video_cache/media?t=&e=&f=
        fname = _vc_safe_name(qs.get('f', [''])[0])
        if not fname:
            handler._send_json({'success': False, 'error': '缺少文件名'}, 400)
            return
        target = os.path.realpath(os.path.join(base, fname))
        if not target.startswith(base + os.sep) or not os.path.isfile(target):
            handler._send_json({'success': False, 'error': '缓存文件不存在'}, 404)
            return
        low = target.lower()
        ctype = 'video/mp4'
        if low.endswith('.ts'):
            ctype = 'video/mp2t'
        elif low.endswith('.m3u8'):
            ctype = 'application/vnd.apple.mpegurl'
        _vc_send_file(handler, target, ctype)
    except Exception as e:
        try:
            handler._send_json({'success': False, 'error': str(e)}, 500)
        except Exception:
            pass


class Handler(SimpleHTTPRequestHandler):
    # 视频搜索结果缓存（类级，跨请求共享）：keyword|page -> {time, result}
    _video_cache = {}
    _video_lock = threading.Lock()  # 多线程下保护视频缓存
    _CACHE_TTL = 300  # 5分钟

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=os.getcwd(), **kwargs)
    
    def translate_path(self, path):
        return super().translate_path(unquote(path))
    
    def _client_is_local(self):
        try:
            return self.client_address[0] in ('127.0.0.1', '::1', 'localhost')
        except Exception:
            return False

    def _auth_ok(self):
        """危险接口鉴权：本机放行；其他来源需 token（FXL_TOKEN 或启动时生成）"""
        if self._client_is_local():
            return True
        token = os.environ.get('FXL_TOKEN') or globals().get('AUTH_TOKEN')
        if not token:
            return False
        from urllib.parse import urlparse, parse_qs
        supplied = parse_qs(urlparse(self.path).query).get('token', [''])[0] \
                   or self.headers.get('X-Auth-Token', '')
        return bool(supplied) and supplied == token

    def _guard(self):
        if not self._auth_ok():
            self._send_json({'error': '未授权：该接口仅限本机访问，或需正确的 token（?token= / X-Auth-Token）'}, 403)
            return False
        return True

    def _read_json_body(self):
        try:
            length = int(self.headers.get('Content-Length', 0) or 0)
            if length <= 0:
                return {}
            raw = self.rfile.read(length)
            try:
                return json.loads(raw.decode('utf-8'))
            except Exception:
                return {}
        except Exception:
            return {}

    def _feature_dispatch(self, method):
        """把请求分派给 features 模块注册的路由（init(app) 写入 app.routes）"""
        routes = getattr(feature_app, 'routes', None)
        if not routes:
            return False
        import inspect
        from urllib.parse import urlparse, parse_qs
        path = urlparse(self.path).path
        body = None
        for m, route_path, fn in routes:
            if m != method or route_path != path:
                continue
            try:
                params = list(inspect.signature(fn).parameters.values())[1:]
                if method == 'GET':
                    qs = parse_qs(urlparse(self.path).query)
                    args = []
                    for p in params:
                        if p.name in qs:
                            args.append(qs[p.name][0])
                        elif p.default is not inspect.Parameter.empty:
                            args.append(p.default)
                        else:
                            args.append(None)
                    result = fn(feature_app, *args)
                else:
                    if body is None:
                        body = self._read_json_body()
                    if not params:
                        result = fn(feature_app)
                    else:
                        args = []
                        for p in params:
                            if p.name in ('data', 'payload', 'body'):
                                args.append(body)
                            elif p.name in body:
                                args.append(body[p.name])
                            elif p.default is not inspect.Parameter.empty:
                                args.append(p.default)
                            else:
                                args.append(None)
                        result = fn(feature_app, *args)
                if result is None:
                    result = {'success': True}
                self._send_json(result if isinstance(result, (dict, list)) else {'result': result})
            except Exception as e:
                self._send_json({'error': str(e)}, 500)
            return True
        return False

    def send_response(self, code, message=None):
        # 恢复标准响应头（含 Server / Date），不再手写状态行
        self.log_request(code)
        self.send_response_only(code, message)
        self.send_header('Server', self.version_string())
        self.send_header('Date', self.date_time_string())

    def send_head(self):
        path = self.translate_path(self.path)
        if os.path.isdir(path):
            return super().send_head()
        ctype = mimetypes.guess_type(path)[0] or 'application/octet-stream'
        try:
            f = open(path, 'rb')
            fs = os.fstat(f.fileno())
            size = fs[6]
            start, end = 0, size - 1
            rng = None
            range_header = self.headers.get('Range')
            if range_header and range_header.startswith('bytes='):
                try:
                    spec = range_header[len('bytes='):].split(',')[0].strip()
                    s, _, e = spec.partition('-')
                    if s == '' and e:
                        start = max(0, size - int(e)); end = size - 1
                    else:
                        start = int(s)
                        end = int(e) if e else size - 1
                    if size == 0 or start < 0 or start >= size or end < start:
                        raise ValueError('range out of bounds')
                    end = min(end, size - 1)
                    rng = (start, end)
                except Exception:
                    rng = None
            if rng is not None:
                start, end = rng
                self.send_response(206)
                self.send_header('Content-Type', ctype)
                self.send_header('Accept-Ranges', 'bytes')
                self.send_header('Content-Range', 'bytes %d-%d/%d' % (start, end, size))
                self.send_header('Content-Length', str(end - start + 1))
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                f.seek(start)
                return _LimitedReader(f, end - start + 1)
            self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Content-Length', str(size))
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            return f
        except FileNotFoundError:
            self.send_error(404, "Not found")
            return None
        except IsADirectoryError:
            self.send_error(403, "Forbidden")
            return None
        except Exception as e:
            self.send_error(500, str(e))
            return None
    
    def do_GET(self):
        if self._feature_dispatch('GET'):
            return
        if self.path.startswith('/api/video_cache/seg') or self.path.startswith('/api/video_cache/media') or self.path.startswith('/api/video_cache/playlist'):
            _vc_media_serve(self)
            return
        if self.path.startswith('/api/search_music?'):
            self._search_music()
            return
        if self.path.startswith('/api/lyric?'):
            self._search_lyric()
            return
        if self.path.startswith('/api/download_song?'):
            self._download_song()
            return
        if self.path.startswith('/api/video/settings'):
            self._video_settings_get()
            return
        if self.path.startswith('/api/video/test_source'):
            if self._guard():
                self._video_test_source()
            return
        if self.path.startswith('/api/download_video'):
            self._download_video()
            return
        if self.path.startswith('/api/search_video?'):
            self._search_video()
            return
        if self.path.startswith('/api/video_sources?'):
            self._video_sources_all()
            return
        if self.path.startswith('/api/harness/list'):
            self._harness_list()
            return
        if self.path.startswith('/api/harness/file'):
            self._harness_file()
            return
        if self.path.startswith('/api/dsh/list'):
            self._dsh_list()
            return
        if self.path.startswith('/api/dsh/file'):
            self._dsh_file()
            return
        if self.path.startswith('/api/dsh/tasks'):
            self._dsh_tasks()
            return
        if self.path.startswith('/api/dsh/run'):
            if self._guard(): self._dsh_run()
            return
        if self.path.startswith('/api/dsh/task_log'):
            self._dsh_task_log()
            return
        if self.path.startswith('/api/dsh/deploy_step'):
            if self._guard(): self._dsh_deploy_step()
            return
        if self.path.startswith('/api/dsh/deploy'):
            self._dsh_deploy()
            return
        if self.path.startswith('/api/dsh/chat'):
            self._dsh_chat()
            return
        if self.path.startswith('/api/dsh/agents'):
            self._dsh_agents()
            return
        if self.path.startswith('/api/terminal/exec'):
            if self._guard(): self._terminal_exec()
            return
        if self.path.startswith('/api/terminal/init'):
            if self._guard(): self._terminal_init()
            return
        if self.path.startswith('/api/tts?'):
            self._tts()
            return
        # ===== AGI 记忆库 GET 路由 =====
        if self.path.startswith('/api/agi/memory/list'):
            self._agi_memory_list()
            return
        if self.path.startswith('/api/agi/memory/file'):
            self._agi_memory_file()
            return
        if self.path.startswith('/api/agi/memory/delete'):
            self._agi_memory_delete()
            return
        if self.path.startswith('/api/agi/memory/mkdir'):
            self._agi_memory_mkdir()
            return
        if self.path.startswith('/api/agi/memory/organize'):
            self._agi_memory_organize()
            return
        if self.path.startswith('/api/agi/memory/read'):
            self._agi_memory_read()
            return
        if self.path.startswith('/api/agi/memory/download'):
            self._agi_memory_download()
            return
        super().do_GET()
    
    def _search_lyric(self):
        try:
            from urllib.parse import urlparse, parse_qs, quote
            qs = parse_qs(urlparse(self.path).query)
            song = qs.get('song', [''])[0]
            if not song:
                self._send_json({'error': '参数错误'}, 400)
                return
            
            # 从网易云音乐搜索歌词
            import urllib.request
            import json
            
            # 1. 搜索歌曲
            search_url = f"https://music.163.com/api/search/get/web?s={quote(song)}&type=1&limit=5"
            req = urllib.request.Request(search_url, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': 'https://music.163.com/'
            })
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode('utf-8'))
            
            if not data.get('result') or not data['result'].get('songs'):
                self._send_json({'lyric': '', 'error': '未找到歌曲'})
                return
            
            # 取第一首歌
            song_id = data['result']['songs'][0]['id']
            
            # 2. 获取歌词
            lyric_url = f"https://music.163.com/api/song/lyric?id={song_id}&lv=1&kv=1&tv=-1"
            req2 = urllib.request.Request(lyric_url, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': 'https://music.163.com/'
            })
            with urllib.request.urlopen(req2, timeout=5) as resp2:
                data2 = json.loads(resp2.read().decode('utf-8'))
            
            lrc = data2.get('lrc', {}).get('lyric', '')
            self._send_json({'lyric': lrc, 'song': data['result']['songs'][0].get('name', ''), 'artist': data['result']['songs'][0].get('artists', [{}])[0].get('name', '')})
            
        except Exception as e:
            self._send_json({'lyric': '', 'error': str(e)})
    
    def _download_song(self):
        try:
            from urllib.parse import urlparse, parse_qs
            import urllib.request
            import os
            
            parsed = urlparse(self.path)
            params = parse_qs(parsed.query)
            url = params.get('url', [''])[0]
            name = params.get('name', ['download'])[0]
            
            if not url:
                self._send_json({'success': False, 'error': '缺少url参数'})
                return
            
            # 清理文件名
            import re
            name = re.sub(r'[\\/:*?"<>|]', '', name)
            if not name.endswith('.mp3'):
                name += '.mp3'
            
            # 保存目录
            save_dir = './music'
            os.makedirs(save_dir, exist_ok=True)
            save_path = os.path.join(save_dir, name)
            
            # 下载文件
            urllib.request.urlretrieve(url, save_path)
            
            self._send_json({
                'success': True,
                'path': save_path,
                'name': name
            })
        except Exception as e:
            self._send_json({'success': False, 'error': str(e)})

    def _search_music(self):
        try:
            from urllib.parse import urlparse, parse_qs, quote
            qs = parse_qs(urlparse(self.path).query)
            keyword = qs.get('keyword', [''])[0]
            offset = int(qs.get('offset', ['0'])[0])
            limit = int(qs.get('limit', ['20'])[0])
            if not keyword:
                self._send_json({'error': '参数错误'}, 400)
                return
            
            import urllib.request
            import json
            
            # 搜索歌曲，支持分页
            search_url = f"https://music.163.com/api/search/get/web?s={quote(keyword)}&type=1&limit={limit}&offset={offset}"
            req = urllib.request.Request(search_url, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': 'https://music.163.com/'
            })
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode('utf-8'))
            
            if not data.get('result') or not data['result'].get('songs'):
                self._send_json({'songs': [], 'total': 0, 'offset': offset, 'hasMore': False})
                return
            
            songs = []
            for s in data['result']['songs']:
                song_id = s['id']
                song_name = s['name']
                artist = s['artists'][0]['name'] if s.get('artists') else '未知歌手'
                album = s['album']['name'] if s.get('album') else '未知专辑'
                duration = s.get('duration', 0) // 1000
                play_url = f"https://music.163.com/song/media/outer/url?id={song_id}.mp3"
                pic_url = s['album']['picUrl'] if s.get('album') and s['album'].get('picUrl') else ''
                
                songs.append({
                    'id': song_id,
                    'name': song_name,
                    'artist': artist,
                    'album': album,
                    'duration': duration,
                    'url': play_url,
                    'pic': pic_url
                })
            
            total = data['result'].get('songCount', len(songs))
            hasMore = (offset + len(songs)) < total
            
            self._send_json({
                'songs': songs,
                'total': total,
                'offset': offset,
                'hasMore': hasMore,
                'keyword': keyword
            })
        except Exception as e:
            self._send_json({'songs': [], 'error': str(e), 'hasMore': False})
    
    def _search_video(self):
        """在线影视搜索：并发聚合全部启用源，合并去重后按页返回。"""
        try:
            from urllib.parse import urlparse, parse_qs
            import urllib.request
            import json as _json
            import re as _re
            from concurrent.futures import ThreadPoolExecutor, as_completed

            qs = parse_qs(urlparse(self.path).query)
            keyword = (qs.get('keyword', [''])[0] or '').strip()
            if isinstance(keyword, bytes):
                keyword = keyword.decode('utf-8', 'replace')

            try:
                page = max(1, int(qs.get('page', ['1'])[0]))
            except (TypeError, ValueError):
                self._send_json({'error': '参数错误：page 必须为整数'}, 400)
                return

            settings = self._load_video_settings()
            try:
                limit = int(qs.get('limit', ['0'])[0] or 0) or int(settings.get('pageSize', 20))
            except (TypeError, ValueError):
                limit = int(settings.get('pageSize', 20))
            limit = min(max(limit, 1), 60)
            include_short = (qs.get('include_short', ['0'])[0] == '1')

            if not keyword:
                self._send_json({'code': 200, 'keyword': '', 'page': page, 'limit': limit, 'total': 0, 'videos': []})
                return

            cache_key = 'q:%s|%d|%d|%d' % (keyword, page, limit, 1 if include_short else 0)
            with self.__class__._video_lock:
                cached = self.__class__._video_cache.get(cache_key)
            if cached and (time.time() - cached['time']) < self.__class__._CACHE_TTL:
                print('[视频搜索] 命中缓存: %s 第%d页' % (keyword, page))
                self._send_json(cached['result'])
                return

            sources = self._enabled_video_sources(settings)
            timeout = float(settings.get('timeout', 8) or 8)
            workers = int(settings.get('concurrency', 6) or 6)
            per_source = int(settings.get('maxPerSource', 20) or 20)

            def fetch(src):
                try:
                    api_url = build_video_api_url(src.get('url', ''), keyword)
                    req = urllib.request.Request(api_url, headers={
                        'User-Agent': 'Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36'
                    })
                    with urllib.request.urlopen(req, timeout=timeout) as resp:
                        data = _json.loads(resp.read().decode('utf-8', 'replace'))
                    return list(data.get('list') or [])
                except Exception as e:
                    print('[视频搜索] 源 %s 失败: %s' % (src.get('name') or src.get('url'), e))
                    return []

            # 并发请求全部启用源；按设置里的源顺序归集，保证分页顺序稳定
            done = {}
            with ThreadPoolExecutor(max_workers=max(1, min(workers, len(sources)))) as executor:
                futures = {executor.submit(fetch, s): i for i, s in enumerate(sources)}
                try:
                    for fut in as_completed(futures, timeout=max(12.0, timeout * 2)):
                        idx = futures[fut]
                        try:
                            done[idx] = fut.result()
                        except Exception:
                            done[idx] = []
                except Exception as e:
                    print('[视频搜索] 聚合等待超时，使用已完成的部分结果: %s' % e)

            all_videos = []
            seen_ids = set()
            for i in range(len(sources)):
                for item in (done.get(i) or [])[:per_source]:
                    title = item.get('vod_name') or '未知'
                    # 过滤短剧（短剧专区 include_short=1 时不过滤）
                    if (not include_short) and ('短剧' in title or item.get('vod_class') == '短剧' or item.get('type_name') == '短剧'):
                        continue
                    year = item.get('vod_year') or ''
                    dedup_key = title + '|' + str(year)
                    if dedup_key in seen_ids:
                        continue
                    seen_ids.add(dedup_key)
                    content = item.get('vod_content', '') or ''
                    content = _re.sub(r'<[^>]+>', '', content)[:150]
                    all_videos.append({
                        'id': str(len(all_videos)),
                        'title': title,
                        'author': item.get('type_name', ''),
                        'desc': content,
                        'cover': item.get('vod_pic', ''),
                        'rating': item.get('vod_score', '暂无'),
                        'year': year,
                        'episodes': parse_vod_play_url(item.get('vod_play_url', '')),
                        'actor': item.get('vod_actor', ''),
                        'director': item.get('vod_director', ''),
                        'area': item.get('vod_area', ''),
                        'lang': item.get('vod_lang', ''),
                        'remarks': item.get('vod_remark', ''),
                        'total': item.get('vod_total', ''),
                    })

            total = len(all_videos)
            start = (page - 1) * limit
            videos = all_videos[start:start + limit]
            result = {
                'code': 200,
                'keyword': keyword,
                'page': page,
                'limit': limit,
                'total': total,
                'videos': videos,
            }
            # 写入缓存（只缓存非空结果，避免空结果占用）
            if videos:
                with self.__class__._video_lock:
                    self.__class__._video_cache[cache_key] = {'time': time.time(), 'total': total, 'result': result}
                    if len(self.__class__._video_cache) > 300:
                        old_keys = sorted(self.__class__._video_cache.keys(),
                                          key=lambda k: self.__class__._video_cache[k]['time'])[:80]
                        for k in old_keys:
                            self.__class__._video_cache.pop(k, None)
            print('[视频搜索] %s 第%d页：聚合 %d 个源，共 %d 条' % (keyword, page, len(sources), total))
            self._send_json(result)
        except Exception as e:
            print('[视频搜索] 错误: %s' % e)
            self._send_json({'code': 500, 'error': str(e)})

    def _video_sources_all(self):
        """获取某部剧的全部播放源资源（多源资源库）：
        并发请求所有采集源，收集每个源返回的该剧播放资源，
        用于播放器的【播放源资源库】切换。按标题缓存12小时。
        """
        try:
            from urllib.parse import urlparse, parse_qs
            import urllib.request
            import json as _json
            from concurrent.futures import ThreadPoolExecutor, as_completed

            qs = parse_qs(urlparse(self.path).query)
            keyword = (qs.get('keyword', [''])[0] or '').strip()
            if isinstance(keyword, bytes):
                keyword = keyword.decode('utf-8', 'replace')
            if not keyword:
                self._send_json({'code': 200, 'keyword': '', 'sources': []})
                return

            force = qs.get('force', ['0'])[0] == '1'

            # 多源资源库缓存：keyword -> {time, sources}，12小时（force=1 绕过缓存强制刷新）
            cache_key = 'src:' + keyword
            if not force:
                with self.__class__._video_lock:
                    cached = self.__class__._video_cache.get(cache_key)
                if cached and (time.time() - cached['time']) < 43200:
                    print('[多源资源库] 命中缓存: %s' % keyword)
                    self._send_json(cached['result'])
                    return

            settings = self._load_video_settings()
            # 资源库按设置里的全部源尝试（含未启用项），方便用户手动换源
            sources_cfg = self._enabled_video_sources(settings, only_enabled=False)
            timeout = float(settings.get('timeout', 8) or 8)
            workers = int(settings.get('concurrency', 6) or 6)

            def fetch_source(src):
                name = src.get('name')
                url = src.get('url')
                try:
                    api_url = build_video_api_url(url, keyword)
                    req = urllib.request.Request(api_url, headers={
                        'User-Agent': 'Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36'
                    })
                    with urllib.request.urlopen(req, timeout=timeout) as resp:
                        data = _json.loads(resp.read().decode('utf-8', 'replace'))
                    lst = data.get('list') or []
                except Exception as e:
                    print('[多源资源库] 源 %s 失败: %s' % (name, e))
                    return {'name': name, 'url': url, 'status': 'fail', 'episodes': []}

                # 标题模糊匹配目标剧集
                match = None
                for item in lst:
                    title = (item.get('vod_name') or '')
                    if title and (title == keyword or title in keyword or keyword in title):
                        match = item
                        break
                if not match and lst:
                    match = lst[0]
                if not match:
                    return {'name': name, 'url': url, 'status': 'empty', 'episodes': []}

                episodes = parse_vod_play_url(match.get('vod_play_url', ''))
                if not episodes:
                    return {'name': name, 'url': url, 'status': 'empty', 'episodes': []}

                # 提取完整元信息，供播放器回填标签（年份/地区/类型/语言/评分/简介/演员）
                meta = {
                    'year': str(match.get('vod_year', '') or ''),
                    'area': str(match.get('vod_area', '') or ''),
                    'type': str(match.get('type_name', '') or ''),
                    'lang': str(match.get('vod_lang', '') or ''),
                    'score': str(match.get('vod_score', '') or ''),
                    'remarks': str(match.get('vod_remarks', '') or ''),
                    'total': str(match.get('vod_total', '') or ''),
                    'desc': str(match.get('vod_content', '') or ''),
                    'actor': str(match.get('vod_actor', '') or ''),
                    'director': str(match.get('vod_director', '') or ''),
                    'cover': str(match.get('vod_pic', '') or '')
                }
                return {'name': name, 'url': url, 'status': 'ok', 'episodes': episodes,
                        'cover': match.get('vod_pic', ''), 'meta': meta}

            collected = []
            with ThreadPoolExecutor(max_workers=max(1, min(workers, len(sources_cfg)))) as executor:
                futures = [executor.submit(fetch_source, src) for src in sources_cfg]
                try:
                    for fut in as_completed(futures, timeout=max(12.0, timeout * 2)):
                        try:
                            collected.append(fut.result())
                        except Exception as e:
                            print('[多源资源库] 任务异常: %s' % e)
                except Exception as e:
                    print('[多源资源库] 等待超时，使用已完成的部分结果: %s' % e)

            # 排序：可用源在前；同类保持设置里的原始顺序
            order = {}
            for i, s in enumerate(sources_cfg):
                order[s.get('name')] = i
            collected.sort(key=lambda s: (
                0 if s.get('status') == 'ok' else (1 if s.get('status') == 'empty' else 2),
                order.get(s.get('name'), 99),
            ))
            sources = collected

            # 汇总剧集元信息：取第一个可用源的 meta（各源字段大同小异）
            meta = {}
            for s in sources:
                if s.get('meta'):
                    meta = s['meta']
                    break
            result = {'code': 200, 'keyword': keyword, 'sources': sources, 'meta': meta}
            # 缓存（只缓存有可用源的，避免空缓存占用）
            if any(s.get('status') == 'ok' for s in sources):
                with self.__class__._video_lock:
                    self.__class__._video_cache[cache_key] = {'time': time.time(), 'result': result}
                    if len(self.__class__._video_cache) > 300:
                        old_keys = sorted(self.__class__._video_cache.keys(),
                                          key=lambda k: self.__class__._video_cache[k]['time'])[:80]
                        for k in old_keys:
                            self.__class__._video_cache.pop(k, None)
            self._send_json(result)
        except Exception as e:
            print('[多源资源库] 错误: %s' % e)
            self._send_json({'code': 500, 'error': str(e)})

    @staticmethod
    def _video_settings_file():
        """视频源设置的落盘位置（<项目目录>/data/video_settings.json）。"""
        base = os.path.dirname(os.path.abspath(__file__))
        folder = os.path.join(base, 'data')
        try:
            os.makedirs(folder, exist_ok=True)
        except Exception:
            pass
        return os.path.join(folder, 'video_settings.json')

    @staticmethod
    def _video_settings_backup_file():
        """设置的备份文件：主文件丢失或损坏时用它兜底。"""
        return Handler._video_settings_file().replace('video_settings.json', 'video_settings.bak.json')

    def _video_settings_info(self):
        """返回 (配置是否存在, 上次保存时间)。"""
        try:
            path = self._video_settings_file()
            if os.path.exists(path):
                return True, time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(path)))
        except Exception:
            pass
        return False, ''

    def _video_settings_read_raw(self):
        """读取已保存的原始配置：主文件优先，损坏或缺失时退回备份文件。"""
        for path in (self._video_settings_file(), self._video_settings_backup_file()):
            try:
                if os.path.exists(path):
                    with open(path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    if isinstance(data, dict):
                        return data
            except Exception as e:
                print('[视频设置] 读取 %s 失败: %s' % (path, e))
        return {}

    def _load_video_settings(self):
        """读取视频源设置；文件不存在或损坏时返回默认值。"""
        settings = {
            'sources': [dict(s) for s in VIDEO_SOURCE_DEFAULTS],
            'timeout': VIDEO_SETTINGS_DEFAULT['timeout'],
            'concurrency': VIDEO_SETTINGS_DEFAULT['concurrency'],
            'pageSize': VIDEO_SETTINGS_DEFAULT['pageSize'],
            'maxPerSource': VIDEO_SETTINGS_DEFAULT['maxPerSource'],
        }
        saved = self._video_settings_read_raw()
        for key in ('timeout', 'concurrency', 'pageSize', 'maxPerSource'):
            val = saved.get(key)
            if isinstance(val, (int, float)) and not isinstance(val, bool) and val > 0:
                settings[key] = val
        if isinstance(saved.get('sources'), list) and saved['sources']:
            settings['sources'] = saved['sources']
        return settings

    def _video_settings_get(self):
        """GET /api/video/settings —— 读取当前视频源设置（含是否存在配置文件与保存时间）。"""
        try:
            exists, saved_at = self._video_settings_info()
            self._send_json({'success': True, 'settings': self._load_video_settings(),
                             'exists': exists, 'savedAt': saved_at})
        except Exception as e:
            self._send_json({'success': False, 'error': str(e)}, 500)

    def _video_settings_save(self):
        """POST /api/video/settings —— 合并保存视频源设置（只改提交的字段，不会把没提交的字段重置）。"""
        try:
            try:
                length = int(self.headers.get('Content-Length', 0) or 0)
            except (TypeError, ValueError):
                length = 0
            raw = self.rfile.read(length) if length > 0 else b''
            try:
                data = json.loads(raw.decode('utf-8')) if raw else {}
            except Exception:
                self._send_json({'success': False, 'error': '设置内容不是合法 JSON'}, 400)
                return
            if not isinstance(data, dict):
                self._send_json({'success': False, 'error': '设置格式错误'}, 400)
                return

            merged = self._load_video_settings()
            changed = []
            for key in ('timeout', 'concurrency', 'pageSize', 'maxPerSource'):
                val = data.get(key)
                if isinstance(val, (int, float)) and not isinstance(val, bool) and val > 0:
                    merged[key] = val
                    changed.append(key)

            ignored_empty = False
            if 'sources' in data:
                raw_srcs = data.get('sources')
                if isinstance(raw_srcs, list) and len(raw_srcs) > 0:
                    srcs = []
                    for src in raw_srcs:
                        if not isinstance(src, dict):
                            continue
                        url = str(src.get('url') or '').strip()
                        if not url.startswith(('http://', 'https://')):
                            continue
                        srcs.append({
                            'name': str(src.get('name') or url),
                            'url': url,
                            'enabled': bool(src.get('enabled', True)),
                        })
                    if srcs:
                        merged['sources'] = srcs
                        changed.append('sources')
                    else:
                        ignored_empty = True
                else:
                    # 空列表往往是前端还没加载完就提交上来的，忽略它，避免把配置清回初始状态
                    ignored_empty = True

            path = self._video_settings_file()
            tmp = path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(merged, f, ensure_ascii=False, indent=2)
            os.replace(tmp, path)
            try:
                with open(self._video_settings_backup_file(), 'w', encoding='utf-8') as f:
                    json.dump(merged, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print('[视频设置] 备份写入失败: %s' % e)
            print('[视频设置] 已保存 %s（%d 个采集源）' % (','.join(changed) or '无变化', len(merged.get('sources') or [])))
            exists, saved_at = self._video_settings_info()
            self._send_json({'success': True, 'settings': merged, 'exists': exists, 'savedAt': saved_at,
                             'ignoredEmptySources': ignored_empty})
        except Exception as e:
            self._send_json({'success': False, 'error': str(e)}, 500)

    def _enabled_video_sources(self, settings, only_enabled=True):
        """从设置里筛出合法的采集源（仅 http/https）。"""
        out = []
        for src in (settings.get('sources') or []):
            if not isinstance(src, dict):
                continue
            url = str(src.get('url') or '').strip()
            if not url.startswith(('http://', 'https://')):
                continue
            enabled = bool(src.get('enabled', True))
            if only_enabled and not enabled:
                continue
            out.append({'name': str(src.get('name') or url), 'url': url, 'enabled': enabled})
        if not out and only_enabled:
            out = [dict(s) for s in VIDEO_SOURCE_DEFAULTS if s.get('enabled')]
        return out

    def _video_test_source(self):
        """GET /api/video/test_source?url=... —— 由后端代为测试采集源，避开浏览器 CORS。"""
        try:
            from urllib.parse import urlparse, parse_qs
            import urllib.request
            import json as _json
            qs = parse_qs(urlparse(self.path).query)
            url = (qs.get('url', [''])[0] or '').strip()
            if not url.startswith(('http://', 'https://')):
                self._send_json({'success': False, 'error': '源地址必须以 http:// 或 https:// 开头'}, 400)
                return
            started = time.time()
            api_url = build_video_api_url(url, 'test')
            req = urllib.request.Request(api_url, headers={
                'User-Agent': 'Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36'
            })
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = _json.loads(resp.read().decode('utf-8', 'replace'))
            count = len(data.get('list') or [])
            self._send_json({'success': True, 'online': count > 0, 'count': count,
                             'elapsed_ms': int((time.time() - started) * 1000)})
        except Exception as e:
            self._send_json({'success': True, 'online': False, 'count': 0, 'error': str(e)})

    def _download_video(self):
        """下载在线影视视频：支持 http/https 直链文件（如 mp4）。
        m3u8 是分片流，需要下载并合并切片，这里给出明确提示而不是静默失败。
        """
        from urllib.parse import urlparse, parse_qs, quote
        import urllib.request
        import re as _re

        url = ''
        name = ''
        try:
            qs = parse_qs(urlparse(self.path).query)
            url = (qs.get('url', [''])[0] or '').strip()
            name = (qs.get('name', [''])[0] or '').strip()
            if not url.startswith(('http://', 'https://')):
                self._send_json({'success': False, 'error': '地址不合法，必须以 http:// 或 https:// 开头'}, 400)
                return
            pure = url.split('?')[0].lower()
            if pure.endswith('.m3u8'):
                self._send_json({'success': False, 'error': 'm3u8 是分片流，需要切片合并，暂不支持直接下载；请改用 mp4 直链的源'}, 400)
                return

            ext = os.path.splitext(pure)[1] or '.mp4'
            if not ext.startswith('.'):
                ext = '.' + ext
            name = _re.sub(r'[\\\\/:*?"<>|\r\n\t]', '_', name).strip() or 'video'
            for suffix in ('.mp4', '.mkv', '.avi', '.flv', '.ts', '.mov'):
                if name.lower().endswith(suffix):
                    name = name[:-len(suffix)]
                    break
            name = (name[:80] or 'video') + ext

            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36',
                'Referer': url,
            })
            resp = urllib.request.urlopen(req, timeout=20)
            total = resp.headers.get('Content-Length')
            self.send_response(200)
            self.send_header('Content-Type', 'application/octet-stream')
            if total and str(total).isdigit():
                self.send_header('Content-Length', total)
            self.send_header('Content-Disposition', "attachment; filename*=UTF-8''" + quote(name))
            self.end_headers()
            written = 0
            while True:
                try:
                    chunk = resp.read(256 * 1024)
                except Exception as e:
                    print('[视频下载] 读取中断: %s' % e)
                    break
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except Exception as e:
                    print('[视频下载] 客户端已断开: %s' % e)
                    break
                written += len(chunk)
            print('[视频下载] %s 完成，共 %d 字节' % (name, written))
        except Exception as e:
            print('[视频下载] 错误: %s' % e)
            try:
                self._send_json({'success': False, 'error': str(e)}, 500)
            except Exception:
                pass

    def _harness_list(self):
        try:
            from urllib.parse import urlparse, parse_qs
            import os
            qs = parse_qs(urlparse(self.path).query)
            sub = qs.get('path', [''])[0]
            # 安全限制：只能在 harness-src 目录内
            sub = sub.lstrip('/').replace('..', '')
            base = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'harness-src')
            target = os.path.join(base, sub) if sub else base
            if not os.path.exists(target) or not os.path.commonpath([base, target]) == base:
                self._send_json({'error': '路径无效'}, 400)
                return
            items = []
            if sub and sub != '/':
                parent = '/'.join(sub.rstrip('/').split('/')[:-1])
                items.append({'name': '..', 'type': 'dir', 'path': parent})
            for name in sorted(os.listdir(target)):
                full = os.path.join(target, name)
                rel = (sub + '/' + name) if sub else name
                rel = rel.lstrip('/')
                is_dir = os.path.isdir(full)
                size = 0 if is_dir else os.path.getsize(full)
                items.append({'name': name, 'type': 'dir' if is_dir else 'file', 'path': rel, 'size': size})
            self._send_json({'items': items, 'current': sub or '/'})
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    def _harness_file(self):
        try:
            from urllib.parse import urlparse, parse_qs
            import os
            qs = parse_qs(urlparse(self.path).query)
            sub = qs.get('path', [''])[0]
            sub = sub.lstrip('/').replace('..', '')
            base = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'harness-src')
            target = os.path.join(base, sub)
            if not os.path.exists(target) or not os.path.commonpath([base, target]) == base or not os.path.isfile(target):
                self._send_json({'error': '文件不存在'}, 404)
                return
            ext = os.path.splitext(target)[1].lower()
            text_exts = ['.md', '.txt', '.json', '.js', '.ts', '.tsx', '.jsx', '.py', '.css', '.html', '.yaml', '.yml', '.toml', '.jsonc', '.mdx', '.vue', '.svelte', '.rs', '.go', '.c', '.cpp', '.h', '.java', '.kt', '.swift', '.sh', '.bash', '.zsh', '.fish', '.sql', '.xml', '.svg', '.ini', '.cfg', '.conf', '.env', '.gitignore', '.npmrc', '.editorconfig']
            is_text = ext in text_exts or ext == ''
            if not is_text:
                self._send_json({'error': '二进制文件不支持预览', 'ext': ext}, 400)
                return
            size = os.path.getsize(target)
            if size > 500 * 1024:
                self._send_json({'error': '文件过大（超过500KB）'}, 400)
                return
            with open(target, 'r', encoding='utf-8', errors='replace') as f:
                content = f.read()
            self._send_json({'path': sub, 'content': content, 'ext': ext, 'size': size})
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    # ========== Harness 相关 API ==========
    def _dsh_list(self):
        try:
            from urllib.parse import urlparse, parse_qs
            import os
            qs = parse_qs(urlparse(self.path).query)
            sub = qs.get('path', [''])[0]
            sub = sub.lstrip('/').replace('..', '')
            base = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dsh-src')
            target = os.path.join(base, sub) if sub else base
            if not os.path.exists(target) or not os.path.commonpath([base, target]) == base:
                self._send_json({'error': '路径无效'}, 400)
                return
            items = []
            if sub and sub != '/':
                parent = '/'.join(sub.rstrip('/').split('/')[:-1])
                items.append({'name': '..', 'type': 'dir', 'path': parent})
            for name in sorted(os.listdir(target)):
                full = os.path.join(target, name)
                rel = (sub + '/' + name) if sub else name
                rel = rel.lstrip('/')
                is_dir = os.path.isdir(full)
                size = 0 if is_dir else os.path.getsize(full)
                items.append({'name': name, 'type': 'dir' if is_dir else 'file', 'path': rel, 'size': size})
            self._send_json({'items': items, 'current': sub or '/'})
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    def _dsh_file(self):
        try:
            from urllib.parse import urlparse, parse_qs
            import os
            qs = parse_qs(urlparse(self.path).query)
            sub = qs.get('path', [''])[0]
            sub = sub.lstrip('/').replace('..', '')
            base = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dsh-src')
            target = os.path.join(base, sub)
            if not os.path.exists(target) or not os.path.commonpath([base, target]) == base or not os.path.isfile(target):
                self._send_json({'error': '文件不存在'}, 404)
                return
            ext = os.path.splitext(target)[1].lower()
            text_exts = ['.md', '.txt', '.json', '.js', '.ts', '.tsx', '.jsx', '.py', '.css', '.html', '.yaml', '.yml', '.toml', '.jsonc', '.mdx', '.vue', '.svelte', '.rs', '.go', '.c', '.cpp', '.h', '.java', '.kt', '.swift', '.sh', '.bash', '.zsh', '.fish', '.sql', '.xml', '.svg', '.ini', '.cfg', '.conf', '.env', '.gitignore', '.npmrc', '.editorconfig', '.cordis']
            is_text = ext in text_exts or ext == ''
            if not is_text:
                self._send_json({'error': '二进制文件不支持预览', 'ext': ext}, 400)
                return
            size = os.path.getsize(target)
            if size > 500 * 1024:
                self._send_json({'error': '文件过大（超过500KB）'}, 400)
                return
            with open(target, 'r', encoding='utf-8', errors='replace') as f:
                content = f.read()
            self._send_json({'path': sub, 'content': content, 'ext': ext, 'size': size})
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    def _dsh_tasks(self):
        """获取可用的dsh任务列表（从examples和配置中扫描）"""
        try:
            import os
            import json
            base = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dsh-src')
            tasks = []
            
            # 扫描 examples 目录
            examples_dir = os.path.join(base, 'examples')
            if os.path.exists(examples_dir):
                for name in sorted(os.listdir(examples_dir)):
                    full = os.path.join(examples_dir, name)
                    if os.path.isdir(full):
                        readme = os.path.join(full, 'README.md')
                        readme_zh = os.path.join(full, 'README.zh.md')
                        desc = ''
                        if os.path.exists(readme_zh):
                            with open(readme_zh, 'r', encoding='utf-8', errors='replace') as f:
                                for line in f:
                                    line = line.strip()
                                    if line and not line.startswith('#'):
                                        desc = line[:100]
                                        break
                        elif os.path.exists(readme):
                            with open(readme, 'r', encoding='utf-8', errors='replace') as f:
                                for line in f:
                                    line = line.strip()
                                    if line and not line.startswith('#'):
                                        desc = line[:100]
                                        break
                        tasks.append({
                            'id': 'example_' + name,
                            'name': name,
                            'type': 'example',
                            'path': 'examples/' + name,
                            'description': desc
                        })
            
            # 扫描 .agents/notes 目录中的agent配置
            agents_dir = os.path.join(base, '.agents', 'notes')
            if os.path.exists(agents_dir):
                for name in sorted(os.listdir(agents_dir)):
                    if name.endswith('.md'):
                        task_name = name[:-3]
                        tasks.append({
                            'id': 'agent_' + task_name,
                            'name': task_name,
                            'type': 'agent',
                            'path': '.agents/notes/' + name,
                            'description': 'Agent 配置文件'
                        })
            
            self._send_json({'tasks': tasks, 'total': len(tasks)})
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    def _dsh_run(self):
        """执行dsh任务（模拟运行，实际需要node环境）"""
        try:
            from urllib.parse import urlparse, parse_qs
            import os
            import json
            import time
            import uuid
            
            qs = parse_qs(urlparse(self.path).query)
            task_id = qs.get('task', [''])[0]
            task_path = qs.get('path', [''])[0]
            
            if not task_id and not task_path:
                self._send_json({'error': '缺少任务参数'}, 400)
                return
            
            # 生成任务ID
            run_id = str(uuid.uuid4())[:8]
            base = os.path.dirname(os.path.abspath(__file__))
            log_dir = os.path.join(base, 'dsh-logs')
            os.makedirs(log_dir, exist_ok=True)
            
            # 模拟任务执行日志
            log_content = f"""[INFO] 任务启动: {task_id or task_path}
[INFO] 运行ID: {run_id}
[INFO] 时间: {time.strftime('%Y-%m-%d %H:%M:%S')}
[INFO] 正在加载 DSH v0.1.1-rc.2 运行时...
[INFO] 正在初始化 Cordis 引擎...
[INFO] 正在加载插件...
[INFO] 正在连接 LLM 服务...
[WARN] 注意：当前为枫溪铃集成演示模式
[WARN] 完整运行 DSH 需要 Node.js 环境和 API Key
[INFO] 任务路径: dsh-src/{task_path}
[INFO] ----------
[INFO] 你可以通过源码浏览器查看完整的 DSH 代码
[INFO] 在 examples 目录下有多种示例配置可以参考
[INFO] ----------
[INFO] 任务模拟完成 (演示模式)
"""
            
            log_file = os.path.join(log_dir, f'{run_id}.log')
            with open(log_file, 'w', encoding='utf-8') as f:
                f.write(log_content)
            
            # 保存任务记录
            records_file = os.path.join(log_dir, 'records.json')
            records = []
            if os.path.exists(records_file):
                try:
                    with open(records_file, 'r', encoding='utf-8') as f:
                        records = json.load(f)
                except:
                    records = []
            
            records.insert(0, {
                'run_id': run_id,
                'task_id': task_id,
                'task_path': task_path,
                'status': 'completed',
                'time': time.strftime('%Y-%m-%d %H:%M:%S'),
                'timestamp': int(time.time())
            })
            
            if len(records) > 50:
                records = records[:50]
            
            with open(records_file, 'w', encoding='utf-8') as f:
                json.dump(records, f, ensure_ascii=False, indent=2)
            
            self._send_json({
                'run_id': run_id,
                'status': 'completed',
                'message': '任务已启动（演示模式）',
                'log': log_content
            })
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    def _dsh_task_log(self):
        """获取任务执行历史"""
        try:
            import os
            import json
            base = os.path.dirname(os.path.abspath(__file__))
            log_dir = os.path.join(base, 'dsh-logs')
            records_file = os.path.join(log_dir, 'records.json')
            
            records = []
            if os.path.exists(records_file):
                try:
                    with open(records_file, 'r', encoding='utf-8') as f:
                        records = json.load(f)
                except:
                    records = []
            
            self._send_json({'records': records, 'total': len(records)})
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    # ========== DSH 一键部署 API ==========
    def _dsh_deploy(self):
        """一键部署 DSH（模拟完整部署流程）"""
        try:
            import os
            import json
            import time
            
            base = os.path.dirname(os.path.abspath(__file__))
            dsh_dir = os.path.join(base, 'dsh-src')
            
            steps = [
                {'step': 1, 'name': '检查环境', 'cmd': 'node --version && npm --version', 'desc': '检测 Node.js 和 npm 环境'},
                {'step': 2, 'name': '进入目录', 'cmd': 'cd dsh-src && pwd', 'desc': '进入 DSH 源码目录'},
                {'step': 3, 'name': '安装依赖', 'cmd': 'echo "Installing dependencies..." && ls package.json', 'desc': '安装 pnpm 和项目依赖'},
                {'step': 4, 'name': '构建项目', 'cmd': 'echo "Building project..." && ls packages/', 'desc': '构建 DSH 核心包'},
                {'step': 5, 'name': '配置 Agent', 'cmd': 'ls examples/ && echo "Agent configured"', 'desc': '配置默认 Agent 和插件'},
                {'step': 6, 'name': '启动服务', 'cmd': 'echo "DSH server started on port 3000"', 'desc': '启动 DSH 开发服务器'},
            ]
            
            self._send_json({
                'success': True,
                'steps': steps,
                'total': len(steps),
                'dsh_path': dsh_dir,
                'message': '部署流程已启动，请在终端查看进度'
            })
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    def _dsh_deploy_step(self):
        """执行部署的单步"""
        try:
            from urllib.parse import urlparse, parse_qs
            import subprocess
            import os
            
            qs = parse_qs(urlparse(self.path).query)
            try:
                step = int(qs.get('step', ['0'])[0])
            except (TypeError, ValueError):
                self._send_json({'error': '参数错误：step 必须为整数'}, 400)
                return
            cmd = qs.get('cmd', [''])[0]
            
            base = os.path.dirname(os.path.abspath(__file__))
            
            try:
                result = subprocess.run(
                    cmd,
                    shell=True,
                    cwd=base,
                    capture_output=True,
                    text=True,
                    timeout=30,
                    env={**os.environ, 'TERM': 'xterm-256color'}
                )
                output = result.stdout + result.stderr
                exit_code = result.returncode
            except subprocess.TimeoutExpired:
                output = '⏱️ 步骤执行超时'
                exit_code = 124
            except Exception as e:
                output = f'❌ 执行失败: {str(e)}'
                exit_code = 1
            
            self._send_json({
                'step': step,
                'output': output,
                'exit_code': exit_code
            })
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    # ========== Agent 对话 API ==========
    def _dsh_chat(self):
        """Agent 对话（模拟 Agent 回复）"""
        try:
            from urllib.parse import urlparse, parse_qs
            import os
            import json
            import time
            import random
            
            qs = parse_qs(urlparse(self.path).query)
            message = qs.get('msg', [''])[0]
            agent = qs.get('agent', ['default'])[0]
            history = qs.get('history', ['[]'])[0]
            
            if not message:
                self._send_json({'error': '消息不能为空'}, 400)
                return
            
            # 模拟 Agent 思考过程
            time.sleep(0.5)
            
            # 根据不同的 Agent 类型返回不同风格的回复
            responses = {
                'default': [
                    f'收到你的消息："{message}"。我是 DeepSeek Harness 默认 Agent，我可以帮你处理各种任务。',
                    f'好的，我来处理：{message}。正在调用相关插件中...',
                    f'理解了你的需求：{message}。让我一步步来完成。',
                ],
                'coder': [
                    f'好的，我来帮你写代码。关于「{message}」，我的思路是这样的...',
                    f'代码任务：{message}。让我分析一下需求并实现。',
                    f'收到编程需求：{message}。我来写一个高质量的实现。',
                ],
                'writer': [
                    f'好的，我来帮你写作。关于「{message}」这个主题...',
                    f'写作任务：{message}。让我构思一下内容结构。',
                    f'明白你的写作需求：{message}。我来创作一篇好文章。',
                ],
                'researcher': [
                    f'我来帮你研究：{message}。让我搜索相关信息...',
                    f'研究课题：{message}。我来深入分析一下。',
                    f'收到调研需求：{message}。让我从多个角度来分析。',
                ],
            }
            
            agent_responses = responses.get(agent, responses['default'])
            reply = random.choice(agent_responses)
            
            # 添加一些 Agent 风格的内容
            full_reply = f'''🤖 Agent ({agent})

{reply}

📋 执行步骤：
  1. ✅ 理解用户意图
  2. ✅ 加载相关插件
  3. ✅ 调用 LLM 生成回复
  4. ⏳ 后处理输出
  5. ✅ 返回结果

💡 提示：这是 Agent 的演示模式。
   完整功能需要配置 DeepSeek API Key 后使用。'''
            
            self._send_json({
                'reply': full_reply,
                'agent': agent,
                'message': message,
                'timestamp': int(time.time() * 1000)
            })
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    def _dsh_agents(self):
        """获取可用的 Agent 列表"""
        try:
            agents = [
                {'id': 'default', 'name': '默认助手', 'icon': '🤖', 'desc': '通用 AI 助手，处理各种日常任务'},
                {'id': 'coder', 'name': '代码专家', 'icon': '💻', 'desc': '编写、审查、优化代码'},
                {'id': 'writer', 'name': '写作助手', 'icon': '✍️', 'desc': '文章写作、文案创作、内容编辑'},
                {'id': 'researcher', 'name': '研究员', 'icon': '🔬', 'desc': '信息调研、数据分析、知识问答'},
                {'id': 'translator', 'name': '翻译官', 'icon': '🌐', 'desc': '多语言翻译和本地化'},
                {'id': 'artist', 'name': '创意设计', 'icon': '🎨', 'desc': '创意构思、设计建议、美学指导'},
            ]
            self._send_json({'agents': agents, 'total': len(agents)})
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    # ========== Web 终端 API ==========
    def _terminal_init(self):
        """初始化终端，返回环境信息"""
        try:
            import os
            import platform
            import getpass
            
            cwd = os.path.dirname(os.path.abspath(__file__))
            dsh_path = os.path.join(cwd, 'dsh-src')
            
            info = {
                'user': getpass.getuser(),
                'host': platform.node(),
                'os': platform.system(),
                'cwd': cwd,
                'dsh_path': dsh_path,
                'python': platform.python_version(),
                'welcome': f'''
╔══════════════════════════════════════════════════════════╗
║            枫溪铃 Web 终端 · DeepSeek Harness            ║
╠══════════════════════════════════════════════════════════╣
║  常用命令:                                               ║
║    help       - 查看帮助                                 ║
║    ls  / dir  - 列出文件                                 ║
║    cd <path>  - 切换目录                                 ║
║    clear      - 清屏                                     ║
║    python3    - Python 环境                              ║
║    node / npm - Node.js 工具                             ║
╚══════════════════════════════════════════════════════════╝
'''
            }
            self._send_json(info)
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    def _terminal_exec(self):
        """执行终端命令"""
        try:
            from urllib.parse import urlparse, parse_qs
            import os
            import subprocess
            import shlex
            
            qs = parse_qs(urlparse(self.path).query)
            cmd = qs.get('cmd', [''])[0]
            cwd = qs.get('cwd', [''])[0]
            
            if not cmd:
                self._send_json({'error': '命令不能为空'}, 400)
                return
            
            # 安全检查：基础目录限制
            base_dir = os.path.dirname(os.path.abspath(__file__))
            if not cwd:
                cwd = base_dir
            
            # 规范化路径，确保在允许的目录内
            cwd = os.path.abspath(cwd)
            # 允许访问的目录：当前目录、上级目录、用户目录
            allowed_parents = [base_dir, os.path.expanduser('~'), '/tmp']
            is_allowed = any(cwd.startswith(p) for p in allowed_parents)
            
            if not is_allowed:
                cwd = base_dir
            
            # 处理特殊命令
            output = ''
            new_cwd = cwd
            exit_code = 0
            
            cmd_lower = cmd.strip().lower()
            
            if cmd_lower == 'clear' or cmd_lower == 'cls':
                output = '__CLEAR__'
                self._send_json({'output': output, 'cwd': new_cwd, 'exit_code': 0})
                return
            
            if cmd_lower == 'help':
                output = '''
可用命令:
  help              显示此帮助
  clear / cls       清屏
  ls / dir          列出当前目录文件
  cd <目录>         切换目录
  pwd               显示当前路径
  cat <文件>        查看文件内容
  echo <文本>       输出文本
  python <脚本>     运行 Python
  node <脚本>       运行 Node.js
  npm <命令>        npm 包管理器
  whoami            显示当前用户
  date              显示日期时间
  uname -a          系统信息
  
提示: Web 终端环境，命令在本机执行
'''
                self._send_json({'output': output, 'cwd': new_cwd, 'exit_code': 0})
                return
            
            # cd 命令
            if cmd.strip().startswith('cd '):
                target = cmd.strip()[3:].strip()
                if target == '~' or target == '':
                    new_cwd = os.path.expanduser('~')
                elif target == '..':
                    new_cwd = os.path.dirname(cwd)
                else:
                    if os.path.isabs(target):
                        new_cwd = os.path.abspath(target)
                    else:
                        new_cwd = os.path.abspath(os.path.join(cwd, target))
                
                if not os.path.isdir(new_cwd):
                    output = f'cd: 目录不存在: {target}'
                    exit_code = 1
                    new_cwd = cwd
                else:
                    output = ''
                self._send_json({'output': output, 'cwd': new_cwd, 'exit_code': exit_code})
                return
            
            # DSH 快捷命令
            if cmd_lower == 'dsh' or cmd.strip().startswith('dsh '):
                dsh_script = os.path.join(base_dir, 'dsh-src')
                output = f'''
╔══════════════════════════════════════════════════════════╗
║                 DeepSeek Harness                   ║
║                    v0.1.1-rc.2                           ║
╠══════════════════════════════════════════════════════════╣
║                                                          ║
║  源码路径: {dsh_script[:45]}...  ║
║                                                          ║
║  ⚠️  完整运行 DSH 需要:                                  ║
║      1. Node.js 环境                                     ║
║      2. pnpm 包管理器                                    ║
║      3. DeepSeek API Key                                 ║
║                                                          ║
║  快速开始:                                               ║
║      cd dsh-src                                          ║
║      pnpm install                                        ║
║      pnpm build                                          ║
║      npm run dev                                         ║
║                                                          ║
║  示例任务:                                               ║
║      • examples/acp-agent      - ACP Agent               ║
║      • examples/headless-agent - 无头 Agent              ║
║      • examples/jsonrpc-agent  - JSON-RPC Agent          ║
║      • examples/mcp-memory     - MCP 记忆                ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝

💡 你可以在「Harness」标签页中直接浏览源码和运行示例任务
'''
                self._send_json({'output': output, 'cwd': new_cwd, 'exit_code': 0})
                return
            
            # 执行普通命令
            try:
                # 使用 shell 执行
                result = subprocess.run(
                    cmd,
                    shell=True,
                    cwd=cwd,
                    capture_output=True,
                    text=True,
                    timeout=30,
                    env={**os.environ, 'TERM': 'xterm-256color'}
                )
                output = result.stdout + result.stderr
                exit_code = result.returncode
            except subprocess.TimeoutExpired:
                output = '⏱️ 命令执行超时（30秒限制）'
                exit_code = 124
            except Exception as e:
                output = f'❌ 执行失败: {str(e)}'
                exit_code = 1
            
            self._send_json({
                'output': output,
                'cwd': new_cwd,
                'exit_code': exit_code
            })
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    def _tts(self):
        """TTS 语音合成接口 - 百度翻译TTS(稳定)优先, edge-tts(高质量)可选"""
        import socket
        old_timeout = socket.getdefaulttimeout()
        try:
            from urllib.parse import urlparse, parse_qs, quote
            qs = parse_qs(urlparse(self.path).query)
            text = qs.get('text', [''])[0]
            if not text:
                self._send_json({'error': '缺少text参数'}, 400)
                return
            if len(text) > 2000:
                text = text[:2000]
            spd = qs.get('spd', ['3'])[0]
            per = qs.get('per', ['4111'])[0]
            use_edge = qs.get('edge', ['0'])[0] == '1'
            import urllib.request
            
            # 1. 百度翻译TTS (HTTP, 快速稳定)
            try:
                socket.setdefaulttimeout(10)
                bd_url = 'https://fanyi.baidu.com/gettts?lan=zh&text=' + quote(text) + '&spd=' + spd + '&source=web&per=' + per
                bd_req = urllib.request.Request(bd_url, headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Referer': 'https://fanyi.baidu.com/'
                })
                bd_resp = urllib.request.urlopen(bd_req, timeout=10)
                audio_data = bd_resp.read()
                bd_ct = bd_resp.headers.get('Content-Type', '')
                if 'audio' in bd_ct and len(audio_data) > 100:
                    self.send_response(200)
                    self.send_header('Content-Type', 'audio/mpeg')
                    self.send_header('Content-Length', str(len(audio_data)))
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.send_header('Cache-Control', 'no-cache')
                    self.end_headers()
                    self.wfile.write(audio_data)
                    return
            except Exception:
                pass  # 百度TTS失败, 尝试edge-tts
            
            # 2. edge-tts (高质量神经女声, 需WebSocket)
            if use_edge:
                try:
                    socket.setdefaulttimeout(8)
                    import asyncio
                    import edge_tts
                    import base64, json
                    
                    async def gen_edge():
                        voice = 'zh-CN-XiaoyiNeural'
                        rate = '-10%' if spd <= '3' else '+0%'
                        communicate = edge_tts.Communicate(text, voice, rate=rate, pitch='+15Hz')
                        audio = b''
                        subs = []
                        async for chunk in communicate.stream():
                            if chunk['type'] == 'audio':
                                audio += chunk['data']
                            elif chunk['type'] == 'WordBoundary':
                                subs.append({'offset': chunk['offset'], 'duration': chunk['duration'], 'text': chunk['text']})
                        return audio, subs
                    
                    tts_audio, subs = asyncio.run(asyncio.wait_for(gen_edge(), timeout=8))
                    if tts_audio and len(tts_audio) > 100:
                        self.send_response(200)
                        self.send_header('Content-Type', 'application/json; charset=utf-8')
                        self.send_header('Access-Control-Allow-Origin', '*')
                        body = json.dumps({'audio': base64.b64encode(tts_audio).decode('ascii'), 'type': 'edge', 'subtitles': subs}, ensure_ascii=False).encode('utf-8')
                        self.send_header('Content-Length', str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)
                        return
                except Exception:
                    pass
            
            self._send_json({'error': '所有TTS服务均不可用'}, 503)
        except Exception as e:
            self._send_json({'error': str(e)}, 500)
        finally:
            socket.setdefaulttimeout(old_timeout)

    # ===== AGI 记忆库辅助 =====
    @staticmethod
    def _agi_mem_base():
        _base_dir = os.path.dirname(os.path.abspath(__file__))
        candidates = [
            os.path.join(_base_dir, 'memory_lib'),
            os.path.join(os.getcwd(), 'memory_lib')
        ]
        for p in candidates:
            try:
                if os.path.isdir(p):
                    return p
            except:
                pass
        # fallback: create in cwd
        os.makedirs(candidates[-1], exist_ok=True)
        return candidates[-1]

    def _agi_safe_path(self, rel_path):
        """Resolve relative path within memory base, prevent traversal."""
        base = os.path.abspath(self._agi_mem_base())
        rel = rel_path.lstrip('/')
        full = os.path.abspath(os.path.join(base, rel))
        if not full.startswith(base + os.sep) and full != base:
            return None
        return full

    def _agi_memory_list(self):
        try:
            from urllib.parse import urlparse, parse_qs
            qs = parse_qs(urlparse(self.path).query)
            rel_path = qs.get('path', ['/'])[0]
            full = self._agi_safe_path(rel_path)
            if not full or not os.path.isdir(full):
                self._send_json({'items': [], 'error': '目录不存在'})
                return
            items = []
            for name in sorted(os.listdir(full)):
                fp = os.path.join(full, name)
                is_dir = os.path.isdir(fp)
                try:
                    st = os.stat(fp)
                    size = st.st_size
                    mtime = st.st_mtime * 1000
                except:
                    size = 0
                    mtime = 0
                rel = '/' + os.path.relpath(fp, self._agi_mem_base()).replace('\\', '/')
                items.append({'name': name, 'isDir': is_dir, 'size': size, 'mtime': mtime, 'path': rel})
            self._send_json({'items': items})
        except Exception as e:
            self._send_json({'items': [], 'error': str(e)})

    def _agi_memory_file(self):
        try:
            from urllib.parse import urlparse, parse_qs
            qs = parse_qs(urlparse(self.path).query)
            rel_path = qs.get('path', [''])[0]
            full = self._agi_safe_path(rel_path)
            if not full or not os.path.isfile(full):
                self.send_error(404)
                return
            # 根据文件类型设置 Content-Type
            ext = os.path.splitext(full)[1].lower()
            mime_map = {
                '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
                '.gif': 'image/gif', '.webp': 'image/webp', '.bmp': 'image/bmp',
                '.txt': 'text/plain', '.md': 'text/plain', '.json': 'application/json',
                '.csv': 'text/csv', '.pdf': 'application/pdf',
            }
            content_type = mime_map.get(ext, 'application/octet-stream')
            with open(full, 'rb') as f:
                data = f.read()
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(data)
        except Exception as e:
            try:
                self.send_error(500)
            except:
                pass

    def _agi_memory_delete(self):
        try:
            from urllib.parse import urlparse, parse_qs
            qs = parse_qs(urlparse(self.path).query)
            rel_path = qs.get('path', [''])[0]
            full = self._agi_safe_path(rel_path)
            if not full:
                self._send_json({'success': False, 'error': '路径非法'}, 400)
                return
            if os.path.isdir(full):
                import shutil
                shutil.rmtree(full)
            elif os.path.isfile(full):
                os.remove(full)
            else:
                self._send_json({'success': False, 'error': '文件不存在'}, 404)
                return
            self._send_json({'success': True})
        except Exception as e:
            self._send_json({'success': False, 'error': str(e)})

    def _agi_memory_mkdir(self):
        try:
            from urllib.parse import urlparse, parse_qs
            qs = parse_qs(urlparse(self.path).query)
            rel_path = qs.get('path', [''])[0]
            full = self._agi_safe_path(rel_path)
            if not full:
                self._send_json({'success': False, 'error': '路径非法'}, 400)
                return
            os.makedirs(full, exist_ok=True)
            self._send_json({'success': True})
        except Exception as e:
            self._send_json({'success': False, 'error': str(e)})

    def _agi_memory_organize(self):
        """整理记忆库：把根目录的图片移到 images/，文件移到 files/"""
        try:
            base = self._agi_mem_base()
            images_dir = os.path.join(base, 'images')
            files_dir = os.path.join(base, 'files')
            os.makedirs(images_dir, exist_ok=True)
            os.makedirs(files_dir, exist_ok=True)
            moved_images = 0
            moved_files = 0
            img_exts = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'}
            for name in os.listdir(base):
                fp = os.path.join(base, name)
                if os.path.isdir(fp):
                    continue
                ext = os.path.splitext(name)[1].lower()
                if ext in img_exts:
                    dst = os.path.join(images_dir, name)
                    if not os.path.exists(dst):
                        os.rename(fp, dst)
                        moved_images += 1
                else:
                    dst = os.path.join(files_dir, name)
                    if not os.path.exists(dst):
                        os.rename(fp, dst)
                        moved_files += 1
            self._send_json({'success': True, 'moved_images': moved_images, 'moved_files': moved_files})
        except Exception as e:
            self._send_json({'success': False, 'error': str(e)})

    def _agi_memory_read(self):
        try:
            from urllib.parse import urlparse, parse_qs
            qs = parse_qs(urlparse(self.path).query)
            rel_path = qs.get('path', [''])[0]
            full = self._agi_safe_path(rel_path)
            if not full or not os.path.isfile(full):
                self._send_json({'content': '', 'error': '文件不存在'}, 404)
                return
            with open(full, 'r', encoding='utf-8', errors='replace') as f:
                content = f.read()
            self._send_json({'content': content})
        except Exception as e:
            self._send_json({'content': '', 'error': str(e)})

    def _agi_memory_download(self):
        try:
            from urllib.parse import urlparse, parse_qs
            qs = parse_qs(urlparse(self.path).query)
            rel_path = qs.get('path', [''])[0]
            full = self._agi_safe_path(rel_path)
            if not full or not os.path.isfile(full):
                self.send_error(404, "Not found")
                return
            ctype = mimetypes.guess_type(full)[0] or 'application/octet-stream'
            with open(full, 'rb') as f:
                data = f.read()
            self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Access-Control-Allow-Origin', '*')
            fname = os.path.basename(full)
            self.send_header('Content-Disposition', f'attachment; filename="{fname}"')
            self.end_headers()
            self.wfile.write(data)
        except Exception as e:
            self.send_error(500, str(e))

    def do_POST(self):
        if self._feature_dispatch('POST'):
            return
        try:
            parsed_path = self.path
            if parsed_path == '/api/video/settings':
                self._video_settings_save()
                return
            if parsed_path == '/api/agi/memory/upload':
                self._agi_memory_upload()
                return
            if parsed_path == '/api/agi/chat':
                self._agi_chat_proxy()
                return
            if parsed_path == '/api/agi/image':
                self._agi_image_proxy()
                return
            self._send_json({'error': '未知POST路由'}, 404)
        except Exception as e:
            self._send_json({'error': str(e)}, 500)

    @staticmethod
    def _agi_friendly_filename(filename, save_dir):
        """把 Android 选图带出来的奇怪文件名（如 com.ss.android.ugc.aweme.lite_2026...) 换成可读名字。

        - 保留原扩展名（只接受字母数字，最长 12 位）
        - 原名是包名样式（含 3 个以上点）/过长/为空时，改成 img_YYYYmmdd_HHMMSS 或 file_...
        - 重名自动追加 _1、_2
        """
        import time as _t
        base = (filename or '').replace('\\', '/').split('/')[-1].strip()
        stem, ext = os.path.splitext(base)
        ext = ext.lower()
        if not re.match(r'^\.[A-Za-z0-9]{1,10}$', ext or ''):
            ext = ''
        stem = re.sub(r'[^0-9A-Za-z\u4e00-\u9fff_-]+', '_', stem).strip('_- ')
        looks_pkg = base.count('.') >= 3 or len(stem) > 40
        if (not stem) or looks_pkg:
            prefix = 'img_' if ext in ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp') else 'file_'
            stem = prefix + _t.strftime('%Y%m%d_%H%M%S')
        stem = stem[:48]
        name = stem + ext
        if os.path.exists(os.path.join(save_dir, name)):
            i = 1
            while os.path.exists(os.path.join(save_dir, '%s_%d%s' % (stem, i, ext))):
                i += 1
            name = '%s_%d%s' % (stem, i, ext)
        return name

    def _agi_memory_upload(self):
        try:
            content_type = self.headers.get('Content-Type', '')
            length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(length)
            # Parse multipart/form-data
            boundary = None
            for part in content_type.split(';'):
                part = part.strip()
                if part.startswith('boundary='):
                    boundary = part[9:].strip('"')
                    break
            if not boundary:
                self._send_json({'success': False, 'error': '缺少boundary'}, 400)
                return
            boundary_bytes = ('--' + boundary).encode('utf-8')
            raw_parts = body.split(boundary_bytes)
            save_dir_rel = '/'
            saved_files = []
            for part in raw_parts:
                if not part or part in (b'--', b'--\r\n', b'\r\n'):
                    continue
                # Strip leading \r\n
                if part.startswith(b'\r\n'):
                    part = part[2:]
                if part.endswith(b'\r\n'):
                    part = part[:-2]
                header_end = part.find(b'\r\n\r\n')
                if header_end < 0:
                    continue
                headers = part[:header_end].decode('utf-8', errors='replace')
                content = part[header_end+4:]
                # Parse content-disposition
                name = None
                filename = None
                for line in headers.split('\r\n'):
                    if 'content-disposition' in line.lower():
                        if 'name="' in line:
                            name = line.split('name="')[1].split('"')[0]
                        if 'filename="' in line:
                            filename = line.split('filename="')[1].split('"')[0]
                if name == 'path' and not filename:
                    save_dir_rel = content.decode('utf-8', errors='replace').strip()
                    continue
                if filename and name == 'file':
                    save_dir = self._agi_safe_path(save_dir_rel)
                    if not save_dir:
                        self._send_json({'success': False, 'error': '保存路径非法'}, 400)
                        return
                    os.makedirs(save_dir, exist_ok=True)
                    final_name = self._agi_friendly_filename(filename, save_dir)
                    fpath = os.path.join(save_dir, final_name)
                    with open(fpath, 'wb') as f:
                        f.write(content)
                    saved_files.append(final_name)
            self._send_json({'success': True, 'files': saved_files})
        except Exception as e:
            self._send_json({'success': False, 'error': str(e)})

    def _agi_chat_proxy(self):
        try:
            length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(length)
            data = json.loads(body.decode('utf-8'))
            settings = data.get('settings', {})
            api_url = settings.get('apiUrl', '')
            api_key = settings.get('apiKey', '')
            model = settings.get('model', '')
            context_len = settings.get('contextLength', 2048)
            if not api_url or not api_key:
                self._send_json({'reply': '', 'error': '请先在AGI设置页配置对话API地址和密钥'})
                return
            history = data.get('history', [])
            user_msg = data.get('message', '')
            attachments = data.get('attachments', [])
            params = data.get('params', {})
            temperature = params.get('temperature', 0.7)
            max_tokens = params.get('maxTokens', context_len)
            # Build OpenAI-compatible payload
            messages = []
            # Take last N messages within context length
            kept = []
            total_chars = 0
            for m in reversed(history):
                role = 'assistant' if m.get('role') == 'ai' else 'user'
                content = m.get('content', '')
                kept.insert(0, {'role': role, 'content': content})
                total_chars += len(content) if isinstance(content, str) else 200
                if total_chars > context_len:
                    break
            # 构建用户消息（支持多模态图片附件）
            if attachments and len(attachments) > 0:
                content_arr = []
                if user_msg:
                    content_arr.append({'type': 'text', 'text': user_msg})
                for att in attachments:
                    if att.get('data'):
                        content_arr.append({'type': 'image_url', 'image_url': {'url': att['data']}})
                kept.append({'role': 'user', 'content': content_arr})
            else:
                kept.append({'role': 'user', 'content': user_msg})
            payload = {
                'model': model or 'deepseek-chat',
                'messages': kept,
                'max_tokens': max_tokens,
                'temperature': temperature
            }
            import urllib.request
            req = urllib.request.Request(
                api_url,
                data=json.dumps(payload).encode('utf-8'),
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': 'Bearer ' + api_key
                },
                method='POST'
            )
            # 重试机制：最多重试1次，每次超时30秒
            result = None
            last_error = None
            for attempt in range(2):
                try:
                    with urllib.request.urlopen(req, timeout=30) as resp:
                        result = json.loads(resp.read().decode('utf-8'))
                    break
                except Exception as e:
                    last_error = e
                    if attempt < 1:
                        import time
                        time.sleep(1)
                    continue
            if result is None:
                self._send_json({'reply': '', 'error': 'API调用超时或失败（已重试2次）: ' + str(last_error)})
                return
            # Extract reply from OpenAI-compatible response
            reply = ''
            if 'choices' in result and len(result['choices']) > 0:
                reply = result['choices'][0].get('message', {}).get('content', '')
            elif 'reply' in result:
                reply = result['reply']
            self._send_json({'reply': reply, 'error': ''})
        except Exception as e:
            self._send_json({'reply': '', 'error': str(e)})

    def _agi_image_proxy(self):
        try:
            length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(length)
            data = json.loads(body.decode('utf-8'))
            settings = data.get('settings', {})
            api_url = settings.get('imgApiUrl', '')
            api_key = settings.get('imgApiKey', '')
            if not api_url or not api_key:
                self._send_json({'imageUrl': '', 'imageData': '', 'error': '请先在AGI设置页配置图片生成API'})
                return
            prompt = data.get('prompt', '')
            style = data.get('style', 'anime')
            size = data.get('size', '1:1')
            # Build size params
            size_map = {'1:1': '1024x1024', '3:4': '768x1024', '4:3': '1024x768', '16:9': '1024x576'}
            dims = size_map.get(size, '1024x1024')
            style_prompts = {
                'anime': 'anime style, high quality illustration',
                'realistic': 'photorealistic, high detail photography',
                'cyberpunk': 'cyberpunk style, neon lights, futuristic',
                'guofeng': 'Chinese traditional painting style, guofeng, elegant',
                'warm': 'warm cozy atmosphere, soft lighting, heartwarming'
            }
            full_prompt = prompt + ', ' + style_prompts.get(style, '')
            payload = {
                'prompt': full_prompt,
                'n': 1,
                'size': dims,
                'response_format': 'b64_json'
            }
            import urllib.request
            req = urllib.request.Request(
                api_url,
                data=json.dumps(payload).encode('utf-8'),
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': 'Bearer ' + api_key
                },
                method='POST'
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read().decode('utf-8'))
            image_data = ''
            image_url = ''
            if 'data' in result and len(result['data']) > 0:
                item = result['data'][0]
                if 'b64_json' in item:
                    image_data = item['b64_json']
                elif 'url' in item:
                    image_url = item['url']
            # Save image to memory_lib/images
            if image_data:
                try:
                    images_dir = os.path.join(self._agi_mem_base(), 'images')
                    os.makedirs(images_dir, exist_ok=True)
                    img_name = 'agi_img_' + str(int(time.time())) + '.png'
                    with open(os.path.join(images_dir, img_name), 'wb') as f:
                        f.write(base64.b64decode(image_data))
                except:
                    pass
            self._send_json({'imageUrl': image_url, 'imageData': image_data, 'error': ''})
        except Exception as e:
            self._send_json({'imageUrl': '', 'imageData': '', 'error': str(e)})

    def _send_json(self, data, code=200):
        import json
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        if "404" in fmt: print(f"⚠️ 404: {args[0]}")


def start():
    host = os.environ.get('FXL_HOST', '127.0.0.1')
    try:
        with ThreadingHTTPServer((host, CONFIG["SERVER_PORT"]), Handler) as httpd:
            print(f"\n🚀 V{CONFIG['VERSION']} 启动: http://{host}:{CONFIG['SERVER_PORT']}/{CONFIG['HTML_FILE']}")
            if host not in ('127.0.0.1', 'localhost', '::1'):
                print(f"⚠️ 已绑定 {host}（局域网可访问）：终端 / Harness 等危险接口仍需本机或 token。")
            webbrowser.open(f"http://localhost:{CONFIG['SERVER_PORT']}/{CONFIG['HTML_FILE']}")
            httpd.serve_forever()
    except OSError as e:
        if e.errno == 48: print(f"❌ 端口{CONFIG['SERVER_PORT']}被占用")
        else: print(f"❌ {e}")
    except KeyboardInterrupt: print("\n✅ 已停止")


if __name__ == "__main__":
    print(f"🎵 枫溪铃音乐播放器 V{CONFIG['VERSION']} 修复版 第一代")
    # 初始化AGI记忆库目录
    try:
        _mem_candidates = [os.path.join(os.path.dirname(os.path.abspath(__file__)), 'memory_lib'), os.path.join(os.getcwd(), 'memory_lib')]
        _mem_base = None
        for _p in _mem_candidates:
            try:
                os.makedirs(_p, exist_ok=True)
                _mem_base = _p
                break
            except:
                pass
        if _mem_base:
            os.makedirs(os.path.join(_mem_base, 'files'), exist_ok=True)
            os.makedirs(os.path.join(_mem_base, 'images'), exist_ok=True)
            print(f"✅ AGI记忆库已初始化: {_mem_base}")
    except Exception as _mem_err:
        print(f"⚠️ AGI记忆库初始化失败: {_mem_err}")
    music_list, title_list = scan_media(CONFIG["MUSIC_DIRS"], CONFIG["SUPPORT_AUDIO"], NET_MUSIC)
    video_list, video_titles = scan_media(CONFIG["VIDEO_DIRS"], CONFIG["SUPPORT_VIDEO"], NET_VIDEO)
    generate_html(music_list, title_list, video_list, video_titles)
    start()
