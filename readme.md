<div align="center">

# StudyTracker: Video Study Tracker

[![简体中文](https://img.shields.io/badge/Language-简体中文-red?style=for-the-badge)](README_zh-CN.md)
[![English](https://img.shields.io/badge/Language-English-blue?style=for-the-badge)](README.md)

</div>

<br>

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.8%2B-yellow)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Backend-Flask-green)](https://flask.palletsprojects.com/)
[![Chrome Extension](https://img.shields.io/badge/Extension-Manifest%20V3-orange)](https://developer.chrome.com/docs/extensions/)

> **From fragmented viewing to systematic mastery.**
>
> StudyTracker is a local-first learning progress tracking system based on Python and a Browser Extension. It automatically records your learning trajectory on Bilibili and YouTube, aggregates scattered videos into structured course cards, and provides visual learning heatmaps and note management functions.

### Built with AI Assistance

![App Screenshot](image/main_en.png)

---

## Core Features

* **Multi-Platform Auto-Tracking**
    * **Bilibili**: Supports multi-part videos (P-series), collections, and lists.
    * **YouTube**: Supports single videos and playlists.
    * *Privacy First*: All data is stored in a local SQLite database and is never uploaded to the cloud.

* **Smart Course Aggregation**
    * Say goodbye to scattered viewing history. The system automatically aggregates videos into structured courses.
    * **Visual Progress Bar**: Pixel-style progress display for episodes, letting you see at a glance what you haven't watched and what is currently in progress.
    ![Detail Screenshot](image/detail_en.png)

* **Immersive Note System**
    * **Timestamp Anchors**: Quickly record ideas via the browser extension; notes automatically attach the video timestamp.
    * **Bi-directional Jumping**: Click the timestamp in the software, and the browser will automatically open the video and jump to that specific second.
    * **Markdown Support**: Built-in MathJax formula rendering and a Markdown editor.

* **Learning Data Analysis**
    * **Heatmap**: Visually display your learning intensity over the past three months.
    * **Multi-dimensional Statistics**: Provides charts for "Today's Focus Trend" and "Category Investment Ratio".
    ![Data Screenshot](image/data_en.png)

* **Management Functions**
    * Manually add courses / Edit metadata / Custom Tags.
    * Data Import / Export (JSON) for easy backup or migration.

---

## Quick Start

### Option 1: Direct Download (Recommended)

No Python environment required. Download and run.

1.  **Download Software**
    * Go to the [**Releases Page**](https://github.com/xiaoshuu/video-study-tracker/releases/tag/v1.0.1) of this repository and download the latest zip package.
    * Extract it to any folder **(Ensure the path contains no non-English characters)**.

2.  **Start Software**
    * Double-click **`StudyTracker.exe`** inside the folder.
    * *Note: If Windows prompts "Unrecognized App", click "More Info" -> "Run Anyway" (as this is open-source software without a digital signature).*
    * Once the window pops up, please **keep it running in the background**.

3.  **Install Browser Extension**
    * Open Chrome or Edge browser.
    * Type `chrome://extensions` (or `edge://extensions` for Edge) in the address bar and hit Enter.
    * Toggle the **"Developer mode"** switch in the top right corner.
    * Click **"Load unpacked"** in the top left.
    * Select the **`extension`** folder from the extracted directory.

4.  **Start Using**
    * Open a Bilibili or YouTube video, enable the extension, and click **"Start Recording"**! Enjoy your learning journey!

### Option 2: Run from Source (For Developers)

If you want to modify the code, you can run it from the source.

**Prerequisites**: [Python 3.8+](https://www.python.org/) and [Git](https://git-scm.com/) installed.

1.  **Clone Repository**
    ```bash
    git clone https://github.com/xiaoshuu/video-study-tracker.git
    cd video-study-tracker/software
    ```

2.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Start Backend**
    ```bash
    python app.py
    ```

4.  **Load Extension**
    * Follow the steps in "Option 1" to load the `extension` folder in your browser's extension manager.

---

## 📖 User Guide

### Scenario 1: Auto-Track Viewing Progress
1.  Ensure **`StudyTracker.exe`** is running in the background.(Data is only sent when the software is open; otherwise, it waits until reconnection.)
2.  Open any **Bilibili** or **YouTube** video in your browser.
3.  Click the **"Start Recording"** button in the extension popup.
4.  **Start Learning!**
    * The software will automatically record your watch time and light up the **"Heatmap"** on the dashboard.
    * The video will be automatically added to the course list, and the progress bar will update in real-time.

### Scenario 2: Manual Course Planning
If you want to add a course to your backlog before watching:

1.  Click **"➕ Add Course"** in the left sidebar.
2.  Paste the link:
    * **Bilibili**: Paste a BV link (e.g., `https://www.bilibili.com/video/BV1xxxx`). The system will automatically fetch the full episode list and title.
    * **YouTube**: Paste a video or playlist link (e.g., `...&list=PLxxxx`). After adding, the title may show as "Sync Pending". **You need to play the video in the browser once** for the extension to complete the metadata.

### Scenario 3: Immersive Notes
1.  **Quick Record**:
    * While watching, type notes directly into the **floating overlay** on the web page and press Enter.
    * The note automatically captures the current **precise timestamp** (e.g., `12:30`).
2.  **Deep Editing**:
    * Return to the **Course Detail Page** in the software to see your notes.
    * Click **"✏️ Edit"** to refine notes using Markdown syntax or LaTeX math formulas.
3.  **Time Travel**:
    * Click the **timestamp (▶ 12:30)** in front of a note, and the browser will automatically open the video and jump to that specific second!

### Scenario 4: Organize & Archive

* **Tags**: Click "✏️ Edit Info" on the detail page to add tags like `Must Watch` or `Hard` for easy filtering.
* **Categorization**: Click "New Category" on the sidebar to move courses into groups like "Coding", "Math", or "English".
* **Data Security**: In the "Settings" page, click **"Export Data"** regularly to generate a JSON backup. Your records are safe even if you reinstall your OS.

### Scenario 5: Manual Progress Correction 
To manually mark progress without watching:
1.  Go to the course detail page.
2.  **Right-click** on the small square representing an episode in the "Full Progress" section.
3.  Select **"Mark as Done"** or **"Reset Progress"** from the context menu.

---

## TODO List

- [x] Add english support.

---

## Project Structure

```text
StudyTracker/
├── software/              # Desktop Application (Flask + PyWebview)
│   ├── app.py             # Backend API & Main Logic
│   ├── dashboard.html     # Frontend SPA Interface
│   ├── requirements.txt   # Python Dependencies
│   └── study_data.db      # SQLite Database (Generated on run)
├── extension/             # Browser Extension Source (Manifest V3)
│   ├── manifest.json      # Extension Configuration
│   ├── background.js      # Background Service Worker (Handles icon clicks, etc.)
│   ├── content.js         # Content Script (Core scraping, UI injection & interaction)
│   ├── popup.html         # Browser toolbar icon popup interface
│   ├── popup.js           # Popup logic control
│   └── popup.css          # Popup styles
└── readme.md              # Project Documentation
```

## Contributing
Issues and Pull Requests are welcome! If you find specific Bilibili/YouTube links that aren't recognized, please attach the link in an Issue.

## License
This project is open-sourced under the MIT License.
