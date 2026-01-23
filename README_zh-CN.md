<div align="center">

# StudyTracker: 网课追踪管家

[![简体中文](https://img.shields.io/badge/Language-简体中文-red?style=for-the-badge)](README_zh-CN.md)
[![English](https://img.shields.io/badge/Language-English-blue?style=for-the-badge)](README.md)

</div>

<br>
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.8%2B-yellow)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Backend-Flask-green)](https://flask.palletsprojects.com/)
[![Chrome Extension](https://img.shields.io/badge/Extension-Manifest%20V3-orange)](https://developer.chrome.com/docs/extensions/)

### 本项目使用AI完成

> **从碎片化观看，到系统化掌握。**
> 
> StudyTracker 是一个基于 Python 和 浏览器插件 的本地化学习进度追踪系统。它能自动记录你在 Bilibili 和 YouTube 上的学习轨迹，将散乱的视频聚合为结构化的课程卡片，并提供可视化的学习热力图和笔记管理功能。

![App Screenshot](image/main.png) 

## 核心特性 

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
    * **Markdown 支持**: 内置 MathJax 公式渲染和 Markdown 编辑器。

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
    * 前往本仓库的 [**Releases 页面**](https://github.com/xiaoshuu/video-study-tracker/releases/tag/v1.0) 下载最新版本的压缩包。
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

## 使用指南

### 场景一：自动追踪观看进度
1.  确保 **`StudyTracker.exe`** 正在后台运行。
2.  在浏览器中打开任意 **Bilibili** 或 **YouTube** 视频。
3.  在插件中，点击 **"开始记录"** 按钮。
4.  **开始学习！**
    * 软件会自动记录你的观看时长，并点亮首页的 **"热力图"**。
    * 视频会自动加入课程列表，进度条会根据你的播放进度实时更新。

### 场景二：手动规划课程 
如果你想先把课程加进来囤着

1.  点击软件左侧边栏的 **"➕ 添加课程"**。
2.  粘贴链接：
    * **B站**: 粘贴 BV 号链接（如 `https://www.bilibili.com/video/BV1xxxx`），软件会自动抓取全集列表和标题。
    * **YouTube**: 粘贴视频或播放列表链接（如 `...&list=PLxxxx`），添加后标题显示为“待同步”，**需要在浏览器播放一次**该视频，插件会自动补全信息。

### 场景三：沉浸式笔记
1.  **快速记录**：
    * 看视频时，遇到重点直接在**网页悬浮窗**输入笔记，按回车。
    * 笔记会自动记录下当前视频的 **精确时间戳** (例如 `12:30`)。
2.  **深度精修**：
    * 回到软件的 **课程详情页**，你会看到刚才记的笔记。
    * 点击 **"✏️ 编辑"**，支持使用 Markdown 语法整理笔记，甚至支持 LaTeX 数学公式。
3.  **时光倒流**：
    * 点击笔记前的 **时间戳 (▶ 12:30)**，浏览器会自动打开该视频，并空降到那一秒！

### 场景四：整理与归档

* **打标签**：点击详情页的 "✏️ 编辑信息"，添加如 `必看`, `难度高` 等标签，方便筛选。
* **分类管理**：点击左侧 "新建分类"，将不同课程移动到 "编程"、"数学" 或 "英语" 分组中。
* **数据安全**：在 "设置" 页面，定期点击 **"导出数据"** 生成 JSON 备份。重装系统也不怕丢失学习记录。

### 场景五：手动修正进度
如果需要在不看视频的情况下手动标记进度：
1.  进入课程详情页。
2.  在“全集进度”区域，鼠标**右键点击**代表分P的小方格。
3.  在弹出的菜单中选择 **“设为已看”** 或 **“重置进度”**。

---

## TODO List

- [ ] 搞个软件图标
- [x] 在程序中可手动更改视频进度
- [x] 插件利用浏览器缓存暂存数据，不打开软件也能记录
- [x] 浏览器插件悬浮窗支持拖拽和最小化
- [x] 浏览器图标弹出快捷开关

## 项目结构

```text
StudyTracker/
├── software/              # 桌面端主程序 (Flask + PyWebview)
│   ├── app.py             # 后端 API 与主逻辑
│   ├── dashboard.html     # 前端单页应用界面
│   ├── requirements.txt   # Python 依赖
│   └── study_data.db      # SQLite 数据库 (运行后生成)
├── extension/             # 浏览器插件源码 (Manifest V3)
│   ├── manifest.json      # 插件配置文件
│   ├── background.js      # 后台服务 Worker (处理图标点击等)
│   ├── content.js         # 内容脚本 (核心抓取、UI注入与交互逻辑)
│   ├── popup.html         # 浏览器图标点击弹窗界面
│   ├── popup.js           # 弹窗逻辑控制
│   └── popup.css          # 弹窗样式表
└── readme.md              # 只是一个readme
```

## 贡献
欢迎提交 Issue 或 Pull Request！ 如果你发现某些特殊的 B站/YouTube 链接无法识别，请在 Issue 中附上该链接。

## 许可证
本项目采用 MIT License 开源。