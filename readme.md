# video-tracker-extension: Your Personal Learning Matrix
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.8%2B-yellow)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Backend-Flask-green)](https://flask.palletsprojects.com/)
[![Chrome Extension](https://img.shields.io/badge/Extension-Manifest%20V3-orange)](https://developer.chrome.com/docs/extensions/)

### 本项目使用AI完成

> **从碎片化观看，到系统化掌握。**
> 
> StudyTracker 是一个基于 Python 和 浏览器插件 的本地化学习进度追踪系统。它能自动记录你在 Bilibili 和 YouTube 上的学习轨迹，将散乱的视频聚合为结构化的课程卡片，并提供可视化的学习热力图和笔记管理功能。

![App Screenshot](image/main.png) 

## 核心特性 (Features)

* **多平台自动追踪**
    * **Bilibili**: 支持分P视频、合集、列表。
    * **YouTube**: 支持单集视频及播放列表。
    * *隐私优先*: 所有数据仅存储在本地 SQLite 数据库，绝不上传云端。

* **智能课程聚合**
    * 告别散乱的观看记录。系统自动将视频聚合。
    * **可视化进度条**: 像素块风格的分P进度展示，一眼看清哪一集没看、哪一集正在看。
![Detail Screenshot](image/detail.png) 

* **沉浸式笔记系统**
    * **时间戳锚点**: 在浏览器插件中快速记录灵感，笔记自动附带视频时间戳。
    * **双向跳转**: 点击软件内的笔记时间戳，浏览器自动打开视频并空降到指定秒数。
    * **Markdown 支持**: 内置 MathJax 公式渲染 (`$E=mc^2$`) 和 Markdown 编辑器。

* **学习数据分析**
    * **热力图**: 直观展示过去三个月的学习强度。
    * **多维统计**: 提供“今日专注时长趋势”和“各类别投入占比”图表。
![Detail Screenshot](image/data.png) 

* **管理功能**
    * 手动添加课程 / 修改元数据 / 自定义标签 (Tags)。
    * 数据导入 / 导出 (JSON)，方便备份或迁移。

## 快速开始

无需安装 Python 环境，下载即用。

1.  **下载软件**
    * 前往本仓库的 [**Releases 页面**](../../releases) 下载最新版本的压缩包。
    * 解压到任意不含中文符号文件夹。

2.  **启动软件**
    * 双击运行文件夹内的 **`StudyTracker.exe`**。
    * *注意：如果 Windows 提示“未识别的应用”，请点击“更多信息” -> “仍要运行” (因为是个人开源软件，没有购买昂贵的数字签名)*。
    * 软件启动后会弹出一个窗口，请**保持它在后台运行**。

3.  **安装浏览器插件**
    * 打开 Chrome 或 Edge 浏览器。
    * 在地址栏输入 `chrome://extensions` (Edge 输入 `edge://extensions`) 并回车。
    * 打开右上角的 **"开发者模式"** 开关。
    * 点击左上角的 **"加载已解压的扩展程序"**。
    * 选择解压目录下的 **`extension`** 文件夹。

4.  **开始使用**
    * 打开 Bilibili 或 YouTube 视频，启用插件，点击 **"开始记录"** 即可！享受你的学习之旅！

---

## 源码运行 

如果你想修改代码，可以使用源码运行。

**前置要求**：已安装 [Python 3.8+](https://www.python.org/) 和 [Git](https://git-scm.com/)。

1.  **克隆仓库**
    ```bash
    git clone [https://github.com/xiaoshuu/video-study-tracker.git](https://github.com/yourusername/video-study-tracker.git)
    cd video-study-tracker/software
    ```

2.  **安装依赖**
    ```bash
    pip install -r requirements.txt
    ```

3.  **启动后端**
    ```bash
    python app.py
    ```

4.  **加载插件**
    * 按照“方式一”中的步骤，在浏览器扩展页面加载项目根目录下的 `extension` 文件夹。


## 项目结构

```text
Synapse/
├── Software/              # 桌面端主程序
│   ├── app.py             # Flask 后端 + PyWebview 壳
│   ├── dashboard.html     # 前端界面 (SPA)
│   └── study_data.db      # SQLite 数据库 (自动生成)
├── Extension/             # 浏览器插件源码
│   ├── manifest.json      # 插件配置
│   ├── content.js         # 核心抓取逻辑
│   └── style.css          # 悬浮窗样式
└── requirements.txt       # Python 依赖列表
```

## 贡献
欢迎提交 Issue 或 Pull Request！ 如果你发现某些特殊的 B站/YouTube 链接无法识别，请在 Issue 中附上该链接。

## 许可证
本项目采用 MIT License 开源。