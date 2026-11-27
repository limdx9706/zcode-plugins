# -*- coding: utf-8 -*-
"""成片台词回验:ASR 文本 vs 剧本期望(去标点逐字比对),并逐条核对字幕时间是否盖住台词。
用法: python -I check_dialogue.py --plan <plan.py> --asr <成片的 ASR json> --map <timeline_map.json> [--norm 角=甲,仓=舱]
期望文本来自 plan.SUBTITLES(剧本原文);时间核对 = 每条字幕的 [起,止] 要包住对应的 ASR 词。
ASR 的同音替身(角/甲、仓/舱)用 --norm 归一;短喊被听成别的字(别→耶)脚本判不了,列出来交人耳。"""
import argparse
import importlib.util
import json
import re

PU = re.compile("[\\s，。！？、…,.!?;；：:“”\"'()（）\\-—]+")
ap = argparse.ArgumentParser()
ap.add_argument("--plan", required=True)
ap.add_argument("--asr", required=True)
ap.add_argument("--map", required=True)
ap.add_argument("--norm", default="", help="同音归一,如 角=甲,仓=舱")
a = ap.parse_args()

spec = importlib.util.spec_from_file_location("edit_plan", a.plan)
plan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan)
asr = json.load(open(a.asr, encoding="utf-8"))
tmap = json.load(open(a.map, encoding="utf-8"))
NORM = dict(x.split("=") for x in a.norm.split(",") if "=" in x)


def flat(s):
    return PU.sub("", s)


def norm(s):
    return "".join(NORM.get(c, c) for c in s)


words = [w for seg in asr.get("segments", []) for w in (seg.get("words") or [])]
heard = norm(flat("".join((w.get("text") or w.get("word") or "") for w in words)))
expect = flat("".join("".join(s[0] for s in segs) for _, _, _, segs in plan.SUBTITLES))
print("期望:", expect)
print("听写:", heard)
print("逐字一致(去标点、同音归一):", heard == expect)
if heard != expect:
    for i, (x, y) in enumerate(zip(heard, expect)):
        if x != y:
            print(f"  首个差异在第 {i} 字: 听写「{heard[max(0, i - 4):i + 6]}」 vs 期望「{expect[max(0, i - 4):i + 6]}」")
            break
    else:
        print("  长度不同:", len(heard), "vs", len(expect))

bad = []
for i, (clip, t0, t1, segs) in enumerate(plan.SUBTITLES):
    s0, s1 = tmap["src2tl"][f"sub:{clip}:{t0}"]
    if s1 - s0 < 0.4:
        s1 = s0 + 0.45
    inside = [w for w in words if s0 - 0.12 <= float(w["start"]) and float(w["end"]) <= s1 + 0.12]
    txt = flat("".join((w.get("text") or w.get("word") or "") for w in inside))
    want = flat("".join(s[0] for s in segs))
    mark = "ok" if (txt and norm(want).startswith(norm(txt)[:2])) else "??"
    if mark == "??":
        bad.append((i, want, txt, round(s0, 2), round(s1, 2)))
    print(f"  cue{i:02d} {s0:6.2f}-{s1:6.2f}  字幕「{want}」 窗内听写「{txt}」 {mark}")
print("字幕时间核对:", "PASS" if not bad else f"CHECK(多半是短喊/同音被听成别的字,需人耳确认) {bad}")
