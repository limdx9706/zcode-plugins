# -*- coding: utf-8 -*-
"""拼接连续性体检(拼接处有没有"人物位置/姿态突变")。

**不靠 timeline_map 定位切点**——映射是按段长累加算出来的,和母版里画面的真实跳变帧有固定偏差
(task3 实测晚 2 帧:标称 13.950s,画面实际在 14.042s 才跳)。按映射去抽"切点两侧帧"会抽到跳变**之前**的两帧,
看起来当然连续——这就是 13.95s 的硬伤连过三轮验收没被发现的原因。

做法:对成片**逐帧差分**,找出所有"与前一帧差异很大"的帧(= 真实的视觉跳变),在每个跳变帧上出三联图:
    左 = 跳变前最后一帧 A   中 = 跳变后第一帧 B   右 = 半透明重叠(A、B 各 50%)+ 差异染品红
判据是**人眼看右图**:同一人物出现第二个轮廓(重影 / 品红描出的人形)= 拼接没剪干净。
换镜头(景别、场景明显不同)的重影不算缺陷——那是正常剪辑;要抓的是"看起来还是同一个场景/机位,
人物却瞬移、换姿势、换衣服"的裸硬切。

数值只用来**找**跳变帧(相邻帧 MAD 超阈值),不用来**判**好坏:全画面均值对"同背景、人物姿态突变"不敏感
(同背景人物突变时均值很低)。连续多帧超阈值 = 快速运动/闪光,不是跳变;单帧孤立超阈值 = 切点。

用法: python -I seam_check.py <成片.mp4> <出图目录(必须是新的空目录)> [--thr 12] [--range T0 T1] [--map timeline_map.json]
    --map 可选:在表里对照每个跳变与最近的标称切点,看偏差几帧。
注意:读图工具按路径缓存图片——**每轮换新的出图目录**,否则会读回上一轮的旧图。"""
import argparse
import io
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

FPS = 24
W = 640                                   # 三联图里每格的宽度
ap = argparse.ArgumentParser()
ap.add_argument("mp4")
ap.add_argument("outdir")
ap.add_argument("--thr", type=float, default=35.0, help="相邻帧 MAD 超过它算视觉跳变(切点普遍 > 40,运动帧 12-30)")
ap.add_argument("--range", nargs=2, type=float, default=None, metavar=("T0", "T1"), help="只扫这段时间(秒)")
ap.add_argument("--map", default="", help="timeline_map.json(可选):对照标称切点,看偏差")
a = ap.parse_args()
if os.path.isdir(a.outdir) and os.listdir(a.outdir):
    sys.exit("出图目录不是空的,为避免读回缓存旧图请换一个新目录: " + a.outdir)
os.makedirs(a.outdir, exist_ok=True)

probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
                                   "-show_entries", "stream=nb_read_frames,r_frame_rate", "-of", "json", a.mp4],
                                  capture_output=True, text=True).stdout)
num, den = probe["streams"][0]["r_frame_rate"].split("/")
assert abs(int(num) / int(den) - FPS) < 0.01, "本脚本按 24fps 写的,该视频是 %s/%s" % (num, den)
N = int(probe["streams"][0]["nb_read_frames"])

