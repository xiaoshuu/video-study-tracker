document.addEventListener('DOMContentLoaded', () => {
    const toggle = document.getElementById('globalToggle');

    // 1. 初始化：从存储中读取状态
    chrome.storage.local.get(['extensionEnabled'], (result) => {
        // 默认为启用 (如果 undefined 则视为 true)
        const isEnabled = result.extensionEnabled !== undefined ? result.extensionEnabled : true;
        toggle.checked = isEnabled;
    });

    // 2. 监听开关变化
    toggle.addEventListener('change', () => {
        const newState = toggle.checked;
        
        // 保存状态到本地存储
        chrome.storage.local.set({ extensionEnabled: newState });

        // 通知当前标签页的 content.js 状态已改变
        chrome.tabs.query({active: true, currentWindow: true}, (tabs) => {
            if (tabs.length > 0 && tabs[0].id) {
                // 忽略非视频页面的错误
                if (tabs[0].url.includes("bilibili.com") || tabs[0].url.includes("youtube.com")) {
                    chrome.tabs.sendMessage(tabs[0].id, { 
                        action: "GLOBAL_STATE_CHANGE",
                        enabled: newState
                    });
                }
            }
        });
    });
});