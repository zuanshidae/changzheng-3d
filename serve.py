#!/usr/bin/env python3
"""为长征三维课件提供本地静态服务。

可移植：ROOT 取自本文件所在目录，解压到任何位置都能直接运行，
        不再依赖任何机器上的绝对路径。
用法：  python3 serve.py            # 默认 8734 端口
        python3 serve.py 9000        # 指定端口
        PORT=9000 python3 serve.py   # 或用环境变量
"""
import json
import os
import re
import sys
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", "8734"))
# 情景再现视频目录：可用环境变量 LONGMARCH_VIDEOS 覆盖；/videos/ 映射到此目录
VIDEO_DIR = os.environ.get("LONGMARCH_VIDEOS", "/Users/lijunyan/Documents/长征/assets/videos")
VIDEO_EXT = (".mp4", ".webm", ".m4v", ".mov")

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def end_headers(self):
        # 禁用缓存，避免改代码后浏览器仍用旧脚本
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Pragma", "no-cache")
        super().end_headers()

    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        if path == "/videos/index.json":
            return self.video_index()
        if path.startswith("/videos/"):
            return self.video_file(path[len("/videos/"):])
        return super().do_GET()

    def video_index(self):
        files = []
        if os.path.isdir(VIDEO_DIR):
            files = sorted(f for f in os.listdir(VIDEO_DIR) if f.lower().endswith(VIDEO_EXT) and not f.startswith("."))
        body = json.dumps({"files": files}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def video_file(self, name):
        # 只允许目录内的单个文件名，拒绝 ../ 等路径穿越
        if not name or "/" in name or "\\" in name or name.startswith(".") or not name.lower().endswith(VIDEO_EXT):
            return self.send_error(404)
        fp = os.path.join(VIDEO_DIR, name)
        if not os.path.isfile(fp):
            return self.send_error(404)
        size = os.path.getsize(fp)
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        m = re.match(r"bytes=(\d*)-(\d*)$", rng or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else size - 1
            else:
                start = max(0, size - int(m.group(2)))
            end = min(end, size - 1)
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % size)
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        else:
            self.send_response(200)
        ctype = "video/webm" if name.lower().endswith(".webm") else "video/mp4"
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        try:
            with open(fp, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(1 << 20, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

if __name__ == "__main__":
    assert os.path.isfile(os.path.join(ROOT, "index.html")), "index.html missing at " + ROOT
    os.chdir(ROOT)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    sys.stderr.write("serving %s on 127.0.0.1:%d\n" % (ROOT, PORT))
    sys.stderr.flush()
    srv.serve_forever()