# 一次性把整片解码成小图序列(算相邻帧 MAD 用);要出图的帧再按帧号取全分辨率
small = np.frombuffer(subprocess.run(
    ["ffmpeg", "-v", "error", "-i", a.mp4, "-vf", "scale=320:180", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
    capture_output=True).stdout, dtype=np.uint8).reshape(-1, 180, 320, 3).astype(np.float32)
assert small.shape[0] == N, (small.shape, N)
dmad = np.abs(small[1:] - small[:-1]).mean(axis=(1, 2, 3))      # dmad[i] = 帧 i+1 相对帧 i 的差异

_cache = {}


def frame_by_index(n):
    """按绝对帧号精确取一帧(整片解码 + select),不依赖 -ss 的 seek 精度。"""
    if n in _cache:
        return _cache[n]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.mp4, "-vf", "select=eq(n\\,%d)" % n, "-frames:v", "1",
                          "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    im = Image.open(io.BytesIO(raw)).convert("RGB") if raw else None
    _cache[n] = im
    return im


# ---------- 自检:全分辨率按帧号取的帧,必须和小图序列的对应帧一致 ----------
k = min(5, N - 1)
fk = frame_by_index(k)
assert fk is not None, "取帧失败"
err = float(np.abs(np.asarray(fk.resize((320, 180)), np.float32) - small[k]).mean())
assert err < 5.0, "按帧号取到的全分辨率帧与解码序列对不上(MAD %.1f)——取帧错位" % err
print("[自检] 成片 %d 帧 / %.3fs;帧 %d 全分辨率与解码序列一致(误差 %.2f)—— 取帧正常" % (N, N / FPS, k, err))

# ---------- 找真实的视觉跳变帧:孤立的大跳变 ----------
# 两条:① 与前一帧的 MAD 超过 --thr;② 是局部最大(前后各 2 帧内没有更大的)——把快速运动/闪光的连续高差分排除掉,
# 只留下"一帧之内画面换了"的切点。24fps 下实拍切点 MAD 普遍 > 40,运动帧多在 12–30。
rng = range(1, N) if not a.range else range(max(1, int(a.range[0] * FPS)), min(N, int(a.range[1] * FPS)))
jumps = [i + 1 for i in rng
         if i < len(dmad) and dmad[i] > a.thr and dmad[i] == dmad[max(0, i - 2):i + 3].max()]

nominal = []
if a.map:
    tm = json.load(open(a.map, encoding="utf-8"))
    lst = sorted(tm["segments"], key=lambda s: s["tl_in"])
    for p, q in zip(lst, lst[1:]):
        if p["clip"] != q["clip"] or abs(q["src_in"] - p["src_out"]) > 1e-6:
            nominal.append((q["tl_in"], "%s.%s->%s.%s" % (p["clip"], p["src_out"], q["clip"], q["src_in"])))
nominal.sort()


def nearest_nominal(t):
    best = None
    for nt, lab in nominal:
        d = abs(nt - t)
        if best is None or d < best[0]:
            best = (d, nt, lab)
    return best


print("")
print("逐帧差分:相邻帧 MAD > %g 的帧(视觉跳变)共 %d 处" % (a.thr, len(jumps)))
hdr = "%2s %5s %8s  %6s" % ("#", "帧", "时间线", "MAD")
if nominal:
    hdr += "  %8s %6s  %s" % ("标称切点", "偏差帧", "标称(片.源出->片.源入)")
print(hdr)
for i, n in enumerate(jumps):
    t = n / FPS
    line = "%2d %5d %8.3f  %6.1f" % (i, n, t, dmad[n - 1])
    if nominal:
        d, nt, lab = nearest_nominal(t)
        line += "  %8.3f %6d  %s" % (nt, round((t - nt) * FPS), lab)
    print(line)

    fa, fb = frame_by_index(n - 1), frame_by_index(n)
    if fa is None or fb is None:
        print("      取帧失败(帧 %d/%d)" % (n - 1, n))
        continue
    sa = fa.resize((W, round(fa.height * W / fa.width)))
    sb = fb.resize((W, round(fb.height * W / fb.width)))
    ov = Image.blend(sa, sb, 0.5)
    dm = np.abs(np.asarray(sa, np.float32) - np.asarray(sb, np.float32)).max(axis=2) > 40
    ova = np.asarray(ov).copy()
    ova[dm] = (255, 0, 200)                 # 差异像素染品红
    sheet = Image.new("RGB", (W * 3 + 16, sa.height + 26), (20, 20, 20))
    sheet.paste(sa, (0, 26))
    sheet.paste(sb, (W + 8, 26))
    sheet.paste(Image.fromarray(ova), (W * 2 + 16, 26))
    ImageDraw.Draw(sheet).text((4, 5), "#%d  frame %d  t=%.3fs   before | after | overlay + diff in magenta" % (i, n, t),
                               fill=(255, 255, 0))
    sheet.save(os.path.join(a.outdir, "seam_%02d_%05dms.png" % (i, int(round(t * 1000)))))

print("")
print("出图 %d 张 -> %s" % (len(jumps), a.outdir))
print("逐张看右图:同一人物出现第二个轮廓(重影/品红人形)= 拼接没剪干净。换镜头的重影不算。")
print("连续多帧超阈值 = 快速运动/闪光;孤立一两帧 = 切点,重点看。MAD 只用来找,不用来判。")
