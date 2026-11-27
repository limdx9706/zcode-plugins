# -*- coding: utf-8 -*-
"""静态画面体检:对成片逐条测"定格段"与"低运动秒"。

用法:
  python -I freeze_check.py <视频或目录>... [--pattern *.mp4] [--json 报告.json] [--no-fail]

口径(实测教训):
  · freezedetect 的 n=0.002 / d=0.8 —— 默认 n=-45dB 宽松档对生成视频测不出任何定格;
  · 必须对**超分后的交付件(sr720)**测:480P 源的编码噪声会让检测漏报(源 0 段、sr720 实测 3 段);
  · 另给逐秒 YDIF(帧间运动量)表:avg<0.25 的秒算"准静态",freezedetect 严但漏、YDIF 宽但不漏,两把尺一起看。

判定:出现任一 ≥d 秒的定格段 → FAIL(返回码 1);--no-fail 只报告。"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import utf8_stdout, ffprobe_duration, ffprobe_fps  # noqa: E402


def run(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def freeze_segments(path, noise, min_dur, dur):
    # -vf 必须写在输出之前:放到 "-f null -" 后面会被当成第二个输出的选项,滤镜根本不生效(恒报 0 段)
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-an",
             "-vf", f"freezedetect=n={noise}:d={min_dur}", "-f", "null", "-"])
    err = r.stderr or ""
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", err)]
    durs = [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", err)]
    segs = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else dur
        d = durs[i] if i < len(durs) else max(0.0, e - s)
        segs.append({"start": round(s, 2), "end": round(e, 2), "dur": round(d, 2)})
    return segs


def ydif_per_sec(path, fps):
    """逐秒平均 YDIF。路径含盘符冒号/中文,所以在文件所在目录用相对文件名喂 movie=。"""
    d, base = os.path.split(path)
    movie = base.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    r = run(["ffprobe", "-v", "error", "-f", "lavfi", "-i", f"movie={movie},signalstats",
             "-show_entries", "frame_tags=lavfi.signalstats.YDIF", "-of", "json"], cwd=d)
    try:
        frames = json.loads(r.stdout)["frames"]
    except Exception:
        return []
    vals = [float(f["tags"]["lavfi.signalstats.YDIF"]) for f in frames
            if "lavfi.signalstats.YDIF" in f.get("tags", {})]
    per = max(1, int(round(fps)))
    return [round(sum(vals[i:i + per]) / len(vals[i:i + per]), 2) for i in range(0, len(vals), per)]


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--pattern", default="*.mp4")
    ap.add_argument("--noise", default="0.002", help="freezedetect 噪声容限(默认 0.002,宽松到 0.003)")
    ap.add_argument("--min-dur", type=float, default=0.8, help="多长的定格算一段(秒)")
    ap.add_argument("--low", type=float, default=0.25, help="逐秒 YDIF 平均低于此值算准静态")
    ap.add_argument("--low-ratio", type=float, default=0.3, help="准静态秒占比达到此值 → WARN")
    ap.add_argument("--json", default="")
    ap.add_argument("--no-fail", action="store_true")
    a = ap.parse_args()
    files = []
    for p in a.inputs:
        if os.path.isdir(p):
            files += sorted(glob.glob(os.path.join(p, a.pattern)))
        else:
            files.append(p)
    report, n_fail = [], 0
    for f in files:
        dur, fps = ffprobe_duration(f), ffprobe_fps(f)
        segs = freeze_segments(f, a.noise, a.min_dur, dur)
        ydif = ydif_per_sec(f, fps)
        low = [i for i, v in enumerate(ydif) if v < a.low]
        frozen = round(sum(s["dur"] for s in segs), 2)
        ratio = round(frozen / dur, 3) if dur else 0
        low_ratio = round(len(low) / max(1, len(ydif)), 2)
        # 两把尺:定格段=硬伤(FAIL);准静态秒占比高=观感发闷(WARN)
        verdict = "FAIL" if segs else ("WARN" if low_ratio >= a.low_ratio else "PASS")
        ok = verdict != "FAIL"
        n_fail += 0 if ok else 1
        name = os.path.basename(f)
        print(f"\n{name}  时长 {dur:.2f}s")
        print(f"  定格段: {len(segs)} 段 / 共 {frozen}s ({ratio:.1%})  " + ("✓ 无" if ok else "✗"))
        for s in segs:
            print(f"    {s['start']:.2f} → {s['end']:.2f}s  ({s['dur']:.2f}s)")
        print(f"  逐秒 YDIF: {' '.join(f'{v:g}' for v in ydif)}")
        print(f"  准静态秒(<{a.low}): {low if low else '无'}  占比 {low_ratio:.0%}")
        print("  判定:", verdict, "" if verdict == "PASS" else
              ("→ 改提示词重抽(见 static-prevention.md)" if verdict == "FAIL" else "→ 无硬定格但发闷,可加运动量"))
        report.append({"file": f, "duration": round(dur, 2), "freeze_segments": segs,
                       "frozen_sec": frozen, "frozen_ratio": ratio, "ydif_per_sec": ydif,
                       "low_motion_sec": low, "low_motion_ratio": low_ratio,
                       "verdict": verdict, "pass": ok})
    if a.json:
        json.dump(report, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("\n报告:", a.json)
    print(f"\n==== FREEZE CHECK: {len(files) - n_fail}/{len(files)} 无定格 ====")
    sys.exit(0 if (a.no_fail or not n_fail) else 1)


if __name__ == "__main__":
    main()
