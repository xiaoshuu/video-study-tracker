// --- 配置区 ---
const SERVER_URL = 'http://127.0.0.1:8899/api/heartbeat';
const NOTE_URL = 'http://127.0.0.1:8899/api/add_note';
let isStudying = false;
let lastLogTime = 0;
let metaCache = null;
let isOffline = false;
// 🌟 新增：全局启用状态
let isGlobalEnabled = true;

// ==========================================
// UI 部分
// ==========================================

// 1. 注入 CSS 样式 (保持不变)
const style = document.createElement('style');
style.textContent = `
    /* 🌟 新增：最外层容器，用于全局控制显隐 */
    #study-extension-root {
        z-index: 2147483647; /* 确保最高层级 */
        position: relative;
    }

    /* 主悬浮窗容器 */
    #my-study-overlay {
        position: fixed;
        top: 100px; right: 30px;
        width: 240px;
        background: white; border-radius: 12px;
        box-shadow: 0 8px 30px rgba(0,0,0,0.25);
        z-index: 2147483647; font-family: sans-serif; color: #333;
        display: flex; flex-direction: column; overflow: hidden;
        transition: all 0.3s ease, top 0s, left 0s; 
    }
    
    /* 顶部标题栏 (作为拖动手柄) */
    .overlay-header {
        background: #f8f9fa; padding: 12px 15px;
        display: flex; justify-content: space-between; align-items: center;
        border-bottom: 1px solid #eee;
        cursor: move; user-select: none;
    }
    
    /* 关闭按钮 */
    #overlay-close-btn {
        cursor: pointer; font-size: 24px; color: #aaa; line-height: 1;
        padding: 0 5px; transition: color 0.2s;
    }
    #overlay-close-btn:hover { color: #e17055; }

    /* 内容主体区域 */
    .overlay-body { padding: 15px; }

    /* 状态点样式 */
    .status-dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 8px; transition: all 0.3s ease; }
    .dot-on { background: #2ecc71; box-shadow: 0 0 5px #2ecc71; }
    .dot-off { background: #bdc3c7; }
    .dot-offline { background: #f1c40f; box-shadow: 0 0 5px #f1c40f; }

    /* 按钮和杂项布局 */
    .today-stat { 
        font-size: 12px; color: #666; margin-bottom: 12px; 
        display: flex; justify-content: center;
        align-items: center; position: relative;
    }
    .btn-main { width: 100%; padding: 10px; border: none; border-radius: 8px; font-weight: bold; cursor: pointer; transition: all 0.2s; font-size: 14px;}
    .btn-start { background: #6c5ce7; color: white; } .btn-start:hover { background: #5f27cd; }
    .btn-stop { background: #e17055; color: white; } .btn-stop:hover { background: #d63031; }

    /* 最小化后的悬浮球 */
    #study-minimized-ball {
        position: fixed; bottom: 100px; right: 30px;
        width: 50px; height: 50px; background: #6c5ce7;
        border-radius: 50%; box-shadow: 0 4px 15px rgba(0,0,0,0.3);
        display: none; justify-content: center; align-items: center;
        cursor: pointer; z-index: 2147483646; color: white; font-size: 26px;
        transition: transform 0.2s, background 0.2s; user-select: none;
    }
    #study-minimized-ball:hover { transform: scale(1.1); background: #5f27cd; }
    
    /* 功能类 */
    .overlay-hidden { display: none !important; visibility: hidden; pointer-events: none; }
    .ball-visible { display: flex !important; }
`;
document.head.appendChild(style);

