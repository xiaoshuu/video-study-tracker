// --- 配置区 ---
const SERVER_URL = 'http://127.0.0.1:8899/api/heartbeat';
const NOTE_URL = 'http://127.0.0.1:8899/api/add_note';
let isStudying = false;
let lastLogTime = 0;
let metaCache = null;
let isOffline = false;

// --- UI 部分 (保持不变) ---
const overlayHTML = `
<div id="my-study-overlay">
    <div style="font-size:14px; font-weight:bold; margin-bottom:5px; display:flex; align-items:center;">
        <span id="status-dot" class="status-dot dot-off"></span>
        <span id="status-text">😴 休息中</span>
    </div>
    <div class="today-stat">
        <span id="sync-status" style="font-size:10px; color:#999; display:none;"></span>
        <div id="today-time-box">今日: <span id="today-time" style="font-weight:bold; color:#3498db;">--</span> 分</div>
    </div>
    <button id="study-toggle-btn" class="btn-start">开始记录</button>
    <div id="note-section" style="margin-top:10px; border-top:1px solid #eee; padding-top:8px; display:none;">
        <input type="text" id="note-input" placeholder="笔记..." style="width:100%; padding:5px; border:1px solid #ddd; border-radius:4px; margin-bottom:5px;">
        <button id="note-send-btn" style="width:100%; background:#2ecc71; color:white; border:none; padding:5px; border-radius:4px; cursor:pointer;">📌 记笔记</button>
        <div id="note-feedback" style="font-size:10px; text-align:center; height:14px;"></div>
    </div>
</div>
`;
const div = document.createElement('div');
div.innerHTML = overlayHTML;
document.body.appendChild(div);

const btn = document.getElementById('study-toggle-btn');
const statusText = document.getElementById('status-text');
const dot = document.getElementById('status-dot');
const todayTimeSpan = document.getElementById('today-time');
const noteSection = document.getElementById('note-section');
const noteInput = document.getElementById('note-input');
const noteBtn = document.getElementById('note-send-btn');
const noteFeedback = document.getElementById('note-feedback');
const syncStatus = document.getElementById('sync-status');

chrome.storage.local.get(['isStudyMode'], (res) => { if (res.isStudyMode) toggleUI(true); });
btn.addEventListener('click', () => {
    const newState = !isStudying;
    chrome.storage.local.set({ isStudyMode: newState });
    toggleUI(newState);
});

// 笔记逻辑
noteBtn.addEventListener('click', async () => {
    if(isOffline) { noteFeedback.innerText = "⚠️ 离线不可用"; return; }
    const content = noteInput.value.trim();
    if (!content) return;
    const video = document.querySelector('video');
    if (!video) return;
    let info = await getFullVideoInfo(video);
    fetch(NOTE_URL, {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ series_id: info.series_id, p_index: info.p_index, timestamp: video.currentTime, content: content })
    }).then(r => r.json()).then(d => {
        if (d.status === 'ok') { noteInput.value = ''; noteFeedback.innerText = "✅ 已保存"; setTimeout(() => { noteFeedback.innerText = ""; }, 2000); }
    });
});

function toggleUI(on) {
    isStudying = on;
    if (on) {
        btn.innerText = "停止记录"; btn.className = "btn-stop";
        statusText.innerText = "📝 正在记录"; dot.className = "status-dot dot-on";
        noteSection.style.display = 'block';
    } else {
        btn.innerText = "开始学习"; btn.className = "btn-start";
        statusText.innerText = "😴 休息中"; dot.className = "status-dot dot-off";
        noteSection.style.display = 'none';
    }
    updateOfflineStatus();
}

