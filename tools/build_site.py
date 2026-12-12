#!/usr/bin/env python3
"""生成可部署到 GitHub Pages 的静态站点目录（不含备份、截图、视频）。
用法: python3 tools/build_site.py [输出目录] [--with-videos]"""
import json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = os.path.abspath(args[0] if args else os.path.join(ROOT, "..", "changzhengai-site"))
WITH_VIDEOS = "--with-videos" in sys.argv
VIDEO_DIR = os.environ.get("LONGMARCH_VIDEOS", "/Users/lijunyan/Documents/长征/assets/videos")
DOMAIN = "changzhengai.top"

def skip(name):
    return ".bak" in name or name.startswith(".") or name.endswith(".pyc")

def copy_tree(rel):
    for d, dirs, files in os.walk(os.path.join(ROOT, rel)):
        dirs[:] = [x for x in dirs if not skip(x) and x != "__pycache__"]
        for f in files:
            if skip(f):
                continue
            src = os.path.join(d, f)
            dst = os.path.join(OUT, os.path.relpath(src, ROOT))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)

os.makedirs(OUT, exist_ok=True)
for item in os.listdir(OUT):          # 清理旧产物，保留 .git
    if item == ".git":
        continue
    p = os.path.join(OUT, item)
    shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)

for rel in ("lib", "data", "src", "assets"):
    copy_tree(rel)
shutil.copy2(os.path.join(ROOT, "index.html"), OUT)
shutil.copy2(os.path.join(ROOT, "长征三维课件-单文件版.html"), os.path.join(OUT, "single.html"))

files = []
os.makedirs(os.path.join(OUT, "videos"), exist_ok=True)
if WITH_VIDEOS and os.path.isdir(VIDEO_DIR):
    files = sorted(f for f in os.listdir(VIDEO_DIR) if f.lower().endswith(".mp4") and not f.startswith("."))
    for f in files:
        shutil.copy2(os.path.join(VIDEO_DIR, f), os.path.join(OUT, "videos", f))
with open(os.path.join(OUT, "videos", "index.json"), "w", encoding="utf-8") as fp:
    json.dump({"files": files}, fp, ensure_ascii=False)

with open(os.path.join(OUT, "CNAME"), "w") as fp:
    fp.write(DOMAIN + "\n")
open(os.path.join(OUT, ".nojekyll"), "w").close()
print("站点已生成:", OUT, "| 视频:", len(files), "个")
