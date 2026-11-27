# -*- coding: utf-8 -*-
"""把剪辑母版 + 字幕 + 贴纸 + 音效 + 配乐 + 结尾卡一次写进**当前打开的** FableCut 工程(REST GET/PUT /api/project)。
字幕/音效/贴纸的时间全部查 timeline_map.json(conform_masters.py 的产物),不手敲。
幂等:先删本脚本上次加的 clip(id 前缀 <prefix>)与 media(id 前缀 m_<prefix>),再整体重建。
用法: python -I fc_build.py --plan <plan.py> --masters <母版目录> --project <p_xxx> [--prefix t3]
                       [--end-card <png>] [--pool <旧工程 project.json>] [--bgm Carefree_KevinMacLeod.mp3] [--bgm-in 0] [--dry-run]
plan.py 约定(都可省,省了就不加那一层):
  SUBTITLES = [(片名, 源入点, 源出点, [(文字, "w"|"g"), …]), …]   文字 = 剧本原文;g = 金色关键词
  SFX       = [(素材文件名, 片名 | "END", 源时间, 音量), …]
  STICKERS  = [{"svg": 文件名, "clip": 片名 | "END", "t0": 源入点, "t1": 源出点, "x": , "y": , "scale": , "rotation": , "why": }, …]
  BGM_DIPS  = [(片名, 源时间, 片名, 源时间), …]                   配乐压低区间
  SLOGAN    = [([(文字, "w"|"g"), …], x, y), …]                   结尾卡大字(x/y 相对画布中心;白 72 / 金 84)
  END_CARD  = (片名, 取帧源时间, 时长秒)
字幕配方(1280x720):资源圆体 Heavy;白 46px y=262 / 金 56px y=258;黑描边 4;x 用 PIL 实测字宽居中。
--pool:复用同一 studio 里旧工程已登记的音效/贴纸/配乐条目(换 id 借过来,不重复上传);没登记的直接用
studio 媒体目录/贴纸库里的文件。"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from importlib import util as ilu

from PIL import ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--plan", required=True)
ap.add_argument("--masters", required=True)
ap.add_argument("--project", required=True, help="当前打开的工程 id(如 p_23b22aa72d)")
ap.add_argument("--prefix", default="t3", help="本脚本产物的 id 前缀(幂等删除用)")
ap.add_argument("--end-card", default="")
ap.add_argument("--pool", default="", help="旧工程 project.json,借音效/贴纸/配乐条目")
ap.add_argument("--bgm", default="Carefree_KevinMacLeod.mp3")
ap.add_argument("--bgm-in", type=float, default=0.0)
ap.add_argument("--bgm-vol", type=float, default=0.26)
ap.add_argument("--title", default="", help="工程显示名")
ap.add_argument("--dry-run", action="store_true")
a = ap.parse_args()

spec = ilu.spec_from_file_location("edit_plan", os.path.abspath(a.plan))
plan = ilu.module_from_spec(spec)
spec.loader.exec_module(plan)

API = os.environ.get("FABLECUT_API", "http://localhost:7777")
STUDIO = os.environ.get("FABLECUT_STUDIO", "D:/AI/agent-video-edit/studio-data")
FONT_PATH = STUDIO + "/library/fonts/ResourceHanRoundedCN-Heavy.ttf"
FONT = "ResourceHanRoundedCN-Heavy"
W, H = 1280, 720
SUB_W, SUB_G, Y_W, Y_G = 46, 56, 262, 258      # 字幕:白/金字号与 y(金白下边缘对齐是像素实测定案)
BIG_W, BIG_G = 72, 84                          # 结尾卡大字
GOLD = "#FFD100"
END_XFADE = 0.5
P = a.prefix

DEFAULT_PROPS = {
    "x": 0, "y": 0, "scale": 1, "rotation": 0, "opacity": 1, "volume": 1, "pan": 0, "anchorX": 0, "anchorY": 0,
    "trimStart": 0, "trimEnd": 100, "trimOffset": 0, "autoOrient": False, "pathOffset": 0, "pathAlign": "start",
    "motionBlur": 0, "motionBlurSamples": 8, "gain": 0, "channelMode": "stereo", "duck": 0, "speed": 1,
    "brightness": 100, "contrast": 100, "saturation": 100, "hue": 0, "blur": 0, "grayscale": 0, "sepia": 0,
    "invert": 0, "temperature": 0, "tint": 0, "vignette": 0, "filterPreset": "none", "fit": "contain",
    "cropL": 0, "cropT": 0, "cropR": 0, "cropB": 0, "flipH": False, "flipV": False, "cornerRadius": 0,
    "blend": "normal", "chromaKey": "", "chromaTolerance": 26, "chromaSoftness": 12, "bgRemove": False,
    "shake": 0, "shakeSpeed": 8, "rgbSplit": 0, "grain": 0, "text": "Title", "fontSize": 72, "color": "#ffffff",
    "color2": "", "font": "Segoe UI", "bold": True, "italic": False, "weight": 0, "align": "center",
    "letterSpacing": 0, "lineHeight": 1.2, "uppercase": False, "textShadow": 12, "glow": 0, "glowColor": "",
    "textAnim": "none", "wordRate": 0.15, "direction": "auto", "highlightColor": "#ffd166", "strokeWidth": 0,
    "strokeColor": "#000000", "bgColor": "#000000", "bgOpacity": 0, "boxW": 0, "boxH": 0, "boxFit": False,
    "vAlign": "middle",
}


def props(**over):
    p = dict(DEFAULT_PROPS)
    p.update(over)
    return p


_fonts = {}


def text_w(text, size):
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(FONT_PATH, size)
    return _fonts[size].getlength(text)


def text_clip(cid, track, start, dur, text, size, color, x, y, stroke=4, shadow=8, name="", fade=0.0):
    c = {"id": cid, "mediaId": None, "kind": "text", "track": track, "start": round(start, 4), "in": 0,
         "duration": round(dur, 4), "name": name or text,
         "props": props(text=text, fontSize=size, color=color, font=FONT, bold=True, align="center",
                        textShadow=shadow, strokeWidth=stroke, strokeColor="#000000", x=round(x, 2), y=y,
                        bgColor="#000000", bgOpacity=0)}
    if fade:
        c["transitionIn"] = {"type": "fade", "duration": fade}
    return c


def rich_line(clips, prefix, track, start, dur, segs, size_w, size_g, y_w, y_g, name="", stroke=4, shadow=8,
              cx=0.0, fade=0.0):
    """一行拆成若干 text clip(白/金字号不同),PIL 实测字宽,整行居中在 cx。"""
    widths = [text_w(t, size_g if c == "g" else size_w) for t, c in segs]
    cur = cx - sum(widths) / 2
    for i, ((t, c), w) in enumerate(zip(segs, widths)):
        gold = c == "g"
        clips.append(text_clip(f"{prefix}-{i}", track, start, dur, t, size_g if gold else size_w,
                               GOLD if gold else "#FFFFFF", cur + w / 2, y_g if gold else y_w, stroke, shadow,
                               name or t, fade))
        cur += w


def probe(path):
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace").stdout)
    v = next((s for s in o["streams"] if s["codec_type"] == "video"), None)
    au = next((s for s in o["streams"] if s["codec_type"] == "audio"), None)
    num, den = (v["r_frame_rate"].split("/") if v else ("0", "1"))
    return {"duration": float(o["format"].get("duration") or 0), "width": v["width"] if v else None,
            "height": v["height"] if v else None, "size": int(o["format"]["size"]),
            "fps": round(int(num) / int(den), 3) if v else None, "codec": v["codec_name"] if v else None,
            "audioCodec": au["codec_name"] if au else None, "audioChannels": au.get("channels") if au else 0,
            "sampleRate": int(au["sample_rate"]) if au else 0, "bitrate": int(float(o["format"].get("bit_rate", 0)))}


# ---------- 读工程 / 清掉本脚本上次的产物 ----------
doc = json.load(urllib.request.urlopen(API + "/api/project", timeout=15))
if (doc["width"], doc["height"]) != (W, H):
    print(f"警告: 工程画布 {doc['width']}x{doc['height']},字幕 y 配方是按 1280x720 实测的,其它画布要重测位置")
doc["clips"] = [c for c in doc["clips"] if not str(c.get("id", "")).startswith(P + "-")]
doc["media"] = [m for m in doc["media"] if not str(m.get("id", "")).startswith(f"m_{P}_")]
for tid, kind in (("V3", "video"), ("V2", "video"), ("A3", "audio"), ("A2", "audio")):
    if not any(t["id"] == tid for t in doc.get("tracks", [])):
        doc.setdefault("tracks", []).insert(0, {"id": tid, "kind": kind})

tmap = json.load(open(os.path.join(a.masters, "timeline_map.json"), encoding="utf-8"))
media, clips = doc["media"], doc["clips"]

# ---------- 母版 ----------
names = sorted(tmap["masters"], key=lambda k: tmap["masters"][k]["base"])
tl = 0.0
for i, mk in enumerate(names):
    src = os.path.join(a.masters, mk + ".mp4")
    dst = STUDIO + f"/media/{P}_{os.path.basename(src)}"
    if not a.dry_run:
        shutil.copyfile(src, dst)
    info = probe(src)
    mid = f"m_{P}_m{i + 1}"
    media.append({"id": mid, "name": os.path.basename(dst), "kind": "video", "src": f"/media/{os.path.basename(dst)}",
                  "folderId": None, **info})
    clips.append({"id": f"{P}-v-{i + 1}", "mediaId": mid, "kind": "video", "track": "V1", "start": round(tl, 4),
                  "in": 0, "duration": info["duration"], "name": f"母版 {mk}", "props": props()})
    tl += info["duration"]
total = round(tl, 4)
END = tmap["total"]

# ---------- 结尾卡 ----------
film_end = END
if a.end_card:
    dst = STUDIO + f"/media/{P}_{os.path.basename(a.end_card)}"
    if not a.dry_run:
        shutil.copyfile(a.end_card, dst)
    im = probe(a.end_card)
    media.append({"id": f"m_{P}_end", "name": os.path.basename(dst), "kind": "image",
                  "src": "/media/" + os.path.basename(dst), "folderId": None, "size": im["size"],
                  "width": im["width"], "height": im["height"], "codec": "png"})
    d = plan.END_CARD[2] + END_XFADE
    clips.append({"id": f"{P}-v-end", "mediaId": f"m_{P}_end", "kind": "image", "track": "V2",
                  "start": round(END - END_XFADE, 4), "in": 0, "duration": d, "name": "结尾卡",
                  "transitionIn": {"type": "fade", "duration": END_XFADE},
                  "keyframes": {"scale": [{"t": 0, "v": 1, "ease": "linear"}, {"t": d, "v": 1.07, "ease": "linear"}]},
                  "props": props()})
    for li, (line, cx, y) in enumerate(plan.SLOGAN):      # 大字:白/金下边缘对齐(大字号盒中心低 (大-小)/2)
        rich_line(clips, f"{P}-slogan-{li}", "V3", END + 0.25 * li, d - END_XFADE - 0.25 * li, line, BIG_W, BIG_G,
                  y, y - (BIG_G - BIG_W) / 2, stroke=5, shadow=10, name="口诀", cx=cx, fade=0.3)
    film_end = round(END + plan.END_CARD[2], 4)

# ---------- 字幕 ----------
for i, (clip, t0, t1, segs) in enumerate(plan.SUBTITLES):
    tl0, tl1 = tmap["src2tl"][f"sub:{clip}:{t0}"]
    if tl1 - tl0 < 0.4:                       # 短喊保底可读时长
        tl1 = tl0 + 0.45
    rich_line(clips, f"{P}-sub-{i:02d}", "V3", tl0, tl1 - tl0, segs, SUB_W, SUB_G, Y_W, Y_G,
              name="".join(s[0] for s in segs))

# ---------- 素材条目:借旧工程 / 直接用 studio 里的文件 ----------
pool = {m["name"]: m for m in json.load(open(a.pool, encoding="utf-8"))["media"]} if a.pool else {}
_lib = {}


def borrow(name):
    """id 用序号,保证每次运行一致。"""
    if name not in _lib:
        _lib[name] = f"m_{P}_lib_{len(_lib)}"
        mid = _lib[name]
        if name in pool:
            media.append({**dict(pool[name]), "id": mid})
        elif name.endswith(".svg"):
            assert os.path.exists(STUDIO + "/library/svg/" + name), name
            media.append({"id": mid, "name": name, "kind": "svg", "src": "/library/svg/" + name, "folderId": None,
                          "size": os.path.getsize(STUDIO + "/library/svg/" + name)})
        else:
            path = STUDIO + "/media/" + name
            assert os.path.exists(path), path
            pr = probe(path)
            media.append({"id": mid, "name": name, "kind": "audio", "src": "/media/" + name, "folderId": None,
                          "size": pr["size"], "duration": pr["duration"], "audioCodec": pr["audioCodec"],
                          "audioChannels": pr["audioChannels"], "sampleRate": pr["sampleRate"],
                          "bitrate": pr["bitrate"]})
        pool[name] = next(m for m in media if m["id"] == mid)
    return _lib[name]


def src_tl(clip, t):
    best, best_d = None, 1e9
    for s in tmap["segments"]:
        if s["clip"] != clip:
            continue
        if s["src_in"] - 1e-6 <= t <= s["src_out"] + 1e-6:
            return s["tl_in"] + (t - s["src_in"]) / s["speed"]
        d = min(abs(t - s["src_in"]), abs(t - s["src_out"]))
        if d < best_d:
            best, best_d = (s["tl_in"] if abs(t - s["src_in"]) < abs(t - s["src_out"]) else s["tl_out"]), d
    return best


for i, (wav, clip, t, vol) in enumerate(getattr(plan, "SFX", [])):
    tlx = END if clip == "END" else src_tl(clip, t)
    mid = borrow(wav)
    clips.append({"id": f"{P}-sfx-{i}", "mediaId": mid, "kind": "audio", "track": "A3", "start": round(tlx, 4),
                  "in": 0, "duration": pool[wav]["duration"], "name": f"音效 {wav}", "props": props(volume=vol)})

if a.bgm:
    kf = [{"t": 0, "v": 0.0, "ease": "ease-in-out"}, {"t": 0.6, "v": a.bgm_vol, "ease": "ease-in-out"}]
    for c0, t0, c1, t1 in getattr(plan, "BGM_DIPS", []):
        d0, d1 = src_tl(c0, t0), src_tl(c1, t1)
        kf += [{"t": round(d0 - 0.25, 3), "v": a.bgm_vol, "ease": "ease-in-out"},
               {"t": round(d0 + 0.05, 3), "v": 0.06, "ease": "ease-in-out"},
               {"t": round(d1 - 0.15, 3), "v": 0.06, "ease": "ease-in-out"},
               {"t": round(d1 + 0.45, 3), "v": a.bgm_vol, "ease": "ease-in-out"}]
    kf += [{"t": round(film_end - 1.6, 3), "v": a.bgm_vol, "ease": "ease-in-out"},
           {"t": round(film_end - 0.1, 3), "v": 0.0, "ease": "ease-in-out"}]
    clips.append({"id": f"{P}-bgm", "mediaId": borrow(a.bgm), "kind": "audio", "track": "A2", "start": 0,
                  "in": a.bgm_in, "duration": round(film_end, 4), "name": "配乐 " + a.bgm,
                  "keyframes": {"volume": kf}, "props": props(volume=a.bgm_vol)})

for i, st in enumerate(getattr(plan, "STICKERS", [])):
    svg, clip = st["svg"], st["clip"]
    if clip == "END":
        if not a.end_card:
            continue
        tl0, tl1 = END, film_end
    else:
        tl0, tl1 = src_tl(clip, st["t0"]), src_tl(clip, st["t1"])
    track = "V3" if svg == "gold-sparkle-frame.svg" else "V2"      # 金光与结尾卡(在 V2)错开轨道
    clips.append({"id": f"{P}-stk-{i}", "mediaId": borrow(svg), "kind": "svg", "track": track,
                  "start": round(tl0, 4), "in": 0, "duration": round(tl1 - tl0, 4), "name": "贴纸 " + st.get("why", svg),
                  "props": props(x=st["x"], y=st["y"], scale=st["scale"], rotation=st.get("rotation", 0))})

if a.title:
    doc["name"] = a.title
doc["outPoint"] = film_end
print(f"masters {len(names)} → 正片 {total:.3f}s; 总长 {film_end:.3f}s; clips {len(clips)} "
      f"(text {sum(c['kind'] == 'text' for c in clips)}, svg {sum(c['kind'] == 'svg' for c in clips)}, "
      f"audio {sum(c['kind'] == 'audio' for c in clips)}), media {len(media)}")
if a.dry_run:
    sys.exit(0)
doc["revision"] = int(doc.get("revision", 0)) + 1
req = urllib.request.Request(API + "/api/project", data=json.dumps(doc, ensure_ascii=False).encode("utf-8"),
                             headers={"Content-Type": "application/json", "X-FableCut-Project": a.project}, method="PUT")
print("PUT", json.load(urllib.request.urlopen(req, timeout=30)))