// 2. 定义 HTML 结构 (🌟 改动：包裹在最外层容器中)
const overlayHTML = `
<div id="study-extension-root">
    <div id="study-minimized-ball" title="点击展开面板">💡</div>

    <div id="my-study-overlay">
        <div class="overlay-header" id="drag-handle">
            <div style="font-size:14px; font-weight:bold; display:flex; align-items:center;">
                <span id="status-dot" class="status-dot dot-off"></span>
                <span id="status-text">😴 休息中</span>
            </div>
            <span id="overlay-close-btn" title="最小化">×</span>
        </div>

        <div class="overlay-body">
            <div class="today-stat">
                <span id="sync-status" style="font-size:10px; color:#f1c40f; display:none; position: absolute; left: 0;"></span>
                <div id="today-time-box">今日: <span id="today-time" style="font-weight:bold; color:#6c5ce7;">0.0</span> 分</div>
            </div>

            <button id="study-toggle-btn" class="btn-main btn-start">开始记录</button>
            
            <div id="note-section" style="margin-top:15px; border-top:1px solid #eee; padding-top:12px; display:none;">
                <input type="text" id="note-input" placeholder="输入笔记 (回车发送)..." style="width:100%; padding:8px; border:1px solid #ddd; border-radius:6px; margin-bottom:8px; box-sizing:border-box; outline:none;">
                <button id="note-send-btn" style="width:100%; background:#2ecc71; color:white; border:none; padding:8px; border-radius:6px; cursor:pointer; font-weight:bold;">📌 保存笔记</button>
                <div id="note-feedback" style="font-size:12px; text-align:center; height:16px; margin-top:6px; font-weight:bold;"></div>
            </div>
        </div>
    </div>
</div>
`;
const divContainer = document.createElement('div');
divContainer.innerHTML = overlayHTML;
document.body.appendChild(divContainer);

// --- 获取 DOM 元素引用 ---
// 🌟 新增：获取根容器
const rootContainer = document.getElementById('study-extension-root');

const mainOverlay = document.getElementById('my-study-overlay');
const miniBall = document.getElementById('study-minimized-ball');
const dragHandle = document.getElementById('drag-handle');
const closeBtn = document.getElementById('overlay-close-btn');
const btn = document.getElementById('study-toggle-btn');
const statusText = document.getElementById('status-text');
const dot = document.getElementById('status-dot');
const todayTimeSpan = document.getElementById('today-time');
const noteSection = document.getElementById('note-section');
const noteInput = document.getElementById('note-input');
const noteBtn = document.getElementById('note-send-btn');
const noteFeedback = document.getElementById('note-feedback');
const syncStatus = document.getElementById('sync-status');

// ==========================================
// 🌟 核心：全局开关控制逻辑
// ==========================================

// 1. 初始化时检查全局状态
chrome.storage.local.get(['extensionEnabled'], (result) => {
    // 默认为 true
    isGlobalEnabled = result.extensionEnabled !== undefined ? result.extensionEnabled : true;
    updateRootVisibility();
});

// 2. 监听来自 popup 的状态变更消息
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === "GLOBAL_STATE_CHANGE") {
        isGlobalEnabled = request.enabled;
        updateRootVisibility();
        
        // 如果全局禁用了，强制停止学习状态
        if (!isGlobalEnabled && isStudying) {
            btn.click(); // 触发停止逻辑
        }
    }
    // 移除了旧的 toggle_study_state 监听器，因为它现在由 popup 里的逻辑替代了
});

// 3. 更新根容器可见性的辅助函数
function updateRootVisibility() {
    if (isGlobalEnabled) {
        rootContainer.style.display = "block";
    } else {
        rootContainer.style.display = "none";
    }
}


// ==========================================
// 以下是原有的 UI 和业务逻辑 (基本不变)
// ==========================================

// 拖拽逻辑
let isDragging = false;
let dragOffsetX, dragOffsetY;
dragHandle.addEventListener('mousedown', (e) => {
    if (e.target === closeBtn) return;
    isDragging = true;
    const rect = mainOverlay.getBoundingClientRect();
    dragOffsetX = e.clientX - rect.left; dragOffsetY = e.clientY - rect.top;
    mainOverlay.style.transition = 'none';
});
document.addEventListener('mousemove', (e) => {
    if (!isDragging) return; e.preventDefault();
    mainOverlay.style.left = `${e.clientX - dragOffsetX}px`; mainOverlay.style.top = `${e.clientY - dragOffsetY}px`;
    mainOverlay.style.right = 'auto'; mainOverlay.style.bottom = 'auto';
});
document.addEventListener('mouseup', () => {
    if (isDragging) { isDragging = false; mainOverlay.style.transition = 'all 0.3s ease, top 0s, left 0s'; }
});

// 最小化/展开逻辑
function setOverlayState(isMinimized) {
    if (isMinimized) { mainOverlay.classList.add('overlay-hidden'); miniBall.classList.add('ball-visible'); }
    else { mainOverlay.classList.remove('overlay-hidden'); miniBall.classList.remove('ball-visible'); }
}
closeBtn.addEventListener('click', (e) => { e.stopPropagation(); setOverlayState(true); });
miniBall.addEventListener('click', () => setOverlayState(false));

