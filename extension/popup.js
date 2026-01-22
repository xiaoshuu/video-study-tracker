document.addEventListener('DOMContentLoaded', function() {
    const btn = document.getElementById('toggleBtn');
    const statusText = document.getElementById('statusText');

    // 1. 初始化：读取保存的状态
    chrome.storage.local.get(['isStudyMode'], (result) => {
        // 如果是从未设置过，默认为 false
        updateUI(result.isStudyMode || false);
    });

    // 2. 绑定点击事件
    btn.addEventListener('click', () => {
        chrome.storage.local.get(['isStudyMode'], (result) => {
            const newState = !result.isStudyMode;
            // 保存状态
            chrome.storage.local.set({ isStudyMode: newState }, () => {
                updateUI(newState);
            });
        });
    });

    // 更新界面显示的函数
    function updateUI(isOn) {
        if (isOn) {
            statusText.innerText = "当前状态: 记录中 📝";
            statusText.className = "status on";
            statusText.style.color = "#2ecc71"; // 绿色
            btn.innerText = "暂停记录";
            btn.style.background = "#e74c3c"; // 红色
        } else {
            statusText.innerText = "当前状态: 休息中 😴";
            statusText.className = "status off";
            statusText.style.color = "#95a5a6"; // 灰色
            btn.innerText = "开始学习";
            btn.style.background = "#3498db"; // 蓝色
        }
    }
});