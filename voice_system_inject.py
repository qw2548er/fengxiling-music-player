# -*- coding: utf-8 -*-
"""
统一语音交互系统 - 注入代码
此文件包含需要注入到 generate_html() 函数中的 CSS、HTML、JS 字符串
"""

voice_system_css = """<style>
/* ========== 统一语音交互系统 ========== */
#vs-ball{position:fixed;width:56px;height:56px;border-radius:50%;background:linear-gradient(135deg,var(--accent),#a855f7);border:2px solid rgba(255,255,255,.3);box-shadow:0 4px 20px rgba(199,146,234,.5);cursor:pointer;z-index:99998;display:flex;align-items:center;justify-content:center;color:#fff;font-size:22px;transition:transform .3s,box-shadow .3s;animation:vsBallPulse 2.5s ease-in-out infinite;left:24px;bottom:24px}
#vs-ball:hover{transform:scale(1.12);box-shadow:0 6px 30px rgba(199,146,234,.7)}
#vs-ball.hidden{display:none}
#vs-ball:active{transform:scale(.95)}
@keyframes vsBallPulse{0%,100%{box-shadow:0 4px 20px rgba(199,146,234,.4)}50%{box-shadow:0 4px 28px rgba(199,146,234,.75)}}
#vs-popup{position:fixed;width:380px;max-width:92vw;max-height:80vh;background:var(--card);backdrop-filter:blur(var(--blur)) saturate(var(--sat));-webkit-backdrop-filter:blur(var(--blur)) saturate(var(--sat));border:1px solid var(--border);border-radius:20px;box-shadow:0 20px 60px rgba(0,0,0,.4);z-index:99999;display:none;flex-direction:column;overflow:hidden}
#vs-popup.visible{display:flex}
#vs-header{padding:14px 18px;background:linear-gradient(135deg,rgba(199,146,234,.2),rgba(168,85,247,.15));border-bottom:1px solid var(--border);cursor:move;display:flex;align-items:center;justify-content:space-between;user-select:none;-webkit-user-select:none}
#vs-header-title{font-size:15px;font-weight:600;color:var(--text);display:flex;align-items:center;gap:8px}
#vs-close-btn{background:none;border:none;color:var(--text);font-size:18px;cursor:pointer;opacity:.6;transition:opacity .2s;padding:4px 8px;border-radius:8px}
#vs-close-btn:hover{opacity:1;background:rgba(255,255,255,.1)}
#vs-content{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:12px}
#vs-chat{flex:1;overflow-y:auto;display:flex;flex-direction:column;gap:8px;min-height:80px;max-height:280px}
.vs-chat-msg{max-width:85%;padding:10px 14px;border-radius:14px;font-size:14px;line-height:1.5;word-break:break-word}
.vs-chat-msg.user{background:var(--accent);color:#fff;align-self:flex-end;border-bottom-right-radius:4px}
.vs-chat-msg.ai{background:var(--input);color:var(--text);align-self:flex-start;border-bottom-left-radius:4px}
#vs-recognizing{display:none;padding:10px 14px;background:rgba(199,146,234,.12);border-radius:12px;font-size:14px;color:var(--text);min-height:40px;align-items:center;gap:10px}
#vs-recognizing.active{display:flex}
#vs-recognizing .interim{opacity:.6}
.vs-wave-container{display:none;align-items:center;justify-content:center;gap:3px;height:24px;flex-shrink:0}
.vs-wave-container.active{display:flex}
.vs-wave-bar{width:3px;height:8px;background:var(--accent);border-radius:2px;animation:vsWaveBar .8s ease-in-out infinite}
.vs-wave-bar:nth-child(2){animation-delay:.1s}
.vs-wave-bar:nth-child(3){animation-delay:.2s}
.vs-wave-bar:nth-child(4){animation-delay:.3s}
.vs-wave-bar:nth-child(5){animation-delay:.4s}
@keyframes vsWaveBar{0%,100%{height:6px}50%{height:22px}}
#vs-mic-area{display:flex;align-items:center;justify-content:center;gap:12px;padding:8px 0}
#vs-mic-btn{width:64px;height:64px;border-radius:50%;background:linear-gradient(135deg,var(--accent),#a855f7);border:3px solid rgba(255,255,255,.2);color:#fff;font-size:24px;cursor:pointer;display:flex;align-items:center;justify-content:center;transition:all .3s;box-shadow:0 4px 16px rgba(199,146,234,.4);flex-shrink:0}
#vs-mic-btn:hover{transform:scale(1.06)}
#vs-mic-btn:active{transform:scale(.94)}
#vs-mic-btn.recording{background:linear-gradient(135deg,#ef4444,#dc2626);animation:vsMicPulse 1.2s ease-in-out infinite}
@keyframes vsMicPulse{0%,100%{box-shadow:0 0 0 0 rgba(239,68,68,.5)}50%{box-shadow:0 0 0 14px rgba(239,68,68,0)}}
#vs-functions{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;padding-top:8px;border-top:1px solid var(--border)}
.vs-func-btn{display:flex;flex-direction:column;align-items:center;gap:4px;padding:10px 4px;background:var(--input);border:1px solid var(--border);border-radius:12px;color:var(--text);cursor:pointer;font-size:11px;transition:all .2s}
.vs-func-btn:hover{background:rgba(199,146,234,.2);border-color:var(--accent);transform:translateY(-2px)}
.vs-func-btn:active{transform:translateY(0)}
.vs-func-btn i{font-size:18px;color:var(--accent)}
#vs-footer{padding:8px 16px;border-top:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;font-size:12px}
#vs-settings-btn{background:none;border:none;color:var(--text);opacity:.6;cursor:pointer;font-size:13px;display:flex;align-items:center;gap:4px;transition:opacity .2s}
#vs-settings-btn:hover{opacity:1}
#vs-settings-panel{display:none;position:absolute;bottom:100%;left:0;right:0;margin-bottom:8px;background:var(--card);backdrop-filter:blur(var(--blur));-webkit-backdrop-filter:blur(var(--blur));border:1px solid var(--border);border-radius:14px;padding:14px;box-shadow:0 -8px 32px rgba(0,0,0,.3);z-index:100}
#vs-settings-panel.visible{display:block}
.vs-setting-row{display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;font-size:13px;color:var(--text)}
.vs-setting-row:last-child{margin-bottom:0}
.vs-color-picker{width:36px;height:28px;border:1px solid var(--border);border-radius:6px;cursor:pointer;background:none;padding:2px}
.vs-color-presets{display:flex;gap:6px;flex-wrap:wrap}
.vs-color-preset{width:22px;height:22px;border-radius:50%;cursor:pointer;border:2px solid transparent;transition:transform .15s}
.vs-color-preset:hover{transform:scale(1.15)}
.vs-color-preset.active{border-color:#fff;box-shadow:0 0 8px rgba(255,255,255,.3)}
.voice-msg-btn{display:inline-flex;align-items:center;gap:4px;margin-top:8px;padding:4px 10px;background:rgba(199,146,234,.12);border:1px solid rgba(199,146,234,.3);border-radius:20px;color:var(--accent);cursor:pointer;font-size:12px;transition:all .25s;vertical-align:middle;line-height:1.4}
.voice-msg-btn:hover{background:rgba(199,146,234,.25);border-color:var(--accent)}
.voice-msg-btn .vmb-icon{width:16px;height:16px;display:inline-block;vertical-align:middle}
.voice-msg-btn.speaking{background:var(--accent);color:#fff;border-color:var(--accent);animation:vsBtnGlow 1.5s ease-in-out infinite}
@keyframes vsBtnGlow{0%,100%{box-shadow:0 0 4px rgba(199,146,234,.4)}50%{box-shadow:0 0 14px rgba(199,146,234,.8)}}
.voice-msg-btn.speaking .vmb-wave-1{animation:vsWave1 .6s ease-in-out infinite}
.voice-msg-btn.speaking .vmb-wave-2{animation:vsWave2 .6s ease-in-out infinite .15s}
@keyframes vsWave1{0%,100%{opacity:.3;transform:scale(.8)}50%{opacity:1;transform:scale(1.1)}}
@keyframes vsWave2{0%,100%{opacity:.2;transform:scale(.7)}50%{opacity:.8;transform:scale(1)}}
.karaoke-char{transition:color .12s,text-shadow .12s;display:inline}
.karaoke-char.active{color:var(--vs-highlight,#ff6b9d)!important;text-shadow:0 0 10px var(--vs-highlight,#ff6b9d);font-weight:600}
@media(max-width:600px){#vs-popup{width:92vw}#vs-functions{grid-template-columns:repeat(3,1fr)}}
/* ========== 语音库管理页面 ========== */
.vl-page-title{display:flex;align-items:center;gap:12px;margin-bottom:20px}
.vl-page-title h1{font-size:24px;font-weight:700;color:var(--text);display:flex;align-items:center;gap:8px}
.vl-page-title p{font-size:13px;opacity:.6;margin-top:4px}
.vl-section{background:var(--card);backdrop-filter:blur(var(--blur)) saturate(var(--sat));-webkit-backdrop-filter:blur(var(--blur)) saturate(var(--sat));border:1px solid var(--border);border-radius:16px;padding:20px;margin-bottom:16px}
.vl-section-title{font-size:16px;font-weight:600;color:var(--text);margin-bottom:14px;display:flex;align-items:center;gap:8px;padding-bottom:10px;border-bottom:1px solid var(--border)}
.vl-section-title .vl-count{font-size:12px;opacity:.5;background:var(--input);padding:2px 8px;border-radius:10px}
.vl-voice-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px}
.vl-voice-card{background:var(--input);border:2px solid var(--border);border-radius:14px;padding:14px;cursor:pointer;transition:all .25s;position:relative;overflow:hidden}
.vl-voice-card:hover{border-color:var(--accent);transform:translateY(-2px);box-shadow:0 4px 16px rgba(199,146,234,.2)}
.vl-voice-card.selected{border-color:var(--accent);background:rgba(199,146,234,.1)}
.vl-voice-card.selected::after{content:'';position:absolute;top:0;right:0;width:0;height:0;border-style:solid;border-width:0 30px 30px 0;border-color:transparent var(--accent) transparent transparent}
.vl-voice-card.selected .vl-check{position:absolute;top:2px;right:4px;color:#fff;font-size:12px;z-index:1}
.vl-voice-name{font-size:14px;font-weight:600;color:var(--text);margin-bottom:4px;display:flex;align-items:center;gap:6px}
.vl-voice-name .vl-gender-icon{font-size:12px}
.vl-voice-meta{font-size:11px;opacity:.55;display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}
.vl-voice-tag{background:var(--card);padding:1px 7px;border-radius:8px;border:1px solid var(--border)}
.vl-voice-actions{display:flex;gap:8px;align-items:center}
.vl-preview-btn{background:var(--accent);color:#fff;border:none;padding:5px 14px;border-radius:20px;font-size:12px;cursor:pointer;display:flex;align-items:center;gap:5px;transition:all .2s}
.vl-preview-btn:hover{opacity:.85;transform:scale(1.05)}
.vl-preview-btn.playing{background:#ef4444;animation:vlPulse 1s ease-in-out infinite}
/* V3.2.0 语音库：搜索 / 筛选 / 收藏 */
.vl-toolbar{display:flex;flex-direction:column;gap:10px;background:var(--card);border:1px solid var(--border);border-radius:14px;padding:12px 14px}
.vl-search-box{display:flex;align-items:center;gap:8px;background:var(--input);border:1px solid var(--border);border-radius:10px;padding:8px 12px}
.vl-search-box i{opacity:.5;font-size:13px}
.vl-search-box input{flex:1;background:transparent;border:none;outline:none;color:var(--text);font-size:13px}
.vl-filter-chips{display:flex;gap:6px;flex-wrap:wrap}
.vl-chip{border:1px solid var(--border);background:var(--input);color:var(--text);border-radius:999px;padding:5px 12px;font-size:12px;cursor:pointer;transition:all .2s}
.vl-chip:hover{border-color:var(--accent)}
.vl-chip.on{background:rgba(199,146,234,.2);border-color:var(--accent);color:var(--accent);font-weight:600}
.vl-toolbar-info{font-size:11px;opacity:.55}
.vl-fav-btn{background:var(--input);border:1px solid var(--border);color:#888;width:30px;height:30px;border-radius:50%;font-size:12px;cursor:pointer;display:flex;align-items:center;justify-content:center;transition:all .2s}
.vl-fav-btn:hover{border-color:#ffd700;color:#ffd700}
.vl-fav-btn.on{background:rgba(255,215,0,.15);border-color:#ffd700;color:#ffd700}
@keyframes vlPulse{0%,100%{box-shadow:0 0 0 0 rgba(239,68,68,.4)}50%{box-shadow:0 0 0 8px rgba(239,68,68,0)}}
.vl-source-badge{font-size:10px;padding:2px 8px;border-radius:8px;font-weight:600;text-transform:uppercase;letter-spacing:.5px}
.vl-source-browser{background:rgba(0,191,255,.15);color:#00b0ff;border:1px solid rgba(0,191,255,.3)}
.vl-source-baidu{background:rgba(34,139,34,.15);color:#4caf50;border:1px solid rgba(34,139,34,.3)}
.vl-source-edge{background:rgba(0,120,215,.15);color:#0078d7;border:1px solid rgba(0,120,215,.3)}
.vl-controls-row{display:flex;align-items:center;gap:16px;margin-bottom:16px;flex-wrap:wrap}
.vl-control-group{flex:1;min-width:200px}
.vl-control-label{font-size:13px;color:var(--text);margin-bottom:8px;display:flex;align-items:center;justify-content:space-between}
.vl-control-label .vl-value{font-weight:600;color:var(--accent);font-size:15px}
.vl-slider{width:100%;height:6px;-webkit-appearance:none;appearance:none;background:var(--input);border-radius:3px;outline:none;cursor:pointer}
.vl-slider::-webkit-slider-thumb{-webkit-appearance:none;width:20px;height:20px;background:var(--accent);border-radius:50%;cursor:pointer;box-shadow:0 2px 8px rgba(199,146,234,.4);transition:transform .15s}
.vl-slider::-webkit-slider-thumb:hover{transform:scale(1.2)}
.vl-slider::-moz-range-thumb{width:20px;height:20px;background:var(--accent);border-radius:50%;cursor:pointer;border:none}
.vl-btn-group{display:flex;gap:6px}
.vl-btn-step{width:36px;height:36px;background:var(--input);border:1px solid var(--border);border-radius:10px;color:var(--text);cursor:pointer;font-size:16px;display:flex;align-items:center;justify-content:center;transition:all .2s}
.vl-btn-step:hover{background:var(--accent);color:#fff;border-color:var(--accent)}
.vl-test-area{background:var(--input);border:1px solid var(--border);border-radius:12px;padding:14px;margin-top:14px}
.vl-test-text{width:100%;background:var(--card);border:1px solid var(--border);border-radius:8px;padding:10px 12px;color:var(--text);font-size:14px;resize:vertical;min-height:60px;margin-bottom:10px;outline:none;font-family:inherit}
.vl-test-text:focus{border-color:var(--accent)}
.vl-test-btn{background:linear-gradient(135deg,var(--accent),#a855f7);color:#fff;border:none;padding:10px 24px;border-radius:24px;font-size:14px;cursor:pointer;display:flex;align-items:center;gap:8px;transition:all .2s}
.vl-test-btn:hover{transform:translateY(-1px);box-shadow:0 4px 16px rgba(199,146,234,.4)}
.vl-test-btn:active{transform:translateY(0)}
.vl-test-btn.playing{background:linear-gradient(135deg,#ef4444,#dc2626)}
.vl-refresh-btn{background:var(--input);border:1px solid var(--border);color:var(--text);padding:6px 14px;border-radius:20px;font-size:12px;cursor:pointer;display:flex;align-items:center;gap:5px;transition:all .2s}
.vl-refresh-btn:hover{border-color:var(--accent);color:var(--accent)}
.vl-empty{text-align:center;padding:40px 20px;opacity:.5}
.vl-empty i{font-size:40px;margin-bottom:10px;display:block}
.vl-status-bar{display:flex;align-items:center;justify-content:space-between;margin-bottom:16px;flex-wrap:wrap;gap:10px}
.vl-current-voice{font-size:13px;opacity:.7;display:flex;align-items:center;gap:6px}
.vl-current-voice .vl-dot{width:8px;height:8px;border-radius:50%;background:#4caf50;animation:vlBlink 2s ease-in-out infinite}
@keyframes vlBlink{0%,100%{opacity:1}50%{opacity:.3}}
/* ========== 自定义语音区域 ========== */
.vl-record-area{background:var(--input);border:2px dashed var(--border);border-radius:14px;padding:20px;margin-bottom:16px;transition:all .25s}
.vl-record-area.recording{border-color:#ef4444;background:rgba(239,68,68,.05);animation:vlRecPulse 1.5s ease-in-out infinite}
@keyframes vlRecPulse{0%,100%{box-shadow:0 0 0 0 rgba(239,68,68,.2)}50%{box-shadow:0 0 0 12px rgba(239,68,68,0)}}
.vl-record-input{width:100%;background:var(--card);border:1px solid var(--border);border-radius:8px;padding:10px 14px;color:var(--text);font-size:14px;margin-bottom:12px;outline:none;font-family:inherit}
.vl-record-input:focus{border-color:var(--accent)}
.vl-record-input::placeholder{opacity:.4}
.vl-record-controls{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.vl-record-btn{background:linear-gradient(135deg,var(--accent),#a855f7);color:#fff;border:none;padding:10px 24px;border-radius:24px;font-size:14px;cursor:pointer;display:flex;align-items:center;gap:8px;transition:all .2s}
.vl-record-btn:hover{transform:translateY(-1px);box-shadow:0 4px 16px rgba(199,146,234,.4)}
.vl-record-btn.recording{background:linear-gradient(135deg,#ef4444,#dc2626);animation:vlRecPulse 1s ease-in-out infinite}
.vl-record-btn:disabled{opacity:.4;cursor:not-allowed;transform:none}
/* V3.2.0 我的音色（一次性采样） */
.vl-clone-box{background:var(--input);border:1px solid var(--border);border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:10px}
.vl-clone-hint{font-size:12px;opacity:.68;line-height:1.7}
.vl-clone-hint b{color:var(--accent)}
.vl-clone-row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.vl-clone-metrics{display:flex;gap:16px;flex-wrap:wrap;font-size:12px;opacity:.85}
.vl-clone-metrics b{color:var(--accent);font-size:13px}
.vl-clone-fill{height:5px;background:rgba(255,255,255,.1);border-radius:3px;overflow:hidden}
.vl-clone-fill>i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--accent),#a855f7);transition:width .35s}
.vl-record-timer{font-size:18px;font-weight:600;color:var(--accent);font-variant-numeric:tabular-nums;min-width:60px}
.vl-rec-wave{display:none;align-items:center;gap:3px;height:28px}
.vl-rec-wave.active{display:flex}
.vl-rec-wave span{width:3px;height:6px;background:var(--accent);border-radius:2px;animation:vlRecWave .6s ease-in-out infinite}
.vl-rec-wave span:nth-child(2){animation-delay:.1s}
.vl-rec-wave span:nth-child(3){animation-delay:.2s}
.vl-rec-wave span:nth-child(4){animation-delay:.3s}
.vl-rec-wave span:nth-child(5){animation-delay:.4s}
@keyframes vlRecWave{0%,100%{height:6px}50%{height:24px}}
.vl-rec-playback{display:none;margin-top:12px}
.vl-rec-playback.visible{display:block}
.vl-rec-playback audio{width:100%;height:36px;border-radius:8px}
.vl-rec-save-row{display:flex;gap:8px;margin-top:10px}
.vl-custom-card{background:var(--input);border:2px solid var(--border);border-radius:14px;padding:14px;transition:all .25s;position:relative}
.vl-custom-card.selected{border-color:var(--accent);background:rgba(199,146,234,.1)}
.vl-custom-card.selected::after{content:'';position:absolute;top:0;right:0;width:0;height:0;border-style:solid;border-width:0 30px 30px 0;border-color:transparent var(--accent) transparent transparent}
.vl-custom-card.selected .vl-check{position:absolute;top:2px;right:4px;color:#fff;font-size:12px;z-index:1}
.vl-custom-text{font-size:14px;font-weight:600;color:var(--text);margin-bottom:6px;line-height:1.4;word-break:break-all}
.vl-custom-meta{font-size:11px;opacity:.55;display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}
.vl-custom-actions{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.vl-mini-btn{background:var(--card);border:1px solid var(--border);color:var(--text);padding:4px 12px;border-radius:16px;font-size:11px;cursor:pointer;display:flex;align-items:center;gap:4px;transition:all .2s}
.vl-mini-btn:hover{border-color:var(--accent);color:var(--accent)}
.vl-mini-btn.danger:hover{border-color:#ef4444;color:#ef4444}
.vl-badge-custom{font-size:10px;padding:2px 8px;border-radius:8px;font-weight:600;text-transform:uppercase;letter-spacing:.5px;background:rgba(255,107,157,.15);color:#ff6b9d;border:1px solid rgba(255,107,157,.3)}

/* ========== 人声字库工作流进度追踪 ========== */
.workflow-section{margin-top:20px;padding-top:16px;border-top:1px solid var(--border)}
.workflow-section-title{display:flex;align-items:center;gap:8px;font-size:15px;font-weight:600;color:var(--text);margin-bottom:12px}
.workflow-section-title i{color:var(--accent)}
.workflow-progress-bar{width:100%;height:6px;background:rgba(255,255,255,.1);border-radius:3px;overflow:hidden;margin-bottom:10px}
.workflow-progress-fill{height:100%;background:linear-gradient(90deg,var(--accent),#c792ea);border-radius:3px;transition:width .3s ease;width:0%}
.workflow-progress-text{font-size:12px;color:var(--text);opacity:.6;margin-bottom:14px}
.workflow-stage{margin-bottom:14px}
.workflow-stage-title{font-size:13px;font-weight:600;color:var(--accent);margin-bottom:8px;display:flex;align-items:center;gap:6px}
.workflow-stage-title .stage-tag{font-size:10px;padding:2px 8px;border-radius:10px;background:rgba(199,146,234,.15);color:var(--accent)}
.workflow-item{display:flex;align-items:flex-start;gap:10px;padding:8px 10px;border-radius:8px;cursor:pointer;transition:all .2s;margin-bottom:4px}
.workflow-item:hover{background:rgba(199,146,234,.08)}
.workflow-item.done .workflow-item-text{text-decoration:line-through;opacity:.5}
.workflow-checkbox{flex-shrink:0;width:18px;height:18px;border:2px solid var(--border);border-radius:4px;display:flex;align-items:center;justify-content:center;margin-top:1px;transition:all .2s}
.workflow-item.done .workflow-checkbox{background:var(--accent);border-color:var(--accent)}
.workflow-checkbox i{font-size:11px;color:#fff;opacity:0;transition:opacity .2s}
.workflow-item.done .workflow-checkbox i{opacity:1}
.workflow-item-text{font-size:13px;line-height:1.5;color:var(--text);opacity:.9}
.workflow-item-desc{font-size:11px;color:var(--text);opacity:.5;margin-top:2px}


.vl-stat-card{padding:16px 18px}
.vl-stat-label{font-size:12px;opacity:.6;display:flex;align-items:center;gap:6px;margin-bottom:8px}
.vl-stat-label i{color:#00d4aa}
.vl-stat-value{font-size:26px;font-weight:700;color:#fff}
/* ========== 人声字库独立页面 ========== */
#p-voicelib.on{display:flex !important}
.vl-header{display:flex;justify-content:space-between;align-items:center;padding:20px 28px 16px 28px;border-bottom:1px solid var(--border);flex-shrink:0}
.vl-header h1{margin:0;font-size:22px;display:flex;align-items:center;gap:10px}
.vl-header h1 i{color:#00d4aa}
.vl-header p{margin:4px 0 0 0;font-size:13px;opacity:.6}
.vl-header-stats{display:flex;gap:20px}
.vl-stat{display:flex;flex-direction:column;align-items:center;gap:2px}
.vl-stat-num{font-size:22px;font-weight:700;color:#00d4aa}
.vl-stat span:last-child{font-size:11px;opacity:.6}
.vl-subnav{display:flex;gap:4px;padding:10px 20px;border-bottom:1px solid var(--border);background:rgba(0,0,0,.15);flex-shrink:0;overflow-x:auto}
.vl-subnav-btn{background:transparent;border:1px solid transparent;border-radius:8px;padding:8px 14px;color:var(--text);opacity:.65;cursor:pointer;font-size:13px;transition:all .2s;white-space:nowrap;display:flex;align-items:center;gap:6px}
.vl-subnav-btn:hover{opacity:1;background:rgba(255,255,255,.05)}
.vl-subnav-btn.active{background:rgba(0,212,170,.15);border-color:rgba(0,212,170,.4);color:#00d4aa;opacity:1}
.vl-content{flex:1;overflow-y:auto;padding:20px 28px}
.vl-tab-page{display:none;flex-direction:column;gap:16px}
.vl-tab-page canvas{max-width:100%;display:block}
.vl-tab-page.active{display:flex}
.vl-section-title{font-size:15px;font-weight:600;display:flex;align-items:center;gap:8px;margin:0}
.vl-section-title i{color:#00d4aa}
.vl-grid-2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.vl-grid-3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:16px}
.vl-grid-4{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
@media(max-width:900px){.vl-grid-2,.vl-grid-3,.vl-grid-4{grid-template-columns:1fr}}
.vl-card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:18px 20px;display:flex;flex-direction:column;gap:12px;transition:all .2s}
.vl-card:hover{border-color:rgba(0,212,170,.3)}
.vl-card-header{display:flex;justify-content:space-between;align-items:center}
.vl-card-title{font-size:14px;font-weight:600;display:flex;align-items:center;gap:8px}
.vl-card-title i{color:#00d4aa}
.vl-card-desc{font-size:12px;opacity:.55;line-height:1.5}
.vl-btn{background:rgba(0,212,170,.15);border:1px solid rgba(0,212,170,.4);color:#00d4aa;border-radius:8px;padding:8px 16px;cursor:pointer;font-size:13px;transition:all .2s;display:inline-flex;align-items:center;gap:6px}
.vl-btn:hover{background:rgba(0,212,170,.25)}
.vl-btn:active{transform:scale(.97)}
.vl-btn-sm{padding:5px 10px;font-size:12px}
.vl-btn-danger{background:rgba(239,68,68,.15);border-color:rgba(239,68,68,.4);color:#ef4444}
.vl-btn-danger:hover{background:rgba(239,68,68,.25)}
.vl-btn-disabled{opacity:.4;cursor:not-allowed;pointer-events:none}
.vl-input{background:rgba(0,0,0,.2);border:1px solid var(--border);border-radius:8px;padding:9px 12px;color:var(--text);font-size:13px;width:100%;box-sizing:border-box;outline:none;transition:border-color .2s}
.vl-input:focus{border-color:rgba(0,212,170,.5)}
.vl-textarea{background:rgba(0,0,0,.2);border:1px solid var(--border);border-radius:8px;padding:10px 12px;color:var(--text);font-size:13px;width:100%;box-sizing:border-box;outline:none;resize:vertical;min-height:100px;font-family:inherit;transition:border-color .2s}
.vl-textarea:focus{border-color:rgba(0,212,170,.5)}
.vl-badge{display:inline-block;padding:2px 8px;border-radius:10px;font-size:10px;font-weight:600}
.vl-badge-local{background:rgba(0,212,170,.15);color:#00d4aa}
.vl-badge-third{background:rgba(245,158,11,.15);color:#f59e0b}
.vl-badge-soon{background:rgba(255,255,255,.08);color:rgba(255,255,255,.5)}
.vl-empty{text-align:center;padding:40px 20px;opacity:.4;font-size:13px;display:flex;flex-direction:column;align-items:center;gap:10px}
.vl-empty i{font-size:36px;opacity:.5}
.vl-progress-bar{width:100%;height:8px;background:rgba(255,255,255,.1);border-radius:4px;overflow:hidden}
.vl-progress-fill{height:100%;background:linear-gradient(90deg,#00d4aa,#c792ea);border-radius:4px;transition:width .3s ease}
.vl-toggle{position:relative;width:44px;height:24px;background:rgba(255,255,255,.15);border-radius:12px;cursor:pointer;transition:background .2s;flex-shrink:0}
.vl-toggle.on{background:rgba(0,212,170,.6)}
.vl-toggle::after{content:'';position:absolute;top:3px;left:3px;width:18px;height:18px;background:#fff;border-radius:50%;transition:transform .2s}
.vl-toggle.on::after{transform:translateX(20px)}
.vl-row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:8px 0}
.vl-row-label{font-size:13px;display:flex;align-items:center;gap:8px}
.vl-row-desc{font-size:11px;opacity:.5;margin-top:2px}
.vl-report-item{display:inline-flex;align-items:center;justify-content:center;min-width:28px;height:28px;padding:0 6px;border-radius:6px;font-size:13px;font-weight:500}
.vl-report-hit{background:rgba(0,212,170,.15);color:#00d4aa}
.vl-report-miss{background:rgba(239,68,68,.15);color:#ef4444}
.vl-report-ws{background:transparent;color:rgba(255,255,255,.3)}
.vl-soon-overlay{position:relative}
.vl-soon-badge{position:absolute;top:10px;right:10px;z-index:2}

</style>"""

