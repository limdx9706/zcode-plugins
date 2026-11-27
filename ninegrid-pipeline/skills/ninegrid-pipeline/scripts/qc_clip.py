# -*- coding: utf-8 -*-
"""单条成片 QC:节拍抽帧(含第 0 帧首帧锁定检查)+ 关键道具区域放大 + 拼成一张对照图 + ASR 拼音比对。

用法:
  python -I qc_clip.py --config pipeline.json --clip c01b --video <成片.mp4> --asr <asr.json>
  python -I qc_clip.py --config pipeline.json --clip c02a --video <成片.mp4> --asr-text "识别文本" --zoom crop

产出:<video 同目录>/qc_<clip>/qc_sheet.png —— 一张图里:上排=首帧+各节拍切点后 0.4s 的全幅帧,
下排=clip.qc_crop 区域的 2 倍放大。主 Agent 必须亲自读这张图(全幅帧只能判构图/节拍,
重影/分裂/多余物体只有放大才看得见)。

拼音比对:期望台词与 ASR 文本都转无声调拼音序列,算期望 token 被 ASR 覆盖的比例 —— 同音字
替换(读音锁)不影响判定;ASR 把"炸"归一化写回、把"一支"写成"一只"也不误报。
注意:ASR 会自动"纠正"口误,所以 coverage=1.0 只证明音节对,不证明声调与语义,人耳终审仍需要。"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import utf8_stdout, load_config, get_clip, ffprobe_duration  # noqa: E402


def pinyin_tokens(text):
    from pypinyin import lazy_pinyin
    return lazy_pinyin([t for t in text if "\u4e00" <= t <= "\u9fff"])


def font(size):
    from PIL import ImageFont
    for p in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/arial.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def grab(video, t, out, vf=None):
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1"]
    if vf:
        cmd += ["-vf", vf]
    cmd.append(out)
    subprocess.run(cmd, check=True)
    return out


def sheet(items, out, cell_w=426):
    """items: [(标签, 图片路径)];每行 5 格。"""
    from PIL import Image, ImageDraw
    imgs = []
    for label, p in items:
        im = Image.open(p).convert("RGB")
        h = int(im.size[1] * cell_w / im.size[0])
        imgs.append((label, im.resize((cell_w, h))))
    cols = 5
    rows = (len(imgs) + cols - 1) // cols
    ch = max(im.size[1] for _, im in imgs) + 26
    canvas = Image.new("RGB", (cell_w * cols, ch * rows), (24, 24, 24))
    d = ImageDraw.Draw(canvas)
    f = font(15)
    for i, (label, im) in enumerate(imgs):
        x, y = (i % cols) * cell_w, (i // cols) * ch
        d.text((x + 6, y + 4), label, fill=(255, 230, 120), font=f)
        canvas.paste(im, (x, y + 24))
    canvas.save(out)
    return out


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--clip", required=True)
    ap.add_argument("--video", required=True)
    ap.add_argument("--asr", default="", help="speech_transcribe 输出的 json(取 segments[].text / words)")
    ap.add_argument("--asr-text", default="", help="没有 json 时直接给识别文本")
    ap.add_argument("--zoom", default="crop", help="是否生成道具放大行:crop=按 clip.qc_crop;all=整帧 2 倍;none")
    a = ap.parse_args()
    cfg = load_config(a.config)
    clip = get_clip(cfg, a.clip)
    dur = ffprobe_duration(a.video)
    cuts = clip.get("cuts") or []
    times = [0.05] + [c + 0.4 for c in cuts] if cuts else \
        [round(dur * i / 5 + 0.05, 2) for i in range(5)]
    odir = os.path.join(os.path.dirname(os.path.abspath(a.video)), f"qc_{a.clip}")
    os.makedirs(odir, exist_ok=True)

    items = []
    for t in times:
        p = grab(a.video, t, os.path.join(odir, f"f_{t:.2f}.png"))
        items.append((f"t={t:.2f}s", p))
    crop = clip.get("qc_crop", "")
    if a.zoom == "crop" and not crop:
        print("提示: 该 clip 未配置 qc_crop(ffmpeg crop 语法 w:h:x:y),未生成道具放大行")
    if crop and a.zoom == "crop":
        w, h = crop.split(":")[:2]
        for t in times:
            p = grab(a.video, t, os.path.join(odir, f"z_{t:.2f}.png"),
                     vf=f"crop={crop},scale={int(w) * 2}:{int(h) * 2}:flags=lanczos")
            items.append((f"ZOOM t={t:.2f}s", p))
    out = sheet(items, os.path.join(odir, "qc_sheet.png"))
    zoomed = " + 道具放大 x2" if a.zoom == "crop" and crop else ""
    print("对照图:", out, f"(首帧 + {len(times) - 1} 个节拍点{zoomed})")

    res = {"clip": a.clip, "video": a.video, "duration": round(dur, 2), "frames": times, "sheet": out}
    asr_text = a.asr_text
    if a.asr:
        d = json.load(open(a.asr, encoding="utf-8"))
        asr_text = "".join(s["text"] for s in d.get("segments", []))
        spk = {s.get("speaker") for s in d.get("segments", []) if s.get("speaker")}
        res["asr_speakers"] = len(spk)
    if asr_text:
        exp = clip.get("expect", "")
        et, gt = pinyin_tokens(exp), pinyin_tokens(asr_text)
        got = set(gt)
        hit = sum(1 for t in et if t in got)
        extra = [t for t in gt if t not in set(et)]
        res.update({"asr": asr_text, "coverage": round(hit / max(1, len(et)), 2),
                    "extra_tokens": len(extra)})
        print(f"ASR: {asr_text}")
        print(f"期望: {exp}")
        print(f"拼音覆盖: {res['coverage']}  多余音节: {len(extra)}" + (
            f"  说话人数: {res['asr_speakers']}" if "asr_speakers" in res else ""))
        if res["coverage"] < 0.95:
            print("!! 覆盖不足:台词被吞/幻听改词,重抽")
        if len(extra) > max(2, len(et) // 8):
            print("!! 多余音节偏多:可能插入幻听句,核对")
    else:
        print("未提供 ASR:用 MCP speech_transcribe(language=zh) 出 json 后传 --asr")
    json.dump(res, open(os.path.join(odir, "qc.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
