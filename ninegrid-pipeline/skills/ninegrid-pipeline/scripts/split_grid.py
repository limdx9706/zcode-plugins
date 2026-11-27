# -*- coding: utf-8 -*-
"""九宫格分镜板 → 9 张单格(关键帧素材)。

用法:
  python -I split_grid.py <分镜板.png> --prefix A --out-dir <单格目录> [--margin 3]

--margin:每格四边再裁掉的像素,用来去掉分格线(1672×941 的板,格 557×314,margin=3 → 551×308,
即 task1 交付单格的实际尺寸)。
命名 <prefix>01..09(行优先:左→右、上→下),对应节拍 P01..P09。"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import utf8_stdout  # noqa: E402


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("--prefix", required=True, help="格名前缀,如 A → A01..A09")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--rows", type=int, default=3)
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--margin", type=int, default=3)
    a = ap.parse_args()
    from PIL import Image
    im = Image.open(a.board).convert("RGB")
    W, H = im.size
    cw, ch = W / a.cols, H / a.rows
    os.makedirs(a.out_dir, exist_ok=True)
    n = 0
    for r in range(a.rows):
        for c in range(a.cols):
            n += 1
            box = (round(c * cw) + a.margin, round(r * ch) + a.margin,
                   round((c + 1) * cw) - a.margin, round((r + 1) * ch) - a.margin)
            cell = im.crop(box)
            out = os.path.join(a.out_dir, f"{a.prefix}{n:02d}.png")
            cell.save(out)
            print(f"{a.prefix}{n:02d}  {cell.size[0]}x{cell.size[1]}  -> {out}")
    print(f"==== {n} 格切出 ====")


if __name__ == "__main__":
    main()
