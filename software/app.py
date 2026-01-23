import webview
from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import datetime
import threading
import re
import requests
import os
import sys
import json

def get_resource_path(relative_path):
    """ 获取资源的绝对路径，兼容开发环境和打包后的 EXE 环境 """
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller 打包后的临时目录
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

def get_executable_dir():
    """ 获取 EXE 所在的真实目录 (用于存放数据库) """
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

# 数据库存放在 EXE 同级目录下
DB_FILE = os.path.join(get_executable_dir(), 'study_data.db')


def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS courses
                 (
                     series_id
                     TEXT
                     PRIMARY
                     KEY,
                     title
                     TEXT,
                     platform
                     TEXT,
                     last_updated
                     TEXT,
                     group_id
                     INTEGER
                     DEFAULT
                     0
                 )''')
    c.execute('''CREATE TABLE IF NOT EXISTS parts
    (
        series_id
        TEXT,
        p_index
        INTEGER,
        p_title
        TEXT,
        current_time
        REAL,
        total_duration
        REAL,
        url
        TEXT,
        bvid
        TEXT,
        PRIMARY
        KEY
                 (
        series_id,
        p_index
                 ))''')
    c.execute('''CREATE TABLE IF NOT EXISTS notes
                 (
                     id
                     INTEGER
                     PRIMARY
                     KEY
                     AUTOINCREMENT,
                     series_id
                     TEXT,
                     p_index
                     INTEGER,
                     timestamp
                     REAL,
                     content
                     TEXT,
                     created_at
                     TEXT
                 )''')
    c.execute('''CREATE TABLE IF NOT EXISTS daily_stats
                 (
                     date
                     TEXT
                     PRIMARY
                     KEY,
                     total_seconds
                     REAL
                 )''')
    c.execute('''CREATE TABLE IF NOT EXISTS groups
                 (
                     id
                     INTEGER
                     PRIMARY
                     KEY
                     AUTOINCREMENT,
                     name
                     TEXT
                 )''')
    c.execute("INSERT OR IGNORE INTO groups (id, name) VALUES (0, '未分类')")
    c.execute("INSERT OR IGNORE INTO groups (id, name) VALUES (1, '编程技术')")
    try:
        c.execute("ALTER TABLE courses ADD COLUMN tags TEXT DEFAULT ''")
    except:
        pass
    conn.commit()
    conn.close()


init_db()

server = Flask(__name__)
CORS(server)


# --- 升级：抓取 B站 标题 + 分P列表 ---
def fetch_bilibili_data(bvid):
    try:
        url = f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}"
        headers = {'User-Agent': 'Mozilla/5.0'}
        res = requests.get(url, headers=headers, timeout=5)
        data = res.json()
        if data['code'] == 0:
            d = data['data']
            # 提取分P列表
            pages = []
            if 'pages' in d:
                for p in d['pages']:
                    pages.append({
                        'p_index': p['page'],
                        'p_title': p['part'],
                        'duration': p['duration']
                    })
            return {'title': d['title'], 'pages': pages}
    except Exception as e:
        print(f"B站抓取失败: {e}")
    return None


# --- 手动添加课程接口 ---
@server.route('/api/manual_add_course', methods=['POST'])
def manual_add_course():
    url = request.json.get('url', '').strip()
    if not url: return jsonify({"status": "error", "msg": "链接不能为空"}), 400

    sid = ""
    title = "新添加课程 (请播放以刷新)"
    platform = "web"
    fetched_pages = []  # 预抓取的分P列表

    # 1. Bilibili
    bv_match = re.search(r'(BV\w+)', url)
    if bv_match:
        sid = bv_match.group(1)
        platform = "bilibili.com"
        # 调用新函数抓取全套数据
        bili_data = fetch_bilibili_data(sid)
        if bili_data:
            title = bili_data['title']
            fetched_pages = bili_data['pages']

    # 2. YouTube List
    elif 'list=' in url:
        list_match = re.search(r'list=([\w-]+)', url)
        if list_match:
            sid = "YT_PL_" + list_match.group(1)
            platform = "youtube.com"
            title = "YouTube 播放列表 (待同步)"
            # YouTube API 限制较多，后端暂不抓取列表，等前端插件播放时补全

    # 3. YouTube Video
    elif 'youtube.com/watch' in url or 'youtu.be/' in url:
        v_match = re.search(r'v=([\w-]+)', url)
        if not v_match: v_match = re.search(r'youtu\.be/([\w-]+)', url)
        if v_match:
            sid = "YT_" + v_match.group(1)
            platform = "youtube.com"
            title = "YouTube 视频 (待同步)"

    else:
        return jsonify({"status": "error", "msg": "不支持的链接格式，请使用 B站 BV号链接 或 YouTube 链接"}), 400

    if not sid: return jsonify({"status": "error", "msg": "无法解析视频 ID"}), 400

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        # 插入课程
        c.execute(
            "INSERT OR IGNORE INTO courses (series_id, title, platform, last_updated, group_id, tags) VALUES (?, ?, ?, ?, 0, '')",
            (sid, title, platform, now))

        # 插入分P数据 (如果有抓取到)
        for page in fetched_pages:
            video_url = f"https://www.bilibili.com/video/{sid}?p={page['p_index']}"
            c.execute("""
                      INSERT
                      OR IGNORE INTO parts (series_id, p_index, p_title, current_time, total_duration, url, bvid)
                VALUES (?, ?, ?, 0, ?, ?, '')
                      """, (sid, page['p_index'], page['p_title'], page['duration'], video_url))

        conn.commit()
        return jsonify({"status": "ok", "series_id": sid, "msg": f"添加成功！已抓取 {len(fetched_pages)} 集"})

    except Exception as e:
        return jsonify({"status": "error", "msg": str(e)}), 500
    finally:
        conn.close()

@server.route('/api/data')
def get_data():
    conn = sqlite3.connect(DB_FILE);
    conn.row_factory = sqlite3.Row;
    c = conn.cursor()
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    c.execute("SELECT total_seconds FROM daily_stats WHERE date=?", (today,));
    r = c.fetchone()
    today_seconds = r['total_seconds'] if r else 0
    c.execute("SELECT * FROM groups");
    groups = [dict(row) for row in c.fetchall()]
    c.execute("SELECT * FROM courses ORDER BY last_updated DESC");
    raw_courses = [dict(row) for row in c.fetchall()]
    full_courses = []
    for course in raw_courses:
        item = dict(course)
        item['tags'] = item['tags'] if item['tags'] else ""
        c.execute("SELECT * FROM parts WHERE series_id=? ORDER BY p_index ASC", (course['series_id'],))
        parts = [dict(row) for row in c.fetchall()]
        item['parts'] = parts
        item['total_episodes'] = len(parts)
        item['total_watched_seconds'] = sum([p['current_time'] for p in parts])
        c.execute("SELECT * FROM notes WHERE series_id=? ORDER BY p_index ASC, timestamp ASC", (course['series_id'],));
        item['notes'] = [dict(row) for row in c.fetchall()]
        full_courses.append(item)
    conn.close()
    return jsonify({"today_seconds": today_seconds, "groups": groups, "courses": full_courses})


@server.route('/api/update_course_meta', methods=['POST'])
def update_course_meta():
    data = request.json
    sid = data.get('series_id');
    title = data.get('title');
    tags = data.get('tags')
    conn = sqlite3.connect(DB_FILE);
    c = conn.cursor()
    if title: c.execute("UPDATE courses SET title = ? WHERE series_id = ?", (title, sid))
    if tags is not None: c.execute("UPDATE courses SET tags = ? WHERE series_id = ?", (tags, sid))
    conn.commit();
    conn.close();
    return jsonify({"status": "ok"})

# --- 手动更新分P进度接口 ---
@server.route('/api/manual_update_progress', methods=['POST'])
def manual_update_progress():
    data = request.json
    sid = data.get('series_id')
    p_idx = data.get('p_index')
    # 接收动作指令
    action = data.get('action')  # 'mark_done' (设为已看) 或 'mark_reset' (重置进度)

    if not sid or p_idx is None or not action:
        return jsonify({"status": "error", "msg": "参数错误"}), 400

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    try:
        if action == 'mark_done':
            # 1. 获取当前分P的总时长
            c.execute("SELECT total_duration FROM parts WHERE series_id=? AND p_index=?", (sid, p_idx))
            row = c.fetchone()
            # 如果知道总时长，就设置进度为总时长
            # 如果总时长未知(为0)，就默认设置一个大于0的值(比如100)表示已看，并把总时长也设为100
            duration = row[0] if row and row[0] > 0 else 0
            target_time = duration
            if duration <= 0:
                target_time = 100
                c.execute("UPDATE parts SET total_duration = 100 WHERE series_id=? AND p_index=?", (sid, p_idx))

            c.execute("UPDATE parts SET current_time = ? WHERE series_id=? AND p_index=?", (target_time, sid, p_idx))

        elif action == 'mark_reset':
            # 重置进度为 0
            c.execute("UPDATE parts SET current_time = 0 WHERE series_id=? AND p_index=?", (sid, p_idx))

        conn.commit()
        return jsonify({"status": "ok", "action": action})

    except Exception as e:
        return jsonify({"status": "error", "msg": str(e)}), 500
    finally:
        conn.close()


@server.route('/api/heartbeat', methods=['POST'])
def heartbeat():
    data = request.json
    try:
        url = data.get('url', '');
        if 'search_query=' in url: return jsonify({"status": "ignored"}), 200
        sid = data.get('series_id') or url
        m_title = data.get('main_title') or '未知课程'
        if m_title in ['null', 'undefined']: m_title = '正在获取...'
        p_idx = int(data.get('p_index', 1));
        p_title = data.get('p_title') or f"第{p_idx}集"
        prog = float(data.get('progress', 0));
        dur = float(data.get('duration', 0));
        full_list = data.get('full_list', [])
        conn = sqlite3.connect(DB_FILE);
        c = conn.cursor()
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S");
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        c.execute(
            "INSERT INTO courses (series_id, title, platform, last_updated, group_id, tags) VALUES (?, ?, ?, ?, 0, '') ON CONFLICT(series_id) DO UPDATE SET title=CASE WHEN title LIKE '%未知%' OR title LIKE '%新添加%' OR ? != '未知课程' THEN ? ELSE title END, last_updated=?",
            (sid, m_title, data.get('platform', 'web'), now, m_title, m_title, now))
        ep_url = ""
        c.execute(
            "INSERT INTO parts (series_id, p_index, p_title, current_time, total_duration, url) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(series_id, p_index) DO UPDATE SET p_title=?, current_time=?, total_duration=?, url=?",
            (sid, p_idx, p_title, prog, dur, url, p_title, prog, dur, url))
        for ep in full_list:
            ep_url = "";
            ep_bvid = ep.get('bvid', '')
            if 'youtube' in data.get('platform', ''):
                ep_url = f"https://www.youtube.com/watch?v={ep_bvid}"
            elif 'bvid' in ep:
                ep_url = f"https://www.bilibili.com/video/{ep['bvid']}"
            c.execute(
                "INSERT OR IGNORE INTO parts (series_id, p_index, p_title, current_time, total_duration, url, bvid) VALUES (?, ?, ?, 0, 0, ?, ?)",
                (sid, ep['p_index'], ep['p_title'], ep_url, ep_bvid))
            c.execute("UPDATE parts SET p_title = ? WHERE series_id = ? AND p_index = ?",
                      (ep['p_title'], sid, ep['p_index']))
        c.execute("INSERT OR IGNORE INTO daily_stats (date, total_seconds) VALUES (?, 0)", (today,))
        c.execute("UPDATE daily_stats SET total_seconds = total_seconds + 5 WHERE date=?", (today,))
        c.execute("SELECT total_seconds FROM daily_stats WHERE date=?", (today,));
        new_total = c.fetchone()[0]
        conn.commit();
        conn.close();
        return jsonify({"status": "ok", "today_seconds": new_total})
    except:
        return jsonify({"status": "error"}), 400


@server.route('/api/stats_analysis')
def stats_analysis():
    conn = sqlite3.connect(DB_FILE);
    conn.row_factory = sqlite3.Row;
    c = conn.cursor()
    dates = [];
    durations = []
    for i in range(6, -1, -1):
        date = (datetime.datetime.now() - datetime.timedelta(days=i)).strftime("%Y-%m-%d")
        c.execute("SELECT total_seconds FROM daily_stats WHERE date=?", (date,));
        r = c.fetchone()
        dates.append(date[5:]);
        durations.append(round((r['total_seconds'] if r else 0) / 60, 1))
    heatmap_data = {}
    year_ago = (datetime.datetime.now() - datetime.timedelta(days=365)).strftime("%Y-%m-%d")
    c.execute("SELECT date, total_seconds FROM daily_stats WHERE date >= ?", (year_ago,));
    for r in c.fetchall(): heatmap_data[r['date']] = round(r['total_seconds'] / 60, 1)
    c.execute("SELECT series_id, group_id FROM courses");
    courses = c.fetchall();
    group_stats = {}
    for course in courses:
        gid = course['group_id'];
        sid = course['series_id']
        c.execute("SELECT sum(current_time) as s FROM parts WHERE series_id=?", (sid,));
        res = c.fetchone();
        sec = res['s'] if res['s'] else 0
        group_stats[gid] = group_stats.get(gid, 0) + sec
    c.execute("SELECT * FROM groups");
    all_groups = {row['id']: row['name'] for row in c.fetchall()};
    pie_labels = [];
    pie_data = []
    for gid, seconds in group_stats.items():
        if seconds > 60: pie_labels.append(all_groups.get(gid, '未知')); pie_data.append(round(seconds / 3600, 2))
    conn.close()
    return jsonify({"trend": {"dates": dates, "values": durations}, "heatmap": heatmap_data,
                    "pie": {"labels": pie_labels, "values": pie_data}})


# 笔记、导出、导入等接口
@server.route('/api/add_note', methods=['POST'])
def add_note():
    data = request.json;
    try:
        conn = sqlite3.connect(DB_FILE);
        c = conn.cursor()
        c.execute("INSERT INTO notes (series_id, p_index, timestamp, content, created_at) VALUES (?, ?, ?, ?, ?)",
                  (data['series_id'], int(data['p_index']), float(data['timestamp']), data['content'],
                   datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit();
        conn.close();
        return jsonify({"status": "ok"})
    except:
        return jsonify({"status": "error"}), 500


@server.route('/api/update_note', methods=['POST'])
def update_note():
    data = request.json;
    conn = sqlite3.connect(DB_FILE);
    conn.execute("UPDATE notes SET content = ? WHERE id = ?", (data['content'], data['id']));
    conn.commit();
    conn.close();
    return jsonify({"status": "ok"})


@server.route('/api/delete_note', methods=['POST'])
def delete_note():
    data = request.json;
    conn = sqlite3.connect(DB_FILE);
    conn.execute("DELETE FROM notes WHERE id = ?", (data['id'],));
    conn.commit();
    conn.close();
    return jsonify({"status": "ok"})


@server.route('/api/delete_course', methods=['POST'])
def delete_course():
    data = request.json;
    sid = data.get('series_id')
    conn = sqlite3.connect(DB_FILE);
    c = conn.cursor()
    c.execute("DELETE FROM courses WHERE series_id = ?", (sid,));
    c.execute("DELETE FROM parts WHERE series_id = ?", (sid,));
    c.execute("DELETE FROM notes WHERE series_id = ?", (sid,))
    conn.commit();
    conn.close();
    return jsonify({"status": "ok"})


@server.route('/api/export_data')
def export_data():
    conn = sqlite3.connect(DB_FILE);
    conn.row_factory = sqlite3.Row;
    c = conn.cursor()
    data = {};
    c.execute("SELECT * FROM courses");
    data['courses'] = [dict(row) for row in c.fetchall()];
    c.execute("SELECT * FROM parts");
    data['parts'] = [dict(row) for row in c.fetchall()];
    c.execute("SELECT * FROM notes");
    data['notes'] = [dict(row) for row in c.fetchall()];
    c.execute("SELECT * FROM groups");
    data['groups'] = [dict(row) for row in c.fetchall()];
    c.execute("SELECT * FROM daily_stats");
    data['daily_stats'] = [dict(row) for row in c.fetchall()]
    conn.close();
    response = jsonify(data);
    response.headers["Content-Disposition"] = "attachment; filename=study_backup.json";
    return response

# --- 导出数据 (调用原生系统对话框保存) ---
@server.route('/api/export_data_dialog', methods=['POST'])
def export_data_dialog():
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()

        # 1. 获取所有数据
        groups = [dict(row) for row in c.execute("SELECT * FROM groups").fetchall()]
        courses = [dict(row) for row in c.execute("SELECT * FROM courses").fetchall()]
        for course in courses:
            sid = course['series_id']
            course['parts'] = [dict(row) for row in c.execute("SELECT * FROM parts WHERE series_id=? ORDER BY p_index", (sid,)).fetchall()]
            course['notes'] = [dict(row) for row in c.execute("SELECT * FROM notes WHERE series_id=? ORDER BY timestamp", (sid,)).fetchall()]
        
        full_data = {"groups": groups, "courses": courses, "export_date": datetime.datetime.now().isoformat()}
        json_str = json.dumps(full_data, indent=2, ensure_ascii=False)

        # 2. 调用 PyWebview 的原生保存对话框
        window = webview.windows[0]
        file_path_result = window.create_file_dialog(
            webview.SAVE_DIALOG,
            directory='',
            save_filename=f'study_backup_{datetime.datetime.now().strftime("%Y%m%d_%H%M")}.json',
            file_types=('JSON Data (*.json)', 'All files (*.*)')
        )

        # 3. 处理结果
        actual_path = None
        if file_path_result:
            if isinstance(file_path_result, str):
                actual_path = file_path_result
            elif isinstance(file_path_result, (list, tuple)) and len(file_path_result) > 0:
                actual_path = file_path_result[0]

        if actual_path:
            with open(actual_path, 'w', encoding='utf-8') as f:
                f.write(json_str)
            return jsonify({"status": "ok", "msg": "导出成功"})
        else:
            return jsonify({"status": "cancel", "msg": "操作已取消"})

    except Exception as e:
        return jsonify({"status": "error", "msg": str(e)}), 500
    finally:
        if 'conn' in locals() and conn:
            conn.close()


# --- 导入数据 (调用原生系统对话框选择文件) ---
@server.route('/api/import_data_dialog', methods=['POST'])
def import_data_dialog():
    try:
        # 1. 调用 PyWebview 的原生打开对话框
        window = webview.windows[0]
        file_path_result = window.create_file_dialog(
            webview.OPEN_DIALOG,
            directory='',
            file_types=('JSON Data (*.json)', 'All files (*.*)')
        )

        # 2. 处理结果
        actual_path = None
        if file_path_result:
            if isinstance(file_path_result, str):
                actual_path = file_path_result
            elif isinstance(file_path_result, (list, tuple)) and len(file_path_result) > 0:
                actual_path = file_path_result[0]

        if not actual_path:
            return jsonify({"status": "cancel", "msg": "操作已取消"})

        # 3. 读取并解析 JSON 文件
        with open(actual_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 4. 导入数据到数据库
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()

        # 导入分组（保留已有的未分类和编程技术分组，添加新分组）
        if 'groups' in data:
            for g in data['groups']:
                c.execute("INSERT OR REPLACE INTO groups (id, name) VALUES (?, ?)", (g['id'], g['name']))

        # 导入课程及其关联数据
        if 'courses' in data:
            for course in data['courses']:
                # 插入课程
                c.execute("""
                    INSERT OR REPLACE INTO courses (series_id, title, platform, last_updated, group_id, tags) 
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    course['series_id'], 
                    course['title'], 
                    course['platform'], 
                    course['last_updated'], 
                    course.get('group_id', 0), 
                    course.get('tags', '')
                ))
                
                # 导入该课程的分P数据
                if 'parts' in course:
                    for part in course['parts']:
                        c.execute("""
                            INSERT OR REPLACE INTO parts (series_id, p_index, p_title, current_time, total_duration, url, bvid)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        """, (
                            part['series_id'],
                            part['p_index'],
                            part['p_title'],
                            part['current_time'],
                            part['total_duration'],
                            part.get('url', ''),
                            part.get('bvid', '')
                        ))
                
                # 导入该课程的笔记数据
                if 'notes' in course:
                    for note in course['notes']:
                        c.execute("""
                            INSERT OR REPLACE INTO notes (id, series_id, p_index, timestamp, content, created_at)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (
                            note.get('id'),
                            note['series_id'],
                            note['p_index'],
                            note['timestamp'],
                            note['content'],
                            note['created_at']
                        ))

        conn.commit()
        conn.close()

        return jsonify({"status": "ok", "msg": "导入成功"})

    except Exception as e:
        return jsonify({"status": "error", "msg": f"导入失败: {str(e)}"}), 500


@server.route('/api/import_data', methods=['POST'])
def import_data():
    try:
        file = request.files['file'];
        import json;
        data = json.load(file);
        conn = sqlite3.connect(DB_FILE);
        c = conn.cursor()
        if 'groups' in data: c.execute("DELETE FROM groups"); [
            c.execute("INSERT INTO groups VALUES (?, ?)", (g['id'], g['name'])) for g in data['groups']]
        if 'courses' in data: c.execute("DELETE FROM courses"); [
            c.execute("INSERT INTO courses VALUES (?, ?, ?, ?, ?, ?)",
                      (i['series_id'], i['title'], i['platform'], i['last_updated'], i['group_id'], i.get('tags', '')))
            for i in data['courses']]
        if 'parts' in data: c.execute("DELETE FROM parts"); [c.execute("INSERT INTO parts VALUES (?, ?, ?, ?, ?, ?, ?)",
                                                                       (i['series_id'], i['p_index'], i['p_title'],
                                                                        i['current_time'], i['total_duration'],
                                                                        i['url'], i.get('bvid', ''))) for i in
                                                             data['parts']]
        if 'notes' in data: c.execute("DELETE FROM notes"); [c.execute("INSERT INTO notes VALUES (?, ?, ?, ?, ?, ?)",
                                                                       (i['id'], i['series_id'], i['p_index'],
                                                                        i['timestamp'], i['content'], i['created_at']))
                                                             for i in data['notes']]
        if 'daily_stats' in data: c.execute("DELETE FROM daily_stats"); [
            c.execute("INSERT INTO daily_stats VALUES (?, ?)", (i['date'], i['total_seconds'])) for i in
            data['daily_stats']]
        conn.commit();
        conn.close();
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"status": "error", "msg": str(e)}), 500


@server.route('/api/update_group', methods=['POST'])
def update_group():
    data = request.json;
    conn = sqlite3.connect(DB_FILE);
    conn.execute("UPDATE courses SET group_id = ? WHERE series_id = ?", (data['group_id'], data['series_id']));
    conn.commit();
    conn.close();
    return jsonify({"status": "ok"})


@server.route('/api/add_group', methods=['POST'])
def add_group():
    data = request.json;
    conn = sqlite3.connect(DB_FILE);
    conn.execute("INSERT INTO groups (name) VALUES (?)", (data['name'],));
    conn.commit();
    conn.close();
    return jsonify({"status": "ok"})


@server.route('/')
def index():
    # 使用 get_resource_path 确保打包后也能找到 html
    html_path = get_resource_path('dashboard.html')
    with open(html_path, 'r', encoding='utf-8') as f:
        return f.read()


def start_server():
    server.run(port=8899, threaded=True, debug=False, use_reloader=False)


if __name__ == '__main__':
    t = threading.Thread(target=start_server);
    t.daemon = True;
    t.start()
    webview.create_window("学习空间", "http://127.0.0.1:8899", width=1200, height=800); webview.start()