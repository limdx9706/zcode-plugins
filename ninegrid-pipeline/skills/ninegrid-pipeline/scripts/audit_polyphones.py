# -*- coding: utf-8 -*-
"""全台词多音字审计(读音锁第一步)。词典 = pypinyin(装在系统 Python 的真实词典,不用模型自己的知识)。

用法:
  python -I audit_polyphones.py --config pipeline.json [--out polyphone_audit.json] [--apply]

--apply:按配置里的 pronunciation_locks([[原字, 替身], ...])把每条 subtitle 换算成音频用字,
        与配置里的 expect 不一致时列出来(提示该把 expect 改成什么)。

判定方法:逐字查 heteronym 全读音表 → 多音字逐个列出"词典孤立默认读法"与"所在词组读法",
人(或 Agent 对照剧本)逐个确认目标读音;读法不对的,在 <d> / {} 里换成同音的单音字。"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import utf8_stdout, load_config  # noqa: E402
from pypinyin import pinyin, Style  # noqa: E402

HAN = lambda ch: "\u4e00" <= ch <= "\u9fff"  # noqa: E731


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", default="polyphone_audit.json")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    cfg = load_config(a.config)
    report = {}
    for clip in cfg["clips"]:
        line = clip.get("subtitle") or clip.get("expect", "")
        for i, ch in enumerate(line):
            if not HAN(ch):
                continue
            rs = pinyin(ch, style=Style.TONE, heteronym=True)[0]
            if len(set(rs)) <= 1:
                continue
            ctx = line[max(0, i - 2):i + 3]
            ent = report.setdefault(ch, {"all": rs, "iso_default": pinyin(ch, style=Style.TONE)[0][0], "hits": []})
            ent["hits"].append({"clip": clip["name"], "ctx": ctx,
                                "ctx_py": " ".join(x[0] for x in pinyin(ctx, style=Style.TONE))})
    for ch, ent in report.items():
        print(f"{ch}  全读音:{'/'.join(ent['all'])}  词典孤立默认:{ent['iso_default']}")
        for h in ent["hits"]:
            print(f"    [{h['clip']}]「{h['ctx']}」词组读法: {h['ctx_py']}")
    out = a.out if os.path.isabs(a.out) else os.path.join(os.path.dirname(os.path.abspath(a.config)), a.out)
    json.dump(report, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("----", len(report), "个多音字;报告存", out)

    if a.apply:
        locks = cfg.get("pronunciation_locks", [])
        print("\n==== 读音锁应用检查 ====")
        for orig, lock in locks:
            print(f"  {orig} → {lock}")
        bad = 0
        for clip in cfg["clips"]:
            sub = clip.get("subtitle", "")
            want = sub
            for orig, lock in locks:
                want = want.replace(orig, lock)
            got = clip.get("expect", "")
            if want != got:
                bad += 1
                print(f"[{clip['name']}] expect 与读音锁结果不一致\n     应为: {want}\n     现为: {got}")
        print("expect 全部一致" if not bad else f"{bad} 条 expect 需要更新")


if __name__ == "__main__":
    main()
