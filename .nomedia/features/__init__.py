# 功能模块集合：加载 .nomedia/features/ 下的模块，收集它们的路由与前端资源
import importlib
import os

_modules = []
_loaded = []


def load_all_features(app):
    """逐个加载功能模块：调用模块的 init(app) 注册路由（app.routes）。"""
    global _modules, _loaded
    _modules = []
    _loaded = []
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        names = sorted(os.listdir(here))
    except Exception as e:
        print(u'⚠️ 功能模块目录不可读: %s' % e)
        return _loaded
    for name in names:
        if not name.endswith('.py') or name.startswith('__'):
            continue
        mod_name = name[:-3]
        try:
            m = importlib.import_module('features.' + mod_name)
            if hasattr(m, 'init'):
                m.init(app)
            _modules.append(m)
            _loaded.append(mod_name)
            print(u'✅ 功能模块加载: %s' % mod_name)
        except Exception as e:
            print(u'⚠️ 功能模块加载失败: %s -> %s' % (mod_name, e))
    return _loaded


def get_all_css():
    out = []
    for m in _modules:
        try:
            fn = getattr(m, 'get_css', None)
            if fn:
                c = fn()
                if c:
                    out.append(c)
        except Exception as e:
            print(u'⚠️ 功能模块样式失败: %s' % e)
    return chr(10).join(out)


def get_all_js():
    out = []
    for m in _modules:
        try:
            fn = getattr(m, 'get_js', None)
            if fn:
                j = fn()
                if j:
                    out.append(j)
        except Exception as e:
            print(u'⚠️ 功能模块脚本失败: %s' % e)
    return chr(10).join(out)


def get_all_html():
    out = []
    for m in _modules:
        try:
            fn = getattr(m, 'get_html', None)
            if fn:
                h = fn()
                if h:
                    out.append(h)
        except Exception as e:
            print(u'⚠️ 功能模块 HTML 失败: %s' % e)
    return chr(10).join(out)
