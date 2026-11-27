# -*- coding: utf-8 -*-
"""FableCut 导出件的收尾:真峰值限制到 -1 dBTP(视频流原样拷贝),然后跑 qc_export 出报告。
为什么需要:FableCut 导出做响度归一但不限制真峰值,个别很陡的辅音起音(实测「记」的塞擦音)会被推到 +1.8~+2.4 dBTP
——导出自检报过线。不要去动源素材的字头,在成片上过一级限制器即可,响度基本不变。
做法:4 倍过采样 → alimiter(lookahead 4ms,不做自动增益)→ 回 48k。
用法: python -I finalize_export.py <导出.mp4> <成片.mp4> [限制 dBTP,默认 -1.5]
默认取 -1.5 而不是 -1:限制器作用在 PCM 上,之后的 AAC 编码会把峰值再抬 0.3~0.7 dB,留这点余量成片实测才稳在 ≤ -1。"""
import os
import subprocess
import sys

src, dst = sys.argv[1], sys.argv[2]
tp = float(sys.argv[3]) if len(sys.argv) > 3 else -1.5
limit = 10 ** (tp / 20)
os.makedirs(os.path.dirname(os.path.abspath(dst)) or ".", exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af",
                f"aresample=192000,alimiter=limit={limit:.4f}:attack=4:release=60:level=disabled,aresample=48000",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", dst], check=True)
print("finalized ->", dst)
subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "qc_export.py"), dst])