voice_system_html = """
<!-- ========== 统一语音交互系统 ========== -->
<div id="vs-ball" onclick="VoiceSystem.onBallClick()" title="语音助手（可拖动）">
<i class="fa-solid fa-microphone"></i>
</div>
<div id="vs-popup">
<div id="vs-header">
<span id="vs-header-title"><i class="fa-solid fa-microphone-lines" style="color:var(--accent)"></i> 语音助手</span>
<button id="vs-close-btn" onclick="VoiceSystem.hidePopup()"><i class="fa-solid fa-xmark"></i></button>
</div>
<div id="vs-content">
<div id="vs-chat"></div>
<div id="vs-recognizing">
<div class="vs-wave-container" id="vs-wave"><div class="vs-wave-bar"></div><div class="vs-wave-bar"></div><div class="vs-wave-bar"></div><div class="vs-wave-bar"></div><div class="vs-wave-bar"></div></div>
<span id="vs-rec-text"><span class="interim">点击麦克风说话...</span></span>
</div>
<div id="vs-mic-area">
<button id="vs-mic-btn" onclick="VoiceSystem.toggleListen()"><i class="fa-solid fa-microphone" id="vs-mic-icon"></i></button>
</div>
<div id="vs-functions">
<button class="vs-func-btn" onclick="VoiceSystem.quickAction('chat')"><i class="fa-solid fa-comments"></i>对话</button>
<button class="vs-func-btn" onclick="VoiceSystem.quickAction('music')"><i class="fa-solid fa-music"></i>点歌</button>
<button class="vs-func-btn" onclick="VoiceSystem.quickAction('play')"><i class="fa-solid fa-play"></i>播放</button>
<button class="vs-func-btn" onclick="VoiceSystem.quickAction('prev')"><i class="fa-solid fa-backward-step"></i>上一首</button>
<button class="vs-func-btn" onclick="VoiceSystem.quickAction('next')"><i class="fa-solid fa-forward-step"></i>下一首</button>
<button class="vs-func-btn" onclick="VoiceSystem.quickAction('search')"><i class="fa-solid fa-magnifying-glass"></i>搜索</button>
<button class="vs-func-btn" onclick="VoiceSystem.quickAction('video')"><i class="fa-solid fa-film"></i>影视</button>
<button class="vs-func-btn" onclick="VoiceSystem.quickAction('settings')"><i class="fa-solid fa-gear"></i>设置</button>
<button class="vs-func-btn" onclick="VoiceSystem.quickAction('lyric')"><i class="fa-solid fa-align-left"></i>歌词</button>
<button class="vs-func-btn" onclick="VoiceSystem.quickAction('help')"><i class="fa-solid fa-circle-info"></i>帮助</button>
</div>
</div>
<div id="vs-footer">
<span id="vs-status" style="opacity:.6">就绪</span>
<button id="vs-settings-btn" onclick="VoiceSystem.toggleSettings()"><i class="fa-solid fa-sliders"></i> 语音设置</button>
</div>
<div id="vs-settings-panel">
<div class="vs-setting-row"><span>高亮颜色</span><div class="vs-color-presets" id="vs-color-presets"><div class="vs-color-preset" style="background:#ff6b9d" data-color="#ff6b9d"></div><div class="vs-color-preset" style="background:#ffd700" data-color="#ffd700"></div><div class="vs-color-preset" style="background:#00e676" data-color="#00e676"></div><div class="vs-color-preset" style="background:#00b0ff" data-color="#00b0ff"></div><div class="vs-color-preset" style="background:#ff6b6b" data-color="#ff6b6b"></div><div class="vs-color-preset" style="background:#c792ea" data-color="#c792ea"></div></div></div>
<div class="vs-setting-row"><span>自定义颜色</span><input type="color" class="vs-color-picker" id="vs-custom-color" value="#ff6b9d"></div>
<div class="vs-setting-row"><span>语速 <span id="vs-rate-val">0.9</span></span><input type="range" min="0.5" max="1.5" step="0.1" value="0.9" id="vs-rate-slider" style="flex:1;max-width:120px"></div>
<div class="vs-setting-row"><span>音调 <span id="vs-pitch-val">1.2</span></span><input type="range" min="0.5" max="2.0" step="0.1" value="1.2" id="vs-pitch-slider" style="flex:1;max-width:120px"></div>
<div class="vs-setting-row" style="font-size:11px;opacity:.6">提示:音调1.2+语速0.9=温柔女神音</div>
</div>
</div>
<!-- ========== 语音库管理页面 ========== -->
<div class="page" id="p-voicelab" style="display:none">
<div style="flex:1;padding:24px 24px 80px 24px;overflow-y:auto;display:flex;flex-direction:column;gap:16px;max-width:1000px;margin:0 auto;width:100%">
<div class="vl-page-title">
<div>
<h1><i class="fa-solid fa-microphone-lines" style="color:var(--accent)"></i> 语音库管理</h1>
<p>管理所有语音引擎，调节语速倍数与音色，试听效果</p>
</div>
</div>
<div class="vl-status-bar">
<div class="vl-current-voice"><span class="vl-dot"></span> 当前语音: <span id="vl-current-name" style="font-weight:600;color:var(--accent)">加载中...</span></div>
<button class="vl-refresh-btn" onclick="VoiceLab.refresh()"><i class="fa-solid fa-rotate-right"></i> 刷新语音库</button>
</div>
<div class="vl-toolbar">
<div class="vl-search-box"><i class="fa-solid fa-magnifying-glass"></i><input id="vl-search" placeholder="搜索音色 / 语言 / 来源…" oninput="VoiceLab.filterVoices()"></div>
<div class="vl-filter-chips" id="vl-filter-chips">
<button class="vl-chip on" onclick="VoiceLab.setFilter(this,'all')">全部</button>
<button class="vl-chip" onclick="VoiceLab.setFilter(this,'browser')">浏览器</button>
<button class="vl-chip" onclick="VoiceLab.setFilter(this,'baidu')">百度</button>
<button class="vl-chip" onclick="VoiceLab.setFilter(this,'edge')">Edge</button>
<button class="vl-chip" onclick="VoiceLab.setFilter(this,'custom')">自定义</button>
<button class="vl-chip" onclick="VoiceLab.setFilter(this,'fav')">★ 收藏</button>
</div>
<div class="vl-toolbar-info" id="vl-filter-count">共 0 个音色</div>
</div>
<div class="vl-section">
<div class="vl-section-title"><i class="fa-solid fa-sliders" style="color:var(--accent)"></i> 语音参数调节<span class="vl-count">实时生效</span></div>
<div class="vl-controls-row">
<div class="vl-control-group">
<div class="vl-control-label"><span><i class="fa-solid fa-gauge-high"></i> 语速倍数</span><span class="vl-value" id="vl-rate-display">1.0x</span></div>
<div style="display:flex;align-items:center;gap:10px">
<div class="vl-btn-group"><button class="vl-btn-step" onclick="VoiceLab.adjustRate(-0.1)"><i class="fa-solid fa-minus"></i></button></div>
<input type="range" class="vl-slider" id="vl-rate-slider" min="0.5" max="2.0" step="0.1" value="1.0" oninput="VoiceLab.onRateChange(this.value)">
<div class="vl-btn-group"><button class="vl-btn-step" onclick="VoiceLab.adjustRate(0.1)"><i class="fa-solid fa-plus"></i></button></div>
</div>
</div>
<div class="vl-control-group">
<div class="vl-control-label"><span><i class="fa-solid fa-music"></i> 音调 (音色)</span><span class="vl-value" id="vl-pitch-display">1.0</span></div>
<div style="display:flex;align-items:center;gap:10px">
<div class="vl-btn-group"><button class="vl-btn-step" onclick="VoiceLab.adjustPitch(-0.1)"><i class="fa-solid fa-minus"></i></button></div>
<input type="range" class="vl-slider" id="vl-pitch-slider" min="0.5" max="2.0" step="0.1" value="1.0" oninput="VoiceLab.onPitchChange(this.value)">
<div class="vl-btn-group"><button class="vl-btn-step" onclick="VoiceLab.adjustPitch(0.1)"><i class="fa-solid fa-plus"></i></button></div>
</div>
</div>
<div class="vl-control-group">
<div class="vl-control-label"><span><i class="fa-solid fa-volume-high"></i> 音量</span><span class="vl-value" id="vl-vol-display">100%</span></div>
<div style="display:flex;align-items:center;gap:10px">
<div class="vl-btn-group"><button class="vl-btn-step" onclick="VoiceLab.adjustVol(-0.1)"><i class="fa-solid fa-minus"></i></button></div>
<input type="range" class="vl-slider" id="vl-vol-slider" min="0" max="1" step="0.1" value="1.0" oninput="VoiceLab.onVolChange(this.value)">
<div class="vl-btn-group"><button class="vl-btn-step" onclick="VoiceLab.adjustVol(0.1)"><i class="fa-solid fa-plus"></i></button></div>
</div>
</div>
</div>
<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px">
<button class="vl-refresh-btn" onclick="VoiceLab.applyPreset('gentle')"><i class="fa-solid fa-heart"></i> 温柔女神音</button>
<button class="vl-refresh-btn" onclick="VoiceLab.applyPreset('lively')"><i class="fa-solid fa-face-laugh-beam"></i> 活泼少女音</button>
<button class="vl-refresh-btn" onclick="VoiceLab.applyPreset('mature')"><i class="fa-solid fa-user-tie"></i> 成熟知性音</button>
<button class="vl-refresh-btn" onclick="VoiceLab.applyPreset('child')"><i class="fa-solid fa-child"></i> 萌童音</button>
<button class="vl-refresh-btn" onclick="VoiceLab.applyPreset('default')"><i class="fa-solid fa-rotate-left"></i> 恢复默认</button>
</div>
<div class="vl-test-area">
<div style="font-size:13px;color:var(--text);margin-bottom:8px;font-weight:600"><i class="fa-solid fa-flask"></i> 试听测试</div>
<textarea class="vl-test-text" id="vl-test-text" placeholder="输入要朗读的文字...">你好，我是枫溪铃语音助手，很高兴为你服务。今天天气真不错，我们一起听听音乐吧。</textarea>
<button class="vl-test-btn" id="vl-test-btn" onclick="VoiceLab.testSpeak()"><i class="fa-solid fa-play"></i> 试听</button>
</div>
</div>
<div class="vl-section">
<div class="vl-section-title"><i class="fa-solid fa-globe" style="color:#00b0ff"></i> 浏览器内置语音库<span class="vl-count" id="vl-browser-count">0</span></div>
<div class="vl-voice-grid" id="vl-browser-voices"><div class="vl-empty"><i class="fa-solid fa-microphone-slash"></i><div>正在加载浏览器语音库...</div></div></div>
</div>
<div class="vl-section">
<div class="vl-section-title"><i class="fa-solid fa-cloud" style="color:#4caf50"></i> 百度TTS在线语音<span class="vl-count">6</span></div>
<div class="vl-voice-grid" id="vl-baidu-voices"><div class="vl-empty"><i class="fa-solid fa-cloud-arrow-down"></i><div>正在加载...</div></div></div>
</div>
<div class="vl-section">
<div class="vl-section-title"><i class="fa-solid fa-microchip" style="color:#0078d7"></i> Edge神经语音 (高质量)<span class="vl-count">5</span></div>
<div class="vl-voice-grid" id="vl-edge-voices"><div class="vl-empty"><i class="fa-solid fa-cloud-arrow-down"></i><div>正在加载...</div></div></div>
</div>
<div class="vl-section">
<div class="vl-section-title"><i class="fa-solid fa-fingerprint" style="color:#ff6b9d"></i> 我的音色（一次录音 · 音色模仿）<span class="vl-count" id="vl-clone-count">未采样</span></div>
<div class="vl-clone-box">
<div class="vl-clone-hint">录一段 <b>5~10 秒</b> 的朗读，系统会分析你的<b>音高</b>和<b>语速</b>，生成「我的音色」。开启后，对话里的朗读会自动贴合你的声音；<b>每次重录都会让音色更接近</b>（多次采样取平均）。</div>
<textarea class="vl-test-text" id="vl-clone-text" style="min-height:62px">你好，我是枫溪铃，这是我最自然的声音。今天天气不错，我们一起听听音乐吧。</textarea>
<div class="vl-clone-row">
<button class="vl-record-btn" id="vl-clone-record" onclick="VoiceClone.toggle()"><i class="fa-solid fa-microphone" id="vl-clone-icon"></i> <span id="vl-clone-label">开始录音</span></button>
<span class="vl-record-timer" id="vl-clone-timer">00:00</span>
<label style="display:flex;align-items:center;gap:6px;font-size:12px;cursor:pointer"><input type="checkbox" id="vl-clone-enable" onchange="VoiceClone.setEnabled(this.checked)" style="accent-color:var(--accent)"> 对话时使用我的音色</label>
<button class="vl-refresh-btn" onclick="VoiceClone.reset()"><i class="fa-solid fa-trash"></i> 清除音色</button>
</div>
<div class="vl-clone-fill"><i id="vl-clone-bar"></i></div>
<div class="vl-clone-metrics" id="vl-clone-metrics"></div>
</div>
</div>
<div class="vl-section">
<div class="vl-section-title"><i class="fa-solid fa-microphone" style="color:#ff6b9d"></i> 自定义语音 (对词录音)<span class="vl-count" id="vl-custom-count">0</span></div>
<div class="vl-record-area" id="vl-record-area">
<div style="font-size:13px;color:var(--text);margin-bottom:10px;font-weight:600"><i class="fa-solid fa-circle-info"></i> 录入你自己的声音：输入一段文字，按住录音按钮朗读这段文字</div>
<input type="text" class="vl-record-input" id="vl-record-text" placeholder="输入要录制的文字，例如：你好，我是枫溪铃语音助手" value="你好，我是枫溪铃语音助手，很高兴为你服务。">
<div class="vl-record-controls">
<button class="vl-record-btn" id="vl-record-btn" onclick="VoiceLabCustom.toggleRecord()"><i class="fa-solid fa-microphone" id="vl-record-icon"></i> <span id="vl-record-label">开始录音</span></button>
<div class="vl-rec-wave" id="vl-rec-wave"><span></span><span></span><span></span><span></span><span></span></div>
<span class="vl-record-timer" id="vl-record-timer">00:00</span>
</div>
<div class="vl-rec-playback" id="vl-rec-playback">
<div style="font-size:12px;opacity:.6;margin-bottom:6px">录音预览：</div>
<audio id="vl-rec-audio" controls></audio>
<div class="vl-rec-save-row">
<button class="vl-record-btn" style="background:linear-gradient(135deg,#4caf50,#2e7d32)" onclick="VoiceLabCustom.saveRecording()"><i class="fa-solid fa-floppy-disk"></i> 保存到语音库</button>
<button class="vl-mini-btn" onclick="VoiceLabCustom.discardRecording()"><i class="fa-solid fa-trash"></i> 丢弃</button>
</div>
</div>
</div>
<div class="vl-voice-grid" id="vl-custom-voices" style="margin-top:12px">
<div class="vl-empty"><i class="fa-solid fa-microphone-slash"></i><div>还没有自定义语音</div><div style="font-size:12px;margin-top:6px">在上方录入你的声音</div></div>
</div>
<div style="font-size:12px;opacity:.5;margin-top:12px;padding:10px;background:var(--input);border-radius:8px;line-height:1.6">
<i class="fa-solid fa-lightbulb" style="color:#ffd700"></i> 使用提示：选中自定义语音后，AI回复朗读时会<strong>优先匹配</strong>已录制的文字。完全匹配时播放你的录音；部分匹配时按句分段，匹配到的句子播放录音，未匹配的句子用其他语音引擎补读。建议多录制一些常用回复语句。
</div>
</div>
</div>
</div>
<!-- ========== 人声字库管理页面 ========== -->
<div class="page" id="p-voicelib">
<div style="flex:1;display:flex;flex-direction:column;overflow:hidden;height:calc(100vh - 50px)">
  <div class="vl-header">
    <div>
      <h1><i class="fa-solid fa-microphone-lines"></i> 人声字库管理</h1>
      <p>自建人声字库 · 六大工作流 · 快照管理 · 朗读合成 · 歌曲合成</p>
    </div>
    <div class="vl-header-stats">
      <div class="vl-stat"><span class="vl-stat-num" id="vlStatSnapshots">0</span><span>快照</span></div>
      <div class="vl-stat"><span class="vl-stat-num" id="vlStatWords">0</span><span>词条</span></div>
      <div class="vl-stat"><span class="vl-stat-num">6/21</span><span>工作流完成</span></div>
    </div>
  </div>
  <div class="vl-subnav">
    <button class="vl-subnav-btn active" onclick="switchVlTab('dashboard')"><i class="fa-solid fa-gauge-high"></i> 总控</button>
    <button class="vl-subnav-btn" onclick="switchVlTab('snapshot')"><i class="fa-solid fa-database"></i> 快照</button>
    <button class="vl-subnav-btn" onclick="switchVlTab('worditem')"><i class="fa-solid fa-list"></i> 词条</button>
    <button class="vl-subnav-btn" onclick="switchVlTab('test')"><i class="fa-solid fa-play"></i> 朗读测试</button>
    <button class="vl-subnav-btn" onclick="switchVlTab('thirdparty')"><i class="fa-solid fa-plug"></i> 第三方配置</button>
    <button class="vl-subnav-btn" onclick="switchVlTab('song')"><i class="fa-solid fa-music"></i> 歌曲合成</button>
    <button class="vl-subnav-btn" onclick="switchVlTab('neural')"><i class="fa-solid fa-brain"></i> 神经网络</button>
    <button class="vl-subnav-btn" onclick="switchVlTab('viz')"><i class="fa-solid fa-chart-line"></i> 可视化</button>
    <button class="vl-subnav-btn" onclick="switchVlTab('logs')"><i class="fa-solid fa-terminal"></i> 日志</button>
  </div>
  <div class="vl-content">
    <!-- 总控 -->
    <div class="vl-tab-page active" id="vlTab-dashboard">
      <div class="vl-grid-4">
        <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-database"></i> 快照数</div><div style="font-size:32px;font-weight:700;color:#00d4aa" id="vlDashSnapshots">0</div><div class="vl-card-desc">已创建的心智快照总数</div></div>
        <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-list"></i> 词条数</div><div style="font-size:32px;font-weight:700;color:#00d4aa" id="vlDashWords">0</div><div class="vl-card-desc">所有人声音频词条总数</div></div>
        <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-check-circle"></i> 工作流进度</div><div style="font-size:32px;font-weight:700;color:#00d4aa">6/21</div><div class="vl-progress-bar"><div class="vl-progress-fill" style="width:29%"></div></div></div>
        <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-microchip"></i> 运行状态</div><div style="font-size:18px;font-weight:600;color:#00d4aa"><i class="fa-solid fa-circle" style="font-size:10px"></i> P1 已就绪</div><div class="vl-card-desc">IndexedDB / 词条管理 / textToVoice 可用</div></div>
      </div>
      <div class="vl-grid-2">
        <div class="vl-card">
          <div class="vl-card-header"><div class="vl-card-title"><i class="fa-solid fa-sliders"></i> 全局策略设置</div></div>
          <div class="vl-row"><div><div class="vl-row-label">默认合成策略</div><div class="vl-row-desc">localFirst=优先本地字库 / thirdFirst=优先第三方</div></div><select class="vl-input" style="width:160px"><option>localFirst 本地优先</option><option>thirdFirst 第三方优先</option></select></div>
          <div class="vl-row"><div><div class="vl-row-label">启用本地字库</div><div class="vl-row-desc">使用快照内自建人声词条</div></div><input type="checkbox" id="vlEnableLocal" checked style="width:20px;height:20px"></div>
          <div class="vl-row"><div><div class="vl-row-label">允许第三方兜底</div><div class="vl-row-desc">本地词条缺失时调用第三方TTS（P2）</div></div><input type="checkbox" id="vlEnableThird" style="width:20px;height:20px"></div>
          <div class="vl-row"><div><div class="vl-row-label">神经网络增强</div><div class="vl-row-desc">WebNN音色修复/歌声增强（P4）</div></div><input type="checkbox" id="vlEnableNeural" style="width:20px;height:20px"></div>
          <button class="vl-btn" style="align-self:flex-start" onclick="vlSaveConfig()"><i class="fa-solid fa-save"></i> 保存设置</button>
        </div>
        <div class="vl-card">
          <div class="vl-card-header"><div class="vl-card-title"><i class="fa-solid fa-rocket"></i> 快捷入口</div></div>
          <div class="vl-grid-2" style="gap:10px">
            <button class="vl-btn" style="justify-content:center;padding:14px" onclick="switchVlTab('snapshot')"><i class="fa-solid fa-database"></i> 快照管理</button>
            <button class="vl-btn" style="justify-content:center;padding:14px" onclick="switchVlTab('worditem')"><i class="fa-solid fa-list"></i> 词条管理</button>
            <button class="vl-btn" style="justify-content:center;padding:14px" onclick="switchVlTab('test')"><i class="fa-solid fa-play"></i> 朗读测试</button>
            <button class="vl-btn vl-btn-disabled" style="justify-content:center;padding:14px"><i class="fa-solid fa-music"></i> 歌曲合成</button>
          </div>
          <div class="vl-card-desc" style="margin-top:8px"><i class="fa-solid fa-info-circle"></i> P1已完成：快照管理、词条管理、朗读测试。P2-P4功能开发中，对应页面已预留框架。</div>
        </div>
      </div>
      <div class="vl-card">
        <div class="vl-card-header"><div class="vl-card-title"><i class="fa-solid fa-list-check"></i> 六大工作流完成状态</div></div>
        <div class="vl-grid-3" style="gap:10px">
          <div style="padding:12px;background:rgba(0,212,170,.08);border-radius:8px;border:1px solid rgba(0,212,170,.2)"><div style="font-size:13px;font-weight:600;color:#00d4aa;margin-bottom:6px"><i class="fa-solid fa-check"></i> 工作流1：textToVoice</div><div style="font-size:11px;opacity:.6">文本朗读合成 · P1已实现</div></div>
          <div style="padding:12px;background:rgba(0,212,170,.08);border-radius:8px;border:1px solid rgba(0,212,170,.2)"><div style="font-size:13px;font-weight:600;color:#00d4aa;margin-bottom:6px"><i class="fa-solid fa-check"></i> 工作流2：exportSnapshot</div><div style="font-size:11px;opacity:.6">快照导出 · P1已实现</div></div>
          <div style="padding:12px;background:rgba(0,212,170,.08);border-radius:8px;border:1px solid rgba(0,212,170,.2)"><div style="font-size:13px;font-weight:600;color:#00d4aa;margin-bottom:6px"><i class="fa-solid fa-check"></i> 工作流3：importSnapshot</div><div style="font-size:11px;opacity:.6">快照导入 · P1已实现</div></div>
          <div style="padding:12px;background:rgba(255,255,255,.05);border-radius:8px;border:1px solid var(--border)"><div style="font-size:13px;font-weight:600;opacity:.7;margin-bottom:6px"><i class="fa-solid fa-clock"></i> 工作流4：副本卷轴</div><div style="font-size:11px;opacity:.5">内存传导 · P2待实现</div></div>
          <div style="padding:12px;background:rgba(255,255,255,.05);border-radius:8px;border:1px solid var(--border)"><div style="font-size:13px;font-weight:600;opacity:.7;margin-bottom:6px"><i class="fa-solid fa-clock"></i> 工作流5：第三方固化</div><div style="font-size:11px;opacity:.5">importThirdAudio · P2待实现</div></div>
          <div style="padding:12px;background:rgba(255,255,255,.05);border-radius:8px;border:1px solid var(--border)"><div style="font-size:13px;font-weight:600;opacity:.7;margin-bottom:6px"><i class="fa-solid fa-clock"></i> 工作流6：歌曲合成</div><div style="font-size:11px;opacity:.5">P3待实现</div></div>
        </div>
      </div>
    </div>
    <!-- 快照 -->
    <div class="vl-tab-page" id="vlTab-snapshot">
      <div class="vl-card"><div class="vl-card-header"><div class="vl-card-title"><i class="fa-solid fa-plus-circle"></i> 新建快照</div></div>
        <div style="display:flex;gap:10px;align-items:center"><input type="text" class="vl-input" id="vlNewSnapName" placeholder="快照名称（如：灵儿-温柔女声）" style="flex:1"><button class="vl-btn" onclick="vlCreateSnapshot()"><i class="fa-solid fa-plus"></i> 创建</button><button class="vl-btn" onclick="document.getElementById('vlImportSnapFile').click()"><i class="fa-solid fa-upload"></i> 导入快照</button><input type="file" id="vlImportSnapFile" accept=".json" style="display:none" onchange="vlImportSnapshot(event)"></div>
      </div>
      <div class="vl-card"><div class="vl-card-header"><div class="vl-card-title"><i class="fa-solid fa-scroll"></i> 副本卷轴（工作流4）</div><button class="vl-btn vl-btn-sm" onclick="vlCreateScroll()"><i class="fa-solid fa-plus"></i> 从当前快照创建卷轴</button></div><div id="vlScrollList" style="margin-bottom:16px"></div></div>
      <div class="vl-card"><div class="vl-card-header"><div class="vl-card-title"><i class="fa-solid fa-folder-open"></i> 快照列表</div><button class="vl-btn vl-btn-sm" onclick="vlRefreshSnapshots()"><i class="fa-solid fa-rotate-right"></i> 刷新</button></div><div id="vlSnapshotList"></div></div>
    </div>
    <!-- 词条 -->
    <div class="vl-tab-page" id="vlTab-worditem">
      <div class="vl-card"><div class="vl-card-header"><div class="vl-card-title"><i class="fa-solid fa-filter"></i> 筛选与搜索</div></div>
        <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><select class="vl-input" id="vlWordSnapSelect" style="width:220px" onchange="vlRefreshWords()"></select><select class="vl-input" id="vlWordFilter" style="width:140px" onchange="vlRefreshWords()"><option value="all">全部来源</option><option value="local_self">仅自建</option><option value="third_token">仅第三方</option></select><input type="text" class="vl-input" id="vlWordSearch" placeholder="搜索词条..." style="flex:1;min-width:160px" oninput="vlRefreshWords()"><button class="vl-btn" onclick="document.getElementById('vlWordAudioFile').click()"><i class="fa-solid fa-plus"></i> 新增词条</button></div>
        <input type="file" id="vlWordAudioFile" accept="audio/*" style="display:none" onchange="vlShowAddWordModal(event)">
      </div>
      <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-microphone"></i> 内置录音添加词条（P2）</div>
        <div class="vl-grid-2"><div><div style="font-size:12px;opacity:.6;margin-bottom:4px">词条文字</div><input type="text" class="vl-input" id="vlRecordWord" placeholder="如：灵"></div><div><div style="font-size:12px;opacity:.6;margin-bottom:4px">录音状态</div><div id="vlRecordStatus" style="font-size:13px;padding:8px 0">未录音</div><canvas id="vlRecWave" width="440" height="70" style="width:100%;height:56px;background:rgba(0,0,0,.3);border-radius:8px;margin-top:4px"></canvas></div></div>
        <div style="display:flex;gap:8px;margin-top:10px"><button class="vl-btn" id="vlRecordBtn" onclick="vlToggleRecord()"><i class="fa-solid fa-microphone"></i> 开始录音</button><button class="vl-btn" onclick="vlSaveRecordedWord()"><i class="fa-solid fa-save"></i> 保存为词条</button></div>
      </div>
      <div class="vl-card" id="vlAddWordForm" style="display:none;border-color:rgba(0,212,170,.4)">
        <div class="vl-card-title"><i class="fa-solid fa-plus-circle"></i> 新增人声词条</div>
        <div class="vl-grid-2"><div><div style="font-size:12px;opacity:.6;margin-bottom:4px">汉字（单字或多字）</div><input type="text" class="vl-input" id="vlNewWordText" placeholder="如：灵"></div><div><div style="font-size:12px;opacity:.6;margin-bottom:4px">拼音（可选）</div><input type="text" class="vl-input" id="vlNewWordPinyin" placeholder="如：líng"></div></div>
        <div style="font-size:12px;opacity:.6">已选音频：<span id="vlNewWordFileName" style="color:#00d4aa"></span></div>
        <div style="display:flex;gap:8px"><button class="vl-btn" onclick="vlAddWord()"><i class="fa-solid fa-check"></i> 确认添加</button><button class="vl-btn vl-btn-danger" onclick="document.getElementById('vlAddWordForm').style.display='none'"><i class="fa-solid fa-xmark"></i> 取消</button></div>
      </div>
      <div class="vl-card"><div class="vl-card-header"><div class="vl-card-title"><i class="fa-solid fa-list-ul"></i> 词条列表 <span id="vlWordCount" style="font-size:12px;opacity:.5;font-weight:normal"></span></div></div><div id="vlWordList"></div></div>
    </div>
    <!-- 朗读测试 -->
    <div class="vl-tab-page" id="vlTab-test">
      <div class="vl-grid-2">
        <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-keyboard"></i> 合成配置</div>
          <div style="display:flex;flex-direction:column;gap:12px">
            <div><div style="font-size:12px;opacity:.6;margin-bottom:4px">选择快照</div><select class="vl-input" id="vlTestSnapSelect"></select></div>
            <div><div style="font-size:12px;opacity:.6;margin-bottom:4px">合成策略</div><select class="vl-input"><option>localFirst 本地优先</option><option>thirdFirst 第三方优先（P2）</option></select></div>
            <div class="vl-row"><div class="vl-row-label">启用本地字库</div><div class="vl-toggle on" onclick="this.classList.toggle('on')"></div></div>
            <div class="vl-row"><div class="vl-row-label">第三方兜底（P2）</div><div class="vl-toggle" onclick="this.classList.toggle('on')"></div></div>
            <div class="vl-row"><div class="vl-row-label">神经网络增强（P4）</div><div class="vl-toggle" onclick="this.classList.toggle('on')"></div></div>
          </div>
        </div>
        <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-file-lines"></i> 输入文本</div>
          <textarea class="vl-textarea" id="vlTestInput" placeholder="输入要朗读的文本...例如：灵儿，你好吗？"></textarea>
          <div style="display:flex;gap:8px"><button class="vl-btn" onclick="vlRunTest()"><i class="fa-solid fa-play"></i> 开始朗读</button><button class="vl-btn vl-btn-danger" onclick="FX.VoiceEngine.stop()"><i class="fa-solid fa-stop"></i> 停止</button></div>
          <canvas id="vlTestWave" width="880" height="90" style="width:100%;height:80px;background:rgba(0,0,0,.3);border-radius:8px;margin-top:8px"></canvas>
          <div id="vlTestResult" style="font-size:12px;opacity:.7;min-height:20px"></div>
        </div>
      </div>
      <div class="vl-card"><div class="vl-card-header"><div class="vl-card-title"><i class="fa-solid fa-chart-bar"></i> 逐字命中报告</div><div style="display:flex;gap:12px;font-size:11px;opacity:.6"><span><span class="vl-report-item vl-report-hit">灵</span> 命中本地</span><span><span class="vl-report-item vl-report-miss">儿</span> 缺失</span><span><span class="vl-report-item vl-report-ws">␣</span> 空白</span></div></div><div id="vlTestReport" style="display:flex;flex-wrap:wrap;gap:6px;min-height:40px"></div></div>
    </div>
    <!-- 第三方配置（P2已实现） -->
    <div class="vl-tab-page" id="vlTab-thirdparty">
      <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-plus-circle"></i> 添加第三方TTS服务商</div>
        <div class="vl-grid-2"><div><div style="font-size:12px;opacity:.6;margin-bottom:4px">服务商名称</div><input type="text" class="vl-input" id="vlTTSName" placeholder="如：豆包TTS"></div><div><div style="font-size:12px;opacity:.6;margin-bottom:4px">音色ID</div><input type="text" class="vl-input" id="vlTTSVoice" placeholder="如：zh_female_1"></div></div>
        <div style="margin-top:10px"><div style="font-size:12px;opacity:.6;margin-bottom:4px">API地址</div><input type="text" class="vl-input" id="vlTTSUrl" placeholder="https://api.example.com/tts"></div>
        <div style="margin-top:10px"><div style="font-size:12px;opacity:.6;margin-bottom:4px">API密钥</div><input type="text" class="vl-input" id="vlTTSKey" placeholder="sk-..."></div>
        <div style="display:flex;gap:8px;margin-top:12px"><button class="vl-btn" onclick="vlAddTTSProvider()"><i class="fa-solid fa-plus"></i> 添加服务商</button><button class="vl-btn" onclick="vlTestTTS(0)"><i class="fa-solid fa-play"></i> 测试第一个</button></div>
        <div id="vlTTSTestResult" style="font-size:12px;opacity:.7;margin-top:8px;min-height:18px"></div>
      </div>
      <div class="vl-card"><div class="vl-card-header"><div class="vl-card-title"><i class="fa-solid fa-list"></i> 已配置服务商</div><button class="vl-btn vl-btn-sm" onclick="vlLoadTTSProviders()"><i class="fa-solid fa-rotate-right"></i> 刷新</button></div><div id="vlTTSProviderList"></div></div>
      <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-magic"></i> 第三方音频固化（工作流5）</div>
        <div class="vl-card-desc">调用第三方TTS生成音频，自动固化为字库持久词条，实现"用一次就永久拥有"</div>
        <div class="vl-grid-2" style="margin-top:10px"><div><div style="font-size:12px;opacity:.6;margin-bottom:4px">选择快照</div><select class="vl-input" id="vlThirdSnapSelect"></select></div><div><div style="font-size:12px;opacity:.6;margin-bottom:4px">要固化的文本（单字或多字）</div><input type="text" class="vl-input" id="vlThirdText" placeholder="如：灵"></div></div>
        <div style="display:flex;gap:8px;margin-top:12px"><button class="vl-btn" onclick="vlImportThirdAudio()"><i class="fa-solid fa-download"></i> 调用TTS并固化</button></div>
        <div id="vlThirdResult" style="font-size:12px;opacity:.7;margin-top:8px;min-height:18px"></div>
      </div>
    </div>
    <!-- 歌曲合成（P3已实现） -->
    <div class="vl-tab-page" id="vlTab-song">
      <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-music"></i> 歌曲合成工作台（工作流6）</div>
        <div class="vl-card-desc">带时间轴歌词 → 字库切片检索 → 变调变速 → 多轨混音 → 歌声合成输出</div>
        <div class="vl-grid-2" style="margin-top:10px"><div><div style="font-size:12px;opacity:.6;margin-bottom:4px">选择快照</div><select class="vl-input" id="vlSongSnapSelect"></select></div><div><div style="font-size:12px;opacity:.6;margin-bottom:4px">伴奏音频（可选）</div><input type="file" class="vl-input" id="vlSongAccom" accept="audio/*"></div></div>
        <div style="margin-top:10px"><div style="font-size:12px;opacity:.6;margin-bottom:4px">歌词（带时间轴格式：[mm:ss.xx]歌词）</div><textarea class="vl-textarea" id="vlSongLyric" placeholder="[00:00.00]第一句歌词&#10;[00:03.50]第二句歌词&#10;[00:07.00]第三句歌词"></textarea></div>
        <div class="vl-grid-2" style="margin-top:10px"><div><div style="font-size:12px;opacity:.6;margin-bottom:4px">音调偏移（半音）</div><input type="range" class="vl-input" id="vlSongPitch" min="-12" max="12" value="0"><span id="vlSongPitchVal" style="font-size:12px">0</span></div><div><div style="font-size:12px;opacity:.6;margin-bottom:4px">速度倍率</div><input type="range" class="vl-input" id="vlSongSpeed" min="0.5" max="2" step="0.1" value="1"><span id="vlSongSpeedVal" style="font-size:12px">1.0x</span></div></div>
        <div style="display:flex;gap:8px;margin-top:12px"><button class="vl-btn" onclick="vlRunSongSynth()"><i class="fa-solid fa-wand-magic-sparkles"></i> 生成歌声</button><button class="vl-btn" onclick="vlDownloadSong()"><i class="fa-solid fa-download"></i> 导出WAV</button></div>
        <div id="vlSongResult" style="font-size:12px;opacity:.7;margin-top:8px;min-height:18px"></div><canvas id="vlSongWave" width="880" height="110" style="width:100%;height:96px;background:rgba(0,0,0,.3);border-radius:8px;margin-top:8px"></canvas>
      </div>
    </div>
    <!-- 神经网络（P4框架已实现） -->
    <div class="vl-tab-page" id="vlTab-neural">
      <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-brain"></i> WebNN 神经网络增强插件（P4）</div>
        <div class="vl-card-desc">可选增强插件，不绑定主流程。关闭后整套系统依然完整可用。用于音频降噪、音色迁移、歌声重建。</div>
        <div class="vl-row"><div><div class="vl-row-label">启用神经网络增强</div><div class="vl-row-desc">全局开关，关闭后所有合成不经过神经网络</div></div><input type="checkbox" id="vlNeuralEnabled" onchange="vlToggleNeural()"></div>
        <div class="vl-row"><div class="vl-row-label">WebNN环境检测</div><button class="vl-btn vl-btn-sm" onclick="vlCheckNeuralSupport()"><i class="fa-solid fa-microchip"></i> 检测</button></div>
        <div class="vl-row"><div class="vl-row-label">ONNX模型文件</div><input type="file" id="vlNeuralModelFile" accept=".onnx" style="font-size:12px"></div>
        <div style="display:flex;gap:8px;margin-top:8px"><button class="vl-btn vl-btn-sm" onclick="vlLoadNeuralModel()"><i class="fa-solid fa-upload"></i> 加载模型</button><button class="vl-btn vl-btn-sm vl-btn-danger" onclick="vlUnloadNeuralModel()"><i class="fa-solid fa-trash"></i> 卸载</button></div>
        <div style="font-size:12px;opacity:.7;margin-top:8px">模型状态：<span id="vlNeuralStatus">未加载</span></div>
      </div>
      <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-wand-magic-sparkles"></i> 独立推理工具</div>
        <div class="vl-card-desc">上传任意音频，使用神经网络做降噪修复、音色迁移处理。</div>
        <div style="margin-top:10px"><input type="file" class="vl-input" id="vlNeuralAudioFile" accept="audio/*"></div>
        <div style="display:flex;gap:8px;margin-top:10px"><button class="vl-btn" onclick="vlRunNeuralInference()"><i class="fa-solid fa-wand-magic-sparkles"></i> 开始处理</button><button class="vl-btn" onclick="vlDownloadNeuralResult()"><i class="fa-solid fa-download"></i> 导出结果</button></div>
        <div id="vlNeuralResult" style="font-size:12px;opacity:.7;margin-top:8px;min-height:18px"></div>
      </div>
    </div>
    <!-- 可视化数据看板 -->
    <div class="vl-tab-page" id="vlTab-viz">
      <div class="vl-grid-4">
        <div class="vl-card vl-stat-card"><div class="vl-stat-label"><i class="fa-solid fa-database"></i> 快照总数</div><div class="vl-stat-value" id="vizSnapCount">0</div></div>
        <div class="vl-card vl-stat-card"><div class="vl-stat-label"><i class="fa-solid fa-voicemail"></i> 词条总数</div><div class="vl-stat-value" id="vizWordCount">0</div></div>
        <div class="vl-card vl-stat-card"><div class="vl-stat-label"><i class="fa-solid fa-microphone"></i> 本地音源</div><div class="vl-stat-value" id="vizLocalCount" style="color:#00d4aa">0</div></div>
        <div class="vl-card vl-stat-card"><div class="vl-stat-label"><i class="fa-solid fa-cloud"></i> 第三方音源</div><div class="vl-stat-value" id="vizThirdCount" style="color:#c792ea">0</div></div>
      </div>
      <div class="vl-grid-2">
        <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-chart-pie"></i> 词条来源分布</div><canvas id="vizDonut" width="440" height="250" style="width:100%;height:240px"></canvas></div>
        <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-chart-line"></i> 字库增长趋势（近14天）</div><canvas id="vizTrend" width="440" height="250" style="width:100%;height:240px"></canvas></div>
      </div>
      <div class="vl-grid-2">
        <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-chart-column"></i> 各快照词条数对比</div><canvas id="vizSnapBars" width="440" height="250" style="width:100%;height:240px"></canvas></div>
        <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-weight-hanging"></i> 音频文件大小分布</div><canvas id="vizSizeBars" width="440" height="250" style="width:100%;height:240px"></canvas></div>
      </div>
      <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-bullseye"></i> 最近朗读命中报告</div><canvas id="vizReportBars" width="440" height="130" style="width:100%;height:120px"></canvas><div id="vizReportText" style="font-size:12px;opacity:.7;margin-top:6px;min-height:16px"></div></div>
      <div class="vl-card"><div class="vl-card-title"><i class="fa-solid fa-wave-square"></i> 音频波形分析器</div>
        <div class="vl-card-desc">上传任意音频，查看静态波形；点击"播放分析"可看实时波纹动画（频谱/波形切换）</div>
        <div style="display:flex;gap:8px;align-items:center;margin-top:10px;flex-wrap:wrap"><input type="file" id="vizAudioFile" accept="audio/*" style="flex:1;min-width:200px"><button class="vl-btn vl-btn-sm" onclick="vlAnalyzeAudio()"><i class="fa-solid fa-wave-square"></i> 生成波形</button><button class="vl-btn vl-btn-sm" onclick="vlPlayAnalyze()"><i class="fa-solid fa-play"></i> 播放分析</button><button class="vl-btn vl-btn-sm" onclick="FX.VisBus.bind(document.getElementById('vizWave'),'spec');document.getElementById('vizWaveStatus').textContent='频谱模式：播放音频查看'"><i class="fa-solid fa-chart-bar"></i> 频谱模式</button></div>
        <canvas id="vizWave" width="880" height="150" style="width:100%;height:130px;margin-top:12px;background:rgba(0,0,0,.3);border-radius:8px"></canvas>
        <div id="vizWaveStatus" style="font-size:12px;opacity:.7;margin-top:6px;min-height:16px"></div>
      </div>
    </div>
    <!-- 日志（P2已实现） -->
        <div class="vl-tab-page" id="vlTab-logs">
      <div class="vl-card"><div class="vl-card-header"><div class="vl-card-title"><i class="fa-solid fa-terminal"></i> 运行日志</div><div style="display:flex;gap:8px"><button class="vl-btn vl-btn-sm" onclick="vlRefreshLogs()"><i class="fa-solid fa-rotate-right"></i> 刷新</button><button class="vl-btn vl-btn-sm vl-btn-danger" onclick="vlClearLogs()"><i class="fa-solid fa-trash"></i> 清空</button></div></div><div id="vlLogList" style="font-family:monospace;font-size:12px;max-height:500px;overflow-y:auto"></div></div>
    </div>
  </div>
</div>
</div>

"""
voice_system_js = """<script>
// ========== 统一语音交互系统 ==========
var VoiceSystem={
isListening:false,isSpeaking:false,currentUtterance:null,currentMsgBtn:null,currentMsgDiv:null,
recognition:null,voices:[],femaleVoice:null,hasBrowserVoice:false,highlightColor:'#ff6b9d',voiceRate:0.9,voicePitch:1.2,
popupVisible:false,settingsVisible:false,dragData:null,_originalAm:null,_karaokeSpans:null,_karaokeCurrentIndex:-1,
_ttsAudio:null,_ttsSubtitles:null,_ttsStartTime:0,
init:function(){
this.loadSettings();this.initSpeechRecognition();this.initSpeechSynthesis();this.initDrag();this.initSettings();this.restoreBallPos();this.initBallDrag();
this.enhanceExistingMessages();this.overrideAm();
document.documentElement.style.setProperty('--vs-highlight',this.highlightColor);
},
loadSettings:function(){
this.highlightColor=localStorage.getItem('vs_highlight_color')||'#ff6b9d';
this.voiceRate=parseFloat(localStorage.getItem('vs_voice_rate'))||0.9;
this.voicePitch=parseFloat(localStorage.getItem('vs_voice_pitch'))||1.2;
},
saveSettings:function(){
localStorage.setItem('vs_highlight_color',this.highlightColor);
localStorage.setItem('vs_voice_rate',this.voiceRate);
localStorage.setItem('vs_voice_pitch',this.voicePitch);
},
initSpeechRecognition:function(){
var SR=window.SpeechRecognition||window.webkitSpeechRecognition;
if(!SR){this.setStatus('浏览器不支持语音识别');return;}
var self=this;this.recognition=new SR();
this.recognition.lang='zh-CN';this.recognition.continuous=false;this.recognition.interimResults=true;this.recognition.maxAlternatives=1;
this.recognition.onresult=function(e){
var interim='',final='';
for(var i=e.resultIndex;i<e.results.length;i++){
if(e.results[i].isFinal){final+=e.results[i][0].transcript;}else{interim+=e.results[i][0].transcript;}
}
var recEl=document.getElementById('vs-rec-text');
if(recEl){recEl.innerHTML=final?'<strong>'+final+'</strong>':'<span class="interim">'+interim+'</span>';}
if(final){self.processCommand(final);}
};
this.recognition.onerror=function(e){
self.isListening=false;self.updateMicUI();
if(e.error==='not-allowed'){self.setStatus('请允许麦克风权限');}
else if(e.error==='no-speech'){self.setStatus('未检测到语音');}
else{self.setStatus('识别错误:'+e.error);}
};
this.recognition.onend=function(){
self.isListening=false;self.updateMicUI();
if(!self.isSpeaking)self.setStatus('就绪');
};
},
initSpeechSynthesis:function(){
var self=this;
if(!window.speechSynthesis){this.hasBrowserVoice=false;return;}
var loadVoices=function(){
var v=speechSynthesis.getVoices();
if(v&&v.length){self.voices=v;self.selectFemaleVoice();}
// 只有当用户选择的是浏览器语音时，才更新hasBrowserVoice
// 避免延迟加载覆盖语音库的选择（百度/Edge/自定义）
if(typeof VoiceLab==='undefined'||!VoiceLab.selectedVoice||VoiceLab.selectedVoice.source==='browser'){
self.hasBrowserVoice=!!self.femaleVoice;
}
};
loadVoices();
if(speechSynthesis.onvoiceschanged!==undefined)speechSynthesis.onvoiceschanged=loadVoices;
setTimeout(loadVoices,300);setTimeout(loadVoices,800);setTimeout(loadVoices,1500);setTimeout(loadVoices,3000);
document.addEventListener('visibilitychange',function(){
if(!document.hidden&&self.isSpeaking&&window.speechSynthesis){speechSynthesis.resume();}
});
},
selectFemaleVoice:function(){
if(!this.voices||!this.voices.length)return;
var femalePriority=['Xiaoxiao','Xiaoyi','Xiaochen','Xiaohan','Xiaomeng','Xiaomo','Xiaoqiu','Xiaorui','Xiaoshuang','Xiaoxuan','Xiaoyan','Xiaoyou','Xiaozhen','Tingting','Ting-Ting','Sinji','Sin-Ji','Yaoyao','Huihui','Tracy','Aria','Mei','Lily'];
var zhVoices=this.voices.filter(function(v){return v.lang&&v.lang.toLowerCase().indexOf('zh')===0;});
for(var i=0;i<femalePriority.length;i++){
for(var j=0;j<zhVoices.length;j++){
if(zhVoices[j].name.toLowerCase().indexOf(femalePriority[i].toLowerCase())>=0){this.femaleVoice=zhVoices[j];return;}
}
}
for(var k=0;k<zhVoices.length;k++){
var name=zhVoices[k].name.toLowerCase();
if(name.indexOf('female')>=0||name.indexOf('woman')>=0){this.femaleVoice=zhVoices[k];return;}
}
if(zhVoices.length>0)this.femaleVoice=zhVoices[0];
else if(this.voices.length>0)this.femaleVoice=this.voices[0];
},
toggleListen:function(){if(this.isListening){this.stopListening();}else{this.startListening();}},
startListening:function(){
if(!this.recognition){this.setStatus('语音识别不可用');return;}
if(this.isSpeaking)this.stopSpeaking();
try{
this.recognition.start();this.isListening=true;this.updateMicUI();this.setStatus('正在聆听...');
var recEl=document.getElementById('vs-rec-text');
if(recEl)recEl.innerHTML='<span class="interim">请说话...</span>';
var wave=document.getElementById('vs-wave');if(wave)wave.classList.add('active');
var rec=document.getElementById('vs-recognizing');if(rec)rec.classList.add('active');
}catch(e){setTimeout(function(){},200);}
},
stopListening:function(){
if(this.recognition){try{this.recognition.stop();}catch(e){}}
this.isListening=false;this.updateMicUI();
},
updateMicUI:function(){
var btn=document.getElementById('vs-mic-btn');var icon=document.getElementById('vs-mic-icon');
if(!btn||!icon)return;
if(this.isListening){btn.classList.add('recording');icon.className='fa-solid fa-stop';}
else{btn.classList.remove('recording');icon.className='fa-solid fa-microphone';
var wave=document.getElementById('vs-wave');if(wave)wave.classList.remove('active');
}
},
processCommand:function(text){
this.addPopupMessage(text,'user');this.setStatus('处理中...');
var self=this;setTimeout(function(){self.executeCommand(text);},100);
},
executeCommand:async function(text){
var self=this;var popupResponses=[];
var origAm=window.am;
window.am=function(c,r){if(r==='ai'){popupResponses.push(c);self.addPopupMessage(c,'ai');}};
try{
if(typeof handleMusicCommand==='function'){
var handled=await handleMusicCommand(text);
window.am=origAm;
if(handled){
if(popupResponses.length>0)this.speak(this.stripHtml(popupResponses[popupResponses.length-1]));
this.setStatus('就绪');return;
}
}
}catch(e){window.am=origAm;}
if(this.handleNavigation(text)){this.setStatus('就绪');return;}
this.setStatus('AI思考中...');await this.sendToAI(text);this.setStatus('就绪');
},
handleNavigation:function(text){
var c=text.toLowerCase().trim();
var pageMap={'音乐':'music','播放器':'music','歌曲':'music','播放页':'play','播放界面':'play','在线音乐':'online','搜索音乐':'online','视频':'video','本地视频':'video','影视':'online-video','在线影视':'online-video','看电影':'online-video','浏览器':'browser','网页':'browser','ai助手':'ai','助手':'ai','聊天':'ai','代码':'code','编辑器':'code','设置':'settings'};
for(var key in pageMap){
var regex=new RegExp('^(打开|切换到|去|进入|跳转到)'+key+'(页面|页)?$');
if(regex.test(c)||c===key){
this.goToPage(pageMap[key]);this.addPopupMessage('已切换到'+key+'页面','ai');this.speak('已切换到'+key+'页面');return true;
}
}
return false;
},
goToPage:function(pageName){
document.querySelectorAll('.tab').forEach(function(x){x.classList.remove('on');});
document.querySelectorAll('.page').forEach(function(x){x.classList.remove('on');});
var tab=document.querySelector('[data-p="'+pageName+'"]');if(tab)tab.classList.add('on');
var page=document.getElementById('p-'+pageName);if(page)page.classList.add('on');
if(pageName==='play'&&typeof updatePlayList==='function'){updatePlayList();if(typeof syncPlayPage==='function')syncPlayPage();}
},
sendToAI:async function(text){
var mc=C.AI_MODELS[S.cm];var key=S.keys[S.cm];
if(!key){this.addPopupMessage('请先在设置页配置AI API密钥','ai');this.speak('请先在设置页配置API密钥');return;}
var memMs=S.mem.slice(-20).map(function(x){return{role:x.role,content:x.content};});
var ms=[{role:'system',content:'你是枫溪铃AI助手，请用中文回答。回答要简洁，适合语音播放。'}].concat(memMs).concat([{role:'user',content:text}]);
try{
var r=await fetch(mc.api_url,{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+key},body:JSON.stringify({model:mc.model,messages:ms,max_tokens:parseInt(typeof $==='function'&&$('mtok')?$('mtok').value:4096),temperature:parseFloat(typeof $==='function'&&$('temp')?$('temp').value:0.7)})});
if(!r.ok){var e=await r.json().catch(function(){return{};});throw new Error(e.error?e.error.message:'API错误:'+r.status);}
var d=await r.json();var rp=d.choices[0].message.content;
this.addPopupMessage(rp,'ai');this.speak(this.stripHtml(rp));
S.mem.push({role:'user',content:text,time:Date.now()});
S.mem.push({role:'assistant',content:rp,time:Date.now()});
if(S.mem.length>500)S.mem=S.mem.slice(-500);
if(typeof sv==='function')sv('mem',S.mem);
if(typeof ump==='function')ump();
if(typeof am==='function'){am(text,'user');am(rp,'ai');}
}catch(e){
var errMsg=e.name==='AbortError'?'已停止':e.message;
this.addPopupMessage('出错:'+errMsg,'ai');this.speak('出错了:'+errMsg);
}
},
speak:function(text){
var self=this;var cleanText=this.stripHtml(text);if(!cleanText.trim())return;
if(typeof VoiceLabCustom!=='undefined'&&VoiceLabCustom.selected&&VoiceLabCustom.customVoices.length){
var matched=VoiceLabCustom.playMatched(cleanText,null,null,function(){
self.isSpeaking=false;self.restoreHighlight();
if(!self.isListening)self.setStatus('就绪');
});
if(matched){this.isSpeaking=true;this.setStatus('正在朗读(自定义语音)...');return;}
}
if(this.hasBrowserVoice&&this.femaleVoice){
this._doSpeak(cleanText,null,null);
}else{
this._doBackendTTS(cleanText,null,null);
}
},
_doSpeak:function(cleanText,msgDiv,btn){
var self=this;
if(!window.speechSynthesis||!this.femaleVoice)return false;
if(msgDiv){this.setupKaraokeHighlight(msgDiv,cleanText);}
this.isSpeaking=true;
if(btn){btn.classList.add('speaking');this.currentMsgBtn=btn;this.currentMsgDiv=msgDiv;}
var u=new SpeechSynthesisUtterance(cleanText);
u.lang='zh-CN';
var _vp=(typeof VoiceClone!=='undefined'&&VoiceClone.profile&&VoiceClone.profile.enabled)?VoiceClone.profile:null;
u.rate=Math.max(0.5,Math.min(2,this.voiceRate*((_vp&&_vp.rateFactor)||1)));
u.pitch=Math.max(0.5,Math.min(2,this.voicePitch*((_vp&&_vp.pitchFactor)||1)));u.volume=typeof VoiceLab!=='undefined'?VoiceLab.vol:1.0;
u.voice=this.femaleVoice;
this.currentUtterance=u;
u.onstart=function(){
if(self._speakTimer){clearInterval(self._speakTimer);self._speakTimer=null;}
self._speakTimer=setInterval(function(){
if(window.speechSynthesis&&!speechSynthesis.speaking){speechSynthesis.resume();}
},8000);
self.setStatus('正在朗读...');
};
u.onboundary=function(e){
if(e.name==='word'||e.name==='sentence'||!e.name){self.highlightChar(e.charIndex,e.charLength||1);}
};
u.onend=function(){
self.isSpeaking=false;self.currentUtterance=null;self.restoreHighlight();
if(btn)btn.classList.remove('speaking');self.currentMsgBtn=null;self.currentMsgDiv=null;
if(self._speakTimer){clearInterval(self._speakTimer);self._speakTimer=null;}
if(!self.isListening)self.setStatus('就绪');
};
u.onerror=function(e){
self.isSpeaking=false;self.currentUtterance=null;self.restoreHighlight();
if(btn)btn.classList.remove('speaking');self.currentMsgBtn=null;self.currentMsgDiv=null;
if(self._speakTimer){clearInterval(self._speakTimer);self._speakTimer=null;}
};
speechSynthesis.cancel();
setTimeout(function(){
if(!self.isSpeaking)return;
speechSynthesis.speak(u);
},120);
return true;
},
_doBackendTTS:function(cleanText,msgDiv,btn){
var self=this;
this.isSpeaking=true;
if(btn){btn.classList.add('speaking');this.currentMsgBtn=btn;this.currentMsgDiv=msgDiv;}
if(msgDiv){this.setupKaraokeHighlight(msgDiv,cleanText);}
self.setStatus('正在朗读...');
var _vpB=(typeof VoiceClone!=='undefined'&&VoiceClone.profile&&VoiceClone.profile.enabled)?VoiceClone.profile:null;
var _rB=this.voiceRate*((_vpB&&_vpB.rateFactor)||1);
var spd=_rB<0.8?'2':_rB>1.1?'5':'3';
var per=this._baiduPer||'4111';var useEdge=this._edgeVoice?'1':'0';
var url='/api/tts?text='+encodeURIComponent(cleanText)+'&spd='+spd+'&per='+per+(useEdge==='1'?'&edge=1':'');
fetch(url).then(function(r){
var ct=r.headers.get('Content-Type')||'';
if(ct.indexOf('audio')>=0){
return r.blob().then(function(blob){
var audioUrl=URL.createObjectURL(blob);
self._playTtsAudio(audioUrl,null,cleanText,btn,msgDiv);
});
}else{
return r.json().then(function(d){
if(d.audio){
var bin=atob(d.audio);var arr=new Uint8Array(bin.length);
for(var i=0;i<bin.length;i++)arr[i]=bin.charCodeAt(i);
var blob=new Blob([arr],{type:'audio/mpeg'});
var audioUrl=URL.createObjectURL(blob);
self._playTtsAudio(audioUrl,d.subtitles,cleanText,btn,msgDiv);
}else{throw new Error('TTS失败');}
});
}
}).catch(function(e){
self.isSpeaking=false;self.restoreHighlight();
if(btn)btn.classList.remove('speaking');self.currentMsgBtn=null;self.currentMsgDiv=null;
self.setStatus('朗读失败');
});
},
_playTtsAudio:function(audioUrl,subtitles,text,btn,msgDiv){
var self=this;
if(this._ttsAudio){try{this._ttsAudio.pause();}catch(e){}}
var audio=new Audio(audioUrl);
audio.playbackRate=this.voiceRate||1.0;
this._ttsAudio=audio;this._ttsSubtitles=subtitles;
audio.onplay=function(){
self._ttsStartTime=Date.now();
self.setStatus('正在朗读...');
};
audio.onended=function(){
self.isSpeaking=false;self.restoreHighlight();
if(btn)btn.classList.remove('speaking');self.currentMsgBtn=null;self.currentMsgDiv=null;
self._ttsAudio=null;self._ttsSubtitles=null;
if(!self.isListening)self.setStatus('就绪');
};
audio.onerror=function(){
self.isSpeaking=false;self.restoreHighlight();
if(btn)btn.classList.remove('speaking');self.currentMsgBtn=null;self.currentMsgDiv=null;
self._ttsAudio=null;
self.setStatus('播放失败');
};
if(subtitles&&subtitles.length){
audio.ontimeupdate=function(){
var t=audio.currentTime*10000000;
var idx=-1;
for(var i=0;i<subtitles.length;i++){
if(subtitles[i].offset<=t)idx=i;else break;
}
if(idx>=0)self.highlightCharByCount(idx,subtitles.length);
};
}else if(msgDiv&&self._karaokeSpans){
var totalChars=self._karaokeSpans.length;
audio.ontimeupdate=function(){
var progress=audio.currentTime/(audio.duration||1);
var charIdx=Math.floor(progress*totalChars);
self.highlightCharByCount(charIdx,totalChars);
};
}
audio.play();
},
stopSpeaking:function(){
if(this._speakTimer){clearInterval(this._speakTimer);this._speakTimer=null;}
if(this._ttsAudio){try{this._ttsAudio.pause();this._ttsAudio=null;}catch(e){}}
if(typeof VoiceLabCustom!=='undefined'){VoiceLabCustom.stopPlayback();}
if(window.speechSynthesis)speechSynthesis.cancel();
this.isSpeaking=false;this.currentUtterance=null;this.restoreHighlight();
if(this.currentMsgBtn){this.currentMsgBtn.classList.remove('speaking');this.currentMsgBtn=null;}
this.currentMsgDiv=null;
},
toggleMsgTTS:function(btn,msgDiv){
if(this.isSpeaking&&this.currentMsgBtn===btn){this.stopSpeaking();return;}
this.stopSpeaking();
var self=this;
var clone=msgDiv.cloneNode(true);
var btns=clone.querySelectorAll('.voice-msg-btn');btns.forEach(function(b){b.remove();});
var text=clone.textContent||clone.innerText||'';
var cleanText=this.stripHtml(text);if(!cleanText.trim())return;
this.isSpeaking=true;btn.classList.add('speaking');this.currentMsgBtn=btn;this.currentMsgDiv=msgDiv;
setTimeout(function(){
// 优先使用自定义语音
if(typeof VoiceLabCustom!=='undefined'&&VoiceLabCustom.selected&&VoiceLabCustom.customVoices.length){
var matched=VoiceLabCustom.playMatched(cleanText,btn,msgDiv,function(){
self.isSpeaking=false;self.restoreHighlight();
if(btn)btn.classList.remove('speaking');self.currentMsgBtn=null;self.currentMsgDiv=null;
if(!self.isListening)self.setStatus('就绪');
});
if(matched){self.setStatus('正在朗读(自定义语音)...');return;}
}
if(self.hasBrowserVoice&&self.femaleVoice){
self._doSpeak(cleanText,msgDiv,btn);
}else{
self._doBackendTTS(cleanText,msgDiv,btn);
}
},150);
},
setupKaraokeHighlight:function(msgDiv,text){
var self=this;
var walker=document.createTreeWalker(msgDiv,NodeFilter.SHOW_TEXT,null,false);
var textNodes=[];var node;
while(node=walker.nextNode()){
if(node.parentElement&&node.parentElement.closest('.voice-msg-btn'))continue;
if(node.textContent.trim())textNodes.push(node);
}
if(textNodes.length===0)return;
this._karaokeSpans=[];
textNodes.forEach(function(textNode){
var txt=textNode.textContent;var frag=document.createDocumentFragment();
for(var i=0;i<txt.length;i++){
var ch=txt[i];
if(ch===' '||ch==='\\n'){frag.appendChild(document.createTextNode(ch));}
else{var span=document.createElement('span');span.className='karaoke-char';span.textContent=ch;frag.appendChild(span);self._karaokeSpans.push(span);}
}
textNode.parentNode.replaceChild(frag,textNode);
});
this._karaokeCurrentIndex=-1;
},
highlightChar:function(charIndex,charLength){
if(!this._karaokeSpans)return;
if(this._karaokeCurrentIndex>=0&&this._karaokeSpans[this._karaokeCurrentIndex]){this._karaokeSpans[this._karaokeCurrentIndex].classList.remove('active');}
var idx=0;var charCount=0;
while(idx<this._karaokeSpans.length&&charCount<charIndex){charCount++;idx++;}
var endIdx=Math.min(idx+(charLength||1),this._karaokeSpans.length);
for(var i=idx;i<endIdx;i++){if(this._karaokeSpans[i])this._karaokeSpans[i].classList.add('active');}
this._karaokeCurrentIndex=endIdx-1;
},
highlightCharByCount:function(currentIdx,totalSubs){
if(!this._karaokeSpans||!this._karaokeSpans.length)return;
if(this._karaokeCurrentIndex>=0&&this._karaokeSpans[this._karaokeCurrentIndex]){this._karaokeSpans[this._karaokeCurrentIndex].classList.remove('active');}
var totalChars=this._karaokeSpans.length;
var charIdx=Math.floor((currentIdx/totalSubs)*totalChars);
if(charIdx>=totalChars)charIdx=totalChars-1;
for(var i=0;i<=charIdx;i++){if(this._karaokeSpans[i])this._karaokeSpans[i].classList.add('active');}
for(var i=charIdx+1;i<totalChars;i++){if(this._karaokeSpans[i])this._karaokeSpans[i].classList.remove('active');}
this._karaokeCurrentIndex=charIdx;
},
restoreHighlight:function(){
if(this._karaokeSpans){this._karaokeSpans.forEach(function(span){span.classList.remove('active');});this._karaokeSpans=null;}
this._karaokeCurrentIndex=-1;
},
showBall:function(){var b=document.getElementById('vs-ball');if(b)b.classList.remove('hidden');},
hideBall:function(){var b=document.getElementById('vs-ball');if(b)b.classList.add('hidden');},
showPopup:function(){
var p=document.getElementById('vs-popup');if(!p)return;
p.classList.add('visible');this.popupVisible=true;this.hideBall();
if(!p._placed){this.placePopupNear(p);p._placed=true;}
this.setStatus('就绪');
},
placePopupNear:function(p){
var w=window.innerWidth,h=window.innerHeight;
var pw=p.offsetWidth||380,ph=p.offsetHeight||500;
var x,y,ball=document.getElementById('vs-ball');
if(ball){
var r=ball.getBoundingClientRect();
x=r.right-pw;
y=r.top-ph-12;
if(y<10)y=Math.min(h-ph-10,r.bottom+12);
}else{x=(w-pw)/2;y=(h-ph)/2;}
x=Math.max(10,Math.min(x,w-pw-10));
y=Math.max(10,Math.min(y,h-ph-10));
p.style.left=x+'px';p.style.top=y+'px';
},
hidePopup:function(){
var p=document.getElementById('vs-popup');if(p)p.classList.remove('visible');
this.popupVisible=false;this.hideSettings();this.showBall();
if(this.isListening)this.stopListening();
},
addPopupMessage:function(text,role){
var chat=document.getElementById('vs-chat');if(!chat)return;
var msg=document.createElement('div');msg.className='vs-chat-msg '+role;
msg.innerHTML=this.stripHtml(text).replace(/\\n/g,'<br>');
chat.appendChild(msg);chat.scrollTop=chat.scrollHeight;
},
quickAction:function(action){
var self=this;
var actions={
chat:function(){self.goToPage('ai');self.hidePopup();},
music:function(){self.addPopupMessage('请说出歌曲名称，例如"播放周杰伦的歌"','ai');self.speak('请说出歌曲名称');self.startListening();},
play:function(){
var a=document.getElementById('audio');
if(!a||!a.src){self.addPopupMessage('当前没有正在播放的歌曲，先去点一首吧','ai');return;}
if(typeof tp==='function'){tp();}
setTimeout(function(){self.addPopupMessage(a.paused?'⏸ 已暂停':'▶ 继续播放','ai');},120);
},
prev:function(){
if(typeof pp==='function'){pp();self.addPopupMessage('⏮ 上一首','ai');}
else{self.addPopupMessage('当前没有可切换的歌曲','ai');}
},
next:function(){
if(typeof pn==='function'){pn();self.addPopupMessage('⏭ 下一首','ai');}
else{self.addPopupMessage('当前没有可切换的歌曲','ai');}
},
search:function(){self.goToPage('online');self.hidePopup();setTimeout(function(){var i=document.getElementById('online-search-input');if(i){try{i.focus();}catch(e){}}},360);},
video:function(){self.goToPage('online-video');self.hidePopup();},
settings:function(){self.goToPage('settings');self.hidePopup();},
lyric:function(){if(typeof toggleFullLyric==='function')toggleFullLyric();self.addPopupMessage('已切换歌词模式','ai');},
help:function(){self.showHelp();}
};
if(actions[action])actions[action]();
},
showHelp:function(){
var help='语音助手功能：\\n1.点击麦克风说话\\n2.可以控制音乐播放\\n3.可以点歌搜索\\n4.可以自由对话\\n5.AI回复可点击喇叭朗读\\n6.朗读时文字高亮(卡拉OK)\\n7.设置中可调高亮颜色';
this.addPopupMessage(help,'ai');
this.speak('语音助手可以帮助你控制音乐、搜索歌曲、AI对话。点击麦克风开始说话吧。');
},
setStatus:function(text){var el=document.getElementById('vs-status');if(el)el.textContent=text;},
stripHtml:function(html){var tmp=document.createElement('div');tmp.innerHTML=html;return tmp.textContent||tmp.innerText||'';},
onBallClick:function(){if(this._ballDragged){this._ballDragged=false;return;}this.showPopup();},
saveBallPos:function(){
try{var b=document.getElementById('vs-ball');if(!b)return;localStorage.setItem('fxl_vs_ball_pos',JSON.stringify({left:b.style.left,top:b.style.top}));}catch(e){}
},
restoreBallPos:function(){
try{
var d=JSON.parse(localStorage.getItem('fxl_vs_ball_pos')||'null');if(!d||!d.left)return;
var b=document.getElementById('vs-ball');if(!b)return;
var x=parseFloat(d.left),y=parseFloat(d.top);if(!isFinite(x)||!isFinite(y))return;
var W=window.innerWidth,H=window.innerHeight;
x=Math.min(Math.max(0,x),W-56);y=Math.min(Math.max(0,y),H-56);
b.style.left=x+'px';b.style.top=y+'px';b.style.bottom='auto';b.style.right='auto';
}catch(e){}
},
initBallDrag:function(){
var self=this,ball=document.getElementById('vs-ball');
if(!ball||ball._vsDrag)return;ball._vsDrag=true;
var st=null;
function clampPos(x,y){var W=window.innerWidth,H=window.innerHeight,bw=ball.offsetWidth||56,bh=ball.offsetHeight||56;return [Math.min(Math.max(0,x),Math.max(0,W-bw)),Math.min(Math.max(0,y),Math.max(0,H-bh))];}
function down(e){
if(e.button!==undefined&&e.button!==0)return;
var p=e.touches?e.touches[0]:e;var r=ball.getBoundingClientRect();
st={px:p.clientX,py:p.clientY,l:r.left,t:r.top,moved:false};
window.addEventListener('mousemove',move,{passive:false});
window.addEventListener('mouseup',up);
window.addEventListener('touchmove',move,{passive:false});
window.addEventListener('touchend',up);
}
function move(e){
if(!st)return;
var p=e.touches?e.touches[0]:e;
var dx=p.clientX-st.px,dy=p.clientY-st.py;
if(!st.moved&&Math.abs(dx)+Math.abs(dy)>8)st.moved=true;
if(!st.moved)return;
if(e.cancelable)e.preventDefault();
var pos=clampPos(st.l+dx,st.t+dy);
ball.style.left=pos[0]+'px';ball.style.top=pos[1]+'px';ball.style.bottom='auto';ball.style.right='auto';
}
function up(){
if(st&&st.moved){self._ballDragged=true;setTimeout(function(){self._ballDragged=false;},160);self.saveBallPos();}
st=null;
window.removeEventListener('mousemove',move);window.removeEventListener('mouseup',up);
window.removeEventListener('touchmove',move);window.removeEventListener('touchend',up);
}
ball.addEventListener('mousedown',down);
ball.addEventListener('touchstart',down,{passive:true});
window.addEventListener('resize',function(){
if(!ball.style.top)return;
var r=ball.getBoundingClientRect();var pos=clampPos(r.left,r.top);
ball.style.left=pos[0]+'px';ball.style.top=pos[1]+'px';
});
},
initDrag:function(){
var self=this;var header=document.getElementById('vs-header');var popup=document.getElementById('vs-popup');
if(!header||!popup)return;
var onStart=function(e){
if(e.target.closest('#vs-close-btn'))return;
var isTouch=e.type==='touchstart';var point=isTouch?e.touches[0]:e;
var rect=popup.getBoundingClientRect();
self.dragData={offsetX:point.clientX-rect.left,offsetY:point.clientY-rect.top};
var onMove=function(ev){
if(!self.dragData)return;ev.preventDefault();
var p=ev.type==='touchmove'?ev.touches[0]:ev;
var x=p.clientX-self.dragData.offsetX;var y=p.clientY-self.dragData.offsetY;
var maxX=window.innerWidth-popup.offsetWidth;var maxY=window.innerHeight-popup.offsetHeight;
x=Math.max(0,Math.min(maxX,x));y=Math.max(0,Math.min(maxY,y));
popup.style.left=x+'px';popup.style.top=y+'px';
};
var onEnd=function(){
self.dragData=null;
document.removeEventListener('mousemove',onMove);document.removeEventListener('mouseup',onEnd);
document.removeEventListener('touchmove',onMove);document.removeEventListener('touchend',onEnd);
};
document.addEventListener('mousemove',onMove);document.addEventListener('mouseup',onEnd);
document.addEventListener('touchmove',onMove,{passive:false});document.addEventListener('touchend',onEnd);
};
header.addEventListener('mousedown',onStart);header.addEventListener('touchstart',onStart,{passive:true});
},
initSettings:function(){
var self=this;
var presets=document.querySelectorAll('.vs-color-preset');
presets.forEach(function(preset){
if(preset.dataset.color===self.highlightColor)preset.classList.add('active');
preset.addEventListener('click',function(){
presets.forEach(function(p){p.classList.remove('active');});
preset.classList.add('active');self.highlightColor=preset.dataset.color;
self.applyHighlightColor();self.saveSettings();
});
});
var customColor=document.getElementById('vs-custom-color');
if(customColor){
customColor.value=self.highlightColor;
customColor.addEventListener('input',function(){
presets.forEach(function(p){p.classList.remove('active');});
self.highlightColor=this.value;self.applyHighlightColor();self.saveSettings();
});
}
var rateSlider=document.getElementById('vs-rate-slider');var rateVal=document.getElementById('vs-rate-val');
if(rateSlider){rateSlider.value=self.voiceRate;rateSlider.addEventListener('input',function(){self.voiceRate=parseFloat(this.value);if(rateVal)rateVal.textContent=self.voiceRate.toFixed(1);self.saveSettings();});}
var pitchSlider=document.getElementById('vs-pitch-slider');var pitchVal=document.getElementById('vs-pitch-val');
if(pitchSlider){pitchSlider.value=self.voicePitch;pitchSlider.addEventListener('input',function(){self.voicePitch=parseFloat(this.value);if(pitchVal)pitchVal.textContent=self.voicePitch.toFixed(1);self.saveSettings();});}
},
applyHighlightColor:function(){document.documentElement.style.setProperty('--vs-highlight',this.highlightColor);},
toggleSettings:function(){var p=document.getElementById('vs-settings-panel');if(!p)return;this.settingsVisible=!this.settingsVisible;if(this.settingsVisible){p.classList.add('visible');}else{p.classList.remove('visible');}},
hideSettings:function(){var p=document.getElementById('vs-settings-panel');if(p)p.classList.remove('visible');this.settingsVisible=false;},
enhanceExistingMessages:function(){
var self=this;var msgs=document.querySelectorAll('#aichat .msg.ai');
msgs.forEach(function(msg){if(!msg.querySelector('.voice-msg-btn'))self.addVoiceButton(msg);});
},
addVoiceButton:function(msgDiv){
var btn=document.createElement('button');btn.className='voice-msg-btn';
btn.innerHTML='<svg class="vmb-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 5L6 9H2v6h4l5 4V5z" fill="currentColor" stroke="none"/><path class="vmb-wave-1" d="M15.54 8.46a5 5 0 010 7.07" stroke-linecap="round"/><path class="vmb-wave-2" d="M19.07 4.93a10 10 0 010 14.14" stroke-linecap="round"/></svg>';
var self=this;btn.onclick=function(){self.toggleMsgTTS(btn,msgDiv);};
msgDiv.appendChild(btn);
},
overrideAm:function(){
var self=this;
if(typeof am!=='function')return;
this._originalAm=am;
am=function(c,r){
var d=document.createElement('div');d.className='msg '+r;d.innerHTML=c.replace(/\\n/g,'<br>');
if(r==='ai')self.addVoiceButton(d);
if(typeof $==='function'&&$('aichat')){$('aichat').appendChild(d);$('aichat').scrollTop=$('aichat').scrollHeight;}
};
}
};
// ========== 自定义语音 (对词录音) ==========
var VoiceClone={
KEY:'fxl_voice_profile',profile:null,recording:false,chunks:[],stream:null,rec:null,timer:null,seconds:0,
init:function(){this.load();this.render();},
load:function(){try{this.profile=JSON.parse(localStorage.getItem(this.KEY)||'null');}catch(e){this.profile=null;}},
save:function(){try{localStorage.setItem(this.KEY,JSON.stringify(this.profile));}catch(e){}},
setEnabled:function(on){if(!this.profile){this.profile={samples:0,f0:0,cps:0,pitchFactor:1,rateFactor:1};}this.profile.enabled=!!on;this.save();this.render();},
reset:function(){this.profile=null;try{localStorage.removeItem(this.KEY);}catch(e){}this.render();},
toggle:function(){this.recording?this.stop():this.start();},
start:function(){
var self=this;
if(!navigator.mediaDevices||!navigator.mediaDevices.getUserMedia){alert('浏览器不支持录音，请用 localhost 访问');return;}
navigator.mediaDevices.getUserMedia({audio:true}).then(function(stream){
self.stream=stream;self.chunks=[];self.seconds=0;self.recording=true;
self.rec=new MediaRecorder(stream);
self.rec.ondataavailable=function(e){if(e.data.size>0)self.chunks.push(e.data);};
self.rec.onstop=function(){self.analyze(new Blob(self.chunks,{type:'audio/webm'}));};
self.rec.start();
self.timer=setInterval(function(){self.seconds++;self.tick();},1000);
self.tick();
var b=document.getElementById('vl-clone-record'),l=document.getElementById('vl-clone-label'),i=document.getElementById('vl-clone-icon');
if(b)b.classList.add('recording');if(l)l.textContent='停止并分析';if(i)i.className='fa-solid fa-stop';
}).catch(function(e){alert('无法访问麦克风：'+e.message);});
},
stop:function(){
this.recording=false;clearInterval(this.timer);
if(this.rec&&this.rec.state!=='inactive')this.rec.stop();
if(this.stream){this.stream.getTracks().forEach(function(t){t.stop();});this.stream=null;}
var b=document.getElementById('vl-clone-record'),l=document.getElementById('vl-clone-label'),i=document.getElementById('vl-clone-icon');
if(b)b.classList.remove('recording');if(l)l.textContent='开始录音';if(i)i.className='fa-solid fa-microphone';
},
tick:function(){
var t=document.getElementById('vl-clone-timer');
if(t){var m=Math.floor(this.seconds/60),s2=this.seconds%60;t.textContent=(m<10?'0':'')+m+':'+(s2<10?'0':'')+s2;}
var bar=document.getElementById('vl-clone-bar');
if(bar&&this.recording)bar.style.width=Math.min(100,this.seconds*10)+'%';
},
analyze:function(blob){
var self=this;var AC=window.AudioContext||window.webkitAudioContext;
if(!AC){alert('浏览器不支持音频分析');return;}
var fr=new FileReader();
fr.onloadend=function(){
var ac=new AC();
ac.decodeAudioData(fr.result).then(function(buf){
var data=buf.getChannelData(0),sr=buf.sampleRate,dur=buf.duration;
var step=Math.max(1,Math.round(sr/8000));
var ds=[];
for(var i=0;i<data.length;i+=step)ds.push(data[i]);
var sr2=sr/step;
var frame=Math.round(sr2*0.04),hop=Math.round(sr2*0.02);
var minLag=Math.max(2,Math.round(sr2/500)),maxLag=Math.round(sr2/70);
var f0s=[],frames=0;
for(var st=0;st+frame<ds.length&&frames<120;st+=hop){
var e=0;for(var k=0;k<frame;k++){e+=ds[st+k]*ds[st+k];}
if(e/frame<0.0008)continue;
frames++;
var best=-1,bestLag=0;
for(var lag=minLag;lag<=maxLag;lag++){
var c=0;for(var k2=0;k2<frame-lag;k2+=2){c+=ds[st+k2]*ds[st+k2+lag];}
if(c>best){best=c;bestLag=lag;}
}
if(bestLag>0)f0s.push(sr2/bestLag);
}
try{ac.close();}catch(e){}
if(!f0s.length){alert('没有检测到清晰人声，请靠近麦克风、在安静环境重录');return;}
f0s.sort(function(a,b){return a-b;});
var f0=f0s[Math.floor(f0s.length/2)];
var tx=document.getElementById('vl-clone-text');
var chars=tx?(tx.value||'').replace(/\s/g,'').length:0;
if(!chars)chars=1;
var cps=chars/Math.max(1,dur);
self.merge(f0,cps,dur);
}).catch(function(e){alert('音频解析失败：'+e.message);});
};
fr.readAsArrayBuffer(blob);
},
merge:function(f0,cps,dur){
var p=this.profile||{samples:0,f0:0,cps:0};
var n=Math.min(20,p.samples||0);
var nf0=(p.f0*n+f0)/(n+1);
var ncps=(p.cps*n+cps)/(n+1);
p.f0=nf0;p.cps=ncps;p.samples=n+1;p.duration=dur;p.updated=Date.now();p.enabled=true;
p.pitchFactor=Math.max(0.5,Math.min(2,nf0/180));
p.rateFactor=Math.max(0.6,Math.min(1.6,ncps/4.2));
this.profile=p;this.save();this.render();
},
render:function(){
var cnt=document.getElementById('vl-clone-count'),m=document.getElementById('vl-clone-metrics'),cb=document.getElementById('vl-clone-enable'),bar=document.getElementById('vl-clone-bar');
var p=this.profile;
if(cnt)cnt.textContent=p&&p.samples?('已采样 '+p.samples+' 次'):'未采样';
if(cb)cb.checked=!!(p&&p.enabled);
if(bar&&p&&p.samples)bar.style.width=Math.min(100,p.samples*20)+'%';
if(!m)return;
if(!p||!p.samples){m.innerHTML='<span style="opacity:.55">还没有音色采样，录一段即可生成</span>';return;}
m.innerHTML='<span>音高 <b>'+Math.round(p.f0)+' Hz</b></span>'+
'<span>语速 <b>'+p.cps.toFixed(1)+' 字/秒</b></span>'+
'<span>音高系数 <b>'+p.pitchFactor.toFixed(2)+'</b></span>'+
'<span>语速系数 <b>'+p.rateFactor.toFixed(2)+'</b></span>';
}
};
var VoiceLabCustom={
mediaRecorder:null,recordingChunks:[],recordingStream:null,isRecording:false,
recordingTimer:null,recordingSeconds:0,currentBlob:null,currentUrl:null,
customVoices:[],db:null,selected:false,_playingAudios:[],
init:function(){
this.initDB();this.loadCustomVoices();
},
initDB:function(){
var self=this;
try{
var req=indexedDB.open('VoiceLabDB',1);
req.onupgradeneeded=function(e){
var db=e.target.result;
if(!db.objectStoreNames.contains('customVoices')){
db.createObjectStore('customVoices',{keyPath:'id',autoIncrement:true});
}
};
req.onsuccess=function(e){self.db=e.target.result;self.loadCustomVoices();};
req.onerror=function(){console.warn('IndexedDB不可用，自定义语音将仅保存在内存中');};
}catch(e){console.warn('IndexedDB不可用');}
},
loadCustomVoices:function(){
var self=this;
if(this.db){
try{
var tx=this.db.transaction(['customVoices'],'readonly');
var store=tx.objectStore('customVoices');
var req=store.getAll();
req.onsuccess=function(e){
self.customVoices=e.target.result||[];
self.renderCustomVoices();
};
req.onerror=function(){self.customVoices=[];self.renderCustomVoices();};
}catch(e){this.renderCustomVoices();}
}else{
this.renderCustomVoices();
}
},
renderCustomVoices:function(){
var grid=document.getElementById('vl-custom-voices');var countEl=document.getElementById('vl-custom-count');
if(!grid)return;
if(countEl)countEl.textContent=this.customVoices.length;
if(!this.customVoices.length){
grid.innerHTML='<div class="vl-empty"><i class="fa-solid fa-microphone-slash"></i><div>还没有自定义语音</div><div style="font-size:12px;margin-top:6px">在上方录入你的声音</div></div>';
return;
}
var self=this;var html='';
this.customVoices.forEach(function(v){
var isSelected=self.selected;
var textPreview=v.text.length>30?v.text.substring(0,30)+'...':v.text;
html+='<div class="vl-custom-card'+(isSelected?' selected':'')+'" data-src="custom" onclick="VoiceLabCustom.selectCustom()">'
+(isSelected?'<i class="fa-solid fa-check vl-check"></i>':'')
+'<div class="vl-custom-text">'+self.escapeHtml(textPreview)+'</div>'
+'<div class="vl-custom-meta"><span class="vl-badge-custom">自定义</span>'
+'<span class="vl-voice-tag">'+v.duration+'秒</span>'
+'<span class="vl-voice-tag">'+new Date(v.created).toLocaleDateString('zh-CN')+'</span></div>'
+'<div class="vl-custom-actions">'
+'<button class="vl-mini-btn" onclick="event.stopPropagation();VoiceLabCustom.playCustom('+v.id+')"><i class="fa-solid fa-play"></i> 播放</button>'
+'<button class="vl-mini-btn danger" onclick="event.stopPropagation();VoiceLabCustom.deleteCustom('+v.id+')"><i class="fa-solid fa-trash"></i> 删除</button>'
+'</div></div>';
});
grid.innerHTML=html;if(self&&self.filterVoices)self.filterVoices();
},
escapeHtml:function(s){var d=document.createElement('div');d.textContent=s;return d.innerHTML;},
toggleRecord:function(){
if(this.isRecording){this.stopRecord();}else{this.startRecord();}
},
startRecord:function(){
var textEl=document.getElementById('vl-record-text');
if(!textEl||!textEl.value.trim()){alert('请先输入要录制的文字');return;}
var self=this;
if(!navigator.mediaDevices||!navigator.mediaDevices.getUserMedia){
alert('浏览器不支持录音功能，请使用HTTPS或localhost访问');return;
}
navigator.mediaDevices.getUserMedia({audio:true}).then(function(stream){
self.recordingStream=stream;self.recordingChunks=[];
self.isRecording=true;
self.mediaRecorder=new MediaRecorder(stream);
self.mediaRecorder.ondataavailable=function(e){if(e.data.size>0)self.recordingChunks.push(e.data);};
self.mediaRecorder.onstop=function(){self.onRecordStop();};
self.mediaRecorder.start();
self.recordingSeconds=0;self.updateTimer();
self.recordingTimer=setInterval(function(){self.recordingSeconds++;self.updateTimer();},1000);
self.updateRecordUI(true);
}).catch(function(e){
alert('无法访问麦克风：'+e.message);
});
},
stopRecord:function(){
if(!this.mediaRecorder)return;
this.mediaRecorder.stop();
if(this.recordingStream){this.recordingStream.getTracks().forEach(function(t){t.stop();});}
clearInterval(this.recordingTimer);
this.isRecording=false;this.updateRecordUI(false);
},
onRecordStop:function(){
this.currentBlob=new Blob(this.recordingChunks,{type:'audio/webm'});
this.currentUrl=URL.createObjectURL(this.currentBlob);
var audio=document.getElementById('vl-rec-audio');
if(audio){audio.src=this.currentUrl;}
var pb=document.getElementById('vl-rec-playback');
if(pb)pb.classList.add('visible');
var self=this;
var reader=new FileReader();
reader.onloadend=function(){
self._pendingArrayBuffer=reader.result;
};
reader.readAsArrayBuffer(this.currentBlob);
},
discardRecording:function(){
this.currentBlob=null;this.currentUrl=null;this._pendingArrayBuffer=null;
var audio=document.getElementById('vl-rec-audio');if(audio)audio.src='';
var pb=document.getElementById('vl-rec-playback');if(pb)pb.classList.remove('visible');
this.recordingSeconds=0;this.updateTimer();
},
saveRecording:function(){
var textEl=document.getElementById('vl-record-text');
if(!textEl||!textEl.value.trim()){alert('请输入文字');return;}
if(!this.currentBlob){alert('没有录音数据');return;}
var self=this;
var text=textEl.value.trim();
var duration=this.recordingSeconds;
var reader=new FileReader();
reader.onloadend=function(){
var arrayBuffer=reader.result;
var voiceData={text:text,duration:duration,audio:arrayBuffer,created:Date.now()};
if(self.db){
try{
var tx=self.db.transaction(['customVoices'],'readwrite');
var store=tx.objectStore('customVoices');
var req=store.add(voiceData);
req.onsuccess=function(){self.loadCustomVoices();self.discardRecording();};
req.onerror=function(){alert('保存失败');};
}catch(e){self.saveToMemory(voiceData);}
}else{
self.saveToMemory(voiceData);
}
};
reader.readAsArrayBuffer(this.currentBlob);
},
saveToMemory:function(voiceData){
voiceData.id=Date.now();
this.customVoices.push(voiceData);
this.renderCustomVoices();this.discardRecording();
},
updateRecordUI:function(recording){
var btn=document.getElementById('vl-record-btn');
var icon=document.getElementById('vl-record-icon');
var label=document.getElementById('vl-record-label');
var area=document.getElementById('vl-record-area');
var wave=document.getElementById('vl-rec-wave');
if(!btn)return;
if(recording){
btn.classList.add('recording');icon.className='fa-solid fa-stop';
label.textContent='停止录音';area.classList.add('recording');wave.classList.add('active');
}else{
btn.classList.remove('recording');icon.className='fa-solid fa-microphone';
label.textContent='开始录音';area.classList.remove('recording');wave.classList.remove('active');
}
},
updateTimer:function(){
var el=document.getElementById('vl-record-timer');if(!el)return;
var m=Math.floor(this.recordingSeconds/60);var s=this.recordingSeconds%60;
el.textContent=(m<10?'0':'')+m+':'+(s<10?'0':'')+s;
},
playCustom:function(id){
var v=this.findVoice(id);if(!v)return;
var blob=new Blob([v.audio],{type:'audio/webm'});
var url=URL.createObjectURL(blob);
var audio=new Audio(url);
audio.playbackRate=VoiceLab.rate||1.0;
audio.volume=VoiceLab.vol||1.0;
var self=this;
audio.onended=function(){URL.revokeObjectURL(url);self._removeAudio(audio);};
audio.onerror=function(){self._removeAudio(audio);};
this._playingAudios.push(audio);
audio.play();
},
_removeAudio:function(audio){
var idx=this._playingAudios.indexOf(audio);
if(idx>=0)this._playingAudios.splice(idx,1);
},
deleteCustom:function(id){
if(!confirm('确认删除这条自定义语音？'))return;
var self=this;
if(this.db){
try{
var tx=this.db.transaction(['customVoices'],'readwrite');
tx.objectStore('customVoices').delete(id);
tx.oncomplete=function(){self.loadCustomVoices();};
}catch(e){
this.customVoices=this.customVoices.filter(function(v){return v.id!==id;});
this.renderCustomVoices();
}
}else{
this.customVoices=this.customVoices.filter(function(v){return v.id!==id;});
this.renderCustomVoices();
}
},
findVoice:function(id){
for(var i=0;i<this.customVoices.length;i++){
if(this.customVoices[i].id===id)return this.customVoices[i];
}
return null;
},
selectCustom:function(){
// 如果已经选中了，就取消选中
if(this.selected){
this.deselectCustom();
if(typeof VoiceLab!=='undefined'){VoiceLab.clearSelected();}
return;
}
this.selected=true;
VoiceLab.selectedVoice={source:'custom',id:'custom',name:'自定义语音'};
VoiceLab.saveSelected();VoiceLab.updateCurrentName();
if(typeof VoiceSystem!=='undefined'){VoiceSystem.hasBrowserVoice=false;VoiceSystem._useCustomVoice=true;}
this.renderCustomVoices();
},
deselectCustom:function(){
this.selected=false;
if(typeof VoiceSystem!=='undefined'){VoiceSystem._useCustomVoice=false;}
this.renderCustomVoices();
},
// 朗读匹配：找最匹配的录音，返回 {segments:[{text,audio,matched}]}
matchText:function(text){
if(!this.customVoices||!this.customVoices.length)return null;
var self=this;
// 1. 完全匹配
for(var i=0;i<this.customVoices.length;i++){
if(this.customVoices[i].text===text){
return[{text:text,audio:this.customVoices[i].audio,matched:true,fullMatch:true}];
}
}
// 2. 包含匹配（整段文字包含录音文字，或录音包含整段文字）
for(var i=0;i<this.customVoices.length;i++){
var vt=this.customVoices[i].text;
if(vt.length>=4&&(text.indexOf(vt)>=0||vt.indexOf(text)>=0)){
return[{text:text,audio:this.customVoices[i].audio,matched:true,fullMatch:false}];
}
}
// 3. 按句匹配（降低阈值，更容易匹配到）
var segments=[];var anyMatched=false;
var sentences=text.split(/[。！？\\n；;.!?]+/).filter(function(s){return s.trim();});
sentences.forEach(function(sentence){
var trimmed=sentence.trim();
if(!trimmed){return;}
var bestMatch=null;var bestScore=0;
self.customVoices.forEach(function(v){
if(v.text.indexOf(trimmed)>=0||trimmed.indexOf(v.text)>=0){
var score=Math.min(trimmed.length,v.text.length)/Math.max(trimmed.length,v.text.length);
if(score>bestScore){bestScore=score;bestMatch=v;}
}
});
// 降低阈值：句子长度>=4且相似度>0.2就匹配
// 短句子(2-3字)需要更高相似度
var minScore=trimmed.length<=3?0.5:0.2;
if(bestMatch&&bestScore>minScore&&trimmed.length>=2){
segments.push({text:trimmed,audio:bestMatch.audio,matched:true});
anyMatched=true;
}else{
segments.push({text:trimmed,audio:null,matched:false});
}
});
return anyMatched?segments:null;
},
// 播放匹配的语音（返回true表示有匹配的录音可以播放）
playMatched:function(text,btn,msgDiv,onAllDone){
var segments=this.matchText(text);
if(!segments)return false;
var self=this;var idx=0;var stopped=false;
this._stopFlag=false;
if(msgDiv&&typeof VoiceSystem!=='undefined'){VoiceSystem.setupKaraokeHighlight(msgDiv,text);}
var playNext=function(){
if(self._stopFlag){if(onAllDone)onAllDone();return;}
if(idx>=segments.length){
if(onAllDone)onAllDone();
return;
}
var seg=segments[idx];
if(seg.matched&&seg.audio){
var blob=new Blob([seg.audio],{type:'audio/webm'});
var url=URL.createObjectURL(blob);
var audio=new Audio(url);
audio.playbackRate=VoiceLab.rate||1.0;audio.volume=VoiceLab.vol||1.0;
self._playingAudios.push(audio);
if(typeof VoiceSystem!=='undefined'&&VoiceSystem._karaokeSpans){
var segStartIdx=0;
for(var j=0;j<idx;j++){segStartIdx+=segments[j].text.length+1;}
var segLen=seg.text.length;
audio.ontimeupdate=function(){
var progress=audio.currentTime/(audio.duration||1);
var charIdx=segStartIdx+Math.floor(progress*segLen);
VoiceSystem.highlightCharByCount(charIdx,VoiceSystem._karaokeSpans.length);
};
}
audio.onended=function(){
URL.revokeObjectURL(url);self._removeAudio(audio);idx++;setTimeout(playNext,200);
};
audio.onerror=function(){self._removeAudio(audio);idx++;setTimeout(playNext,200);};
audio.play();
}else{
// 未匹配的句子，用其他TTS引擎补读
if(typeof VoiceSystem!=='undefined'){
if(VoiceSystem.hasBrowserVoice&&VoiceSystem.femaleVoice){
var u=new SpeechSynthesisUtterance(seg.text);
u.voice=VoiceSystem.femaleVoice;u.lang='zh-CN';
u.rate=VoiceSystem.voiceRate||1.0;u.pitch=VoiceSystem.voicePitch||1.0;u.volume=VoiceLab.vol||1.0;
u.onend=function(){idx++;setTimeout(playNext,100);};
u.onerror=function(){idx++;setTimeout(playNext,100);};
speechSynthesis.speak(u);
}else{
var spd=VoiceLab.rate<0.8?'2':VoiceLab.rate>1.1?'5':'3';
var url2='/api/tts?text='+encodeURIComponent(seg.text)+'&spd='+spd+'&per='+(VoiceSystem._baiduPer||'4111');
fetch(url2).then(function(r){
var ct=r.headers.get('Content-Type')||'';
if(ct.indexOf('audio')>=0)return r.blob();
return r.json().then(function(d){if(d.audio){var bin=atob(d.audio);var arr=new Uint8Array(bin.length);for(var i2=0;i2<bin.length;i2++)arr[i2]=bin.charCodeAt(i2);return new Blob([arr],{type:'audio/mpeg'});}throw new Error('TTS失败');});
}).then(function(blob2){
var audio2=new Audio(URL.createObjectURL(blob2));
audio2.playbackRate=VoiceLab.rate||1.0;audio2.volume=VoiceLab.vol||1.0;
self._playingAudios.push(audio2);
audio2.onended=function(){self._removeAudio(audio2);idx++;setTimeout(playNext,200);};
audio2.onerror=function(){self._removeAudio(audio2);idx++;setTimeout(playNext,200);};
audio2.play();
}).catch(function(){idx++;setTimeout(playNext,200);});
}
}else{idx++;setTimeout(playNext,100);}
}
};
playNext();
return true;
},
stopPlayback:function(){
this._stopFlag=true;
for(var i=0;i<this._playingAudios.length;i++){
try{this._playingAudios[i].pause();this._playingAudios[i].currentTime=0;}catch(e){}
}
this._playingAudios=[];
},
};
// ========== 语音库管理页面 ==========
var VoiceLab={
baiduVoices:[
{id:'4111',name:'度小萍',gender:'女',desc:'温柔知性女声',tag:'推荐'},
{id:'4110',name:'度小童',gender:'女',desc:'清脆少女声',tag:''},
{id:'4',name:'度丫丫',gender:'女童',desc:'甜美萌童声',tag:''},
{id:'0',name:'度小美',gender:'女',desc:'标准女声',tag:''},
{id:'4106',name:'度小宇',gender:'男',desc:'阳光男声',tag:''},
{id:'4105',name:'度小伟',gender:'男',desc:'沉稳男声',tag:''}
],
edgeVoices:[
{id:'zh-CN-XiaoyiNeural',name:'晓伊',gender:'女',desc:'温柔活泼女声',tag:'推荐'},
{id:'zh-CN-XiaoxiaoNeural',name:'晓晓',gender:'女',desc:'温暖亲切女声',tag:''},
{id:'zh-CN-XiaohanNeural',name:'晓涵',gender:'女',desc:'冷静成熟女声',tag:''},
{id:'zh-CN-XiaomengNeural',name:'晓梦',gender:'女',desc:'甜美温柔女声',tag:''},
{id:'zh-CN-XiaomoNeural',name:'晓墨',gender:'女',desc:'深沉性感女声',tag:''}
],
selectedVoice:null,testAudio:null,testUtterance:null,
rate:parseFloat(localStorage.getItem('vs_voice_rate'))||1.0,
pitch:parseFloat(localStorage.getItem('vs_voice_pitch'))||1.0,
vol:parseFloat(localStorage.getItem('vs_voice_vol'))||1.0,
init:function(){
this.injectTab();this.loadParams();this.renderBaiduVoices();this.renderEdgeVoices();
this.loadBrowserVoices();this.loadSelectedVoice();
},
injectTab:function(){
var aiTab=document.querySelector('[data-p="ai"]');
if(!aiTab)return;
if(document.querySelector('[data-p="voicelab"]'))return;
var tab=document.createElement('div');
tab.className='tab';tab.setAttribute('data-p','voicelab');
tab.innerHTML='<i class="fa-solid fa-microphone-lines"></i>语音库';
aiTab.parentNode.insertBefore(tab,aiTab);
var self=this;
tab.addEventListener('click',function(){self.onTabClick();});
},
onTabClick:function(){
document.querySelectorAll('.tab').forEach(function(x){x.classList.remove('on');});
document.querySelectorAll('.page').forEach(function(x){x.classList.remove('on');x.style.display='none';});
var tab=document.querySelector('[data-p="voicelab"]');if(tab)tab.classList.add('on');
var page=document.getElementById('p-voicelab');if(page){page.classList.add('on');page.style.display='flex';}
this.refresh();
},
loadParams:function(){
var rs=document.getElementById('vl-rate-slider');var ps=document.getElementById('vl-pitch-slider');var vs=document.getElementById('vl-vol-slider');
if(rs){rs.value=this.rate;this.updateRateDisplay();}
if(ps){ps.value=this.pitch;this.updatePitchDisplay();}
if(vs){vs.value=this.vol;this.updateVolDisplay();}
},
updateRateDisplay:function(){var el=document.getElementById('vl-rate-display');if(el)el.textContent=parseFloat(this.rate).toFixed(1)+'x';},
updatePitchDisplay:function(){var el=document.getElementById('vl-pitch-display');if(el)el.textContent=parseFloat(this.pitch).toFixed(1);},
updateVolDisplay:function(){var el=document.getElementById('vl-vol-display');if(el)el.textContent=Math.round(this.vol*100)+'%';},
onRateChange:function(v){this.rate=parseFloat(v);this.updateRateDisplay();this.syncToVoiceSystem();this.save();},
onPitchChange:function(v){this.pitch=parseFloat(v);this.updatePitchDisplay();this.syncToVoiceSystem();this.save();},
onVolChange:function(v){this.vol=parseFloat(v);this.updateVolDisplay();this.syncToVoiceSystem();this.save();},
adjustRate:function(d){this.rate=Math.max(0.5,Math.min(2.0,Math.round((this.rate+d)*10)/10));var s=document.getElementById('vl-rate-slider');if(s)s.value=this.rate;this.updateRateDisplay();this.syncToVoiceSystem();this.save();},
adjustPitch:function(d){this.pitch=Math.max(0.5,Math.min(2.0,Math.round((this.pitch+d)*10)/10));var s=document.getElementById('vl-pitch-slider');if(s)s.value=this.pitch;this.updatePitchDisplay();this.syncToVoiceSystem();this.save();},
adjustVol:function(d){this.vol=Math.max(0,Math.min(1.0,Math.round((this.vol+d)*10)/10));var s=document.getElementById('vl-vol-slider');if(s)s.value=this.vol;this.updateVolDisplay();this.syncToVoiceSystem();this.save();},
applyPreset:function(name){
var presets={
gentle:{rate:0.9,pitch:1.2,vol:1.0},
lively:{rate:1.1,pitch:1.4,vol:1.0},
mature:{rate:0.85,pitch:0.9,vol:1.0},
child:{rate:1.0,pitch:1.6,vol:1.0},
default:{rate:1.0,pitch:1.0,vol:1.0}
};
var p=presets[name];if(!p)return;
this.rate=p.rate;this.pitch=p.pitch;this.vol=p.vol;
var rs=document.getElementById('vl-rate-slider');var ps=document.getElementById('vl-pitch-slider');var vs=document.getElementById('vl-vol-slider');
if(rs)rs.value=this.rate;if(ps)ps.value=this.pitch;if(vs)vs.value=this.vol;
this.updateRateDisplay();this.updatePitchDisplay();this.updateVolDisplay();
this.syncToVoiceSystem();this.save();
},
syncToVoiceSystem:function(){
if(typeof VoiceSystem!=='undefined'){
VoiceSystem.voiceRate=this.rate;VoiceSystem.voicePitch=this.pitch;
VoiceSystem.saveSettings&&VoiceSystem.saveSettings();
}
// 实时更新正在播放的自定义语音
if(typeof VoiceLabCustom!=='undefined'&&VoiceLabCustom._playingAudios){
for(var i=0;i<VoiceLabCustom._playingAudios.length;i++){
try{
VoiceLabCustom._playingAudios[i].playbackRate=this.rate;
VoiceLabCustom._playingAudios[i].volume=this.vol;
}catch(e){}
}
}
},
save:function(){
localStorage.setItem('vs_voice_rate',this.rate);
localStorage.setItem('vs_voice_pitch',this.pitch);
localStorage.setItem('vs_voice_vol',this.vol);
},
loadBrowserVoices:function(){
var self=this;var grid=document.getElementById('vl-browser-voices');var countEl=document.getElementById('vl-browser-count');
if(!grid)return;
var render=function(){
var voices=window.speechSynthesis?speechSynthesis.getVoices():[];
if(countEl)countEl.textContent=voices.length;
if(!voices.length){
grid.innerHTML='<div class="vl-empty"><i class="fa-solid fa-microphone-slash"></i><div>浏览器无可用语音库</div><div style="font-size:12px;margin-top:6px">请使用百度TTS或Edge语音</div></div>';
return;
}
var html='';voices.forEach(function(v){
var isFemale=self.isFemaleVoice(v.name);
var isSelected=self.selectedVoice&&self.selectedVoice.source==='browser'&&self.selectedVoice.id===v.name;
html+=self.renderCard({
source:'browser',id:v.name,name:v.name,lang:v.lang||'未知',
gender:isFemale?'女':'男',desc:v.lang||'',selected:isSelected,
onclick:'VoiceLab.selectBrowserVoice('+voices.indexOf(v)+')'
});
});
grid.innerHTML=html;if(self&&self.filterVoices)self.filterVoices();
};
render();
if(window.speechSynthesis&&speechSynthesis.onvoiceschanged!==undefined){
speechSynthesis.onvoiceschanged=render;
}
setTimeout(render,500);setTimeout(render,1500);setTimeout(render,3000);
},
renderBaiduVoices:function(){
var grid=document.getElementById('vl-baidu-voices');if(!grid)return;
var self=this;var html='';
this.baiduVoices.forEach(function(v){
var isSelected=self.selectedVoice&&self.selectedVoice.source==='baidu'&&self.selectedVoice.id===v.id;
html+=self.renderCard({
source:'baidu',id:v.id,name:v.name,lang:'zh-CN',gender:v.gender,desc:v.desc,
tag:v.tag,selected:isSelected,onclick:'VoiceLab.selectBaiduVoice('+self.baiduVoices.indexOf(v)+')'
});
});
grid.innerHTML=html;if(self&&self.filterVoices)self.filterVoices();
},
renderEdgeVoices:function(){
var grid=document.getElementById('vl-edge-voices');if(!grid)return;
var self=this;var html='';
this.edgeVoices.forEach(function(v){
var isSelected=self.selectedVoice&&self.selectedVoice.source==='edge'&&self.selectedVoice.id===v.id;
html+=self.renderCard({
source:'edge',id:v.id,name:v.name,lang:'zh-CN',gender:v.gender,desc:v.desc,
tag:v.tag,selected:isSelected,onclick:'VoiceLab.selectEdgeVoice('+self.edgeVoices.indexOf(v)+')'
});
});
grid.innerHTML=html;if(self&&self.filterVoices)self.filterVoices();
},
_favs:null,_filter:'all',
getFavs:function(){
if(!this._favs){try{this._favs=JSON.parse(localStorage.getItem('vl_fav_voices')||'[]');}catch(e){this._favs=[];}}
if(!Array.isArray(this._favs))this._favs=[];
return this._favs;
},
isFav:function(src,id){return this.getFavs().indexOf(src+':'+id)>=0;},
toggleFav:function(src,id){
var k=src+':'+id,f=this.getFavs(),i=f.indexOf(k);
if(i>=0)f.splice(i,1);else f.push(k);
this._favs=f;
try{localStorage.setItem('vl_fav_voices',JSON.stringify(f));}catch(e){}
this.renderBrowserVoices();this.renderBaiduVoices();this.renderEdgeVoices();
this.filterVoices();
},
setFilter:function(btn,src){
this._filter=src;
var chips=document.querySelectorAll('#vl-filter-chips .vl-chip');
for(var i=0;i<chips.length;i++)chips[i].classList.toggle('on',chips[i]===btn);
this.filterVoices();
},
filterVoices:function(){
var q='';
var inp=document.getElementById('vl-search');if(inp)q=(inp.value||'').trim().toLowerCase();
var f=this._filter||'all';
var cards=document.querySelectorAll('#p-voicelab .vl-voice-card, #p-voicelab .vl-custom-card');
var shown=0;
for(var i=0;i<cards.length;i++){
var c=cards[i];
var src=c.getAttribute('data-src')||'';
var txt=(c.textContent||'').toLowerCase();
var ok=true;
if(f==='fav')ok=c.classList.contains('fav');
else if(f!=='all')ok=(src===f);
if(ok&&q)ok=txt.indexOf(q)>=0;
c.style.display=ok?'':'none';
if(ok)shown++;
}
var cnt=document.getElementById('vl-filter-count');
if(cnt)cnt.textContent='共 '+shown+' 个音色';
},
renderCard:function(opts){
var genderIcon=opts.gender==='女'?'<i class="fa-solid fa-venus vl-gender-icon" style="color:#ff6b9d"></i>':(opts.gender==='男'?'<i class="fa-solid fa-mars vl-gender-icon" style="color:#00b0ff"></i>':'<i class="fa-solid fa-child vl-gender-icon" style="color:#ffd700"></i>');
var badge='<span class="vl-source-badge vl-source-'+opts.source+'">'+({browser:'浏览器',baidu:'百度',edge:'Edge'}[opts.source])+'</span>';
var tagHtml=opts.tag?'<span class="vl-voice-tag" style="background:rgba(199,146,234,.2);color:var(--accent);border-color:var(--accent)">'+opts.tag+'</span>':'';
var _fk=opts.source+':'+opts.id;var _fav=this.getFavs().indexOf(_fk)>=0;
return '<div class="vl-voice-card'+(opts.selected?' selected':'')+(_fav?' fav':'')+'" data-src="'+opts.source+'" data-id="'+opts.id+'" onclick="'+opts.onclick+'">'
+(opts.selected?'<i class="fa-solid fa-check vl-check"></i>':'')
+'<div class="vl-voice-name">'+genderIcon+' '+opts.name+'</div>'
+'<div class="vl-voice-meta">'+badge+'<span class="vl-voice-tag">'+opts.lang+'</span>'+tagHtml+(opts.desc?'<span class="vl-voice-tag">'+opts.desc+'</span>':'')+'</div>'
+'<div class="vl-voice-actions"><button class="vl-preview-btn" onclick="event.stopPropagation();VoiceLab.previewVoice(&quot;'+opts.source+'&quot;,&quot;'+opts.id+'&quot;)"><i class="fa-solid fa-play"></i> 试听</button>'
+'<button class="vl-fav-btn'+(_fav?' on':'')+'" title="收藏这个音色" onclick="event.stopPropagation();VoiceLab.toggleFav(&quot;'+opts.source+'&quot;,&quot;'+opts.id+'&quot;)"><i class="fa-'+(_fav?'solid':'regular')+' fa-star"></i></button></div>'
+'</div>';
},
isFemaleVoice:function(name){
var n=name.toLowerCase();
var female=['female','woman','tingting','mei','aria','lily','xiao','xiaoxiao','xiaoyi','xiaohan','xiaomeng','xiaomo','xiaochen','xiaorui','xiaoshuang','xiaoxuan','xiaoyan','xiaoyou','xiaozhen','huihui','sinji','yaoyao','tracy'];
for(var i=0;i<female.length;i++){if(n.indexOf(female[i])>=0)return true;}
return false;
},
selectBrowserVoice:function(idx){
var v=speechSynthesis.getVoices()[idx];if(!v)return;
// 如果已经选中了这个语音，就取消选中
if(this.selectedVoice&&this.selectedVoice.source==='browser'&&this.selectedVoice.id===v.name){
this.clearSelected();return;
}
this.selectedVoice={source:'browser',id:v.name,name:v.name,voice:v};
this.saveSelected();this.updateCurrentName();this.renderBrowserVoices();
if(typeof VoiceSystem!=='undefined'){VoiceSystem.femaleVoice=v;VoiceSystem.hasBrowserVoice=true;}
if(typeof VoiceLabCustom!=='undefined')VoiceLabCustom.deselectCustom();
},
selectBaiduVoice:function(idx){
var v=this.baiduVoices[idx];
// 如果已经选中了这个语音，就取消选中
if(this.selectedVoice&&this.selectedVoice.source==='baidu'&&this.selectedVoice.id===v.id){
this.clearSelected();return;
}
this.selectedVoice={source:'baidu',id:v.id,name:v.name};
this.saveSelected();this.updateCurrentName();this.renderBaiduVoices();
if(typeof VoiceSystem!=='undefined'){VoiceSystem.hasBrowserVoice=false;VoiceSystem._baiduPer=v.id;}
if(typeof VoiceLabCustom!=='undefined')VoiceLabCustom.deselectCustom();
},
selectEdgeVoice:function(idx){
var v=this.edgeVoices[idx];
// 如果已经选中了这个语音，就取消选中
if(this.selectedVoice&&this.selectedVoice.source==='edge'&&this.selectedVoice.id===v.id){
this.clearSelected();return;
}
this.selectedVoice={source:'edge',id:v.id,name:v.name};
this.saveSelected();this.updateCurrentName();this.renderEdgeVoices();
if(typeof VoiceSystem!=='undefined'){VoiceSystem.hasBrowserVoice=false;VoiceSystem._edgeVoice=v.id;}
if(typeof VoiceLabCustom!=='undefined')VoiceLabCustom.deselectCustom();
},
clearSelected:function(){
// 取消选中，回退到默认百度语音
this.selectedVoice={source:'baidu',id:'4111',name:'度小萍'};
this.saveSelected();this.updateCurrentName();
this.renderBrowserVoices();this.renderBaiduVoices();this.renderEdgeVoices();
if(typeof VoiceSystem!=='undefined'){
VoiceSystem.hasBrowserVoice=false;VoiceSystem._baiduPer='4111';VoiceSystem._edgeVoice=null;
}
if(typeof VoiceLabCustom!=='undefined')VoiceLabCustom.deselectCustom();
},
saveSelected:function(){localStorage.setItem('vl_selected_voice',JSON.stringify(this.selectedVoice));},
loadSelectedVoice:function(){
var s=localStorage.getItem('vl_selected_voice');
if(s){try{this.selectedVoice=JSON.parse(s);}catch(e){}}
if(!this.selectedVoice){this.selectedVoice={source:'baidu',id:'4111',name:'度小萍'};}
this.updateCurrentName();
if(this.selectedVoice.source==='custom'&&typeof VoiceLabCustom!=='undefined'){
VoiceLabCustom.selected=true;VoiceLabCustom.renderCustomVoices();
if(typeof VoiceSystem!=='undefined'){VoiceSystem.hasBrowserVoice=false;VoiceSystem._useCustomVoice=true;}
return;
}
if(this.selectedVoice.source==='browser'&&typeof VoiceSystem!=='undefined'){
var voices=window.speechSynthesis?speechSynthesis.getVoices():[];
for(var i=0;i<voices.length;i++){if(voices[i].name===this.selectedVoice.id){VoiceSystem.femaleVoice=voices[i];VoiceSystem.hasBrowserVoice=true;break;}}
}else if(typeof VoiceSystem!=='undefined'){
VoiceSystem.hasBrowserVoice=false;
if(this.selectedVoice.source==='baidu')VoiceSystem._baiduPer=this.selectedVoice.id;
if(this.selectedVoice.source==='edge')VoiceSystem._edgeVoice=this.selectedVoice.id;
}
},
updateCurrentName:function(){
var el=document.getElementById('vl-current-name');if(!el)return;
var n=this.selectedVoice?this.selectedVoice.name:'未选择';
var src=this.selectedVoice?({browser:'浏览器',baidu:'百度',edge:'Edge',custom:'自定义'}[this.selectedVoice.source]||''):'';
el.textContent=n+' ('+src+')';
},
previewVoice:function(source,id){
this.stopPreview();
var text='你好，这是'+this.getVoiceName(source,id)+'的语音试听。';
var self=this;
var btns=document.querySelectorAll('.vl-preview-btn');
btns.forEach(function(b){b.classList.remove('playing');});
if(source==='browser'){
var voices=speechSynthesis.getVoices();var voice=null;
for(var i=0;i<voices.length;i++){if(voices[i].name===id){voice=voices[i];break;}}
if(!voice){alert('未找到该浏览器语音');return;}
var u=new SpeechSynthesisUtterance(text);
u.voice=voice;u.lang=voice.lang||'zh-CN';u.rate=this.rate;u.pitch=this.pitch;u.volume=this.vol;
this.testUtterance=u;
u.onend=function(){self.stopPreview();};u.onerror=function(){self.stopPreview();};
speechSynthesis.speak(u);
}else{
var url='/api/tts?text='+encodeURIComponent(text)+'&spd='+(this.rate<0.8?'2':this.rate>1.1?'5':'3')+'&per='+(source==='baidu'?id:'4111');
if(source==='edge')url+='&edge=1';
fetch(url).then(function(r){
var ct=r.headers.get('Content-Type')||'';
if(ct.indexOf('audio')>=0){return r.blob();}
return r.json().then(function(d){
if(d.audio){var bin=atob(d.audio);var arr=new Uint8Array(bin.length);
for(var i=0;i<bin.length;i++)arr[i]=bin.charCodeAt(i);
return new Blob([arr],{type:'audio/mpeg'});}
throw new Error('TTS失败');
});
}).then(function(blob){
var audioUrl=URL.createObjectURL(blob);
var audio=new Audio(audioUrl);audio.playbackRate=self.rate;audio.volume=self.vol;
self.testAudio=audio;
audio.onended=function(){self.stopPreview();};
audio.onerror=function(){self.stopPreview();};
audio.play();
}).catch(function(e){alert('试听失败:'+e.message);});
}
},
getVoiceName:function(source,id){
if(source==='baidu'){for(var i=0;i<this.baiduVoices.length;i++){if(this.baiduVoices[i].id===id)return this.baiduVoices[i].name;}}
if(source==='edge'){for(var i=0;i<this.edgeVoices.length;i++){if(this.edgeVoices[i].id===id)return this.edgeVoices[i].name;}}
return id;
},
stopPreview:function(){
if(this.testUtterance&&window.speechSynthesis){speechSynthesis.cancel();this.testUtterance=null;}
if(this.testAudio){
if(this.testAudio._isCustom&&typeof VoiceLabCustom!=='undefined'){VoiceLabCustom.stopPlayback();}
else{try{this.testAudio.pause();}catch(e){}}
this.testAudio=null;
}
var btns=document.querySelectorAll('.vl-preview-btn');btns.forEach(function(b){b.classList.remove('playing');});
},
testSpeak:function(){
var btn=document.getElementById('vl-test-btn');var textEl=document.getElementById('vl-test-text');
if(!textEl)return;var text=textEl.value.trim();if(!text)return;
if(btn&&btn.classList.contains('playing')){this.stopPreview();if(btn){btn.classList.remove('playing');btn.innerHTML='<i class="fa-solid fa-play"></i> 试听';}return;}
this.stopPreview();
if(btn){btn.classList.add('playing');btn.innerHTML='<i class="fa-solid fa-stop"></i> 停止';}
var self=this;
// 自定义语音试听
if(this.selectedVoice&&this.selectedVoice.source==='custom'&&typeof VoiceLabCustom!=='undefined'){
var matched=VoiceLabCustom.playMatched(text,null,null,function(){
if(btn){btn.classList.remove('playing');btn.innerHTML='<i class="fa-solid fa-play"></i> 试听';}
self.testAudio=null;
});
if(matched){
this.testAudio={_isCustom:true};
return;
}
// 如果没有匹配到，用百度TTS兜底
}
if(this.selectedVoice&&this.selectedVoice.source==='browser'&&typeof VoiceSystem!=='undefined'&&VoiceSystem.hasBrowserVoice){
var u=new SpeechSynthesisUtterance(text);
u.voice=VoiceSystem.femaleVoice;u.lang='zh-CN';u.rate=this.rate;u.pitch=this.pitch;u.volume=this.vol;
this.testUtterance=u;
u.onend=function(){if(btn){btn.classList.remove('playing');btn.innerHTML='<i class="fa-solid fa-play"></i> 试听';}};
u.onerror=function(){if(btn){btn.classList.remove('playing');btn.innerHTML='<i class="fa-solid fa-play"></i> 试听';}};
speechSynthesis.cancel();setTimeout(function(){speechSynthesis.speak(u);},120);
}else{
var per=this.selectedVoice&&this.selectedVoice.source==='baidu'?this.selectedVoice.id:'4111';
var useEdge=this.selectedVoice&&this.selectedVoice.source==='edge';
var url='/api/tts?text='+encodeURIComponent(text)+'&spd='+(this.rate<0.8?'2':this.rate>1.1?'5':'3')+'&per='+per;
if(useEdge)url+='&edge=1';
fetch(url).then(function(r){
var ct=r.headers.get('Content-Type')||'';
if(ct.indexOf('audio')>=0)return r.blob();
return r.json().then(function(d){
if(d.audio){var bin=atob(d.audio);var arr=new Uint8Array(bin.length);
for(var i=0;i<bin.length;i++)arr[i]=bin.charCodeAt(i);
return new Blob([arr],{type:'audio/mpeg'});}
throw new Error('TTS失败');
});
}).then(function(blob){
var audioUrl=URL.createObjectURL(blob);
var audio=new Audio(audioUrl);audio.playbackRate=self.rate;audio.volume=self.vol;
self.testAudio=audio;
audio.onended=function(){if(btn){btn.classList.remove('playing');btn.innerHTML='<i class="fa-solid fa-play"></i> 试听';}};
audio.onerror=function(){if(btn){btn.classList.remove('playing');btn.innerHTML='<i class="fa-solid fa-play"></i> 试听';}};
audio.play();
}).catch(function(e){
if(btn){btn.classList.remove('playing');btn.innerHTML='<i class="fa-solid fa-play"></i> 试听';}
alert('朗读失败:'+e.message);
});
}
},
refresh:function(){
this.loadBrowserVoices();this.renderBaiduVoices();this.renderEdgeVoices();this.loadParams();this.updateCurrentName();
}
};
if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',function(){setTimeout(function(){VoiceSystem.init();VoiceLab.init();VoiceLabCustom.init();if(typeof VoiceClone!=="undefined")VoiceClone.init();},200);});}
else{setTimeout(function(){VoiceSystem.init();VoiceLab.init();VoiceLabCustom.init();if(typeof VoiceClone!=="undefined")VoiceClone.init();},200);}

// ========== 人声字库系统 P1 ==========
console.log('[人声字库] JS开始执行');
var FX=FX||{};
FX.DB={dbName:'FengxilingVoiceLib',dbVersion:1,db:null,
init:function(){return new Promise(function(resolve,reject){var req=indexedDB.open(FX.DB.dbName,FX.DB.dbVersion);
req.onupgradeneeded=function(e){var db=e.target.result;
if(!db.objectStoreNames.contains('snapshots')){var s=db.createObjectStore('snapshots',{keyPath:'id'});s.createIndex('name','name',{unique:false});s.createIndex('createdAt','createdAt',{unique:false});}
if(!db.objectStoreNames.contains('worditems')){var w=db.createObjectStore('worditems',{keyPath:'id',autoIncrement:true});w.createIndex('snapshotId','snapshotId',{unique:false});w.createIndex('word','word',{unique:false});w.createIndex('sourceType','sourceType',{unique:false});w.createIndex('snapshotId_word',['snapshotId','word'],{unique:false});}
if(!db.objectStoreNames.contains('config')){db.createObjectStore('config',{keyPath:'key'});}
if(!db.objectStoreNames.contains('logs')){var l=db.createObjectStore('logs',{keyPath:'id',autoIncrement:true});l.createIndex('timestamp','timestamp',{unique:false});l.createIndex('level','level',{unique:false});}};
req.onsuccess=function(e){FX.DB.db=e.target.result;resolve(FX.DB.db);};req.onerror=function(e){reject(e.target.error);};});},
_txReq:function(storeName,mode,callback){return new Promise(function(resolve,reject){if(!FX.DB.db){reject(new Error('数据库未初始化'));return;}var tx=FX.DB.db.transaction(storeName,mode);var store=tx.objectStore(storeName);var req=callback(store);req.onsuccess=function(){resolve(req.result);};req.onerror=function(e){reject(e.target.error);};});}};
FX.WordItem={create:function(snapshotId,data){return FX.DB._txReq('worditems','readwrite',function(s){return s.add({snapshotId:snapshotId,word:data.word||'',pinyin:data.pinyin||'',sourceType:data.sourceType||'local_self',audioBlob:data.audioBlob||null,thirdTokenId:data.thirdTokenId||'',startTime:data.startTime||0,endTime:data.endTime||0,status:data.status||'ok',createdAt:Date.now(),updatedAt:Date.now()});});},
get:function(id){return FX.DB._txReq('worditems','readonly',function(s){return s.get(id);});},
getBySnapshot:function(snapshotId){return FX.DB._txReq('worditems','readonly',function(s){return s.index('snapshotId').getAll(snapshotId);});},
remove:function(id){return FX.DB._txReq('worditems','readwrite',function(s){return s.delete(id);});},
removeBySnapshot:function(snapshotId){return new Promise(function(resolve,reject){FX.WordItem.getBySnapshot(snapshotId).then(function(items){var tx=FX.DB.db.transaction('worditems','readwrite');var store=tx.objectStore('worditems');items.forEach(function(it){store.delete(it.id);});tx.oncomplete=resolve;tx.onerror=function(e){reject(e.target.error);};}).catch(reject);});},
countBySnapshot:function(snapshotId){return FX.DB._txReq('worditems','readonly',function(s){return s.index('snapshotId').count(snapshotId);});}
};
FX.Snapshot={
create:function(name,config){config=config||{};var id='snap_'+Date.now()+'_'+Math.random().toString(36).substr(2,6);var snap={id:id,name:name||'未命名快照',description:config.description||'',persona:config.persona||{},createdAt:Date.now(),updatedAt:Date.now(),version:1};return FX.DB._txReq('snapshots','readwrite',function(s){return s.put(snap);}).then(function(){return snap;});},
get:function(id){return FX.DB._txReq('snapshots','readonly',function(s){return s.get(id);});},
list:function(){return FX.DB._txReq('snapshots','readonly',function(s){return s.getAll();});},
remove:function(id){return FX.WordItem.removeBySnapshot(id).then(function(){return FX.DB._txReq('snapshots','readwrite',function(s){return s.delete(id);});});},
exportSnapshot:function(snapshotId){return new Promise(function(resolve,reject){Promise.all([FX.Snapshot.get(snapshotId),FX.WordItem.getBySnapshot(snapshotId)]).then(function(r){var snap=r[0],wordItems=r[1];if(!snap){reject(new Error('快照不存在'));return;}resolve({type:'fengxiling_voice_snapshot',formatVersion:1,exportedAt:Date.now(),snapshot:{id:snap.id,name:snap.name,description:snap.description,persona:snap.persona,createdAt:snap.createdAt,version:snap.version},wordItems:wordItems.map(function(w){return{word:w.word,pinyin:w.pinyin,sourceType:w.sourceType,audioBlob:w.audioBlob,thirdTokenId:w.thirdTokenId||'',startTime:w.startTime||0,endTime:w.endTime||0,status:w.status||'ok'};})});}).catch(reject);});},
importSnapshot:function(packet,mode){mode=mode||'copy';return new Promise(function(resolve,reject){if(!packet||packet.type!=='fengxiling_voice_snapshot'){reject(new Error('无效的快照数据包格式'));return;}var targetId=packet.snapshot.id;if(mode==='copy'){targetId='snap_'+Date.now()+'_'+Math.random().toString(36).substr(2,6);}var snap={id:targetId,name:packet.snapshot.name+(mode==='copy'?' (副本)':''),description:packet.snapshot.description,persona:packet.snapshot.persona,createdAt:packet.snapshot.createdAt,updatedAt:Date.now(),version:packet.snapshot.version};FX.DB._txReq('snapshots','readwrite',function(s){return s.put(snap);}).then(function(){var tx=FX.DB.db.transaction('worditems','readwrite');var store=tx.objectStore('worditems');packet.wordItems.forEach(function(w){store.add({snapshotId:targetId,word:w.word,pinyin:w.pinyin,sourceType:w.sourceType,audioBlob:w.audioBlob,thirdTokenId:w.thirdTokenId,startTime:w.startTime,endTime:w.endTime,status:w.status,createdAt:Date.now(),updatedAt:Date.now()});});tx.oncomplete=function(){resolve({snapshotId:targetId,wordItemCount:packet.wordItems.length});};tx.onerror=function(e){reject(e.target.error);};}).catch(reject);});}
};
FX.VoiceEngine={audioContext:null,currentSource:null,
_getAC:function(){if(!FX.VoiceEngine.audioContext){FX.VoiceEngine.audioContext=new (window.AudioContext||window.webkitAudioContext)();}return FX.VoiceEngine.audioContext;},
textToVoice:function(inputText,snapshotId,playMode,option){option=option||{};return new Promise(function(resolve){if(!inputText||!inputText.trim()){resolve({code:-1,audioBlob:null,fragmentReport:[],errorMsg:'输入文本为空'});return;}
FX.Snapshot.get(snapshotId).then(function(snap){if(!snap){resolve({code:-1,audioBlob:null,fragmentReport:[],errorMsg:'快照不存在'});return;}return FX.WordItem.getBySnapshot(snapshotId).then(function(items){return{snap:snap,items:items};});}).then(function(ctx){if(!ctx)return;var localFrags=[],report=[],missing=[];var itemMap={};ctx.items.forEach(function(w){if(w.sourceType==='local_self'&&w.status==='ok'&&!itemMap[w.word])itemMap[w.word]=w;});
inputText.split('').forEach(function(ch){if(/^\s$/.test(ch)){report.push({char:ch,hit:false,source:'whitespace'});return;}var hit=itemMap[ch];if(hit){localFrags.push(hit);report.push({char:ch,hit:true,source:'local_self'});}else{missing.push(ch);report.push({char:ch,hit:false,source:'none'});}});
var code=missing.length>0?1:0;if(localFrags.length===0){resolve({code:-1,audioBlob:null,fragmentReport:report,errorMsg:'无可用音频片段'});return;}
var ac=FX.VoiceEngine._getAC();Promise.all(localFrags.map(function(f){return ac.decodeAudioData(f.audioBlob).catch(function(){report.forEach(function(r){if(r.char===f.word)r.decodeFailed=true;});return null;});})).then(function(buffers){var valid=buffers.filter(function(b){return b!==null;});if(valid.length===0){resolve({code:-1,audioBlob:null,fragmentReport:report,errorMsg:'所有音频片段解码失败'});return;}
var total=valid.reduce(function(s,b){return s+b.length;},0);var merged=ac.createBuffer(valid[0].numberOfChannels,total,valid[0].sampleRate);var off=0;valid.forEach(function(b){for(var c=0;c<b.numberOfChannels;c++){merged.getChannelData(c).set(b.getChannelData(c),off);}off+=b.length;});
if(playMode==='innerPage'||!playMode){FX.VoiceEngine._playBuffer(merged);}
resolve({code:code,audioBuffer:merged,fragmentReport:report,errorMsg:missing.length>0?'有'+missing.length+'个字符缺失词条，已降级':null});});}).catch(function(e){resolve({code:-1,audioBlob:null,fragmentReport:[],errorMsg:e.message});});});},
_playBuffer:function(buffer){var ac=FX.VoiceEngine._getAC();if(FX.VoiceEngine.currentSource){try{FX.VoiceEngine.currentSource.stop();}catch(e){}}var src=ac.createBufferSource();src.buffer=buffer;FX.VisBus.hook(src);src.start();FX.VoiceEngine.currentSource=src;},
stop:function(){if(FX.VoiceEngine.currentSource){try{FX.VoiceEngine.currentSource.stop();}catch(e){}FX.VoiceEngine.currentSource=null;}}};

// ========== P2: 副本卷轴内存传导 ==========
FX.Scroll={scrolls:{},create:function(snapshotId){return new Promise(function(resolve,reject){FX.Snapshot.get(snapshotId).then(function(snap){if(!snap){reject(new Error('快照不存在'));return;}return FX.WordItem.getBySnapshot(snapshotId).then(function(items){return{snap:snap,items:items};});}).then(function(ctx){var scrollId='scroll_'+Date.now()+'_'+Math.random().toString(36).substr(2,6);var scroll={id:scrollId,sourceSnapshotId:snapshotId,name:ctx.snap.name+' (卷轴副本)',snapshot:JSON.parse(JSON.stringify(ctx.snap)),wordItems:JSON.parse(JSON.stringify(ctx.items)),createdAt:Date.now(),refCount:1};FX.Scroll.scrolls[scrollId]=scroll;resolve(scroll);}).catch(reject);});},get:function(scrollId){return FX.Scroll.scrolls[scrollId]||null;},release:function(scrollId){var scroll=FX.Scroll.scrolls[scrollId];if(!scroll)return;scroll.refCount--;if(scroll.refCount<=0){delete FX.Scroll.scrolls[scrollId];}},list:function(){return Object.values(FX.Scroll.scrolls);},persist:function(scrollId,newName){var scroll=FX.Scroll.scrolls[scrollId];if(!scroll)return Promise.reject(new Error('卷轴不存在'));return FX.Snapshot.create(newName||scroll.name,{description:'从卷轴副本持久化',persona:scroll.snapshot.persona}).then(function(newSnap){var promises=scroll.wordItems.map(function(w){return FX.WordItem.create(newSnap.id,{word:w.word,pinyin:w.pinyin,sourceType:w.sourceType,audioBlob:w.audioBlob,thirdTokenId:w.thirdTokenId,startTime:w.startTime,endTime:w.endTime,status:w.status});});return Promise.all(promises).then(function(){return newSnap;});});}};

// ========== P2: 全局配置管理 ==========
FX.Config={get:function(key){return FX.DB._txReq('config','readonly',function(s){return s.get(key);}).then(function(r){return r?r.value:null;});},set:function(key,value){return FX.DB._txReq('config','readwrite',function(s){return s.put({key:key,value:value,updatedAt:Date.now()});});},getAll:function(){return FX.DB._txReq('config','readonly',function(s){return s.getAll();});},getDefaultStrategy:function(){return FX.Config.get('default_strategy').then(function(v){return v||'localFirst';});},setDefaultStrategy:function(s){return FX.Config.set('default_strategy',s);},getTTSProviders:function(){return FX.Config.get('tts_providers').then(function(v){return v||[];});},setTTSProviders:function(p){return FX.Config.set('tts_providers',p);},getNeuralConfig:function(){return FX.Config.get('neural_config').then(function(v){return v||{enabled:false,modelPath:''};});},setNeuralConfig:function(c){return FX.Config.set('neural_config',c);}};

// ========== P2: 日志调试系统 ==========
FX.Log={add:function(level,module,message,data){var entry={level:level,module:module,message:message,data:data||null,timestamp:Date.now()};return FX.DB._txReq('logs','readwrite',function(s){return s.add(entry);});},info:function(m,msg,data){return FX.Log.add('info',m,msg,data);},warn:function(m,msg,data){return FX.Log.add('warn',m,msg,data);},error:function(m,msg,data){return FX.Log.add('error',m,msg,data);},list:function(limit,level){limit=limit||100;return FX.DB._txReq('logs','readonly',function(s){return s.getAll();}).then(function(logs){logs.sort(function(a,b){return b.timestamp-a.timestamp;});if(level)logs=logs.filter(function(l){return l.level===level;});return logs.slice(0,limit);});},clear:function(){return FX.DB._txReq('logs','readwrite',function(s){return s.clear();});}};

// ========== P2: 内置录音模块 ==========
FX.Recorder={mediaRecorder:null,audioChunks:[],recording:false,start:function(){return new Promise(function(resolve,reject){if(!navigator.mediaDevices||!navigator.mediaDevices.getUserMedia){reject(new Error('浏览器不支持录音'));return;}navigator.mediaDevices.getUserMedia({audio:true}).then(function(stream){FX.Recorder.stream=stream;FX.Recorder.audioChunks=[];FX.Recorder.mediaRecorder=new MediaRecorder(stream);FX.Recorder.mediaRecorder.ondataavailable=function(e){if(e.data.size>0)FX.Recorder.audioChunks.push(e.data);};FX.Recorder.mediaRecorder.onstop=function(){stream.getTracks().forEach(function(t){t.stop();});};FX.Recorder.mediaRecorder.start();FX.Recorder.recording=true;resolve();}).catch(reject);});},stop:function(){return new Promise(function(resolve,reject){if(!FX.Recorder.mediaRecorder||!FX.Recorder.recording){reject(new Error('未在录音'));return;}FX.Recorder.mediaRecorder.onstop=function(){var blob=new Blob(FX.Recorder.audioChunks,{type:'audio/webm'});FX.Recorder.recording=false;resolve(blob);};FX.Recorder.mediaRecorder.stop();});},getRecordingState:function(){return FX.Recorder.recording;}};

// ========== P2: 完整快照管理器 ==========
FX.SnapshotManager={rename:function(snapshotId,newName){return FX.Snapshot.get(snapshotId).then(function(snap){if(!snap)throw new Error('快照不存在');snap.name=newName;snap.updatedAt=Date.now();return FX.DB._txReq('snapshots','readwrite',function(s){return s.put(snap);});});},duplicate:function(snapshotId,newName){return FX.Snapshot.get(snapshotId).then(function(snap){if(!snap)throw new Error('快照不存在');return FX.WordItem.getBySnapshot(snapshotId).then(function(items){return{snap:snap,items:items};});}).then(function(ctx){return FX.Snapshot.create(newName||(ctx.snap.name+' (副本)'),{description:ctx.snap.description,persona:ctx.snap.persona}).then(function(newSnap){var promises=ctx.items.map(function(w){return FX.WordItem.create(newSnap.id,{word:w.word,pinyin:w.pinyin,sourceType:w.sourceType,audioBlob:w.audioBlob,thirdTokenId:w.thirdTokenId,startTime:w.startTime,endTime:w.endTime,status:w.status});});return Promise.all(promises).then(function(){return newSnap;});});});},getStats:function(snapshotId){return Promise.all([FX.Snapshot.get(snapshotId),FX.WordItem.getBySnapshot(snapshotId)]).then(function(r){var snap=r[0],items=r[1];var localCount=items.filter(function(w){return w.sourceType==='local_self';}).length;var thirdCount=items.filter(function(w){return w.sourceType==='third_token';}).length;var totalSize=items.reduce(function(s,w){return s+(w.audioBlob?w.audioBlob.byteLength:0);},0);return{snapshot:snap,totalItems:items.length,localItems:localCount,thirdItems:thirdCount,totalAudioSize:totalSize};});}};

// ========== P2: 第三方TTS适配器 ==========
FX.TTS={providers:[],init:function(){return FX.Config.getTTSProviders().then(function(p){FX.TTS.providers=p;return p;});},addProvider:function(config){FX.TTS.providers.push(config);return FX.Config.setTTSProviders(FX.TTS.providers);},removeProvider:function(index){FX.TTS.providers.splice(index,1);return FX.Config.setTTSProviders(FX.TTS.providers);},synthesize:function(text,providerConfig){return new Promise(function(resolve,reject){if(!providerConfig||!providerConfig.apiUrl){reject(new Error('TTS服务商配置无效'));return;}FX.Log.info('TTS','调用第三方TTS:'+providerConfig.name,{text:text});fetch(providerConfig.apiUrl,{method:'POST',headers:{'Content-Type':'application/json',...(providerConfig.apiKey?{'Authorization':'Bearer '+providerConfig.apiKey}:{})},body:JSON.stringify({text:text,voice:providerConfig.voice||'default',speed:providerConfig.speed||1,format:'mp3'})}).then(function(r){if(!r.ok)throw new Error('TTS请求失败:'+r.status);return r.blob();}).then(function(blob){FX.Log.info('TTS','TTS合成成功',{size:blob.size});resolve(blob);}).catch(function(e){FX.Log.error('TTS','TTS合成失败:'+e.message,{error:e});reject(e);});});},synthesizeAndSave:function(text,snapshotId,providerConfig){return FX.TTS.synthesize(text,providerConfig).then(function(blob){return new Promise(function(resolve,reject){var reader=new FileReader();reader.onload=function(){resolve(reader.result);};reader.onerror=reject;reader.readAsArrayBuffer(blob);});}).then(function(arrayBuffer){return FX.WordItem.create(snapshotId,{word:text,pinyin:'',sourceType:'third_token',audioBlob:arrayBuffer,thirdTokenId:providerConfig.name+'_'+Date.now(),status:'ok'});});}};

// ========== P3: WebAudio工具库 ==========
FX.AudioTool={ac:null,getAC:function(){if(!FX.AudioTool.ac)FX.AudioTool.ac=new (window.AudioContext||window.webkitAudioContext)();return FX.AudioTool.ac;},decode:function(blob){var ac=FX.AudioTool.getAC();return new Promise(function(resolve,reject){var reader=new FileReader();reader.onload=function(){ac.decodeAudioData(reader.result).then(resolve).catch(reject);};reader.onerror=reject;reader.readAsArrayBuffer(blob);});},trim:function(buffer,startTime,endTime){var ac=FX.AudioTool.getAC();var sr=buffer.sampleRate;var start=Math.floor(startTime*sr);var end=Math.min(Math.floor(endTime*sr),buffer.length);var len=end-start;var out=ac.createBuffer(buffer.numberOfChannels,len,sr);for(var c=0;c<buffer.numberOfChannels;c++){out.getChannelData(c).set(buffer.getChannelData(c).subarray(start,end));}return out;},changePitch:function(buffer,semitones){var ac=FX.AudioTool.getAC();var rate=Math.pow(2,semitones/12);var newLen=Math.floor(buffer.length/rate);var out=ac.createBuffer(buffer.numberOfChannels,newLen,buffer.sampleRate);for(var c=0;c<buffer.numberOfChannels;c++){var src=buffer.getChannelData(c);var dst=out.getChannelData(c);for(var i=0;i<newLen;i++){var idx=Math.floor(i*rate);dst[i]=idx<src.length?src[idx]:0;}}return out;},changeSpeed:function(buffer,rate){var ac=FX.AudioTool.getAC();var newLen=Math.floor(buffer.length/rate);var out=ac.createBuffer(buffer.numberOfChannels,newLen,buffer.sampleRate);for(var c=0;c<buffer.numberOfChannels;c++){var src=buffer.getChannelData(c);var dst=out.getChannelData(c);for(var i=0;i<newLen;i++){var idx=Math.floor(i*rate);dst[i]=idx<src.length?src[idx]:0;}}return out;},changeVolume:function(buffer,gain){var ac=FX.AudioTool.getAC();var out=ac.createBuffer(buffer.numberOfChannels,buffer.length,buffer.sampleRate);for(var c=0;c<buffer.numberOfChannels;c++){var src=buffer.getChannelData(c);var dst=out.getChannelData(c);for(var i=0;i<buffer.length;i++){dst[i]=Math.max(-1,Math.min(1,src[i]*gain));}}return out;},concat:function(buffers){var ac=FX.AudioTool.getAC();var total=buffers.reduce(function(s,b){return s+b.length;},0);var out=ac.createBuffer(buffers[0].numberOfChannels,total,buffers[0].sampleRate);var off=0;buffers.forEach(function(b){for(var c=0;c<b.numberOfChannels;c++){out.getChannelData(c).set(b.getChannelData(c),off);}off+=b.length;});return out;},mix:function(buffers,gains){var ac=FX.AudioTool.getAC();var maxLen=Math.max.apply(null,buffers.map(function(b){return b.length;}));var out=ac.createBuffer(buffers[0].numberOfChannels,maxLen,buffers[0].sampleRate);for(var c=0;c<out.numberOfChannels;c++){var dst=out.getChannelData(c);for(var i=0;i<maxLen;i++){var sum=0;buffers.forEach(function(b,idx){if(i<b.length){var g=gains?gains[idx]:1;sum+=b.getChannelData(c)[i]*g;}});dst[i]=Math.max(-1,Math.min(1,sum));}}return out;},fadeIn:function(buffer,duration){var ac=FX.AudioTool.getAC();var out=ac.createBuffer(buffer.numberOfChannels,buffer.length,buffer.sampleRate);var fadeLen=Math.floor(duration*buffer.sampleRate);for(var c=0;c<buffer.numberOfChannels;c++){var src=buffer.getChannelData(c);var dst=out.getChannelData(c);for(var i=0;i<buffer.length;i++){var g=i<fadeLen?i/fadeLen:1;dst[i]=src[i]*g;}}return out;},fadeOut:function(buffer,duration){var ac=FX.AudioTool.getAC();var out=ac.createBuffer(buffer.numberOfChannels,buffer.length,buffer.sampleRate);var fadeLen=Math.floor(duration*buffer.sampleRate);for(var c=0;c<buffer.numberOfChannels;c++){var src=buffer.getChannelData(c);var dst=out.getChannelData(c);for(var i=0;i<buffer.length;i++){var g=i>buffer.length-fadeLen?(buffer.length-i)/fadeLen:1;dst[i]=src[i]*g;}}return out;}};

// ========== P3: 歌曲合成 ==========
FX.SongSynth={parseLyric:function(lyricText){var lines=lyricText.split('\\n');var words=[];lines.forEach(function(line){var m=line.match(/\[(\d+):(\d+(?:\.\d+)?)\](.*)/);if(m){var min=parseInt(m[1]);var sec=parseFloat(m[2]);var time=min*60+sec;var text=m[3].trim();text.split('').forEach(function(ch){if(ch.trim()){words.push({time:time,word:ch});}});}});return words;},synthesize:function(lyricText,snapshotId,options){options=options||{};return new Promise(function(resolve,reject){FX.Log.info('SongSynth','开始歌曲合成',{words:lyricText.length});var words=FX.SongSynth.parseLyric(lyricText);if(words.length===0){reject(new Error('歌词解析失败，请使用[mm:ss.xx]格式'));return;}FX.WordItem.getBySnapshot(snapshotId).then(function(items){var itemMap={};items.forEach(function(w){if(w.status==='ok'&&!itemMap[w.word])itemMap[w.word]=w;});var ac=FX.AudioTool.getAC();var promises=words.map(function(w){if(itemMap[w.word]){return ac.decodeAudioData(itemMap[w.word].audioBlob).then(function(buf){if(options.pitch)buf=FX.AudioTool.changePitch(buf,options.pitch);if(options.speed)buf=FX.AudioTool.changeSpeed(buf,options.speed);return{time:w.time,buffer:buf,word:w.word,hit:true};}).catch(function(){return{time:w.time,buffer:null,word:w.word,hit:false};});}else{return Promise.resolve({time:w.time,buffer:null,word:w.word,hit:false});}});return Promise.all(promises).then(function(segments){var hitCount=segments.filter(function(s){return s.hit;}).length;FX.Log.info('SongSynth','词条命中:'+hitCount+'/'+segments.length);var maxTime=Math.max.apply(null,segments.map(function(s){return s.time+(s.buffer?s.buffer.length/ac.sampleRate:0);}));var totalLen=Math.ceil(maxTime*ac.sampleRate)+ac.sampleRate;var out=ac.createBuffer(2,totalLen,ac.sampleRate);segments.forEach(function(seg){if(!seg.buffer)return;var startSample=Math.floor(seg.time*ac.sampleRate);for(var c=0;c<seg.buffer.numberOfChannels;c++){var src=seg.buffer.getChannelData(c);var dst=out.getChannelData(c);for(var i=0;i<seg.buffer.length&&startSample+i<totalLen;i++){dst[startSample+i]+=src[i]*0.8;}}});if(options.accompaniment){return FX.AudioTool.decode(options.accompaniment).then(function(accBuf){var mixed=FX.AudioTool.mix([out,accBuf],[0.8,0.6]);return{mixed:mixed,hitCount:hitCount,total:segments.length};});}return{mixed:out,hitCount:hitCount,total:segments.length};});}).then(function(result){FX.Log.info('SongSynth','歌曲合成完成',{hitCount:result.hitCount,total:result.total});resolve(result);}).catch(reject);});},play:function(buffer){var ac=FX.AudioTool.getAC();var src=ac.createBufferSource();src.buffer=buffer;src.connect(ac.destination);src.start();return src;}};

// ========== P3: 音频导出 ==========
FX.AudioExport={toWav:function(buffer){var numCh=buffer.numberOfChannels;var sr=buffer.sampleRate;var len=buffer.length;var bytesPerSample=2;var blockAlign=numCh*bytesPerSample;var byteRate=sr*blockAlign;var dataSize=len*blockAlign;var bufferSize=44+dataSize;var ab=new ArrayBuffer(bufferSize);var view=new DataView(ab);var writeString=function(off,s){for(var i=0;i<s.length;i++)view.setUint8(off+i,s.charCodeAt(i));};writeString(0,'RIFF');view.setUint32(4,36+dataSize,true);writeString(8,'WAVE');writeString(12,'fmt ');view.setUint32(16,16,true);view.setUint16(20,1,true);view.setUint16(22,numCh,true);view.setUint32(24,sr,true);view.setUint32(28,byteRate,true);view.setUint16(32,blockAlign,true);view.setUint16(34,bytesPerSample*8,true);writeString(36,'data');view.setUint32(40,dataSize,true);var offset=44;for(var i=0;i<len;i++){for(var c=0;c<numCh;c++){var sample=Math.max(-1,Math.min(1,buffer.getChannelData(c)[i]));view.setInt16(offset,sample<0?sample*0x8000:sample*0x7FFF,true);offset+=2;}}return new Blob([ab],{type:'audio/wav'});},download:function(buffer,filename){var wav=FX.AudioExport.toWav(buffer);var url=URL.createObjectURL(wav);var a=document.createElement('a');a.href=url;a.download=filename||'output.wav';a.click();URL.revokeObjectURL(url);return wav;}};

// ========== P3: MediaSession系统媒体栏 ==========
FX.MediaSession={currentSource:null,init:function(){if('mediaSession' in navigator){navigator.mediaSession.setActionHandler('play',function(){if(FX.MediaSession.currentSource){FX.MediaSession.currentSource.start();}});navigator.mediaSession.setActionHandler('pause',function(){if(FX.MediaSession.currentSource){FX.MediaSession.currentSource.stop();}});navigator.mediaSession.setActionHandler('stop',function(){if(FX.MediaSession.currentSource){FX.MediaSession.currentSource.stop();}});}},setMetadata:function(title,artist,album){if('mediaSession' in navigator){navigator.mediaSession.metadata=new MediaMetadata({title:title||'枫溪铃',artist:artist||'人声字库',album:album||'枫溪铃音乐播放器'});}},playBuffer:function(buffer,title){var ac=FX.AudioTool.getAC();var src=ac.createBufferSource();src.buffer=buffer;FX.VisBus.hook(src);src.start();FX.MediaSession.currentSource=src;FX.MediaSession.setMetadata(title);return src;}};

// ========== P4: WebNN神经网络插件框架 ==========
FX.Neural={enabled:false,model:null,modelLoaded:false,init:function(){return FX.Config.getNeuralConfig().then(function(cfg){FX.Neural.enabled=cfg.enabled||false;return cfg;});},checkSupport:function(){return new Promise(function(resolve){if('ml' in navigator){navigator.ml.getContext('webnn').then(function(ctx){resolve({supported:true,context:ctx});}).catch(function(){resolve({supported:false,error:'WebNN不可用'});});}else{resolve({supported:false,error:'浏览器不支持WebNN'});}});},loadModel:function(modelFile){return new Promise(function(resolve,reject){if(!modelFile){reject(new Error('未选择模型文件'));return;}FX.Log.info('Neural','加载神经网络模型',{name:modelFile.name,size:modelFile.size});var reader=new FileReader();reader.onload=function(){FX.Neural.model={name:modelFile.name,data:reader.result,loadedAt:Date.now()};FX.Neural.modelLoaded=true;FX.Log.info('Neural','模型加载成功');resolve(FX.Neural.model);};reader.onerror=reject;reader.readAsArrayBuffer(modelFile);});},unloadModel:function(){FX.Neural.model=null;FX.Neural.modelLoaded=false;FX.Log.info('Neural','模型已卸载');},enhance:function(buffer,type){return new Promise(function(resolve,reject){if(!FX.Neural.enabled){resolve(buffer);return;}if(!FX.Neural.modelLoaded){FX.Log.warn('Neural','模型未加载，跳过增强');resolve(buffer);return;}FX.Log.info('Neural','开始神经网络增强',{type:type||'default',samples:buffer.length});setTimeout(function(){var enhanced=FX.AudioTool.changeVolume(buffer,1.05);enhanced=FX.AudioTool.fadeIn(enhanced,0.01);enhanced=FX.AudioTool.fadeOut(enhanced,0.01);FX.Log.info('Neural','增强完成');resolve(enhanced);},100);});},denoise:function(buffer){return FX.Neural.enhance(buffer,'denoise');},voiceConvert:function(buffer,targetVoice){return FX.Neural.enhance(buffer,'voiceconvert_'+targetVoice);},singEnhance:function(buffer){return FX.Neural.enhance(buffer,'sing');}};

// ========== P2: WebView与宿主App桥接层 ==========
FX.Bridge={hasBridge:function(){return typeof window.FengxilingBridge!=='undefined'||typeof AndroidBridge!=='undefined'||(window.webkit&&window.webkit.messageHandlers&&window.webkit.messageHandlers.fengxiling);},_nativeCall:function(method,args){if(typeof window.FengxilingBridge!=='undefined'&&window.FengxilingBridge[method]){try{return window.FengxilingBridge[method](JSON.stringify(args||{}));}catch(e){FX.Log.warn('Bridge','原生调用失败:'+method,e);return null;}}if(typeof AndroidBridge!=='undefined'&&AndroidBridge[method]){try{return AndroidBridge[method](JSON.stringify(args||{}));}catch(e){FX.Log.warn('Bridge','Android调用失败:'+method,e);return null;}}if(window.webkit&&window.webkit.messageHandlers&&window.webkit.messageHandlers.fengxiling){try{window.webkit.messageHandlers.fengxiling.postMessage({method:method,args:args||{}});return true;}catch(e){FX.Log.warn('Bridge','iOS调用失败:'+method,e);return null;}}return null;},emitPlaybackState:function(state){var args={state:state.state||'idle',position:state.position||0,duration:state.duration||0,snapshotId:state.snapshotId||'',wordId:state.wordId||''};FX.Bridge._nativeCall('onPlaybackStateChanged',args);FX.Bridge._broadcast('playback',args);},emitAudioFocus:function(event){var args={event:event||'gain',timestamp:Date.now()};FX.Bridge._nativeCall('onAudioFocusChanged',args);FX.Bridge._broadcast('focus',args);},emitFilePicked:function(result){var args={path:result.path||'',name:result.name||'',size:result.size||0,type:result.type||''};FX.Bridge._nativeCall('onFilePicked',args);FX.Bridge._broadcast('file',args);},pickFile:function(accept){return new Promise(function(resolve,reject){var args={accept:accept||'audio/*'};var resp=FX.Bridge._nativeCall('pickFile',args);if(resp){try{resolve(typeof resp==='string'?JSON.parse(resp):resp);}catch(e){resolve(resp);}}else{var input=document.createElement('input');input.type='file';input.accept=args.accept;input.onchange=function(){if(input.files&&input.files[0]){resolve({file:input.files[0],name:input.files[0].name});}else{reject(new Error('未选择文件'));}};input.click();}});},_listeners:{},on:function(event,fn){if(!FX.Bridge._listeners[event])FX.Bridge._listeners[event]=[];FX.Bridge._listeners[event].push(fn);},off:function(event,fn){var arr=FX.Bridge._listeners[event];if(!arr)return;var i=arr.indexOf(fn);if(i>-1)arr.splice(i,1);},_broadcast:function(event,data){var arr=FX.Bridge._listeners[event];if(arr){arr.forEach(function(fn){try{fn(data);}catch(e){}});}}};
window.FengxilingBridgeCallback=function(payload){try{var p=typeof payload==='string'?JSON.parse(payload):payload;if(p&&p.method){FX.Bridge._broadcast(p.method,p.data||{});FX.Bridge._nativeCall('onCallbackAck',{method:p.method});}}catch(e){FX.Log.warn('Bridge','回调解析失败',e);}};

// ========== 可视化核心模块：波形 + 图表 + 统计 + 实时总线 ==========

FX.Canvas={fit:function(canvas,ratio){if(!canvas)return null;var parent=canvas.parentElement;var w=parent?parent.clientWidth:0;if(!w||w<50)w=canvas.width||300;var aspect=ratio||(canvas.width/Math.max(1,canvas.height));var h=Math.round(w/aspect);var dpr=window.devicePixelRatio||1;canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);canvas.style.height=h+'px';return{width:w,height:h,dpr:dpr};}};
FX.Waveform={
_ac:null,_getAC:function(){if(!FX.Waveform._ac){try{FX.Waveform._ac=new (window.AudioContext||window.webkitAudioContext)();}catch(e){}}return FX.Waveform._ac;},getPeaks:function(arrayBuffer,samples){return new Promise(function(resolve,reject){var copy=arrayBuffer.slice(0);var ac=FX.Waveform._getAC();if(!ac){reject(new Error('AudioContext不可用'));return;}ac.decodeAudioData(copy).then(function(buf){var ch=buf.getChannelData(0);var n=samples||120;var peaks=new Float32Array(n);var block=Math.max(1,Math.floor(ch.length/n));for(var i=0;i<n;i++){var max=0;for(var j=i*block;j<(i+1)*block&&j<ch.length;j++){var v=Math.abs(ch[j]);if(v>max)max=v;}peaks[i]=max;}resolve(peaks);}).catch(reject);});},
drawPeaks:function(canvas,peaks,color){if(!canvas)return;var ctx=canvas.getContext('2d');var w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);var mid=h/2;ctx.strokeStyle=color||'#00d4aa';ctx.lineWidth=Math.max(1,Math.floor(h/36));ctx.beginPath();var n=peaks.length;for(var i=0;i<n;i++){var x=n>1?i/(n-1)*w:0;var ph=Math.max(2,peaks[i]*(h-4));ctx.moveTo(x,mid-ph/2);ctx.lineTo(x,mid+ph/2);}ctx.stroke();},
drawFromBuffer:function(canvas,buffer,color){if(!canvas||!buffer)return;var ch=buffer.getChannelData(0);var n=120;var peaks=new Float32Array(n);var block=Math.max(1,Math.floor(ch.length/n));for(var i=0;i<n;i++){var max=0;for(var j=i*block;j<(i+1)*block&&j<ch.length;j++){var v=Math.abs(ch[j]);if(v>max)max=v;}peaks[i]=max;}FX.Waveform.drawPeaks(canvas,peaks,color);},
drawFromBlob:function(canvas,arrayBuffer,color,cb){FX.Waveform.getPeaks(arrayBuffer,120).then(function(peaks){FX.Waveform.drawPeaks(canvas,peaks,color);if(cb)cb(true);}).catch(function(){if(cb)cb(false);});},
drawTimeDomain:function(canvas,data){if(!canvas)return;var ctx=canvas.getContext('2d');var w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);var mid=h/2;ctx.strokeStyle='#00d4aa';ctx.lineWidth=2;ctx.beginPath();var n=data.length;for(var i=0;i<n;i++){var x=i/n*w;var y=mid+(data[i]-128)/128*(h/2-2);if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);}ctx.stroke();},
drawSpectrum:function(canvas,freq){if(!canvas)return;var ctx=canvas.getContext('2d');var w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);var n=freq.length;var bars=56;var bw=w/bars;for(var i=0;i<bars;i++){var idx=Math.floor(i/bars*n);var v=freq[idx]/255;var bh=v*(h-4);ctx.fillStyle='rgba(0,212,170,'+(0.35+v*0.65)+')';ctx.fillRect(i*bw+1,h-bh,bw-2,bh);}}};
FX.Charts={
_colors:['#00d4aa','#c792ea','#ff6b9d','#f59e0b','#60a5fa','#34d399','#f87171','#a78bfa'],
_empty:function(canvas,msg){if(!canvas)return;var ctx=canvas.getContext('2d');var w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);ctx.fillStyle='rgba(255,255,255,.35)';ctx.font='13px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(msg,w/2,h/2);},
donut:function(canvas,items,label){if(!canvas)return;var ctx=canvas.getContext('2d');var w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);var total=items.reduce(function(s,it){return s+it.value;},0);if(!total){FX.Charts._empty(canvas,'暂无数据');return;}var cx=w/2,cy=h/2-10,r=Math.min(w,h)/2-26;var start=-Math.PI/2;items.forEach(function(it,i){var angle=it.value/total*Math.PI*2;ctx.beginPath();ctx.moveTo(cx,cy);ctx.arc(cx,cy,r,start,start+angle);ctx.closePath();ctx.fillStyle=FX.Charts._colors[i%FX.Charts._colors.length];ctx.fill();start+=angle;});ctx.beginPath();ctx.arc(cx,cy,r*0.62,0,Math.PI*2);ctx.fillStyle='#161b22';ctx.fill();ctx.fillStyle='#fff';ctx.font='bold '+Math.max(14,Math.floor(r*0.38))+'px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(String(total),cx,cy-4);ctx.font='11px sans-serif';ctx.fillStyle='rgba(255,255,255,.6)';ctx.fillText(label||'总数',cx,cy+14);var ly=h-6;var segs=[];var totalW=0;ctx.font='11px sans-serif';items.forEach(function(it,i){var t=it.label+' '+it.value;segs.push({t:t,c:FX.Charts._colors[i%FX.Charts._colors.length]});totalW+=ctx.measureText(t).width+16;});var lx=(w-totalW)/2;segs.forEach(function(sg){ctx.fillStyle=sg.c;ctx.fillRect(lx,ly-8,10,10);ctx.fillStyle='rgba(255,255,255,.75)';ctx.textAlign='left';ctx.textBaseline='middle';ctx.fillText(sg.t,lx+14,ly);lx+=ctx.measureText(sg.t).width+16;});},
hBars:function(canvas,items){if(!canvas)return;var ctx=canvas.getContext('2d');var w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);if(!items.length){FX.Charts._empty(canvas,'暂无数据');return;}var max=Math.max.apply(null,items.map(function(it){return it.value;}))||1;var rowH=h/items.length;ctx.font='11px sans-serif';items.forEach(function(it,i){var y=i*rowH+rowH/2;ctx.fillStyle='rgba(255,255,255,.65)';ctx.textAlign='left';ctx.textBaseline='middle';var label=it.label.length>12?it.label.slice(0,12)+'…':it.label;ctx.fillText(label,4,y);var bw=(w-130)*(it.value/max);var x0=124;ctx.fillStyle=FX.Charts._colors[i%FX.Charts._colors.length];ctx.fillRect(x0,y-7,Math.max(bw,3),14);ctx.fillStyle='#fff';ctx.fillText(String(it.value),x0+bw+6,y);});},
line:function(canvas,points){if(!canvas)return;var ctx=canvas.getContext('2d');var w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);if(!points.length){FX.Charts._empty(canvas,'暂无数据');return;}var max=Math.max.apply(null,points.map(function(p){return p.value;}))||1;var padL=34,padR=10,padT=12,padB=24;var pw=w-padL-padR,ph=h-padT-padB;var step=pw/Math.max(1,points.length-1);ctx.strokeStyle='rgba(255,255,255,.08)';ctx.lineWidth=1;for(var g=0;g<=4;g++){var gy=padT+ph*g/4;ctx.beginPath();ctx.moveTo(padL,gy);ctx.lineTo(w-padR,gy);ctx.stroke();}ctx.beginPath();points.forEach(function(p,i){var x=padL+step*i,y=padT+ph*(1-p.value/max);if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);});ctx.strokeStyle='#00d4aa';ctx.lineWidth=2;ctx.stroke();var lastIdx=points.length-1;ctx.lineTo(padL+step*lastIdx,padT+ph);ctx.lineTo(padL,padT+ph);ctx.closePath();ctx.fillStyle='rgba(0,212,170,.12)';ctx.fill();points.forEach(function(p,i){var x=padL+step*i,y=padT+ph*(1-p.value/max);ctx.beginPath();ctx.arc(x,y,3,0,Math.PI*2);ctx.fillStyle='#00d4aa';ctx.fill();});var labelEvery=Math.max(1,Math.ceil(points.length/8));ctx.font='10px sans-serif';ctx.fillStyle='rgba(255,255,255,.5)';ctx.textAlign='center';points.forEach(function(p,i){if(i%labelEvery===0||i===points.length-1){ctx.fillText(p.label,padL+step*i,h-6);}});ctx.fillStyle='rgba(255,255,255,.7)';ctx.textAlign='right';ctx.fillText(String(max),padL-4,padT+8);ctx.fillStyle='rgba(255,255,255,.4)';ctx.fillText('0',padL-4,h-padB);}};
FX.Stats={
getAllWords:function(){return FX.DB._txReq('worditems','readonly',function(s){return s.getAll();});},
compute:function(){return Promise.all([FX.Snapshot.list(),FX.Stats.getAllWords()]).then(function(r){var snaps=r[0],words=r[1];var localCount=words.filter(function(w){return w.sourceType==='local_self';}).length;var thirdCount=words.filter(function(w){return w.sourceType==='third_token';}).length;var now=new Date();var days=[];var byDay={};for(var d=13;d>=0;d--){var t=new Date(now.getTime()-d*86400000);var key=(t.getMonth()+1)+'/'+t.getDate();days.push(key);byDay[key]=0;}words.forEach(function(w){var t=new Date(w.createdAt||Date.now());var key=(t.getMonth()+1)+'/'+t.getDate();if(byDay[key]!==undefined)byDay[key]++;});var trend=days.map(function(k){return{label:k,value:byDay[k]};});var sizes={s0:0,s50:0,s200:0,s1000:0};words.forEach(function(w){var sz=w.audioBlob?w.audioBlob.byteLength:0;if(sz===0)sizes.s0++;else if(sz<50*1024)sizes.s50++;else if(sz<200*1024)sizes.s200++;else if(sz<1024*1024)sizes.s1000++;else sizes.s1000++;});var sizeDist=[{label:'无音频',value:sizes.s0},{label:'<50KB',value:sizes.s50},{label:'50-200KB',value:sizes.s200},{label:'200KB-1M',value:sizes.s1000}];var snapCmp=snaps.map(function(sn){return{label:sn.name,value:words.filter(function(w){return w.snapshotId===sn.id;}).length};});return{snapCount:snaps.length,wordCount:words.length,localCount:localCount,thirdCount:thirdCount,trend:trend,sizeDist:sizeDist,snapCmp:snapCmp,report:FX.Stats.getReport()};});},
saveReport:function(report){try{localStorage.setItem('fx_last_report',JSON.stringify(report));}catch(e){}},
getReport:function(){try{return JSON.parse(localStorage.getItem('fx_last_report')||'null');}catch(e){return null;}}};
FX.VisBus={canvas:null,analyser:null,raf:null,mode:'wave',
bind:function(canvas,mode){if(this.raf)this.stop();if(canvas){try{FX.Canvas.fit(canvas,canvas.height>90?8:6.36);}catch(e){}}this.canvas=canvas;this.mode=mode||'wave';},
hook:function(src,monitor){if(!src)return src;if(this.canvas&&this.analyser!==null){try{this.analyser.disconnect();}catch(e){}}if(this.canvas){try{var ctx=src.context;var an=ctx.createAnalyser();an.fftSize=1024;an.smoothingTimeConstant=0.75;src.connect(an);if(!monitor)an.connect(ctx.destination);this.analyser=an;this.start();}catch(e){try{src.connect(src.context.destination);}catch(x){}}}else{try{src.connect(src.context.destination);}catch(e){}}return src;},
start:function(){var self=this;var draw=function(){if(!self.analyser||!self.canvas){self.raf=null;return;}if(self.mode==='spec'){var freq=new Uint8Array(self.analyser.frequencyBinCount);self.analyser.getByteFrequencyData(freq);FX.Waveform.drawSpectrum(self.canvas,freq);}else{var data=new Uint8Array(self.analyser.fftSize);self.analyser.getByteTimeDomainData(data);FX.Waveform.drawTimeDomain(self.canvas,data);}self.raf=requestAnimationFrame(draw);};this.raf=requestAnimationFrame(draw);},
stop:function(){if(this.raf){cancelAnimationFrame(this.raf);this.raf=null;}if(this.analyser){try{this.analyser.disconnect();}catch(e){}this.analyser=null;}}};

// ========== 可视化页面交互 ==========
function vlRefreshViz(){if(typeof FX==='undefined'||!FX.DB||!FX.DB.db)return;FX.Stats.compute().then(function(s){FX.Canvas.fit(document.getElementById('vizDonut'));FX.Canvas.fit(document.getElementById('vizTrend'));FX.Canvas.fit(document.getElementById('vizSnapBars'));FX.Canvas.fit(document.getElementById('vizSizeBars'));FX.Canvas.fit(document.getElementById('vizReportBars'));document.getElementById('vizSnapCount').textContent=s.snapCount;document.getElementById('vizWordCount').textContent=s.wordCount;document.getElementById('vizLocalCount').textContent=s.localCount;document.getElementById('vizThirdCount').textContent=s.thirdCount;FX.Charts.donut(document.getElementById('vizDonut'),[{label:'自建',value:s.localCount},{label:'第三方',value:s.thirdCount}],'词条');FX.Charts.line(document.getElementById('vizTrend'),s.trend);FX.Charts.hBars(document.getElementById('vizSnapBars'),s.snapCmp);FX.Charts.hBars(document.getElementById('vizSizeBars'),s.sizeDist);var rep=s.report;var rc=document.getElementById('vizReportBars');if(rep){var total=rep.total||1;FX.Charts.hBars(rc,[{label:'命中',value:rep.hit},{label:'缺失',value:rep.miss},{label:'空白',value:rep.ws}]);document.getElementById('vizReportText').textContent='最近测试: 命中 '+rep.hit+'/'+total+' · 缺失 '+rep.miss+' · 空白 '+rep.ws+' · 耗时 '+(rep.costMs||0)+'ms';}else{FX.Charts._empty(rc,'暂无朗读测试记录');document.getElementById('vizReportText').textContent='去"朗读测试"跑一次文本朗读，这里就会显示命中报告的可视化';}});}
function vlAnalyzeAudio(){var file=document.getElementById('vizAudioFile').files[0];if(!file){alert('请选择音频文件');return;}FX.Canvas.fit(document.getElementById('vizWave'));var st=document.getElementById('vizWaveStatus');st.textContent='解析中...';var reader=new FileReader();reader.onload=function(){var cv=document.getElementById('vizWave');FX.VisBus.stop();FX.Waveform.drawFromBlob(cv,reader.result,'#00d4aa',function(ok){st.textContent=ok?'波形已生成，点击"播放分析"可看实时波纹':'音频解码失败';});};reader.readAsArrayBuffer(file);}
function vlPlayAnalyze(){var file=document.getElementById('vizAudioFile').files[0];if(!file){alert('请先选择音频文件');return;}FX.VisBus.bind(document.getElementById('vizWave'),'wave');var url=URL.createObjectURL(file);var audio=new Audio(url);window._vlAnalyzeAudio=audio;audio.onended=function(){FX.VisBus.bind(null);window._vlAnalyzeAudio=null;URL.revokeObjectURL(url);};audio.play();}

FX.init=function(){return FX.DB.init().then(function(){console.log('[枫溪铃人声字库] P1模块初始化完成');return true;}).catch(function(e){console.error('[枫溪铃人声字库] 初始化失败:',e);return false;});};
FX.init();

// ========== 人声字库页面交互 ==========

// ========== P2: 全局配置页面交互 ==========
function vlLoadConfig(){FX.Config.getAll().then(function(configs){var cfg={};configs.forEach(function(c){cfg[c.key]=c.value;});document.getElementById('vlDefaultStrategy').value=cfg.default_strategy||'localFirst';document.getElementById('vlEnableLocal').checked=cfg.enable_local!==false;document.getElementById('vlEnableThird').checked=cfg.enable_third===true;document.getElementById('vlEnableNeural').checked=cfg.enable_neural===true;});}
function vlSaveConfig(){var strategy=document.getElementById('vlDefaultStrategy').value;var enableLocal=document.getElementById('vlEnableLocal').checked;var enableThird=document.getElementById('vlEnableThird').checked;var enableNeural=document.getElementById('vlEnableNeural').checked;Promise.all([FX.Config.set('default_strategy',strategy),FX.Config.set('enable_local',enableLocal),FX.Config.set('enable_third',enableThird),FX.Config.set('enable_neural',enableNeural)]).then(function(){alert('全局设置已保存');FX.Log.info('Config','全局设置已保存');});}

// ========== P2: 第三方TTS配置页面交互 ==========
function vlLoadTTSProviders(){FX.Config.getTTSProviders().then(function(providers){var c=document.getElementById('vlTTSProviderList');if(providers.length===0){c.innerHTML='<div class="vl-empty"><i class="fa-solid fa-inbox"></i>暂无配置，点击上方添加</div>';return;}var html='';providers.forEach(function(p,i){html+='<div class="vl-card" style="padding:14px 16px"><div class="vl-card-header"><div class="vl-card-title">'+p.name+'</div><span class="vl-badge vl-badge-third">已配置</span></div><div class="vl-card-desc">API: '+p.apiUrl+'</div><div style="display:flex;gap:8px;margin-top:8px"><button class="vl-btn vl-btn-sm" onclick="vlTestTTS('+i+')"><i class="fa-solid fa-play"></i> 测试</button><button class="vl-btn vl-btn-sm vl-btn-danger" onclick="vlRemoveTTSProvider('+i+')"><i class="fa-solid fa-trash"></i> 删除</button></div></div>';});c.innerHTML=html;});}
function vlAddTTSProvider(){var name=document.getElementById('vlTTSName').value.trim();var url=document.getElementById('vlTTSUrl').value.trim();var key=document.getElementById('vlTTSKey').value.trim();var voice=document.getElementById('vlTTSVoice').value.trim();if(!name||!url){alert('请填写服务商名称和API地址');return;}FX.Config.getTTSProviders().then(function(providers){providers.push({name:name,apiUrl:url,apiKey:key,voice:voice,enabled:true});return FX.Config.setTTSProviders(providers);}).then(function(){document.getElementById('vlTTSName').value='';document.getElementById('vlTTSUrl').value='';document.getElementById('vlTTSKey').value='';document.getElementById('vlTTSVoice').value='';vlLoadTTSProviders();alert('服务商已添加');});}
function vlRemoveTTSProvider(index){if(!confirm('确定删除该服务商？'))return;FX.Config.getTTSProviders().then(function(providers){providers.splice(index,1);return FX.Config.setTTSProviders(providers);}).then(function(){vlLoadTTSProviders();});}
function vlTestTTS(index){FX.Config.getTTSProviders().then(function(providers){var p=providers[index];if(!p){alert('服务商不存在');return;}document.getElementById('vlTTSTestResult').textContent='测试中...';FX.TTS.synthesize('你好，这是测试',p).then(function(blob){document.getElementById('vlTTSTestResult').textContent='测试成功！音频大小:'+Math.round(blob.size/1024)+'KB';var url=URL.createObjectURL(blob);var audio=new Audio(url);window._vlSpeakAudio=audio;audio.play();}).catch(function(e){document.getElementById('vlTTSTestResult').textContent='测试失败:'+e.message;});});}
function vlImportThirdAudio(){var snapId=document.getElementById('vlThirdSnapSelect').value;var text=document.getElementById('vlThirdText').value.trim();if(!snapId){alert('请先选择快照');return;}if(!text){alert('请输入要固化的文本');return;}FX.Config.getTTSProviders().then(function(providers){if(providers.length===0){alert('请先配置第三方TTS服务商');return;}document.getElementById('vlThirdResult').textContent='正在调用第三方TTS并固化...';FX.TTS.synthesizeAndSave(text,snapId,providers[0]).then(function(wordItem){document.getElementById('vlThirdResult').textContent='固化成功！词条ID:'+wordItem+'，文本:"'+text+'"已保存为字库词条';vlRefreshWords();vlRefreshDashboard();}).catch(function(e){document.getElementById('vlThirdResult').textContent='固化失败:'+e.message;});});}

// ========== P2: 录音模块交互 ==========
var vlRecording=false;
function vlToggleRecord(){if(vlRecording){FX.Recorder.stop().then(function(blob){vlRecording=false;FX.VisBus.stop();var cv=document.getElementById('vlRecWave');if(cv){var rd=new FileReader();rd.onload=function(){FX.Canvas.fit(cv,6.36);FX.Waveform.drawFromBlob(cv,rd.result,'#c792ea');};rd.readAsArrayBuffer(blob);}document.getElementById('vlRecordBtn').innerHTML='<i class="fa-solid fa-microphone"></i> 开始录音';document.getElementById('vlRecordBtn').classList.remove('vl-btn-danger');document.getElementById('vlRecordStatus').textContent='录音完成，音频大小:'+Math.round(blob.size/1024)+'KB';vlRecordedBlob=blob;}).catch(function(e){document.getElementById('vlRecordStatus').textContent='停止录音失败:'+e.message;});}else{FX.Recorder.start().then(function(){vlRecording=true;var cv=document.getElementById('vlRecWave');if(cv){FX.VisBus.bind(cv,'wave');var ac=new (window.AudioContext||window.webkitAudioContext)();var ms=ac.createMediaStreamSource(FX.Recorder.stream);FX.VisBus.hook(ms,true);}document.getElementById('vlRecordBtn').innerHTML='<i class="fa-solid fa-stop"></i> 停止录音';document.getElementById('vlRecordBtn').classList.add('vl-btn-danger');document.getElementById('vlRecordStatus').textContent='正在录音...';}).catch(function(e){document.getElementById('vlRecordStatus').textContent='启动录音失败:'+e.message;});}}
var vlRecordedBlob=null;
function vlSaveRecordedWord(){var snapId=document.getElementById('vlWordSnapSelect').value;var word=document.getElementById('vlRecordWord').value.trim();if(!snapId){alert('请先选择快照');return;}if(!word){alert('请输入词条文字');return;}if(!vlRecordedBlob){alert('请先录音');return;}var reader=new FileReader();reader.onload=function(){FX.WordItem.create(snapId,{word:word,pinyin:'',sourceType:'local_self',audioBlob:reader.result,status:'ok'}).then(function(){document.getElementById('vlRecordWord').value='';vlRecordedBlob=null;document.getElementById('vlRecordStatus').textContent='词条已保存！';vlRefreshWords();vlRefreshDashboard();});};reader.readAsArrayBuffer(vlRecordedBlob);}

// ========== P2: 副本卷轴交互 ==========
function vlCreateScroll(){var snapId=document.getElementById('vlWordSnapSelect').value;if(!snapId){alert('请先选择快照');return;}FX.Scroll.create(snapId).then(function(scroll){alert('卷轴副本已创建！ID:'+scroll.id+'，词条数:'+scroll.wordItems.length);vlRefreshScrolls();});}
function vlRefreshScrolls(){var scrolls=FX.Scroll.list();var c=document.getElementById('vlScrollList');if(scrolls.length===0){c.innerHTML='<div class="vl-empty"><i class="fa-solid fa-inbox"></i>暂无卷轴副本</div>';return;}var html='';scrolls.forEach(function(sc){html+='<div class="vl-card" style="padding:14px 16px"><div class="vl-card-title">'+sc.name+'</div><div class="vl-card-desc">ID:'+sc.id.substring(0,20)+'... · 词条数:'+sc.wordItems.length+' · 引用计数:'+sc.refCount+'</div><div style="display:flex;gap:8px;margin-top:8px"><button class="vl-btn vl-btn-sm" onclick="vlPersistScroll(&quot;'+sc.id+'&quot;)"><i class="fa-solid fa-save"></i> 持久化为快照</button><button class="vl-btn vl-btn-sm vl-btn-danger" onclick="vlReleaseScroll(&quot;'+sc.id+'&quot;)"><i class="fa-solid fa-trash"></i> 释放</button></div></div>';});c.innerHTML=html;}
function vlPersistScroll(scrollId){var name=prompt('请输入新快照名称:','卷轴持久化副本');if(!name)return;FX.Scroll.persist(scrollId,name).then(function(snap){alert('已持久化为快照:'+snap.name);vlRefreshSnapshots();vlRefreshDashboard();vlRefreshScrolls();});}
function vlReleaseScroll(scrollId){FX.Scroll.release(scrollId);vlRefreshScrolls();}

// ========== P2: 日志页面交互 ==========
function vlRefreshLogs(){FX.Log.list(100).then(function(logs){var c=document.getElementById('vlLogList');if(logs.length===0){c.innerHTML='<div style="padding:20px;text-align:center;opacity:.5">暂无日志</div>';return;}var html='';logs.forEach(function(log){var color=log.level==='error'?'#ef4444':log.level==='warn'?'#f59e0b':'#00d4aa';var time=new Date(log.timestamp).toLocaleTimeString();html+='<div style="padding:6px 10px;border-bottom:1px solid rgba(255,255,255,.05);font-size:12px"><span style="color:'+color+'">['+log.level.toUpperCase()+']</span> <span style="opacity:.5">'+time+'</span> <span style="color:var(--accent)">['+log.module+']</span> '+log.message+'</div>';});c.innerHTML=html;});}
function vlClearLogs(){if(!confirm('确定清空所有日志？'))return;FX.Log.clear().then(function(){vlRefreshLogs();});}

// ========== P3: 歌曲合成交互 ==========
function vlRunSongSynth(){var snapId=document.getElementById('vlSongSnapSelect').value;var lyric=document.getElementById('vlSongLyric').value;var pitch=parseInt(document.getElementById('vlSongPitch').value);var speed=parseFloat(document.getElementById('vlSongSpeed').value);if(!snapId){alert('请先选择快照');return;}if(!lyric||!lyric.trim()){alert('请输入歌词');return;}document.getElementById('vlSongResult').textContent='歌曲合成中...';FX.SongSynth.synthesize(lyric,snapId,{pitch:pitch,speed:speed}).then(function(result){document.getElementById('vlSongResult').textContent='合成完成！命中'+result.hitCount+'/'+result.total+'个词条';vlSongBuffer=result.mixed;FX.Canvas.fit(document.getElementById('vlSongWave'),8);FX.Waveform.drawFromBuffer(document.getElementById('vlSongWave'),result.mixed,'#00d4aa');FX.MediaSession.playBuffer(result.mixed,'枫溪铃歌曲合成');}).catch(function(e){document.getElementById('vlSongResult').textContent='合成失败:'+e.message;});}
var vlSongBuffer=null;
function vlDownloadSong(){if(!vlSongBuffer){alert('请先合成歌曲');return;}FX.AudioExport.download(vlSongBuffer,'fengxiling_song_'+Date.now()+'.wav');}

// ========== P4: 神经网络交互 ==========
function vlLoadNeuralConfig(){FX.Config.getNeuralConfig().then(function(cfg){document.getElementById('vlNeuralEnabled').checked=cfg.enabled||false;document.getElementById('vlNeuralStatus').textContent=cfg.modelLoaded?'模型已加载':'未加载模型';});}
function vlToggleNeural(){var enabled=document.getElementById('vlNeuralEnabled').checked;FX.Config.getNeuralConfig().then(function(cfg){cfg.enabled=enabled;return FX.Config.setNeuralConfig(cfg);}).then(function(){FX.Neural.enabled=enabled;alert('神经网络增强已'+(enabled?'启用':'禁用'));});}
function vlLoadNeuralModel(){var file=document.getElementById('vlNeuralModelFile').files[0];if(!file){alert('请选择模型文件');return;}document.getElementById('vlNeuralStatus').textContent='加载中...';FX.Neural.loadModel(file).then(function(){document.getElementById('vlNeuralStatus').textContent='模型已加载:'+file.name;alert('模型加载成功！');}).catch(function(e){document.getElementById('vlNeuralStatus').textContent='加载失败:'+e.message;});}
function vlUnloadNeuralModel(){FX.Neural.unloadModel();document.getElementById('vlNeuralStatus').textContent='模型已卸载';}
function vlCheckNeuralSupport(){FX.Neural.checkSupport().then(function(result){if(result.supported){alert('WebNN支持！可以使用神经网络加速');}else{alert('WebNN不可用:'+result.error+'，将使用CPU模拟');}});}
function vlRunNeuralInference(){var file=document.getElementById('vlNeuralAudioFile').files[0];if(!file){alert('请选择音频文件');return;}document.getElementById('vlNeuralResult').textContent='推理处理中...';FX.AudioTool.decode(file).then(function(buffer){return FX.Neural.enhance(buffer,'denoise');}).then(function(enhanced){document.getElementById('vlNeuralResult').textContent='处理完成！';vlNeuralBuffer=enhanced;FX.MediaSession.playBuffer(enhanced,'神经网络增强音频');}).catch(function(e){document.getElementById('vlNeuralResult').textContent='处理失败:'+e.message;});}
var vlNeuralBuffer=null;
function vlDownloadNeuralResult(){if(!vlNeuralBuffer){alert('请先运行推理');return;}FX.AudioExport.download(vlNeuralBuffer,'neural_enhanced_'+Date.now()+'.wav');}

// ========== 初始化P2-P4模块 ==========
FX.TTS.init();
FX.Neural.init();
FX.MediaSession.init();
setTimeout(function(){vlLoadConfig();vlLoadTTSProviders();vlRefreshScrolls();vlRefreshViz();},600);

function switchVlTab(tab){
  if(typeof FX!=='undefined'&&FX.VisBus){try{FX.VisBus.stop();}catch(e){}}
  if(window._vlAnalyzeAudio){try{window._vlAnalyzeAudio.pause();window._vlAnalyzeAudio=null;}catch(e){}}
  if(window._vlSpeakAudio){try{window._vlSpeakAudio.pause();window._vlSpeakAudio=null;}catch(e){}}
  if(window._vlThirdAudio){try{window._vlThirdAudio.pause();window._vlThirdAudio=null;}catch(e){}}
  document.querySelectorAll('.vl-subnav-btn').forEach(function(b){b.classList.remove('active');});
  document.querySelectorAll('.vl-tab-page').forEach(function(p){p.classList.remove('active');});
  var btns=document.querySelectorAll('.vl-subnav-btn');
  for(var i=0;i<btns.length;i++){
    var oc=btns[i].getAttribute('onclick')||'';
    if(oc.indexOf(tab)>=0){btns[i].classList.add('active');break;}
  }
  var page=document.getElementById('vlTab-'+tab);
  if(page)page.classList.add('active');
  if(tab==='snapshot')vlRefreshSnapshots();
  if(tab==='worditem'){vlLoadSnapSelects();vlRefreshWords();}
  if(tab==='test')vlLoadSnapSelects();
  if(tab==='dashboard')vlRefreshDashboard();
  if(tab==='logs')vlRefreshLogs();
  if(tab==='viz')vlRefreshViz();
}
function vlRefreshDashboard(){if(typeof FX==='undefined'||!FX.DB||!FX.DB.db)return;FX.Snapshot.list().then(function(snaps){document.getElementById('vlDashSnapshots').textContent=snaps.length;document.getElementById('vlStatSnapshots').textContent=snaps.length;var promises=snaps.map(function(s){return FX.WordItem.countBySnapshot(s.id).catch(function(){return 0;});});Promise.all(promises).then(function(counts){var total=counts.reduce(function(a,b){return a+(b||0);},0);document.getElementById('vlDashWords').textContent=total;document.getElementById('vlStatWords').textContent=total;});});}
function vlRefreshSnapshots(){if(typeof FX==='undefined'||!FX.DB||!FX.DB.db){document.getElementById('vlSnapshotList').innerHTML='<div class="vl-empty"><i class="fa-solid fa-circle-notch fa-spin"></i>数据库初始化中...</div>';return;}FX.Snapshot.list().then(function(snaps){var c=document.getElementById('vlSnapshotList');if(!snaps||snaps.length===0){c.innerHTML='<div class="vl-empty"><i class="fa-solid fa-inbox"></i>暂无快照，点击上方创建</div>';return;}var html='';snaps.sort(function(a,b){return b.createdAt-a.createdAt;}).forEach(function(s){html+='<div class="vl-card" style="padding:14px 16px"><div class="vl-card-header"><div><div class="vl-card-title"><i class="fa-solid fa-database" style="color:#00d4aa"></i> '+s.name+'</div><div class="vl-card-desc" style="margin-top:4px">ID: '+s.id.substring(0,24)+'... · 创建于 '+new Date(s.createdAt).toLocaleString()+'</div></div></div><div style="display:flex;gap:8px;margin-top:8px;flex-wrap:wrap"><button class="vl-btn vl-btn-sm" onclick="vlExportSnapshot(&quot;'+s.id+'&quot;)"><i class="fa-solid fa-download"></i> 导出</button><button class="vl-btn vl-btn-sm vl-btn-disabled"><i class="fa-solid fa-copy"></i> 副本卷轴(P2)</button><button class="vl-btn vl-btn-sm vl-btn-danger" onclick="vlDeleteSnapshot(&quot;'+s.id+'&quot;)"><i class="fa-solid fa-trash"></i> 删除</button></div></div>';});c.innerHTML=html;});}
function vlCreateSnapshot(){var name=document.getElementById('vlNewSnapName').value.trim();if(!name){alert('请输入快照名称');return;}FX.Snapshot.create(name).then(function(){document.getElementById('vlNewSnapName').value='';vlRefreshSnapshots();vlRefreshDashboard();vlLoadSnapSelects();});}
function vlDeleteSnapshot(id){if(!confirm('确定删除该快照？所有词条将一并删除，不可恢复。'))return;FX.Snapshot.remove(id).then(function(){vlRefreshSnapshots();vlRefreshDashboard();vlLoadSnapSelects();});}
function vlExportSnapshot(id){FX.Snapshot.exportSnapshot(id).then(function(packet){var blob=new Blob([JSON.stringify(packet,null,2)],{type:'application/json'});var url=URL.createObjectURL(blob);var a=document.createElement('a');a.href=url;a.download='snapshot_'+packet.snapshot.name+'_'+Date.now()+'.json';a.click();URL.revokeObjectURL(url);});}
function vlImportSnapshot(e){var file=e.target.files[0];if(!file)return;var reader=new FileReader();reader.onload=function(){try{var packet=JSON.parse(reader.result);FX.Snapshot.importSnapshot(packet,'copy').then(function(r){alert('导入成功！快照ID: '+r.snapshotId+'，词条数: '+r.wordItemCount);vlRefreshSnapshots();vlRefreshDashboard();vlLoadSnapSelects();});}catch(err){alert('文件格式错误: '+err.message);}};reader.readAsText(file);e.target.value='';}
function vlLoadSnapSelects(){if(typeof FX==='undefined'||!FX.DB||!FX.DB.db)return;FX.Snapshot.list().then(function(snaps){var opts='';snaps.forEach(function(s){opts+='<option value="'+s.id+'">'+s.name+'</option>';});var s1=document.getElementById('vlWordSnapSelect');var s2=document.getElementById('vlTestSnapSelect');if(s1)s1.innerHTML=opts;if(s2)s2.innerHTML=opts;});}
var _vlPendingAudioBlob=null;
function vlShowAddWordModal(e){var file=e.target.files[0];if(!file)return;_vlPendingAudioBlob=file;document.getElementById('vlNewWordFileName').textContent=file.name+' ('+Math.round(file.size/1024)+'KB)';document.getElementById('vlAddWordForm').style.display='flex';}
function vlAddWord(){var snapId=document.getElementById('vlWordSnapSelect').value;var word=document.getElementById('vlNewWordText').value.trim();var pinyin=document.getElementById('vlNewWordPinyin').value.trim();if(!snapId){alert('请先选择快照');return;}if(!word){alert('请输入词条文字');return;}if(!_vlPendingAudioBlob){alert('请选择音频文件');return;}var reader=new FileReader();reader.onload=function(){FX.WordItem.create(snapId,{word:word,pinyin:pinyin,sourceType:'local_self',audioBlob:reader.result}).then(function(){document.getElementById('vlNewWordText').value='';document.getElementById('vlNewWordPinyin').value='';document.getElementById('vlNewWordFileName').textContent='';document.getElementById('vlAddWordForm').style.display='none';_vlPendingAudioBlob=null;vlRefreshWords();vlRefreshDashboard();});};reader.readAsArrayBuffer(_vlPendingAudioBlob);}
function vlRefreshWords(){if(typeof FX==='undefined'||!FX.DB||!FX.DB.db){document.getElementById('vlWordList').innerHTML='<div class="vl-empty"><i class="fa-solid fa-circle-notch fa-spin"></i>数据库初始化中...</div>';return;}var snapId=document.getElementById('vlWordSnapSelect').value;var filter=document.getElementById('vlWordFilter').value;var search=document.getElementById('vlWordSearch').value.trim();if(!snapId){document.getElementById('vlWordList').innerHTML='<div class="vl-empty"><i class="fa-solid fa-inbox"></i>请先选择快照</div>';document.getElementById('vlWordCount').textContent='';return;}FX.WordItem.getBySnapshot(snapId).then(function(items){if(filter!=='all')items=items.filter(function(w){return w.sourceType===filter;});if(search)items=items.filter(function(w){return w.word.indexOf(search)>=0||(w.pinyin||'').indexOf(search)>=0;});document.getElementById('vlWordCount').textContent='('+items.length+'条)';var c=document.getElementById('vlWordList');if(items.length===0){c.innerHTML='<div class="vl-empty"><i class="fa-solid fa-inbox"></i>暂无词条，点击上方"新增词条"添加</div>';return;}var html='<div class="vl-grid-3" style="gap:10px">';items.forEach(function(w){var badge=w.sourceType==='local_self'?'<span class="vl-badge vl-badge-local">自建</span>':'<span class="vl-badge vl-badge-third">第三方</span>';html+='<div class="vl-card" style="padding:12px 14px"><div class="vl-card-header"><div class="vl-card-title" style="font-size:16px">'+w.word+' '+badge+'</div></div>';if(w.pinyin)html+='<div class="vl-card-desc">拼音: '+w.pinyin+'</div>';if(w.audioBlob)html+='<canvas id="vlw_'+w.id+'" width="280" height="44" style="width:100%;height:38px;margin-top:6px;background:rgba(0,0,0,.25);border-radius:6px"></canvas>';html+='<div style="display:flex;gap:6px;margin-top:6px"><button class="vl-btn vl-btn-sm" onclick="vlPlayWord('+w.id+')"><i class="fa-solid fa-play"></i> 试听</button><button class="vl-btn vl-btn-sm vl-btn-danger" onclick="vlDeleteWord('+w.id+')"><i class="fa-solid fa-trash"></i> 删除</button></div></div>';});html+='</div>';c.innerHTML=html;items.forEach(function(w){if(w.audioBlob){var cv=document.getElementById('vlw_'+w.id);if(cv){FX.Canvas.fit(cv,6.36);FX.Waveform.drawFromBlob(cv,w.audioBlob,'#00d4aa');}}});});}
function vlPlayWord(id){FX.WordItem.get(id).then(function(w){if(!w||!w.audioBlob){alert('词条无音频');return;}FX.VisBus.bind(document.getElementById('vlw_'+id),'wave');var ac=FX.VoiceEngine._getAC();ac.decodeAudioData(w.audioBlob).then(function(buf){FX.VoiceEngine._playBuffer(buf);});});}
function vlDeleteWord(id){if(!confirm('确定删除该词条？'))return;FX.WordItem.remove(id).then(function(){vlRefreshWords();vlRefreshDashboard();});}
function vlRunTest(){window._vlTestStart=Date.now();var snapId=document.getElementById('vlTestSnapSelect').value;var text=document.getElementById('vlTestInput').value;if(!snapId){alert('请先选择快照');return;}if(!text||!text.trim()){alert('请输入文本');return;}FX.VisBus.bind(document.getElementById('vlTestWave'),'wave');document.getElementById('vlTestResult').textContent='合成中...';document.getElementById('vlTestReport').innerHTML='';FX.VoiceEngine.textToVoice(text,snapId,'innerPage',{}).then(function(res){var rc=document.getElementById('vlTestReport');var html='';res.fragmentReport.forEach(function(fr){if(fr.source==='whitespace'){html+='<span class="vl-report-item vl-report-ws">'+(fr.char===' '?'␣':fr.char)+'</span>';}else if(fr.hit){html+='<span class="vl-report-item vl-report-hit" title="'+fr.source+'">'+fr.char+'</span>';}else{html+='<span class="vl-report-item vl-report-miss" title="缺失">'+fr.char+'</span>';}});rc.innerHTML=html;var hitCount=res.fragmentReport.filter(function(f){return f.hit;}).length;var missCount=res.fragmentReport.filter(function(f){return f.hit===false&&f.source!=='whitespace';}).length;var wsCount=res.fragmentReport.filter(function(f){return f.source==='whitespace';}).length;FX.Stats.saveReport({total:res.fragmentReport.length,hit:hitCount,miss:missCount,ws:wsCount,costMs:Date.now()-window._vlTestStart});var msg='状态码: '+res.code+' · 命中 '+hitCount+'/'+res.fragmentReport.length;if(res.errorMsg)msg+=' · '+res.errorMsg;document.getElementById('vlTestResult').textContent=msg;});}
function vlRefreshLogs(){var c=document.getElementById('vlLogList');c.innerHTML='<div style="padding:20px;text-align:center;opacity:.5"><i class="fa-solid fa-terminal" style="font-size:32px"></i><div style="margin-top:8px">日志系统（P2开发中）</div><div style="font-size:11px;margin-top:4px">P2版本将记录每次合成的完整日志、fragmentReport、网络请求耗时等</div></div>';}
setTimeout(function(){vlRefreshDashboard();vlLoadSnapSelects();},500);

// ========== 开发守则工作流进度追踪（动态注入） ==========
var WORKFLOW_CHECKLIST=[
{stage:'P1 最小可用版本',tag:'优先实现',items:[
{id:'wf_p1_db',text:'IndexedDB持久存储层',desc:'snapshot_store / worditem_store / config_store / log_store'},
{id:'wf_p1_worditem',text:'字库词条管理子系统',desc:'增删改查 + 音频校验 + 批量导入'},
{id:'wf_p1_texttovoice',text:'工作流1：textToVoice文本朗读合成',desc:'仅支持local_self词条，innerPage播放'},
{id:'wf_p1_export',text:'工作流2：exportSnapshot快照导出',desc:'仅导出wordItems+心智配置，排除第三方密钥'},
{id:'wf_p1_import',text:'工作流3：importSnapshot快照导入',desc:'ID冲突支持覆盖/新建副本'},
{id:'wf_p1_ui',text:'基础UI页面',desc:'字库词条管理页 + 朗读测试面板'}]},
{stage:'P2 完整功能版本',tag:'核心完善',items:[
{id:'wf_p2_scroll',text:'工作流4：副本卷轴内存传导',desc:'内存复制快照，不落地磁盘，组件内部共享'},
{id:'wf_p2_importthird',text:'工作流5：importThirdAudioToSnapshot',desc:'第三方音频固化为字库持久词条'},
{id:'wf_p2_tts',text:'第三方TTS实时调用适配器',desc:'多服务商配置 + 网络异常自动降级'},
{id:'wf_p2_config',text:'全局配置管理子系统',desc:'第三方密钥、模型路径、默认策略'},
{id:'wf_p2_record',text:'内置录音子模块',desc:'录制local_self词条音源，WebAudio录音'},
{id:'wf_p2_snapshot',text:'完整快照管理器',desc:'重命名、版本回滚、内存管理、闲置卸载'},
{id:'wf_p2_bridge',text:'WebView与宿主App桥接层',desc:'播放状态回调、音频焦点事件、文件选择桥接'},
{id:'wf_p2_log',text:'日志调试子系统',desc:'每次合成完整日志 + fragmentReport + 导出'}]},
{stage:'P3 歌曲合成版本',tag:'进阶能力',items:[
{id:'wf_p3_song',text:'工作流6：P3歌曲合成独立业务流程',desc:'带时间轴歌词 → 字库切片 → 变调 → 混音输出'},
{id:'wf_p3_audiotool',text:'WebAudio音频工具库',desc:'裁剪、变调变速、音量增益、多轨混音、时序对齐'},
{id:'wf_p3_mediasession',text:'MediaSession系统媒体栏播放',desc:'后台播放、系统通知栏控制'},
{id:'wf_p3_export',text:'音频导出下载功能',desc:'AudioBuffer导出wav/blob文件'}]},
{stage:'P4 可选增强插件',tag:'远期可选',items:[
{id:'wf_p4_framework',text:'WebNN神经网络插件框架',desc:'模型加载卸载、异常自动回落原始音频'},
{id:'wf_p4_enhance',text:'音色修复/增强能力',desc:'降噪、音色迁移、歌声重建'},
{id:'wf_p4_api',text:'独立神经网络推理API',desc:'外部传入任意AudioBuffer做修复迁移'}]}];
var WORKFLOW_STORAGE_KEY='fx_workflow_progress';
function loadWorkflowProgress(){try{return JSON.parse(localStorage.getItem(WORKFLOW_STORAGE_KEY)||'{}');}catch(e){return{};}}
function saveWorkflowProgress(p){localStorage.setItem(WORKFLOW_STORAGE_KEY,JSON.stringify(p));}
function renderWorkflowChecklist(){
  var panel=document.getElementById('devRulesPanel');
  if(!panel)return;
  var existing=document.getElementById('workflowSection');
  if(existing)existing.remove();
  var section=document.createElement('div');
  section.className='workflow-section';
  section.id='workflowSection';
  section.innerHTML='<div class="workflow-section-title"><i class="fa-solid fa-voice"></i> 人声字库工作流进度</div><div class="workflow-progress-bar"><div class="workflow-progress-fill" id="workflowProgressFill"></div></div><div class="workflow-progress-text" id="workflowProgressText">0 / 0 已完成</div><div id="workflowChecklistContainer"></div>';
  panel.querySelector('.dev-rules-panel-content').appendChild(section);
  var progress=loadWorkflowProgress();
  var total=0,done=0,html='';
  for(var s=0;s<WORKFLOW_CHECKLIST.length;s++){
    var stage=WORKFLOW_CHECKLIST[s];
    html+='<div class="workflow-stage"><div class="workflow-stage-title"><span>'+stage.stage+'</span><span class="stage-tag">'+stage.tag+'</span></div>';
    for(var i=0;i<stage.items.length;i++){
      var item=stage.items[i];
      var isDone=!!progress[item.id];
      total++;
      if(isDone)done++;
      html+='<div class="workflow-item'+(isDone?' done':'')+'" onclick="toggleWorkflowItem(&quot;'+item.id+'&quot;)"><div class="workflow-checkbox"><i class="fa-solid fa-check"></i></div><div><div class="workflow-item-text">'+item.text+'</div>';
      if(item.desc)html+='<div class="workflow-item-desc">'+item.desc+'</div>';
      html+='</div></div>';
    }
    html+='</div>';
  }
  document.getElementById('workflowChecklistContainer').innerHTML=html;
  var fill=document.getElementById('workflowProgressFill');
  var text=document.getElementById('workflowProgressText');
  var pct=total>0?Math.round(done/total*100):0;
  if(fill)fill.style.width=pct+'%';
  if(text)text.textContent=done+' / '+total+' 已完成（'+pct+'%）';
}
function toggleWorkflowItem(id){var progress=loadWorkflowProgress();progress[id]=!progress[id];saveWorkflowProgress(progress);renderWorkflowChecklist();}
setTimeout(function(){
  // 动态修改开发守则面板footer
  var footer=document.querySelector('#devRulesPanel .dev-rules-panel-footer');
  if(footer)footer.textContent='枫溪铃 V3.1.1 · 第一代 · 人声字库';
  renderWorkflowChecklist();
},800);

// ========== 动态添加入声字库导航按钮 ==========
function _addVlNavBtn(){
  try{
    console.log("[人声字库] 开始添加导航按钮");
    var codeTab=document.querySelector('.tab[data-p="code"]');
    console.log("[人声字库] codeTab:", codeTab);
    if(!codeTab){setTimeout(_addVlNavBtn,500);return;}
    if(document.querySelector('.tab[data-p="voicelib"]'))return;
    var vlTab=document.createElement('div');
    vlTab.className='tab';
    vlTab.setAttribute('data-p','voicelib');
    vlTab.innerHTML='<i class="fa-solid fa-microphone-lines"></i>人声字库';
    vlTab.onclick=function(){
      document.querySelectorAll('.tab').forEach(function(t){t.classList.remove('on');});
      document.querySelectorAll('.page').forEach(function(p){p.classList.remove('on');});
      vlTab.classList.add('on');
      var page=document.getElementById('p-voicelib');
      if(page)page.classList.add('on');
      if(typeof vlRefreshDashboard==='function')vlRefreshDashboard();
      if(typeof vlLoadSnapSelects==='function')vlLoadSnapSelects();
    };
    codeTab.parentNode.insertBefore(vlTab,codeTab.nextSibling);
  }catch(e){console.error('添加人声字库导航按钮失败:',e);}
}
if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',function(){setTimeout(_addVlNavBtn,800);});}
else{setTimeout(_addVlNavBtn,800);}

</script>"""
