# -*- coding: utf-8 -*-
"""逐帧出图(审片用)。两种模式:
  sheet: 按固定步长抽一串帧,拼成联络表(每格半分辨率,默认 4 列 × 6 行 = 24 帧一张)
         python -I qc_frames.py sheet <视频> <出图前缀> [t0 t1 步长] [--cols N] [--scale S]
  tile : 指定时刻的全分辨率帧拼图(看细节/道具放大)
         python -I qc_frames.py tile <视频> <出图.png> t1 t2 … [--cols N] [--crop w:h:x:y] [--scale S]
读图工具按路径缓存图片:同一标签不要复用,重抽后换新文件名,否则会读回旧图。"""
import io
import os
import subprocess
import sys

from PIL import Image, ImageDraw


def grab(mp4, t, crop=None, scale=1.0):
    vf = ("crop=" + crop if crop else "null") + (f",scale=iw*{scale}:ih*{scale}" if scale != 1.0 else "")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", mp4, "-frames:v", "1", "-vf", vf,
                          "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    if not raw:
        return None
    return Image.open(io.BytesIO(raw)).convert("RGB")


def stamp(im, t):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 78, 20), fill=(0, 0, 0))
    d.text((4, 4), f"{t:.2f}s", fill=(255, 255, 0))
    return im


def opt(args, name, default, cast):
    if name in args:
        i = args.index(name)
        val = cast(args[i + 1])
        del args[i:i + 2]
        return val
    return default


def main():
    args = sys.argv[1:]
    cols = opt(args, "--cols", 4, int)
    scale = opt(args, "--scale", None, float)
    crop = opt(args, "--crop", None, str)
    mode, mp4 = args[0], args[1]
    if not os.path.isfile(mp4):                 # 路径错了要报错,不能静默产出空结果
        sys.exit("视频不存在: " + mp4)
    if mode == "sheet":
        out_prefix, rest = args[2], args[3:]
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                                   capture_output=True, text=True).stdout.strip() or 0)
        t0 = float(rest[0]) if len(rest) > 0 else 0.0
        t1 = min(float(rest[1]) if len(rest) > 1 else dur, dur)
        step = float(rest[2]) if len(rest) > 2 else 0.25
        scale = scale or 0.5
        times = []
        t = t0
        while t < t1 - 1e-6:
            times.append(t)
            t += step
        per = cols * 6
        os.makedirs(os.path.dirname(os.path.abspath(out_prefix)) or ".", exist_ok=True)
        for page in range((len(times) + per - 1) // per):
            cells = [c for c in (stamp(im, tt) if im else None for tt, im in
                                 ((tt, grab(mp4, tt, scale=scale)) for tt in times[page * per:(page + 1) * per])) if c]
            w, h = cells[0].size
            sheet = Image.new("RGB", (w * cols, h * ((len(cells) + cols - 1) // cols)), (30, 30, 30))
            for i, im in enumerate(cells):
                sheet.paste(im, ((i % cols) * w, (i // cols) * h))
            out = f"{out_prefix}_{page + 1}.png"
            sheet.save(out)
            print(out, sheet.size, "frames", len(cells))
    elif mode == "tile":
        out, times = args[2], [float(x) for x in args[3:]]
        scale = scale or 1.0
        frames = []
        for t in times:
            im = grab(mp4, t, crop, scale)
            if im is not None:
                frames.append(stamp(im, t))
        w, h = frames[0].size
        sheet = Image.new("RGB", (w * cols, h * ((len(frames) + cols - 1) // cols)), (0, 0, 0))
        for i, im in enumerate(frames):
            sheet.paste(im, ((i % cols) * w, (i // cols) * h))
        os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
        sheet.save(out)
        print(out, sheet.size, "frames", len(frames))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
