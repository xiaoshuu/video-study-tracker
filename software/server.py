import json
import sqlite3
import datetime
import os
from http.server import HTTPServer, BaseHTTPRequestHandler

# --- 配置区 ---
PORT = 8899
DB_FILE = 'study_data.db'


# --- 数据库初始化 ---
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # 创建视频进度表
    c.execute('''
              CREATE TABLE IF NOT EXISTS video_progress
              (
                  url
                  TEXT
                  PRIMARY
                  KEY,
                  platform
                  TEXT,
                  title
                  TEXT,
                  current_time
                  REAL,
                  total_duration
                  REAL,
                  last_updated
                  TEXT
              )
              ''')
    conn.commit()
    conn.close()


# 启动时确保数据库存在
init_db()


class FullStackHandler(BaseHTTPRequestHandler):

    # 1. 处理浏览器的跨域预检 (CORS)
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    # 2. 处理 GET 请求 (网页 + 获取历史)
    def do_GET(self):
        # A. 如果访问根目录，直接把 index.html 发给浏览器
        if self.path == '/' or self.path == '/index.html':
            if os.path.exists('index.html'):
                self.send_response(200)
                self.send_header('Content-type', 'text/html; charset=utf-8')
                self.end_headers()
                with open('index.html', 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"Error: index.html not found in this folder!")
            return

        # B. 如果是获取 API 数据
        if self.path.startswith('/api/history'):
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            # 拿最近看的10条
            c.execute(
                'SELECT title, current_time, total_duration, url, last_updated FROM video_progress ORDER BY last_updated DESC LIMIT 10')
            rows = c.fetchall()
            conn.close()

            # 组装数据
            history = []
            for row in rows:
                history.append({
                    "title": row[0],
                    "progress": row[1],
                    "total": row[2],
                    "url": row[3],
                    "last_watched": row[4]
                })

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(history).encode('utf-8'))
            return

    # 3. 处理 POST 请求 (接收插件数据)
    def do_POST(self):
        if self.path == '/api/heartbeat':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)

            try:
                data = json.loads(post_data.decode('utf-8'))

                # 强转数字，防止 NaN 错误
                prog = float(data.get('progress', 0))
                dur = float(data.get('duration', 0))
                title = data.get('title', '无标题')

                conn = sqlite3.connect(DB_FILE)
                c = conn.cursor()
                now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                # 存入数据库
                c.execute('''
                    INSERT OR REPLACE INTO video_progress 
                    (url, platform, title, current_time, total_duration, last_updated)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (data.get('url'), data.get('platform'), title, prog, dur, now_str))

                conn.commit()
                conn.close()

                print(f"[{now_str}]  已记录: {title[:10]}... -> {int(prog)}秒")

                self.send_response(200)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "ok"}).encode('utf-8'))

            except Exception as e:
                print(f" 数据错误: {e}")
                self.send_response(500)
                self.end_headers()


if __name__ == '__main__':
    print("=" * 40)
    print(f" 全功能服务器已启动: http://localhost:{PORT}")
    print(" 请直接点击上面的链接查看界面，不要双击html文件！")
    print("=" * 40)
    server = HTTPServer(('localhost', PORT), FullStackHandler)
    server.serve_forever()