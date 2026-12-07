#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把源码版 index.html 内联合并为「双击即可打开」的单文件成品。

源码包里 index.html 通过相对路径引用 8 个本地脚本；本脚本把它们内联，
产出一个零外部依赖、可直接分享的 .html。改完代码后运行一次即可同步成品。

用法：  python3 tools/build_single.py
        python3 tools/build_single.py 输出文件.html
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, 'index.html')
DEFAULT_OUT = os.path.join(ROOT, '长征三维课件-单文件版.html')


def build(out_path):
    with open(INDEX, 'r', encoding='utf-8') as f:
        html = f.read()

    count = [0]

    def inline(m):
        rel = m.group(1)
        src_path = os.path.join(ROOT, rel)
        if not os.path.isfile(src_path):
            raise FileNotFoundError('缺少依赖脚本: ' + rel)
        with open(src_path, 'r', encoding='utf-8') as sf:
            code = sf.read()
        # 防止脚本内容里出现 </script> 提前闭合内联块
        code = code.replace('</script', '<\\/script')
        count[0] += 1
        return '<script>\n' + code + '\n</script>'

    out = re.sub(r'<script src="([^"]+)"></script>', inline, html)
    if count[0] != 8:
        raise RuntimeError('应内联 8 个脚本，实际 %d 个；请检查 index.html 的 script 标签' % count[0])

    # 内联后不应再残留任何外部依赖
    left = re.findall(r'<script[^>]+src=', out)
    if left:
        raise RuntimeError('仍残留外部脚本引用: %r' % left)

    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(out)
    return out_path, os.path.getsize(out_path), count[0]


if __name__ == '__main__':
    target = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    path, size, n = build(target)
    print('已生成: %s' % path)
    print('大小: %d 字节，内联 %d 个脚本，零外部依赖' % (size, n))
