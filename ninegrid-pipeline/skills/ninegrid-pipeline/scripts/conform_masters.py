# -*- coding: utf-8 -*-
"""按剪辑方案(plan.py)合成母版,并输出"源时间 → 时间线时间"映射。FableCut 里只放两三个视频 clip 的做法(见 step4-edit.md)。
  1) 每段:输入级 -ss/-t 取段,setpts/倍速 + atempo(保音高),fps 归一;断点处(换片/源时间不连续/倍速变化)15ms 音频微淡;
     同组 concat 成组文件(无损中间件)。
  2) 组间:plan.DISSOLVES 里有的 → xfade + acrossfade(偏移用组文件实测帧数算);没有的 → 另起一条母版(硬切)。
  3) 最后一条母版尾部补 0.3s(画面克隆 + 静音),别让最后一个字的尾音被截。
  4) 母版落 mp4 + timeline_map.json:每段的时间线位置、字幕源时间映射、每条母版的时长。
plan.py 约定:
  SEGMENTS  = [(组, 片名, 源入点, 源出点, 倍速, 说明), …]      倍速只加在无台词段
  DISSOLVES = [(前组, 后组, 秒), …]
  SUBTITLES = [(片名, 源入点, 源出点, [(文字, "w"|"g"), …]), …]
用法: python -I conform_masters.py --plan <plan.py> --src <成片目录> [--suffix _sr720] --out <输出目录> [--fps 24]
成片文件名 = <片名>_*.mp4(目录里取最短的那个;--suffix 指定优先匹配)。"""
import argparse
import glob
import importlib.util
import json
import os
import subprocess

ap = argparse.ArgumentParser()
ap.add_argument("--plan", required=True)
ap.add_argument("--src", required=True, help="成片目录(SD 480P 或 sr720)")
ap.add_argument("--suffix", default="", help="文件名后缀优先匹配,如 _sr720")
ap.add_argument("--out", required=True)
ap.add_argument("--fps", type=int, default=24)
ap.add_argument("--tail-pad", type=float, default=0.3)
a = ap.parse_args()
FPS = a.fps
TAIL_PAD = a.tail_pad

spec = importlib.util.spec_from_file_location("edit_plan", os.path.abspath(a.plan))
plan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan)
os.makedirs(a.out, exist_ok=True)


def clip_path(name):
    cands = sorted(glob.glob(os.path.join(a.src, f"{name}_*.mp4")), key=lambda p: (not p.endswith(a.suffix + ".mp4"), len(p)))
    if not cands:
        raise SystemExit(f"成片不存在: {name}_*.mp4 in {a.src}")
    return cands[0]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit("ffmpeg failed:\n" + " ".join(cmd)[:500] + "\n" + (r.stderr or "")[-1200:])


def nb_frames(path):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                        "stream=nb_read_frames", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    return int(o)


# ---------- 1) 分组渲染 ----------
groups, order = {}, []
for g in dict.fromkeys(s[0] for s in plan.SEGMENTS):
    order.append(g)
    segs = [s for s in plan.SEGMENTS if s[0] == g]
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for _, clip, a0, b0, sp, _ in segs:
        cmd += ["-ss", f"{a0:.3f}", "-t", f"{b0 - a0:.3f}", "-i", clip_path(clip)]
    fc, names = [], []
    for i, (_, clip, a0, b0, sp, _) in enumerate(segs):
        fc.append(f"[{i}:v]setpts=(PTS-STARTPTS)/{sp},fps={FPS},setsar=1,format=yuv420p,settb=AVTB[v{i}]")
        ach = f"[{i}:a]aresample=48000,asetpts=PTS-STARTPTS"
        if sp != 1.0:
            ach += f",atempo={sp}"
        dur = (b0 - a0) / sp
        brk_prev = i == 0 or segs[i - 1][1] != clip or abs(segs[i - 1][3] - a0) > 1e-6 or segs[i - 1][4] != sp
        brk_next = (i == len(segs) - 1 or segs[i + 1][1] != clip or abs(segs[i + 1][2] - b0) > 1e-6
                    or segs[i + 1][4] != sp)
        if brk_prev:      # 倍速交界处两段音频波形接不上,会留单采样尖峰 —— 一律微淡
            ach += ",afade=t=in:st=0:d=0.015"
        if brk_next:
            ach += f",afade=t=out:st={max(dur - 0.015, 0):.4f}:d=0.015"
        fc.append(ach + f"[a{i}]")
        names += [f"[v{i}]", f"[a{i}]"]
    fc.append("".join(names) + f"concat=n={len(segs)}:v=1:a=1[gv][ga]")
    gpath = os.path.join(a.out, f"{g}.mkv")
    run(cmd + ["-filter_complex", ";".join(fc), "-map", "[gv]", "-map", "[ga]", "-c:v", "libx264", "-crf", "8",
               "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", gpath])
    n = nb_frames(gpath)
    groups[g] = {"path": gpath, "frames": n, "dur": n / FPS}
    print(g, "segments", len(segs), "frames", n, f"{n / FPS:.3f}s", flush=True)