// 业务逻辑初始化
chrome.storage.local.get(['isStudyMode'], (res) => { if (res.isStudyMode) toggleUI(true); });

btn.addEventListener('click', () => {
    const newState = !isStudying;
    chrome.storage.local.set({ isStudyMode: newState });
    toggleUI(newState);
});

function toggleUI(on) {
    isStudying = on;
    if (on) {
        btn.innerText = "停止记录"; btn.className = "btn-main btn-stop"; noteSection.style.display = 'block';
    } else {
        btn.innerText = "开始学习"; btn.className = "btn-main btn-start"; noteSection.style.display = 'none';
    }
    updateOfflineStatus();
}

function updateOfflineStatus() {
    if (!isStudying) { statusText.innerText = "😴 休息中"; dot.className = "status-dot dot-off"; syncStatus.style.display = "none"; return; }
    if (isOffline) {
        statusText.innerText = "💾 缓存模式"; dot.className = "status-dot dot-offline";
        chrome.storage.local.get(['offlineQueue'], (res) => {
            const count = res.offlineQueue ? res.offlineQueue.length : 0;
            syncStatus.style.display = "block"; syncStatus.innerText = `待同步: ${count}`;
        });
    } else {
        statusText.innerText = "📝 在线记录"; dot.className = "status-dot dot-on"; syncStatus.style.display = "none";
    }
}

// 笔记逻辑
noteInput.addEventListener('keypress', (e) => { if(e.key === 'Enter') noteBtn.click(); });
noteBtn.addEventListener('click', async () => {
    if(isOffline) { showFeedback("⚠️ 离线模式暂不支持笔记", "#f1c40f"); return; }
    const content = noteInput.value.trim(); if (!content) return;
    const video = document.querySelector('video'); if (!video) { showFeedback("❌ 未找到视频", "red"); return; }
    noteBtn.disabled = true; noteBtn.innerText = "正在保存...";
    let info = await getFullVideoInfo(video);
    if (!info) { showFeedback("❌ 无法获取信息", "red"); noteBtn.disabled = false; noteBtn.innerText = "📌 保存笔记"; return; }
    try {
        const r = await fetch(NOTE_URL, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ series_id: info.series_id, p_index: info.p_index, timestamp: video.currentTime, content: content }) });
        const d = await r.json(); if (d.status === 'ok') { noteInput.value = ''; showFeedback("✅ 笔记已保存", "#2ecc71"); } else throw new Error();
    } catch(e) { showFeedback("❌ 保存失败", "red"); } finally { noteBtn.disabled = false; noteBtn.innerText = "📌 保存笔记"; }
});
function showFeedback(text, color) { noteFeedback.innerText = text; noteFeedback.style.color = color; setTimeout(() => { noteFeedback.innerText = ""; }, 3000); }

