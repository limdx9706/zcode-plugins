# -*- coding: utf-8 -*-
"""入口 B:九宫格分镜板与单格图已经准备好时,把它们收进 task 并校验。

两种情形:
  1. 板 + 单格都给  → 逐格比对"单格是否真出自这张板",不合格报错(防止拿错板/错格/旧版)
  2. 只给板          → --split-missing 直接从板裁出缺的格(margin 去分格线)

用法:
  python -I ingest_cells.py --boards <板.png 或目录> --cells <给定单格目录> \
      --out-boards <task>/work/boards --out-cells <task>/work/cells \
      [--split-missing] [--margin 3] [--tolerance 8] [--allow-mismatch] [--dry-run]

命名约定:每张板一个前缀(A/B/C…,取自文件名首个字母片段,或用 --prefix 指定),
单格 A01…A09(行优先)。收进 task 后统一成这个名字。

校验口径:单格与板对应格都降采样到 96×54 灰度再比平均绝对差(容忍裁切 margin 的几像素差异);
差值超过 --tolerance 判为"不是这张板的这一格"。另报尺寸差异(不同 margin 造成的不算错)。"""
import argparse
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import utf8_stdout  # noqa: E402


def probe_prefix(path):
    m = re.match(r"([A-Za-z]+)", os.path.basename(path))
    return m.group(1).upper() if m else None


def grid_boxes(w, h, rows, cols, margin):
    cw, ch = w / cols, h / rows
    out = []
    for r in range(rows):
        for c in range(cols):
            out.append((round(c * cw) + margin, round(r * ch) + margin,
                        round((c + 1) * cw) - margin, round((r + 1) * ch) - margin))
    return out


def thumb_diff(a, b, size=(96, 54)):
    """两图降采样后灰度平均绝对差(0-255)。"""
    from PIL import Image, ImageChops
    ga = a.convert("L").resize(size, Image.BILINEAR)
    gb = b.convert("L").resize(size, Image.BILINEAR)
    d = ImageChops.difference(ga, gb)
    hist = d.histogram()
    total = sum(i * n for i, n in enumerate(hist))
    return total / float(size[0] * size[1])


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--boards", nargs="+", required=True, help="板图文件或目录")
    ap.add_argument("--cells", default="", help="给定的单格目录(情形 2 可省)")
    ap.add_argument("--out-boards", default="", help="收进哪个目录(默认原处不动)")
    ap.add_argument("--out-cells", required=True, help="单格收进哪个目录(通常是 <task>/work/cells)")
    ap.add_argument("--prefix", default="", help="板没有字母前缀时手动指定(仅单张板时有效)")
    ap.add_argument("--rows", type=int, default=3)
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--margin", type=int, default=3)
    ap.add_argument("--tolerance", type=float, default=8.0)
    ap.add_argument("--split-missing", action="store_true", help="缺的格从板直接裁")
    ap.add_argument("--allow-mismatch", action="store_true", help="不匹配只警告不失败")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    from PIL import Image
    import shutil

    boards = []
    for p in a.boards:
        if os.path.isdir(p):
            boards += sorted(glob.glob(os.path.join(p, "*.png")))
        else:
            boards.append(p)
    if not boards:
        sys.exit("没有找到分镜板")
    if len(boards) > 1 and a.prefix:
        sys.exit("方案里有多张板时不要用 --prefix,前缀取文件名(如 A_冲刷与破壁.png → A)")

    problems, warns, manifest = [], [], {"boards": [], "tolerance": a.tolerance}
    for bp in boards:
        prefix = a.prefix or probe_prefix(bp)
        if not prefix:
            problems.append(f"板文件名没有字母前缀,请用 --prefix 指定: {os.path.basename(bp)}")
            continue
        im = Image.open(bp).convert("RGB")
        boxes = grid_boxes(im.size[0], im.size[1], a.rows, a.cols, a.margin)
        rec = {"board": os.path.basename(bp), "prefix": prefix, "size": list(im.size), "cells": []}
        for i, box in enumerate(boxes, 1):
            name = f"{prefix}{i:02d}.png"
            given = os.path.join(a.cells, name) if a.cells else ""
            src_kind, diff, note = None, None, ""
            if given and os.path.exists(given):
                gi = Image.open(given).convert("RGB")
                diff = round(thumb_diff(im.crop(box), gi), 2)
                src_kind = "given"
                if list(gi.size) != [box[2] - box[0], box[3] - box[1]]:
                    note = f"尺寸 {gi.size[0]}x{gi.size[1]} vs 板格 {box[2]-box[0]}x{box[3]-box[1]}(margin 可能不同,不致命)"
                    warns.append(f"{name}: {note}")
                if diff > a.tolerance:
                    msg = f"{name}: 与板第 {i} 格差异 {diff} > {a.tolerance},可能不是这张板/这一格"
                    (warns if a.allow_mismatch else problems).append(msg)
            else:
                if not a.split_missing:
                    problems.append(f"{name}: 单格缺失({given or a.cells or '未给 cells'}),可加 --split-missing 从板裁")
                    rec["cells"].append({"name": name, "source": None, "ok": False})
                    continue
                src_kind = "split"
                if not a.dry_run:
                    os.makedirs(a.out_cells, exist_ok=True)
                    im.crop(box).save(os.path.join(a.out_cells, name))
                diff = 0.0
            if src_kind == "given" and not a.dry_run:
                os.makedirs(a.out_cells, exist_ok=True)
                dst = os.path.join(a.out_cells, name)
                if os.path.abspath(given) != os.path.abspath(dst):
                    shutil.copy2(given, dst)
            rec["cells"].append({"name": name, "source": src_kind, "diff": diff, "ok": diff is not None and diff <= a.tolerance, "note": note})
        if a.out_boards and not a.dry_run:
            os.makedirs(a.out_boards, exist_ok=True)
            dst = os.path.join(a.out_boards, os.path.basename(bp))
            if os.path.abspath(bp) != os.path.abspath(dst):
                shutil.copy2(bp, dst)
            rec["board_copy"] = dst
        manifest["boards"].append(rec)

    for rec in manifest["boards"]:
        print(f"\n板 {rec['board']} (前缀 {rec['prefix']}, {rec['size'][0]}x{rec['size'][1]})")
        for c in rec["cells"]:
            tag = "OK  " if c.get("ok") else "FAIL"
            src = c.get("source") or "缺失"
            d = c.get("diff")
            print(f"  {tag} {c['name']:<8} {src:<5} diff={d if d is None else f'{d:5.2f}'}  {c.get('note','')}")
    if warns:
        print("\n警告:")
        for w in warns:
            print("  W:", w)
    if problems:
        print("\n问题(先修好再往下):")
        for p in problems:
            print("  E:", p)
    total = sum(len(r["cells"]) for r in manifest["boards"])
    print(f"\n==== 共 {len(manifest['boards'])} 张板 / {total} 格;问题 {len(problems)} ====")
    if not a.dry_run:
        mf = os.path.join(a.out_cells, "cells_manifest.json")
        json.dump(manifest, open(mf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("清单:", mf)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
