# -*- coding: utf-8 -*-
"""Android bootstrap: run the embedded 枫溪铃 music player on 127.0.0.1:8000.

Called from Java after the player bundle has been extracted to app storage:
    android_boot.boot('/data/user/0/com.fengxiling.player/files/player')
"""
import os
import sys
import threading
import traceback

_started = False


def _log(msg):
    try:
        print('[android_boot] ' + str(msg), flush=True)
    except Exception:
        pass


def _existing_dirs(candidates):
    out = []
    for d in candidates:
        try:
            if os.path.isdir(d):
                out.append(d)
        except Exception:
            pass
    return out


def boot(player_dir):
    """Start the music player HTTP server in a background thread (idempotent)."""
    global _started
    if _started:
        return True
    _started = True
    try:
        player_dir = os.path.abspath(player_dir)
        os.chdir(player_dir)
        if player_dir not in sys.path:
            sys.path.insert(0, player_dir)
        os.environ.setdefault('FXL_HOST', '127.0.0.1')
        os.environ.setdefault('BROWSER', 'true')

        import all_in_one as app

        # Never try to launch an external browser on Android.
        try:
            app.webbrowser.open = lambda *a, **k: None
        except Exception:
            pass

        # ---- media directories on public storage ----
        ext = '/storage/emulated/0/Download/music-player'
        music_candidates = [
            os.path.join(ext, 'music'), os.path.join(ext, 'MP3'),
            os.path.join(ext, 'FLAC'), os.path.join(ext, 'Downloads'),
            os.path.join(ext, 'Download'), os.path.join(ext, 'Media'),
            '/storage/emulated/0/Music',
            '/storage/emulated/0/Download/音乐',
            '/storage/emulated/0/Download/「音理音理」音乐下载存储地',
            '/storage/emulated/0/Download/kgmusic',
        ]
        video_candidates = [
            os.path.join(ext, 'videos'), os.path.join(ext, 'MP4'),
            os.path.join(ext, 'movies'), os.path.join(ext, 'Media'),
            '/storage/emulated/0/Movies',
            '/storage/emulated/0/DCIM/Camera',
        ]
        music_dirs = _existing_dirs(music_candidates)
        video_dirs = _existing_dirs(video_candidates)
        try:
            app.CONFIG['MUSIC_DIRS'] = music_dirs
            app.CONFIG['VIDEO_DIRS'] = video_dirs
        except Exception:
            pass
        _log('music dirs: %r' % (music_dirs,))

        # ---- allow serving media from absolute public-storage paths ----
        try:
            from urllib.parse import unquote as _unquote
            _orig_translate = app.Handler.translate_path
            _allowed_roots = ('/storage/', '/sdcard/')

            def _translate_path(self, path):
                p = _unquote(path.split('?', 1)[0])
                if p.startswith(_allowed_roots):
                    return os.path.normpath(p)
                return _orig_translate(self, path)

            app.Handler.translate_path = _translate_path
        except Exception:
            _log('translate_path patch failed:\n' + traceback.format_exc())

        # ---- subprocess(shell=True) must use Android's /system/bin/sh ----
        try:
            shell_path = '/system/bin/sh' if os.path.exists('/system/bin/sh') else None
            if shell_path:
                _orig_run = app.subprocess.run

                def _run(cmd, *a, **kw):
                    if kw.get('shell') and 'executable' not in kw:
                        kw['executable'] = shell_path
                    return _orig_run(cmd, *a, **kw)

                app.subprocess.run = _run
        except Exception:
            _log('subprocess patch failed:\n' + traceback.format_exc())

        # ---- writable dirs inside app storage ----
        try:
            mem = os.path.join(player_dir, 'memory_lib')
            os.makedirs(os.path.join(mem, 'files'), exist_ok=True)
            os.makedirs(os.path.join(mem, 'images'), exist_ok=True)
            data = os.path.join(player_dir, 'data')
            os.makedirs(data, exist_ok=True)
        except Exception:
            _log('dir init failed:\n' + traceback.format_exc())

        # ---- scan local media and generate the page ----
        try:
            music_list, title_list = app.scan_media(
                app.CONFIG['MUSIC_DIRS'], app.CONFIG['SUPPORT_AUDIO'], getattr(app, 'NET_MUSIC', []))
            video_list, video_titles = app.scan_media(
                app.CONFIG['VIDEO_DIRS'], app.CONFIG['SUPPORT_VIDEO'], getattr(app, 'NET_VIDEO', []))
            app.generate_html(music_list, title_list, video_list, video_titles)
            _log('html generated, songs=%d videos=%d' % (len(music_list), len(video_list)))
        except Exception:
            _log('scan/generate failed:\n' + traceback.format_exc())

        # ---- start HTTP server in a daemon thread ----
        try:
            t = threading.Thread(target=app.start, name='fengxiling-server', daemon=True)
            t.start()
        except Exception:
            _log('server thread failed:\n' + traceback.format_exc())
        _log('boot done')
        return True
    except Exception:
        _log('boot failed:\n' + traceback.format_exc())
        return False
