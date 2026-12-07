#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成长征课件所需的中国区域真实高程网格。
高程来源: AWS Terrain Tiles (Terrarium) 公开全球 DEM 栅格,
         融合 SRTM / ASTER GDEM / NASA 等公开测量数据, 纯自然地理数据,
         不含任何行政区划或国界信息。
处理方式: 一次性下载所需瓦片 -> 双线性重采样为等经纬网格 -> 量化为单字节。
产出: data/dem.js (同步内嵌 base64, 页面运行时不发起任何网络请求)
行政边界仍使用国内合规 DataV 省级 GeoJSON (含台湾省 / 南海诸岛 / 九段线)。
"""
import math, os, struct, zlib, base64, urllib.request, tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'dem.js')
# 用系统临时目录，避免硬编码本机路径，源码包解压到任何位置都能运行
TILE_DIR = os.path.join(tempfile.gettempdir(), 'lm_dem_tiles')
os.makedirs(TILE_DIR, exist_ok=True)

Z = 5
N = 256 * (1 << Z)
LON0, LON1, LAT0, LAT1 = 73.0, 136.0, 3.0, 54.0
STEP = 0.1
UNIT = 36.0                      # 每级 36 米, 254 级覆盖 9144 米
NX = int(round((LON1 - LON0) / STEP)) + 1
NY = int(round((LAT1 - LAT0) / STEP)) + 1


def merc_px(lon, lat):
    gx = (lon + 180.0) / 360.0 * N
    s = math.sin(math.radians(max(-85.0, min(85.0, lat))))
    gy = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * N
    return gx, gy


x0, _ = merc_px(LON0, LAT0)
x1, _ = merc_px(LON1, LAT1)
_, ytop = merc_px(0, LAT1)
_, ybot = merc_px(0, LAT0)
TX0, TX1 = int(x0 // 256), int(x1 // 256)
TY0, TY1 = int(ytop // 256), int(ybot // 256)
print('tiles x=%d..%d y=%d..%d total=%d' % (TX0, TX1, TY0, TY1, (TX1 - TX0 + 1) * (TY1 - TY0 + 1)))


def fetch(t):
    tx, ty = t
    path = os.path.join(TILE_DIR, '%d_%d.png' % (tx, ty))
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return t, path
    url = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png' % (Z, tx, ty)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=30) as r:
                buf = r.read()
            with open(path, 'wb') as f:
                f.write(buf)
            return t, path
        except Exception as e:
            if attempt == 2:
                print('FAIL', t, e)
                return t, None
    return t, None


tiles_req = [(x, y) for y in range(TY0, TY1 + 1) for x in range(TX0, TX1 + 1)]
with ThreadPoolExecutor(max_workers=8) as ex:
    results = list(ex.map(fetch, tiles_req))
print('downloaded', sum(1 for _, p in results if p))


def decode_png(buf):
    """纯标准库解码 8bit 非隔行 PNG, 返回 (w,h,bpp,raw)"""
    pos, idat, w, h, ct = 8, b'', 0, 0, 0
    while pos + 12 <= len(buf):
        ln = struct.unpack('>I', buf[pos:pos + 4])[0]
        typ = buf[pos + 4:pos + 8]
        data = buf[pos + 8:pos + 8 + ln]
        if typ == b'IHDR':
            w, h, bd, ct = struct.unpack('>IIBB', data[:10])
        elif typ == b'IDAT':
            idat += data
        elif typ == b'IEND':
            break
        pos += 12 + ln
    raw = zlib.decompress(idat)
    bpp = {0: 1, 2: 3, 4: 2, 6: 4}[ct]
    stride = w * bpp
    out = bytearray(h * stride)
    prev = bytearray(stride)
    p = 0
    for yy in range(h):
        ft = raw[p]; p += 1
        line = bytearray(raw[p:p + stride]); p += stride
        if ft == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif ft == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif ft == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pp = a + b - c
                pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        out[yy * stride:(yy + 1) * stride] = line
        prev = line
    return w, h, bpp, bytes(out)


TILES = {}
for t, path in results:
    if not path:
        continue
    with open(path, 'rb') as f:
        buf = f.read()
    try:
        w, h, bpp, raw = decode_png(buf)
        TILES[t] = (w, h, bpp, raw)
    except Exception as e:
        print('decode fail', t, e)
print('decoded tiles', len(TILES))


def tile_h(tx, ty, fx, fy):
    e = TILES.get((tx, ty))
    if not e:
        return 0.0
    w, h, bpp, raw = e
    ix = max(0, min(w - 1, int(fx)))
    iy = max(0, min(h - 1, int(fy)))
    ix2 = min(w - 1, ix + 1)
    iy2 = min(h - 1, iy + 1)
    dx, dy = fx - ix, fy - iy

    def px(xx, yy):
        o = (yy * w + xx) * bpp
        r, g, b = raw[o], raw[o + 1], raw[o + 2] if bpp >= 3 else 0
        return r * 256 + g + b / 256.0 - 32768

    a = px(ix, iy) * (1 - dx) * (1 - dy)
    b = px(ix2, iy) * dx * (1 - dy)
    c = px(ix, iy2) * (1 - dx) * dy
    d = px(ix2, iy2) * dx * dy
    return a + b + c + d


def elevation(lon, lat):
    gx, gy = merc_px(lon, lat)
    tx, ty = int(gx // 256), int(gy // 256)
    return tile_h(tx, ty, gx - tx * 256, gy - ty * 256)


grid = bytearray(NX * NY)
vmax = 0
hmax = 0.0
for j in range(NY):
    lat = LAT1 - j * STEP
    for i in range(NX):
        lon = LON0 + i * STEP
        hm = elevation(lon, lat)
        if hm > hmax:
            hmax = hm
        v = int(round(hm / UNIT)) if hm > 0 else 0
        if v > 254:
            v = 254
        grid[j * NX + i] = v
        if v > vmax:
            vmax = v
    if j % 100 == 0:
        print('row', j, '/', NY)

b64 = base64.b64encode(bytes(grid)).decode('ascii')
with open(OUT, 'w') as f:
    f.write('/* 真实高程网格 (公开全球 DEM 重采样, 量化 %g 米/级), 同步内嵌, 无网络请求 */\n' % UNIT)
    f.write('const DEM = {\n')
    f.write('  nx: %d, ny: %d, lon0: %g, lon1: %g, lat0: %g, lat1: %g, step: %g, unit: %g,\n'
            % (NX, NY, LON0, LON1, LAT0, LAT1, STEP, UNIT))
    f.write('  data: "%s"\n' % b64)
    f.write('};\n')

print('grid %dx%d = %d cells, max %.0f m (level %d)' % (NX, NY, NX * NY, hmax, vmax))
print('base64 KB:', len(b64) // 1024, '->', OUT)
# 若干校验点
for name, lon, lat in [('珠峰', 86.93, 27.99), ('夹金山', 102.75, 30.75),
                       ('遵义', 106.93, 27.71), ('瑞金', 116.03, 25.88),
                       ('吴起', 108.18, 36.93), ('上海', 121.47, 31.23)]:
    print('  %s %.0f m' % (name, elevation(lon, lat)))
