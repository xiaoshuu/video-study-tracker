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
import socket
import logging
import traceback
import time

def get_resource_path(relative_path):
    """ 获取资源的绝对路径，兼容开发环境和打包后的 EXE 环境 """
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

def get_executable_dir():
    """ 获取 EXE 所在的真实目录 (用于存放数据库) """
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

DB_FILE = os.path.join(get_executable_dir(), 'study_data.db')

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS courses (series_id TEXT PRIMARY KEY, title TEXT, platform TEXT, last_updated TEXT, group_id INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS parts (series_id TEXT, p_index INTEGER, p_title TEXT, current_time REAL, total_duration REAL, url TEXT, bvid TEXT, PRIMARY KEY (series_id, p_index))''')
    c.execute('''CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, series_id TEXT, p_index INTEGER, timestamp REAL, content TEXT, created_at TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS daily_stats (date TEXT PRIMARY KEY, total_seconds REAL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS groups (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)''')

    c.execute("INSERT OR IGNORE INTO groups (id, name) VALUES (0, '未分类')")
    c.execute("INSERT OR IGNORE INTO groups (id, name) VALUES (1, '编程学习')")
    
    # 自动迁移：添加字段
    try: c.execute("ALTER TABLE courses ADD COLUMN tags TEXT DEFAULT ''")
    except: pass
    try: c.execute("ALTER TABLE groups ADD COLUMN sort_order INTEGER DEFAULT 0")
    except: pass
    
    # 自动迁移：给 courses 表添加 sort_order
    try: 
        c.execute("ALTER TABLE courses ADD COLUMN sort_order INTEGER DEFAULT 0")
        # 初始化：按 last_updated 倒序赋予初始顺序，防止顺序乱掉
        # SQLite 比较简单，这里简单处理，新加的默认0
    except: pass

    conn.commit()
    conn.close()

init_db()

server = Flask(__name__)
CORS(server)

# --- 辅助：抓取 B站 标题 + 分P列表 ---
def fetch_bilibili_data(bvid):
    try:
        url = f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}"
        headers = {'User-Agent': 'Mozilla/5.0'}
        res = requests.get(url, headers=headers, timeout=5)
        data = res.json()
        if data['code'] == 0:
            d = data['data']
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

# --- API: 手动添加课程 ---
@server.route('/api/manual_add_course', methods=['POST'])
def manual_add_course():
    url = request.json.get('url', '').strip()
    if not url: return jsonify({"status": "error", "msg": "链接不能为空"}), 400

    sid = ""
    title = "新添加课程 (请播放以刷新)"
    platform = "web"
    fetched_pages = []

    # 1. Bilibili
    bv_match = re.search(r'(BV\w+)', url)
    if bv_match:
        sid = bv_match.group(1)
        platform = "bilibili.com"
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

    conn = sqlite3.connect(DB_FILE); c = conn.cursor(); now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        # 添加新课程时，放到最前面 (sort_order = -1 或者 最小) 
        # 或者放到最后面，这里我们默认设为0，后续靠排序
        c.execute("INSERT OR IGNORE INTO courses (series_id, title, platform, last_updated, group_id, tags) VALUES (?, ?, ?, ?, 0, '')", (sid, title, platform, now))
        for page in fetched_pages:
            video_url = f"https://www.bilibili.com/video/{sid}?p={page['p_index']}"
            c.execute("INSERT OR IGNORE INTO parts (series_id, p_index, p_title, current_time, total_duration, url, bvid) VALUES (?, ?, ?, 0, ?, ?, '')", (sid, page['p_index'], page['p_title'], page['duration'], video_url))
        conn.commit(); return jsonify({"status": "ok", "series_id": sid, "msg": f"添加成功！已抓取 {len(fetched_pages)} 集"})
    except Exception as e: return jsonify({"status": "error", "msg": str(e)}), 500
    finally: conn.close()

# --- API: 获取首页数据 ---
@server.route('/api/data')
def get_data():
    conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    c.execute("SELECT total_seconds FROM daily_stats WHERE date=?", (today,)); r = c.fetchone()
    today_seconds = r['total_seconds'] if r else 0
    
    c.execute("SELECT * FROM groups ORDER BY sort_order ASC"); 
    groups = [dict(row) for row in c.fetchall()]
    
    # 🌟 修改：先按 sort_order 升序，如果顺序一样(比如都是0)，再按最后更新时间降序
    c.execute("SELECT * FROM courses ORDER BY sort_order ASC, last_updated DESC"); 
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
        c.execute("SELECT * FROM notes WHERE series_id=? ORDER BY p_index ASC, timestamp ASC", (course['series_id'],)); item['notes'] = [dict(row) for row in c.fetchall()]
        full_courses.append(item)
    conn.close()
    return jsonify({"today_seconds": today_seconds, "groups": groups, "courses": full_courses})

@server.route('/api/reorder_groups', methods=['POST'])
def reorder_groups():
    new_order_ids = request.json.get('ids', [])
    conn = sqlite3.connect(DB_FILE); c = conn.cursor()
    try:
        for index, gid in enumerate(new_order_ids):
            c.execute("UPDATE groups SET sort_order = ? WHERE id = ?", (index, gid))
        conn.commit(); return jsonify({"status": "ok"})
    except Exception as e: return jsonify({"status": "error", "msg": str(e)}), 500
    finally: conn.close()

@server.route('/api/reorder_courses', methods=['POST'])
def reorder_courses():
    # 接收 series_id 的列表
    new_order_sids = request.json.get('sids', [])
    conn = sqlite3.connect(DB_FILE); c = conn.cursor()
    try:
        # 在该分组内，重新分配 sort_order
        for index, sid in enumerate(new_order_sids):
            c.execute("UPDATE courses SET sort_order = ? WHERE series_id = ?", (index, sid))
        conn.commit(); return jsonify({"status": "ok"})
    except Exception as e: return jsonify({"status": "error", "msg": str(e)}), 500
    finally: conn.close()

# --- API: 更新课程元数据 (手动编辑) ---
@server.route('/api/update_course_meta', methods=['POST'])
def update_course_meta():
    data = request.json
    sid = data.get('series_id')
    title = data.get('title')
    tags = data.get('tags')
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    if title: c.execute("UPDATE courses SET title = ? WHERE series_id = ?", (title, sid))
    if tags is not None: c.execute("UPDATE courses SET tags = ? WHERE series_id = ?", (tags, sid))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})

# --- API: 手动更新进度 (右键菜单) ---
@server.route('/api/manual_update_progress', methods=['POST'])
def manual_update_progress():
    data = request.json
    sid = data.get('series_id')
    p_idx = data.get('p_index')
    action = data.get('action')

    if not sid or p_idx is None or not action:
        return jsonify({"status": "error", "msg": "参数错误"}), 400

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    try:
        if action == 'mark_done':
            c.execute("SELECT total_duration FROM parts WHERE series_id=? AND p_index=?", (sid, p_idx))
            row = c.fetchone()
            duration = row[0] if row and row[0] > 0 else 0
            target_time = duration
            if duration <= 0:
                target_time = 100
                c.execute("UPDATE parts SET total_duration = 100 WHERE series_id=? AND p_index=?", (sid, p_idx))
            c.execute("UPDATE parts SET current_time = ? WHERE series_id=? AND p_index=?", (target_time, sid, p_idx))

        elif action == 'mark_reset':
            c.execute("UPDATE parts SET current_time = 0 WHERE series_id=? AND p_index=?", (sid, p_idx))

        conn.commit()
        return jsonify({"status": "ok", "action": action})
    except Exception as e:
        return jsonify({"status": "error", "msg": str(e)}), 500
    finally:
        conn.close()

# --- API: 心跳 (核心逻辑修复) ---
@server.route('/api/heartbeat', methods=['POST'])
def heartbeat():
    data = request.json
    try:
        url = data.get('url', '')
        if 'search_query=' in url: return jsonify({"status": "ignored"}), 200
        
        sid = data.get('series_id') or url
        m_title = data.get('main_title') or '未知课程'
        if m_title in ['null', 'undefined']: m_title = '正在获取...'
        
        # 🌟 修复 Bug 1：从 URL 优先解析 P 参数，防止插件数据缺失导致默认回 1
        p_idx_raw = data.get('p_index')
        url_p_match = re.search(r'[?&]p=(\d+)', url)
        url_idx_match = re.search(r'[?&]index=(\d+)', url)
        
        if url_p_match:
            p_idx = int(url_p_match.group(1)) # 信任 URL 中的 p= 参数
        elif url_idx_match:
            p_idx = int(url_idx_match.group(1)) # 信任 URL 中的 index= 参数
        elif p_idx_raw:
            p_idx = int(p_idx_raw)
        else:
            p_idx = 1 # 实在找不到才默认为 1

        p_title = data.get('p_title') or f"第{p_idx}集"
        prog = float(data.get('progress', 0))
        dur = float(data.get('duration', 0))
        full_list = data.get('full_list', [])
        
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        today = datetime.datetime.now().strftime("%Y-%m-%d")

        c.execute("""
            INSERT INTO courses (series_id, title, platform, last_updated, group_id, tags) 
            VALUES (?, ?, ?, ?, 0, '') 
            ON CONFLICT(series_id) DO UPDATE SET 
                title = CASE 
                    WHEN title LIKE '%未知%' OR title LIKE '%新添加%' OR title LIKE '%待同步%' 
                    THEN ? 
                    ELSE title 
                END, 
                last_updated = ?
            """, (sid, m_title, data.get('platform', 'web'), now, m_title, now))
        
        # 更新当前分P
        c.execute("""
            INSERT INTO parts (series_id, p_index, p_title, current_time, total_duration, url) 
            VALUES (?, ?, ?, ?, ?, ?) 
            ON CONFLICT(series_id, p_index) DO UPDATE SET 
                p_title=?, current_time=?, total_duration=?, url=?
            """, (sid, p_idx, p_title, prog, dur, url, p_title, prog, dur, url))
        
        # 批量插入分P列表 (如果有)
        for ep in full_list:
            ep_url = ""
            ep_bvid = ep.get('bvid', '')
            if 'youtube' in data.get('platform', ''):
                ep_url = f"https://www.youtube.com/watch?v={ep_bvid}"
            elif 'bvid' in ep:
                ep_url = f"https://www.bilibili.com/video/{ep['bvid']}"
                
            c.execute("""
                INSERT OR IGNORE INTO parts (series_id, p_index, p_title, current_time, total_duration, url, bvid) 
                VALUES (?, ?, ?, 0, 0, ?, ?)
                """, (sid, ep['p_index'], ep['p_title'], ep_url, ep_bvid))
            
            # 更新列表中的分P标题 (不覆盖进度)
            c.execute("UPDATE parts SET p_title = ? WHERE series_id = ? AND p_index = ?", 
                      (ep['p_title'], sid, ep['p_index']))
        
        # 更新每日统计
        c.execute("INSERT OR IGNORE INTO daily_stats (date, total_seconds) VALUES (?, 0)", (today,))
        c.execute("UPDATE daily_stats SET total_seconds = total_seconds + 5 WHERE date=?", (today,))
        c.execute("SELECT total_seconds FROM daily_stats WHERE date=?", (today,))
        new_total = c.fetchone()[0]
        
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "today_seconds": new_total})
    except Exception as e:
        print(f"Heartbeat Error: {e}")
        return jsonify({"status": "error"}), 400

# --- API: 统计分析 ---
@server.route('/api/stats_analysis')
def stats_analysis():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    dates = []
    durations = []
    for i in range(6, -1, -1):
        date = (datetime.datetime.now() - datetime.timedelta(days=i)).strftime("%Y-%m-%d")
        c.execute("SELECT total_seconds FROM daily_stats WHERE date=?", (date,))
        r = c.fetchone()
        dates.append(date[5:])
        durations.append(round((r['total_seconds'] if r else 0) / 60, 1))
        
    heatmap_data = {}
    year_ago = (datetime.datetime.now() - datetime.timedelta(days=365)).strftime("%Y-%m-%d")
    c.execute("SELECT date, total_seconds FROM daily_stats WHERE date >= ?", (year_ago,))
    for r in c.fetchall(): 
        heatmap_data[r['date']] = round(r['total_seconds'] / 60, 1)
        
    c.execute("SELECT series_id, group_id FROM courses")
    courses = c.fetchall()
    group_stats = {}
    for course in courses:
        gid = course['group_id']
        sid = course['series_id']
        c.execute("SELECT sum(current_time) as s FROM parts WHERE series_id=?", (sid,))
        res = c.fetchone()
        sec = res['s'] if res['s'] else 0
        group_stats[gid] = group_stats.get(gid, 0) + sec
        
    c.execute("SELECT * FROM groups")
    all_groups = {row['id']: row['name'] for row in c.fetchall()}
    pie_labels = []
    pie_data = []
    for gid, seconds in group_stats.items():
        if seconds > 60: 
            pie_labels.append(all_groups.get(gid, '未知'))
            pie_data.append(round(seconds / 3600, 2))
            
    conn.close()
    return jsonify({"trend": {"dates": dates, "values": durations}, "heatmap": heatmap_data,
                    "pie": {"labels": pie_labels, "values": pie_data}})

# --- API: 笔记与分组操作 ---
@server.route('/api/add_note', methods=['POST'])
def add_note():
    data = request.json
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("INSERT INTO notes (series_id, p_index, timestamp, content, created_at) VALUES (?, ?, ?, ?, ?)",
                  (data['series_id'], int(data['p_index']), float(data['timestamp']), data['content'],
                   datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok"})
    except:
        return jsonify({"status": "error"}), 500

@server.route('/api/update_note', methods=['POST'])
def update_note():
    data = request.json
    conn = sqlite3.connect(DB_FILE)
    conn.execute("UPDATE notes SET content = ? WHERE id = ?", (data['content'], data['id']))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})

@server.route('/api/delete_note', methods=['POST'])
def delete_note():
    data = request.json
    conn = sqlite3.connect(DB_FILE)
    conn.execute("DELETE FROM notes WHERE id = ?", (data['id'],))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})

@server.route('/api/delete_course', methods=['POST'])
def delete_course():
    data = request.json
    sid = data.get('series_id')
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM courses WHERE series_id = ?", (sid,))
    c.execute("DELETE FROM parts WHERE series_id = ?", (sid,))
    c.execute("DELETE FROM notes WHERE series_id = ?", (sid,))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})

@server.route('/api/update_group', methods=['POST'])
def update_group():
    data = request.json
    conn = sqlite3.connect(DB_FILE)
    conn.execute("UPDATE courses SET group_id = ? WHERE series_id = ?", (data['group_id'], data['series_id']))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})

@server.route('/api/add_group', methods=['POST'])
def add_group():
    data = request.json
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # 获取当前最大序号
    c.execute("SELECT MAX(sort_order) FROM groups")
    max_order = c.fetchone()[0]
    if max_order is None: max_order = 0
    
    c.execute("INSERT INTO groups (name, sort_order) VALUES (?, ?)", (data['name'], max_order + 1))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})


@server.route('/api/delete_group', methods=['POST'])
def delete_group():
    data = request.json
    gid = data.get('id')

    # 保护机制：ID 0 (未分类) 绝对不能删
    if gid == 0:
        return jsonify({"status": "error", "msg": "默认分类不可删除"}), 400

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        # 1. 安全转移：把该组下的所有课程移动到 "未分类" (group_id = 0)
        c.execute("UPDATE courses SET group_id = 0 WHERE group_id = ?", (gid,))

        # 2. 删除分组
        c.execute("DELETE FROM groups WHERE id = ?", (gid,))

        conn.commit()
        return jsonify({"status": "ok"})
    except Exception as e:
        conn.rollback()
        return jsonify({"status": "error", "msg": str(e)}), 500
    finally:
        conn.close()

# --- 导出数据 (旧接口保留，但推荐使用 dialog 版本) ---
@server.route('/api/export_data')
def export_data():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    data = {}
    c.execute("SELECT * FROM courses")
    data['courses'] = [dict(row) for row in c.fetchall()]
    c.execute("SELECT * FROM parts")
    data['parts'] = [dict(row) for row in c.fetchall()]
    c.execute("SELECT * FROM notes")
    data['notes'] = [dict(row) for row in c.fetchall()]
    c.execute("SELECT * FROM groups")
    data['groups'] = [dict(row) for row in c.fetchall()]
    c.execute("SELECT * FROM daily_stats")
    data['daily_stats'] = [dict(row) for row in c.fetchall()]
    conn.close()
    response = jsonify(data)
    response.headers["Content-Disposition"] = "attachment; filename=study_backup.json"
    return response

# --- 导出数据 (调用原生系统对话框保存) ---
@server.route('/api/export_data_dialog', methods=['POST'])
def export_data_dialog():
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        groups = [dict(row) for row in c.execute("SELECT * FROM groups").fetchall()]
        courses = [dict(row) for row in c.execute("SELECT * FROM courses").fetchall()]
        for course in courses:
            sid = course['series_id']
            course['parts'] = [dict(row) for row in c.execute("SELECT * FROM parts WHERE series_id=? ORDER BY p_index", (sid,)).fetchall()]
            course['notes'] = [dict(row) for row in c.execute("SELECT * FROM notes WHERE series_id=? ORDER BY timestamp", (sid,)).fetchall()]
        
        full_data = {"groups": groups, "courses": courses, "export_date": datetime.datetime.now().isoformat()}
        json_str = json.dumps(full_data, indent=2, ensure_ascii=False)

        window = webview.windows[0]
        file_path_result = window.create_file_dialog(webview.SAVE_DIALOG, directory='', save_filename=f'study_backup_{datetime.datetime.now().strftime("%Y%m%d_%H%M")}.json', file_types=('JSON Data (*.json)', 'All files (*.*)'))
        
        actual_path = None
        if file_path_result:
            if isinstance(file_path_result, str): actual_path = file_path_result
            elif isinstance(file_path_result, (list, tuple)) and len(file_path_result) > 0: actual_path = file_path_result[0]

        if actual_path:
            with open(actual_path, 'w', encoding='utf-8') as f: f.write(json_str)
            return jsonify({"status": "ok", "msg": "导出成功"})
        else:
            return jsonify({"status": "cancel", "msg": "操作已取消"})
    except Exception as e:
        return jsonify({"status": "error", "msg": str(e)}), 500
    finally:
        if 'conn' in locals() and conn: conn.close()

# --- 导入数据 ---
@server.route('/api/import_data_dialog', methods=['POST'])
def import_data_dialog():
    try:
        window = webview.windows[0]
        file_path_result = window.create_file_dialog(webview.OPEN_DIALOG, directory='', file_types=('JSON Data (*.json)', 'All files (*.*)'))
        actual_path = None
        if file_path_result:
            if isinstance(file_path_result, str): actual_path = file_path_result
            elif isinstance(file_path_result, (list, tuple)) and len(file_path_result) > 0: actual_path = file_path_result[0]
        if not actual_path: return jsonify({"status": "cancel", "msg": "操作已取消"})

        with open(actual_path, 'r', encoding='utf-8') as f: data = json.load(f)
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        
        if 'groups' in data:
            for g in data['groups']: c.execute("INSERT OR REPLACE INTO groups (id, name) VALUES (?, ?)", (g['id'], g['name']))
        
        if 'courses' in data:
            for course in data['courses']:
                c.execute("INSERT OR REPLACE INTO courses (series_id, title, platform, last_updated, group_id, tags) VALUES (?, ?, ?, ?, ?, ?)",
                          (course['series_id'], course['title'], course['platform'], course['last_updated'], course.get('group_id', 0), course.get('tags', '')))
                if 'parts' in course:
                    for part in course['parts']:
                        c.execute("INSERT OR REPLACE INTO parts (series_id, p_index, p_title, current_time, total_duration, url, bvid) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                  (part['series_id'], part['p_index'], part['p_title'], part['current_time'], part['total_duration'], part.get('url', ''), part.get('bvid', '')))
                if 'notes' in course:
                    for note in course['notes']:
                        c.execute("INSERT OR REPLACE INTO notes (id, series_id, p_index, timestamp, content, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                                  (note.get('id'), note['series_id'], note['p_index'], note['timestamp'], note['content'], note['created_at']))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "msg": "导入成功"})
    except Exception as e:
        return jsonify({"status": "error", "msg": f"导入失败: {str(e)}"}), 500

@server.route('/')
def index():
    html_path = get_resource_path('dashboard.html')
    with open(html_path, 'r', encoding='utf-8') as f: return f.read()

# 固定端口，保证浏览器插件能连接
SERVER_PORT = 8899

def is_port_in_use(port):
    """ 检测端口是否被占用 """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('127.0.0.1', port))
            return False
        except OSError:
            return True

def verify_server_ready(port):
    """ 轮询检测后端是否启动成功 """
    url = f"http://127.0.0.1:{port}/api/data" # 检测一个轻量接口
    for _ in range(50): # 尝试 50 次，每次 0.1 秒，共 5 秒
        try:
            requests.get(url, timeout=1)
            return True
        except:
            time.sleep(0.1)
    return False

def start_server(port):
    try:
        logging.info(f"Attempting to start server on port {port}...") 
        server.run(port=port, threaded=True, debug=False, use_reloader=False)
    except Exception as e:
        error_msg = f"Server Startup Failed: {str(e)}\n{traceback.format_exc()}"
        logging.error(error_msg)
        print(error_msg)

if __name__ == '__main__':
    # 配置日志
    log_path = os.path.join(get_executable_dir(), 'error.log')
    logging.basicConfig(
        filename=log_path,
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    logging.info("========== 应用启动 ==========")
    logging.info(f"数据库路径: {DB_FILE}")
    logging.info(f"日志路径: {log_path}")

    try:
        # 1. 检测端口是否被占用
        if is_port_in_use(SERVER_PORT):
            logging.warning(f"端口 {SERVER_PORT} 已被占用，可能是上次未正常退出")
            # 尝试连接看是不是自己的旧实例
            try:
                test_resp = requests.get(f"http://127.0.0.1:{SERVER_PORT}/api/data", timeout=1)
                if test_resp.status_code == 200:
                    logging.info("检测到已有实例运行，直接打开窗口")
                    # 已有实例在运行，直接打开窗口连接它
                    window = webview.create_window("学习空间", f"http://127.0.0.1:{SERVER_PORT}", width=1200, height=800)
                    webview.start()
                    sys.exit(0)
            except:
                logging.error(f"端口 {SERVER_PORT} 被其他程序占用，请关闭占用程序后重试")
                # 显示错误窗口
                window = webview.create_window("学习空间 - 启动失败", 
                    html=f"<div style='text-align:center; margin-top:15%; font-family:sans-serif;'><h1>⚠️ 启动失败</h1><p>端口 {SERVER_PORT} 被占用</p><p>请检查是否有其他程序占用该端口，或重启电脑后重试。</p></div>", 
                    width=500, height=300)
                webview.start()
                sys.exit(1)
        
        # 2. 启动 Flask 服务
        logging.info(f"正在启动服务，端口: {SERVER_PORT}")
        t = threading.Thread(target=start_server, args=(SERVER_PORT,))
        t.daemon = True
        t.start()
        
        # 3. 延迟启动窗口逻辑
        def delayed_start(window):
            logging.info("窗口已创建，等待后端就绪...")
            if verify_server_ready(SERVER_PORT):
                logging.info("后端就绪，加载主页面")
                window.load_url(f"http://127.0.0.1:{SERVER_PORT}")
            else:
                logging.error("后端启动超时")
                window.load_html("<div style='text-align:center; margin-top:15%; font-family:sans-serif;'><h1>⚠️ 启动失败</h1><p>无法连接到后台服务</p><p>请查看 error.log 日志文件获取详细信息。</p></div>")

        # 4. 创建窗口，先显示 Loading
        window = webview.create_window("学习空间", html="<h1 style='text-align:center; margin-top: 20%; font-family: sans-serif;'>正在初始化数据库...</h1>", width=1200, height=800)
        webview.start(func=delayed_start, args=(window,))
        logging.info("应用正常退出")
        
    except Exception as e:
        error_msg = f"Main Process Error: {str(e)}\n{traceback.format_exc()}"
        logging.error(error_msg)
        print(error_msg)