function updateOfflineStatus() {
    if (!isStudying) return;
    if (isOffline) {
        statusText.innerText = "💾 缓存模式";
        dot.style.backgroundColor = "#f1c40f"; dot.style.boxShadow = "0 0 5px #f1c40f";
        syncStatus.style.display = "block";
        chrome.storage.local.get(['offlineQueue'], (res) => { syncStatus.innerText = `待同步: ${res.offlineQueue ? res.offlineQueue.length : 0}`; });
    } else {
        statusText.innerText = "📝 在线记录";
        dot.style.backgroundColor = "#2ecc71"; dot.style.boxShadow = "0 0 5px #2ecc71";
        syncStatus.style.display = "none";
    }
}

// --- 🌟 核心：全平台信息抓取 ---
async function getFullVideoInfo(videoEl) {
    const url = window.location.href;
    const domain = window.location.hostname;

    // 默认基础信息
    let data = {
        series_id: url,
        main_title: cleanTitle(document.title), // 使用清洗函数
        p_index: 1,
        p_title: "单集",
        full_list: []
    };

    // --- Bilibili 逻辑 ---
    if (domain.includes('bilibili')) {
        const bvMatch = url.match(/(BV\w+)/);
        if (bvMatch) {
            data.main_title = document.title.replace("_bilibili", "");
            const apiData = await fetchBilibiliMetadata(bvMatch[1]);
            if (apiData) {
                data.series_id = apiData.series_id;
                data.main_title = apiData.main_title;
                data.p_index = apiData.p_index;
                data.p_title = apiData.p_title;
                data.full_list = apiData.full_list;
            }
        }
    }

    // --- 🌟 YouTube 逻辑 (修复版) ---
    else if (domain.includes('youtube')) {
        // 1. 过滤垃圾页面 (搜索页、主页等)
        if (!window.location.pathname.includes('/watch')) {
            return null; // 只有 watch 页面才记录
        }

        const urlParams = new URLSearchParams(window.location.search);
        const videoId = urlParams.get('v');
        const listId = urlParams.get('list');
        const indexParam = urlParams.get('index');

        // 2. 强力标题清洗
        // 优先找页面上的 H1 标签，因为它通常不带 "- YouTube" 后缀
        const h1 = document.querySelector('ytd-watch-metadata #title h1 yt-formatted-string') || // 新版
                   document.querySelector('h1.ytd-video-primary-info-renderer'); // 旧版

        let rawTitle = h1 ? h1.innerText : document.title;
        const currentTitle = cleanTitle(rawTitle); // 清洗后缀

        if (listId) {
            // --- 合集模式 ---
            data.series_id = "YT_PL_" + listId; // 只要有 list 参数，就一定是合集！

            // 抓取合集总标题 (侧边栏顶部)
            const playlistHeader = document.querySelector('ytd-playlist-panel-renderer .title.style-scope.ytd-playlist-panel-renderer') ||
                                   document.querySelector('ytd-playlist-panel-renderer #header-description h3 a');

            if (playlistHeader) {
                data.main_title = playlistHeader.innerText.trim();
            } else {
                // 如果侧边栏还没加载出来，暂时用当前视频标题，后面会更新
                data.main_title = "YouTube 合集 (" + listId + ")";
            }

            // 获取当前 P
            data.p_index = indexParam ? parseInt(indexParam) : 1;
            data.p_title = currentTitle;

            // 抓取全集列表 (侧边栏)
            const items = document.querySelectorAll('ytd-playlist-panel-video-renderer');
            if (items && items.length > 0) {
                data.full_list = Array.from(items).map((item, idx) => {
                    const titleSpan = item.querySelector('#video-title');
                    const linkAnchor = item.querySelector('a#wc-endpoint');
                    const href = linkAnchor ? linkAnchor.href : "";

                    // 提取视频 ID
                    let vid = "";
                    try {
                        if (href.includes('v=')) vid = href.split('v=')[1].split('&')[0];
                    } catch(e){}

                    // 提取标题 (去除换行和空格)
                    let pName = titleSpan ? titleSpan.innerText.replace(/\s+/g, ' ').trim() : `第${idx+1}集`;

                    return {
                        p_index: idx + 1,
                        p_title: pName,
                        bvid: vid
                    };
                });
            }
        } else {
            // --- 单集模式 ---
            data.series_id = "YT_" + videoId;
            data.main_title = currentTitle;
            data.p_title = "正片";
            data.full_list = [{ p_index: 1, p_title: currentTitle, bvid: videoId }];
        }
    }

    return data;
}

