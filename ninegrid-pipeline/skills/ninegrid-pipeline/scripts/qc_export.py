# -*- coding: utf-8 -*-
"""成片导出后的体检(四件套里能量化的三件 + 帧级异常扫描),结果写成一份报告。台词回验用 ASR 单独跑。
用法: python -I work/edit/qc_export.py <成片.mp4> [报告.txt]
检查:规格 / 黑帧 / 定格 / 响度与真峰值 / 采样峰值 / 近黑帧·单帧闪白·大跳变(应为设计内的切点)。"""
import array
import json
import math
import os
import re
import subprocess
import sys

f = sys.argv[1]
rep = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(f)[0] + "_qc.txt"
L = []


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


p = json.loads(sh(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f]).stdout)
v = next(s for s in p["streams"] if s["codec_type"] == "video")
a = next(s for s in p["streams"] if s["codec_type"] == "audio")
dur = float(p["format"]["duration"])
L.append(f"文件: {f}")
L.append(f"规格: {v['width']}x{v['height']} {v['r_frame_rate']} {v['codec_name']} {v.get('nb_frames')} 帧 | "
         f"音频 {a['codec_name']} {a['sample_rate']}Hz {a['channels']}ch | 时长 {dur:.2f}s | {int(p['format']['size']) / 1e6:.1f} MB")

r = sh(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-vf", "blackdetect=d=0.04:pix_th=0.05", "-an", "-f", "null", "-"])
blacks = re.findall(r"black_start:\S+", r.stderr)
L.append(f"黑帧段: {len(blacks)} {' '.join(blacks[:5])}")

r = sh(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-vf", "freezedetect=n=0.002:d=0.8", "-an", "-f", "null", "-"])
fr = re.findall(r"freeze_start: \S+", r.stderr)
L.append(f"定格段(≥0.8s): {len(fr)} {' '.join(fr[:5])}")

r = sh(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"])
tail = r.stderr[r.stderr.rfind("Summary:"):]
I = re.search(r"I:\s*(-?[\d.]+) LUFS", tail)
LRA = re.search(r"LRA:\s*(-?[\d.]+) LU", tail)
TP = re.search(r"Peak:\s*(-?[\d.]+) dBFS", tail)
L.append(f"响度: {I.group(1) if I else '?'} LUFS | LRA {LRA.group(1) if LRA else '?'} LU | 真峰值 {TP.group(1) if TP else '?'} dBTP"
         f"  (目标 -16 LUFS / ≤ -1 dBTP)")

r = sh(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-af", "volumedetect", "-vn", "-f", "null", "-"])
mean = re.search(r"mean_volume: (-?[\d.]+)", r.stderr)
mx = re.search(r"max_volume: (-?[\d.]+)", r.stderr)
L.append(f"采样电平: mean {mean.group(1) if mean else '?'} dB | max {mx.group(1) if mx else '?'} dB  (max ≤ -1 为无削波)")

r = sh(["ffprobe", "-v", "error", "-f", "lavfi", "-i", f"movie={f},signalstats",
        "-show_entries", "frame_tags=lavfi.signalstats.YAVG,lavfi.signalstats.YDIF", "-of", "csv=p=0"])
rows = [x.strip().split(",") for x in r.stdout.splitlines() if x.strip()]
y = [float(x[0]) for x in rows]
d = [float(x[1]) for x in rows]
fps = eval(v["r_frame_rate"])
dark = [round(i / fps, 2) for i, val in enumerate(y) if val < 25]
flash = [round(i / fps, 2) for i in range(1, len(y) - 1) if abs(y[i] - y[i - 1]) > 45 and abs(y[i] - y[i + 1]) > 45]
jumps = [round(i / fps, 2) for i in range(1, len(d)) if d[i] > 40]
L.append(f"帧扫描: 共 {len(y)} 帧 | 近黑帧 {len(dark)} {dark[:10]} | 单帧闪白 {len(flash)} {flash[:10]}")
L.append(f"  大跳变(切点/闪白, 应与分镜切点对应): {len(jumps)} → {jumps}")

tmp = os.path.join(os.environ.get("TEMP", "."), "qc_peak_scan.f32")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vn", "-f", "f32le", "-ac", "2", "-ar", "48000", tmp], check=True)
arr = array.array("f")
arr.frombytes(open(tmp, "rb").read())
os.remove(tmp)
n = len(arr) // 2
win = 2400
def _db(i):
    e = min(i + win, n)
    return 20 * math.log10(max(max(max(abs(arr[2 * j]), abs(arr[2 * j + 1])) for j in range(i, e)), 1e-9))


tops = sorted(((_db(i), i / 48000) for i in range(0, n, win)), reverse=True)[:5]
L.append("最响的 50ms 窗口: " + ", ".join(f"{t:.2f}s {db:.1f}dB" for db, t in tops))

ok = (not blacks) and (not fr) and (float(mx.group(1)) <= -0.9) and (not dark) and (not flash)
L.append("判定: " + ("PASS" if ok else "CHECK") + " (黑帧 0 / 定格 0 / 采样峰值 ≤ -0.9dB / 无近黑帧 / 无单帧闪白)")
txt = "\n".join(L)
open(rep, "w", encoding="utf-8").write(txt + "\n")
sys.stdout.buffer.write((txt + "\n").encode("utf-8"))
