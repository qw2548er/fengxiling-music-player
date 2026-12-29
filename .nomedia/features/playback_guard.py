# 播放与观看记录加固模块
# 1) 退出播放/退出全屏后彻底停声
# 2) 关闭播放器后回到进入播放前的那一屏，不再被丢回主页面
# 3) 观看记录落盘 + 与浏览器备份合并 + 观看记录页搜索框可用


def init(app):
    return None


def get_css():
    return '''
.danmu-history-empty{text-align:center;padding:40px;opacity:.5}
'''


def get_js():
    return '''

// ====================== 播放退出与观看记录加固 ======================
// 本段只用轮询/事件旁路的方式挂钩，刻意不重定义主程序里的同名函数：
// 同一段脚本里函数声明会被提升，先存原函数再重定义同名函数会把自己的新函数
// 当成原函数，造成无限递归（已实测 RangeError: Maximum call stack size exceeded）。

var SQ = String.fromCharCode(39);
var QT = String.fromCharCode(34);

// ---------- 1. 彻底停掉视频声音 ----------
function fxlStopVideoAudio() {
  try { if (window._ovHls) { window._ovHls.destroy(); window._ovHls = null; } } catch (e) {}
  var ids = ["ov-player", "ov-fullscreen-player"];
  for (var i = 0; i < ids.length; i++) {
    var v = document.getElementById(ids[i]);
    if (!v) continue;
    try { v.pause(); } catch (e) {}
    try { v.removeAttribute("src"); } catch (e) {}
    try { v.src = ""; } catch (e) {}
    try { v.load(); } catch (e) {}
  }
  var vids = document.querySelectorAll("video");
  for (var k = 0; k < vids.length; k++) {
    if (!vids[k].paused) { try { vids[k].pause(); } catch (e) {} }
  }
}

function fxlToast(msg) {
  if (typeof danmuToast === "function") { danmuToast(msg); return; }
  var el = document.createElement("div");
  el.className = "video-ext-toast";
  el.textContent = msg;
  document.body.appendChild(el);
  setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 1800);
}

// ---------- 2. 记住播放器没开时停在哪一屏 ----------
var fxlScreenMemo = [];

function fxlPlayerVisible() {
  var m = document.getElementById("danmu-player-modal");
  if (!m) return false;
  var d = m.style.display;
  return !!(d && d !== "none");
}

function fxlCollectScreens() {
  var out = [];
  var nodes = document.querySelectorAll("[id$=-modal], [id$=-page], [class*=-page]");
  for (var i = 0; i < nodes.length; i++) {
    var el = nodes[i];
    if (!el || !el.id) continue;
    if (el.id === "danmu-player-modal" || el.id === "danmu-fullscreen-player") continue;
    var d = el.style.display;
    if (d && d !== "none") out.push([el.id, d]);
  }
  return out;
}

setInterval(function () {
  if (!fxlPlayerVisible()) fxlScreenMemo = fxlCollectScreens();
}, 700);

function fxlRestoreScreens() {
  for (var i = 0; i < fxlScreenMemo.length; i++) {
    var el = document.getElementById(fxlScreenMemo[i][0]);
    if (!el) continue;
    var cur = el.style.display;
    if (!cur || cur === "none") el.style.display = fxlScreenMemo[i][1];
  }
}

var fxlLastVideoSrc = "";

function closeVideoPlayer() {
  try {
    var ov = document.getElementById("ov-player");
    if (ov && ov.src) fxlLastVideoSrc = ov.src;
  } catch (e) {}
  fxlStopVideoAudio();
  var m = document.getElementById("danmu-player-modal");
  if (m) m.style.display = "none";
  fxlRestoreScreens();
}

function closeFullscreenPlayer() {
  fxlStopVideoAudio();
  var f = document.getElementById("danmu-fullscreen-player");
  if (f) f.style.display = "none";
  var m = document.getElementById("danmu-player-modal");
  if (m) m.style.display = "flex";
  var vid = document.getElementById("ov-player");
  if (vid && fxlLastVideoSrc) {
    try { vid.src = fxlLastVideoSrc; vid.load(); } catch (e) {}
  }
}

function openFullscreenPlayer() {
  var ov = document.getElementById("ov-player");
  var src = ov ? (ov.src || "") : "";
  if (!src || src.indexOf("blob:") === 0) {
    // 分片流（hls.js / 本机缓存）的 blob 地址不能搬到另一个 <video> 上，
    // 改用整页放大：画面与声音不中断，效果一样是铺满屏幕。
    if (typeof fxlToggleVideoZoom === "function") { fxlToggleVideoZoom(); return; }
    fxlToast("当前设备不支持整屏放大，已继续在窗口内播放");
    return;
  }
  fxlLastVideoSrc = src;
  if (ov) { try { ov.pause(); } catch (e) {} }
  var m = document.getElementById("danmu-player-modal");
  if (m) m.style.display = "none";
  var f = document.getElementById("danmu-fullscreen-player");
  if (f) f.style.display = "flex";
  var vid = document.getElementById("ov-fullscreen-player");
  if (vid) {
    try { vid.src = src; vid.load(); vid.play(); } catch (e) {}
  }
}

setInterval(function () {
  var m = document.getElementById("danmu-player-modal");
  var f = document.getElementById("danmu-fullscreen-player");
  if (!m || !m.style.display || m.style.display === "none") {
    var a = document.getElementById("ov-player");
    if (a && !a.paused) { try { a.pause(); } catch (e) {} }
  }
  if (!f || !f.style.display || f.style.display === "none") {
    var b = document.getElementById("ov-fullscreen-player");
    if (b && !b.paused) { try { b.pause(); } catch (e) {} }
  }
}, 3000);

document.addEventListener("visibilitychange", function () {
  if (document.hidden) {
    var vids = document.querySelectorAll("video");
    for (var i = 0; i < vids.length; i++) { try { vids[i].pause(); } catch (e) {} }
  }
});

// ---------- 3. 观看记录落盘（轮询旁路） ----------
function fxlHistorySave(allowEmpty) {
  try {
    return fetch("/api/history/save", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ records: watchHistory, allow_empty: !!allowEmpty })
    }).then(function (r) { return r.json(); }).catch(function () {});
  } catch (e) { return Promise.resolve(); }
}

function fxlHistoryMerge(remote) {
  var local = (typeof watchHistory !== "undefined" && Array.isArray(watchHistory)) ? watchHistory : [];
  var map = {};
  function fxlKey(r) { return String(r.title || "") + "|" + String(r.episode || "") + "|" + String(r.id || ""); }
  function fxlPut(r) {
    if (!r || (!r.title && !r.id)) return;
    var k = fxlKey(r);
    if (!map[k] || (r.time || 0) > (map[k].time || 0)) map[k] = r;
  }
  var i;
  for (i = 0; i < remote.length; i++) fxlPut(remote[i]);
  for (i = 0; i < local.length; i++) fxlPut(local[i]);
  var out = [];
  for (var k2 in map) { if (Object.prototype.hasOwnProperty.call(map, k2)) out.push(map[k2]); }
  out.sort(function (a, b) { return (b.time || 0) - (a.time || 0); });
  return out.slice(0, 1000);
}

var fxlHistorySnap = null;
var fxlHistorySynced = false;

function fxlHistorySyncOnce() {
  fetch("/api/history", { cache: "no-store" })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var remote = (d && d.records) ? d.records : [];
      var merged = fxlHistoryMerge(remote);
      if (merged.length && JSON.stringify(merged) !== JSON.stringify(watchHistory)) {
        watchHistory = merged;
        try { localStorage.setItem("fxl_watch_history", JSON.stringify(merged)); } catch (e) {}
        if (merged.length !== remote.length) fxlHistorySave(false);
      }
      fxlHistorySynced = true;
      fxlHistorySnap = JSON.stringify(watchHistory);
    })
    .catch(function () {
      fxlHistorySynced = true;
      fxlHistorySnap = JSON.stringify(watchHistory);
    });
}

setInterval(function () {
  if (typeof watchHistory === "undefined" || !Array.isArray(watchHistory)) return;
  if (!fxlHistorySynced) return;
  var snap = JSON.stringify(watchHistory);
  if (fxlHistorySnap === null) { fxlHistorySnap = snap; return; }
  if (snap === fxlHistorySnap) return;
  var wasEmpty = (fxlHistorySnap === "[]");
  fxlHistorySnap = snap;
  if (watchHistory.length === 0 && !wasEmpty) fxlHistorySave(true);
  else if (watchHistory.length > 0) fxlHistorySave(false);
}, 2500);

// ---------- 4. 观看记录页搜索框（原来是死的） ----------
function fxlHistoryItemHtml(item, index) {
  var timeStr = (typeof formatTime === "function") ? formatTime(item.time) : "";
  var open = "playFromHistory(" + SQ;
  var close = SQ + ")";
  var delCall = "deleteWatchRecord(" + index + ")";
  return "<div class=" + QT + "danmu-history-item" + QT + ">" +
    "<div class=" + QT + "danmu-history-cover" + QT + " onclick=" + QT + open + item.id + close + QT + ">" + (item.cover ? "<img src=" + QT + item.cover + QT + ">" : "") + "</div>" +
    "<div class=" + QT + "danmu-history-info" + QT + " onclick=" + QT + open + item.id + close + QT + ">" +
      "<div class=" + QT + "danmu-history-title-item" + QT + ">" + (item.title || "") + "</div>" +
      "<div class=" + QT + "danmu-history-episode" + QT + ">" + (item.episode || "") + "</div>" +
      "<div class=" + QT + "danmu-history-meta" + QT + ">" +
        "<span class=" + QT + "danmu-source-tag" + QT + ">" + (item.source || "默认") + "</span>" +
        "<div class=" + QT + "danmu-history-progress" + QT + ">" +
          "<div class=" + QT + "danmu-progress-bar" + QT + "><div class=" + QT + "danmu-progress-fill" + QT + " style=" + QT + "width:" + (item.progress || 0) + "%" + QT + "></div></div>" +
          "<span class=" + QT + "danmu-history-progress-text" + QT + ">已看 " + (item.progress || 0) + "%</span>" +
        "</div>" +
      "</div>" +
    "</div>" +
    "<div class=" + QT + "danmu-history-right" + QT + ">" +
      "<span class=" + QT + "danmu-history-time" + QT + ">" + timeStr + "</span>" +
      "<button class=" + QT + "danmu-history-delete" + QT + " onclick=" + QT + delCall + QT + "><i class=" + QT + "fa-regular fa-trash-can" + QT + "></i></button>" +
    "</div>" +
  "</div>";
}

function fxlRenderHistoryFiltered(kw) {
  var container = document.getElementById("danmu-history-list");
  var countEl = document.getElementById("danmu-history-count");
  if (!container) return;
  var list = [];
  for (var i = 0; i < watchHistory.length; i++) {
    var r = watchHistory[i];
    var blob = ((r.title || "") + " " + (r.year || "") + " " + (r.author || "") + " " + (r.area || "") + " " + (r.episode || "") + " " + (r.actor || "") + " " + (r.director || "")).toLowerCase();
    if (blob.indexOf(kw) !== -1) list.push([r, i]);
  }
  if (countEl) countEl.textContent = list.length + " 部";
  if (!list.length) {
    container.innerHTML = "<div class=" + QT + "danmu-history-empty" + QT + ">没有匹配的观看记录</div>";
    return;
  }
  container.innerHTML = list.map(function (pair) { return fxlHistoryItemHtml(pair[0], pair[1]); }).join("");
}

function fxlHistorySearchBind() {
  var box = document.querySelector(".danmu-history-search input");
  if (!box || box.dataset.fxlBound === "1") return;
  box.dataset.fxlBound = "1";
  box.addEventListener("input", function () {
    var raw = this.value || "";
    var kw = raw.trim().toLowerCase();
    if (!kw) { if (typeof renderAllHistory === "function") renderAllHistory(); return; }
    fxlRenderHistoryFiltered(kw);
  });
}

setTimeout(function () { fxlHistorySearchBind(); fxlHistorySyncOnce(); }, 2500);
setTimeout(fxlHistorySearchBind, 6000);
'''