# ---------- 2) 组间叠化 / 另起母版 ----------
diss = {(p, q): d for p, q, d in getattr(plan, "DISSOLVES", [])}


def xfade_join(left, right, d, out_name):
    L = left["dur"]
    out = os.path.join(a.out, out_name + ".mkv")
    run(["ffmpeg", "-v", "error", "-y", "-i", left["path"], "-i", right["path"], "-filter_complex",
         f"[0:v]settb=AVTB[lv];[1:v]settb=AVTB[rv];[lv][rv]xfade=transition=fade:duration={d}:offset={L - d:.4f}[v];"
         f"[0:a][1:a]acrossfade=d={d}:c1=tri:c2=tri[a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "8",
         "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", out])
    n = nb_frames(out)
    print(out_name, "frames", n, f"{n / FPS:.3f}s", flush=True)
    return {"path": out, "frames": n, "dur": n / FPS}


masters = []          # [{name, info, groups:[g], offsets:{g: 组在母版内的起点}}]
cur = None
for gi, g in enumerate(order):
    if gi == 0:
        cur = {"name": f"M{len(masters) + 1}", "info": groups[g], "groups": [g], "offsets": {g: 0.0}}
        continue
    prev = order[gi - 1]
    if (prev, g) in diss and cur["groups"][-1] == prev:
        d = diss[(prev, g)]
        info = xfade_join(cur["info"], groups[g], d, f"{cur['name']}_x{len(cur['groups'])}")
        cur["offsets"][g] = cur["info"]["dur"] - d
        cur["info"] = info
        cur["groups"].append(g)
    else:
        masters.append(cur)
        cur = {"name": f"M{len(masters) + 1}", "info": groups[g], "groups": [g], "offsets": {g: 0.0}}
masters.append(cur)

# ---------- 3) 落 mp4 母版 ----------
ENC = ["-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]
base, out_masters = 0.0, {}
for mi, m in enumerate(masters):
    mp4 = os.path.join(a.out, m["name"] + ".mp4")
    tail = (["-vf", f"tpad=stop_mode=clone:stop_duration={TAIL_PAD}", "-af", f"apad=pad_dur={TAIL_PAD}"]
            if mi == len(masters) - 1 else [])
    run(["ffmpeg", "-v", "error", "-y", "-i", m["info"]["path"], "-map", "v:0", "-map", "a:0"] + ENC + tail + [mp4])
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                               capture_output=True, text=True).stdout.strip())
    out_masters[m["name"]] = {"path": mp4, "frames": nb_frames(mp4), "dur": round(dur, 4), "base": round(base, 4)}
    base += dur
    print(m["name"], mp4, out_masters[m["name"]]["frames"], "frames", f"{dur:.3f}s", flush=True)

# ---------- 4) 时间线映射 ----------
segs_out, cursor = [], {}
for m in masters:
    cursor = {}
    for g, clip, a0, b0, sp, note in [s for s in plan.SEGMENTS if s[0] in m["groups"]]:
        local = cursor.get(g, 0.0)
        d = (b0 - a0) / sp
        segs_out.append({"master": m["name"], "group": g, "clip": clip, "src_in": a0, "src_out": b0, "speed": sp,
                         "note": note, "tl_in": round(out_masters[m["name"]]["base"] + m["offsets"][g] + local, 4),
                         "tl_out": round(out_masters[m["name"]]["base"] + m["offsets"][g] + local + d, 4)})
        cursor[g] = local + d


def src2tl(clip, t):
    """源时间 → 时间线。落在取用段内按段内位置换算;否则吸附到该片最近段的端点。"""
    best = None
    for s in segs_out:
        if s["clip"] != clip:
            continue
        if s["src_in"] - 1e-6 <= t <= s["src_out"] + 1e-6:
            return round(s["tl_in"] + (t - s["src_in"]) / s["speed"], 4)
        d = min(abs(t - s["src_in"]), abs(t - s["src_out"]))
        cand = (d, s["tl_in"] if abs(t - s["src_in"]) < abs(t - s["src_out"]) else s["tl_out"])
        if best is None or d < best[0]:
            best = cand
    return round(best[1], 4)


mapping = {"fps": FPS, "masters": out_masters, "segments": segs_out, "src2tl": {}, "total": round(base, 4)}
for item in getattr(plan, "SUBTITLES", []):
    mapping["src2tl"][f"sub:{item[0]}:{item[1]}"] = [src2tl(item[0], item[1]), src2tl(item[0], item[2])]
json.dump(mapping, open(os.path.join(a.out, "timeline_map.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("TOTAL", mapping["total"], "s | masters:", ", ".join(f"{k}={v['dur']}s" for k, v in out_masters.items()))