// --- 核心抓取与数据发送逻辑 ---
async function getFullVideoInfo(videoEl) { const url = window.location.href; const domain = window.location.hostname; let data = { series_id: url, main_title: cleanTitle(document.title), p_index: 1, p_title: "单集", full_list: [] }; if (domain.includes('bilibili')) { const bvMatch = url.match(/(BV\w+)/); if (bvMatch) { data.main_title = document.title.replace("_bilibili", ""); const apiData = await fetchBilibiliMetadata(bvMatch[1]); if (apiData) { data.series_id = apiData.series_id; data.main_title = apiData.main_title; data.p_index = apiData.p_index; data.p_title = apiData.p_title; data.full_list = apiData.full_list; } } } else if (domain.includes('youtube')) { if (!window.location.pathname.includes('/watch')) return null; const urlParams = new URLSearchParams(window.location.search); const videoId = urlParams.get('v'); const listId = urlParams.get('list'); const indexParam = urlParams.get('index'); const h1 = document.querySelector('ytd-watch-metadata #title h1 yt-formatted-string') || document.querySelector('h1.ytd-video-primary-info-renderer'); let rawTitle = h1 ? h1.innerText : document.title; const currentTitle = cleanTitle(rawTitle); if (listId) { data.series_id = "YT_PL_" + listId; const playlistHeader = document.querySelector('ytd-playlist-panel-renderer .title.style-scope.ytd-playlist-panel-renderer') || document.querySelector('ytd-playlist-panel-renderer #header-description h3 a'); if (playlistHeader) { data.main_title = playlistHeader.innerText.trim(); } else { data.main_title = "YouTube 合集 (" + listId + ")"; } data.p_index = indexParam ? parseInt(indexParam) : 1; data.p_title = currentTitle; const items = document.querySelectorAll('ytd-playlist-panel-video-renderer'); if (items && items.length > 0) { data.full_list = Array.from(items).map((item, idx) => { const titleSpan = item.querySelector('#video-title'); const linkAnchor = item.querySelector('a#wc-endpoint'); let vid = ""; try { if (linkAnchor.href.includes('v=')) vid = linkAnchor.href.split('v=')[1].split('&')[0]; } catch(e){} let pName = titleSpan ? titleSpan.innerText.replace(/\s+/g, ' ').trim() : `第${idx+1}集`; return { p_index: idx + 1, p_title: pName, bvid: vid }; }); } } else { data.series_id = "YT_" + videoId; data.main_title = currentTitle; data.p_title = "正片"; data.full_list = [{ p_index: 1, p_title: currentTitle, bvid: videoId }]; } } return data; }
function cleanTitle(title) { if (!title) return "未知视频"; return title.replace(/\s-\sYouTube$/, "").replace(/\s-\sYouTube Music$/, "").trim(); }
async function fetchBilibiliMetadata(bvid) { if (metaCache && metaCache.bvid === bvid && metaCache.data.full_list.length > 0) return metaCache.data; try { const res = await fetch(`https://api.bilibili.com/x/web-interface/view?bvid=${bvid}`); const json = await res.json(); if (json.code === 0) { const d = json.data; let result = { series_id: bvid, main_title: d.title, p_index: 1, p_title: "正片", full_list: [] }; if (d.ugc_season) { result.series_id = "SEASON_" + d.ugc_season.id; result.main_title = d.ugc_season.title; let globalIdx = 1; for (let sec of d.ugc_season.sections || []) { for (let ep of sec.episodes || []) { result.full_list.push({ p_index: globalIdx, p_title: ep.title, cid: ep.cid, bvid: ep.bvid }); if (ep.bvid === bvid) { result.p_index = globalIdx; result.p_title = ep.title; } globalIdx++; } } } else if (d.pages && d.pages.length > 1) { result.series_id = bvid; result.main_title = d.title; result.full_list = d.pages.map(p => ({ p_index: p.page, p_title: p.part, cid: p.cid })); const pMatch = window.location.href.match(/[?&]p=(\d+)/); const currentP = pMatch ? parseInt(pMatch[1]) : 1; result.p_index = currentP; if (d.pages[currentP - 1]) result.p_title = d.pages[currentP - 1].part; } else { result.full_list = [{ p_index: 1, p_title: d.title }]; } metaCache = { bvid: bvid, data: result }; return result; } } catch (e) {} return null; }
async function saveData(data) { if (!data || !isGlobalEnabled) return; try { const response = await fetch(SERVER_URL, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data) }); const respData = await response.json(); if (respData.today_seconds) todayTimeSpan.innerText = (respData.today_seconds/60).toFixed(1); if (isOffline) { isOffline = false; updateOfflineStatus(); syncOfflineData(); } } catch (e) { isOffline = true; chrome.storage.local.get(['offlineQueue'], (res) => { let queue = res.offlineQueue || []; queue.push(data); if (queue.length > 2000) queue.shift(); chrome.storage.local.set({ offlineQueue: queue }, () => { updateOfflineStatus(); }); }); } }
function syncOfflineData() { chrome.storage.local.get(['offlineQueue'], async (res) => { let queue = res.offlineQueue || []; if (queue.length === 0) return; chrome.storage.local.set({ offlineQueue: [] }); for (let item of queue) { try { await fetch(SERVER_URL, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(item) }); } catch (e) {} } }); }
document.addEventListener('timeupdate', (event) => { if (!isStudying || event.target.tagName !== 'VIDEO') return; const now = Date.now(); if (now - lastLogTime > 5000) { lastLogTime = now; handleHeartbeat(event.target); } }, true);
async function handleHeartbeat(videoEl) { const info = await getFullVideoInfo(videoEl); if (!info) return; const data = { ...info, url: window.location.href, progress: videoEl.currentTime, duration: videoEl.duration || 1, platform: window.location.hostname }; saveData(data); }