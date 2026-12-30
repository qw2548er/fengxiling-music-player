# 枫溪铃音乐播放器 V3.2.12

单文件 Python Web 应用：本地音乐 / 视频播放 + 在线影视聚合搜索 + 弹幕 + 投屏 +
极速缓存（本机本地化）+ 断点续播 + AI 助手 + 语音交互。

后端是 Python 标准库 `http.server`，前端页面由主程序启动时自动生成，**不依赖任何 Web 框架**。

> ⚠️ 项目状态：**早期实验版（alpha）**。功能多、改动快，代码里可能仍有 bug；
> 欢迎通过 Issues / PR 反馈或修复。

---

## 运行环境

- Python **3.8 及以上**（在 3.12 上实测通过；原包字节码显示 3.11 / 3.13 也跑过）
- **无第三方依赖**，只用标准库
- 可选：`edge-tts`（`pip install edge-tts`），装了才会有更高音质的 TTS；
  没装会自动回退到百度 TTS，不影响启动
- 建议用 Termux / 手机端 Python 运行；电脑上直接跑也可以

## 快速开始

```bash
cd fengxiling-music-player
python3 all_in_one.py
```

启动后会：

1. 扫描 `music/ MP3/ FLAC/ Downloads/ Download/ Media/` 等目录里的本地音乐（仓库不带音乐，自行放入）；
2. 扫描 `videos/ MP4/ movies/ …` 里的本地视频；
3. 生成 `index.html`；
4. 在 `http://127.0.0.1:8000/index.html` 起服务并尝试打开浏览器。

## 环境变量

| 变量 | 默认值 | 说明 |
|---|---|---|
| `FXL_HOST` | `127.0.0.1` | 改成 `0.0.0.0` 可让局域网访问（危险接口仍需 token） |
| `FXL_TOKEN` | 启动时随机生成 | 终端等可执行命令的接口所需口令，启动日志会打印出来 |

> 默认只绑定本机。局域网访问时，能执行命令的接口（`/api/terminal/*`、
> `/api/video/test_source`）必须带 `?token=xxx` 或请求头
> `X-Auth-Token: xxx`，否则返回 403。

## 目录结构

```
fengxiling-music-player/
├── all_in_one.py            # 主程序：配置 / 路由 / HTML 模板 / HTTP Handler
├── voice_system_inject.py   # 语音交互系统（CSS/HTML/JS 注入）
├── index.html               # 启动时生成的单页前端（可删，会重新生成）
├── lib/hls.min.js           # 本地 hls.js（m3u8 播放，断网也能用）
├── data/                    # 运行时数据（JSON，首次运行自动生成）
│   ├── video_settings.json  # 视频采集源设置（含备份 .bak.json）
│   ├── video_cache.json     # 极速缓存索引
│   ├── video_cache/         # 本机缓存的分片 / 视频文件
│   └── watch_history.json   # 观看记录
├── .nomedia/
│   ├── features/            # 15 个功能模块（路由 + 前端资源）
│   └── assets/              # Lottie 动画 / 字体 / 图片
├── memory_lib/              # AI 记忆库（files / images，首次运行自动生成）
├── android-shell/           # Android WebView 壳 APK（可选）
├── 修复说明.md              # 历次改动记录（含 V3.2.12）
├── 修补说明_缓存限速.md     # 缓存下载给播放让路的说明
└── 修补说明_观看记录.md     # 观看记录同名函数互相覆盖的修复说明
```

> **AI 工作台**：对话 / 图片生成 / 记忆库 / 设置 / 终端。
> 对话与生图使用设置页里配置的模型 API（DeepSeek / 豆包 / OpenClaw / 自定义），
> 不依赖任何外部源码目录；终端功能对应 `/api/terminal/*`。
> DSH 相关的源码浏览 / 演示任务 / 一键部署页已移除，仓库不包含 DSH 源码。

## 功能模块

`.nomedia/features/` 下 15 个模块，启动时自动加载并把路由挂到主程序：

| 模块 | 作用 |
|---|---|
| `video_cache` | 极速缓存 / 断点续播 / 后台预缓存 |
| `playback_guard` | 播放退出停声、本机与远端观看记录合并、记录页搜索 |
| `history` | 观看记录读写 |
| `favorite` | 收藏 |
| `danmaku` | 弹幕存取 |
| `cast` | DLNA 投屏（SSDP + AVTransport） |
| `download` / `cache` / `timer` / `applock` / `live` / `qrcode` / `webview` | 下载、缓存管理、定时、应用锁、直播、二维码、书签 |
| `video_ext` / `settings_guard` | 播放器增强与设置防重置（纯前端注入） |

## Android 壳（可选）

### 内置 Python 一体版（推荐，装完即用）

`android/` 是内置 Chaquopy（CPython 3.12）的完整 APK 工程：

- 把 `all_in_one.py`、`voice_system_inject.py`、`.nomedia/`、`lib/` 打成
  `android/app/src/main/assets/player_bundle.zip` 随 APK 分发
- 首次启动解压到应用私有目录，自动启动本地服务 `127.0.0.1:8000`，WebView 加载页面
- 不再需要 Termux；申请「所有文件访问」权限用于扫描
  `/storage/emulated/0/Download/music-player/` 下的音乐/视频（以及系统 `Music`/`Movies` 等目录）
- 由 GitHub Actions 云端构建：`.github/workflows/build-android.yml`，
  产物上传到 Release：`fengxiling-player-3.2.12-embedded.apk`

### 旧版 WebView 壳

`android-shell/枫溪铃音乐播放器_3.1.0.apk` 是一个 WebView 壳：

- 安装后打开，会加载 `http://localhost:8000/index.html`（地址可在连接页修改）
- 需要先在手机（如 Termux）里运行：
  ```bash
  cd /sdcard/Download/music-player
  python all_in_one.py
  ```
- 壳自带系统 TTS 朗读与音色训练/保存能力（`FengxilingNative` JS 桥）

## 常见问题

**端口被占用**：改 `CONFIG["SERVER_PORT"]`（`all_in_one.py` 顶部）后重启。

**页面空白 / 功能没加载**：看启动日志是否出现
`✅ 功能模块加载 15 个`、`✅ 功能模块已注入`、`✅ 语音交互系统已注入`；
`.nomedia/features/__init__.py` 必须存在，缺了会导致所有功能路由失效。

**观看记录不保存**：检查 `data/` 目录是否可写；空文件会被自动重建，不需要手动删。

**缓存把带宽吃满、播放卡**：见 `修补说明_缓存限速.md`，顶部有
`PLAY_CHUNK_SLEEP` / `IDLE_CHUNK_SLEEP` / `PLAY_WINDOW` 三个可调参数。

## 注意与免责声明

- 本项目是**个人练习 / 实验项目**，代码中可能存在 bug，按现状（AS IS）提供。
- 在线影视使用的是第三方采集接口，**内容版权与合规风险由使用者自行承担**；
  请勿将本项目用于任何侵权或违法用途。
- 字体（TTXiChaoYuanJ 等）与 Lottie 素材的授权未确认，商用前请自行核实；
  如原作者有异议，请联系删除。
- 本地音乐、私人数据、观看记录、记忆库均未包含在仓库中。
- 本项目以 MIT License 开源（见 `LICENSE`）。