// 辅助函数：清洗标题
function cleanTitle(title) {
    if (!title) return "未知视频";
    return title.replace(/\s-\sYouTube$/, "")  // 去除 " - YouTube"
                .replace(/\s-\sYouTube Music$/, "") // 去除 " - YouTube Music"
                .trim();
}

// B站 API 保持不变
async function fetchBilibiliMetadata(bvid) {
    if (metaCache && metaCache.bvid === bvid && metaCache.data.full_list.length > 0) return metaCache.data;
    try {
        const res = await fetch(`https://api.bilibili.com/x/web-interface/view?bvid=${bvid}`);
        const json = await res.json();
        if (json.code === 0) {
            const d = json.data;
            let result = { series_id: bvid, main_title: d.title, p_index: 1, p_title: "正片", full_list: [] };
            if (d.ugc_season) {
                result.series_id = "SEASON_" + d.ugc_season.id; result.main_title = d.ugc_season.title;
                let globalIdx = 1;
                for (let sec of d.ugc_season.sections || []) {
                    for (let ep of sec.episodes || []) {
                        result.full_list.push({ p_index: globalIdx, p_title: ep.title, cid: ep.cid, bvid: ep.bvid });
                        if (ep.bvid === bvid) { result.p_index = globalIdx; result.p_title = ep.title; }
                        globalIdx++;
                    }
                }
            } else if (d.pages && d.pages.length > 1) {
                result.series_id = bvid; result.main_title = d.title;
                result.full_list = d.pages.map(p => ({ p_index: p.page, p_title: p.part, cid: p.cid }));
                const pMatch = window.location.href.match(/[?&]p=(\d+)/);
                const currentP = pMatch ? parseInt(pMatch[1]) : 1;
                result.p_index = currentP;
                if (d.pages[currentP - 1]) result.p_title = d.pages[currentP - 1].part;
            } else { result.full_list = [{ p_index: 1, p_title: d.title }]; }
            metaCache = { bvid: bvid, data: result }; return result;
        }
    } catch (e) {} return null;
}

// 缓存与同步逻辑 (保持不变)
async function saveData(data) {
    if (!data) return;
    try {
        const response = await fetch(SERVER_URL, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data) });
        const respData = await response.json();
        if (respData.today_seconds) todayTimeSpan.innerText = (respData.today_seconds/60).toFixed(1);
        if (isOffline) { isOffline = false; updateOfflineStatus(); syncOfflineData(); }
    } catch (e) {
        isOffline = true;
        chrome.storage.local.get(['offlineQueue'], (res) => {
            let queue = res.offlineQueue || [];
            queue.push(data);
            if (queue.length > 2000) queue.shift();
            chrome.storage.local.set({ offlineQueue: queue }, () => { updateOfflineStatus(); });
        });
    }
}

function syncOfflineData() {
    chrome.storage.local.get(['offlineQueue'], async (res) => {
        let queue = res.offlineQueue || [];
        if (queue.length === 0) return;
        chrome.storage.local.set({ offlineQueue: [] });
        for (let item of queue) {
            try { await fetch(SERVER_URL, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(item) }); } catch (e) {}
        }
    });
}

document.addEventListener('timeupdate', (event) => {
    if (!isStudying || event.target.tagName !== 'VIDEO') return;
    const now = Date.now();
    if (now - lastLogTime > 5000) {
        lastLogTime = now;
        handleHeartbeat(event.target);
    }
}, true);

async function handleHeartbeat(videoEl) {
    const info = await getFullVideoInfo(videoEl);
    if (!info) return;

    const data = {
        ...info,
        url: window.location.href,
        progress: videoEl.currentTime,
        duration: videoEl.duration || 1,
        platform: window.location.hostname
    };
    saveData(data);
}