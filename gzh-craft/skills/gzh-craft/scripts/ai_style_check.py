#!/usr/bin/env python3
"""去 AI 味自检（公众号 HTML / 纯文本）。

只查高置信的“AI 句式”和节奏统计，不做主观评分：
- 否定式对仗：不是…而是… / 不仅…更是…
- 虚假范围：从…到…
- 空泛总结：值得一提的是 / 不难发现 / 综上所述 / 这意味着
- 品牌宣言：我们深知 / 我们相信 / 愿你 / 让我们一起
- 大词：赋能 / 闭环 / 底层逻辑 / 生态 / 维度 / 打造 / 赋予 / 彰显 / 焕新 / 重塑 / 见证 / 开启 / 奔赴
- 标点：破折号 —— 过多；单句顿号三连以上
- 节奏：句长标准差过小、段落长度过于均匀

用法:
    python3 ai_style_check.py article.html
    python3 ai_style_check.py article.html --strict
    python3 ai_style_check.py article.html --json
"""

import argparse
import json
import re
import statistics
import sys
from html.parser import HTMLParser

SKIP_TAGS = {"script", "style", "pre", "code"}
CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")

CHECKS = [
    ("否定式对仗", re.compile(r"(?:不是|并非)[^。！？!?]{0,40}(?:而是|是)"),
     "拆成两句陈述：先说事实，再说判断。"),
    ("否定式对仗", re.compile(r"不仅[^。！？!?]{0,40}(?:更是|还|也)"),
     "删掉“不仅”，直接说第二个信息。"),
    ("虚假范围", re.compile(r"从[^。！？!?]{0,40}到"),
     "换成两个具体场景，或“先…再…”。"),
    ("空泛总结", re.compile(r"值得一提的是|不难发现|综上所述|总而言之|换句话说|也就是说|这意味着"),
     "删掉；读者已经看到了。"),
    ("品牌宣言", re.compile(r"我们深知|我们相信|我们希望|愿你|让我们一起"),
     "换成具体动作/事实，或直接删。"),
    ("大词", re.compile(r"赋能|闭环|底层逻辑|抓手|生态位|维度|范式|旨在|致力于|打造|赋予|彰显|诠释|焕新|重塑|见证|开启|奔赴|情绪价值|仪式感"),
     "换成具体动作：帮、做完、原因、方面、做、给、看出、换新、改、看到、开始、去。"),
]


class TextCollector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.texts = []

    def handle_starttag(self, tag, attrs):
        self.stack.append(tag.lower())

    def handle_endtag(self, tag):
        tag = tag.lower()
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if any(t in SKIP_TAGS for t in self.stack):
            return
        text = data.replace("\u00a0", " ").strip()
        if text and CJK.search(text):
            self.texts.append(text)


def snippet(text, start, end, width=16):
    s = max(0, start - width)
    e = min(len(text), end + width)
    return re.sub(r"\s+", " ", text[s:e]).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    raw = open(args.file, encoding="utf-8", errors="replace").read()
    parser = TextCollector()
    parser.feed(raw)
    text = "\n".join(parser.texts)

    issues = []
    for name, rx, advice in CHECKS:
        for m in rx.finditer(text):
            issues.append({
                "type": name,
                "match": m.group(0),
                "snippet": snippet(text, m.start(), m.end()),
                "advice": advice,
            })

    dashes = text.count("——")
    if dashes > 2:
        issues.append({
            "type": "破折号过多",
            "match": f"{dashes} 处 ——",
            "snippet": "全文",
            "advice": "破折号控制在 2 处以内；改用句号/逗号。",
        })

    for sent in re.split(r"[。！？!?]", text):
        sent = sent.strip()
        # 产品规格/价格/编号列表是事实清单，不算 AI 三元排比
        if "×" in sent or "¥" in sent or "01、02、03" in sent:
            continue
        if sent and sent.count("、") >= 3:
            issues.append({
                "type": "顿号三连",
                "match": sent[:30],
                "snippet": sent[:60],
                "advice": "三项并列删一项，或改成两项/四项不对称。",
            })

    sentences = [s.strip() for s in re.split(r"[。！？!?]", text) if len(s.strip()) >= 2]
    paras = [p.strip() for p in re.split(r"\n+", text) if len(p.strip()) >= 8]
    sent_lens = [len(s) for s in sentences]
    para_lens = [len(p) for p in paras]
    sent_std = round(statistics.pstdev(sent_lens), 1) if len(sent_lens) > 2 else 0
    para_std = round(statistics.pstdev(para_lens), 1) if len(para_lens) > 2 else 0

    if len(sent_lens) >= 12 and sent_std < 8:
        issues.append({
            "type": "句长过于均匀",
            "match": f"句长标准差 {sent_std}",
            "snippet": "全文",
            "advice": "拆出 3–8 字短句，或把两句合成一句；让节奏有起伏。",
        })
    if len(para_lens) >= 6 and para_std < 10:
        issues.append({
            "type": "段落过于均匀",
            "match": f"段长标准差 {para_std}",
            "snippet": "全文",
            "advice": "让一段只有一句话，或让另一段多两行；不要每段一样长。",
        })

    stats = {
        "chars": len(text),
        "sentences": len(sentences),
        "avgSentenceLen": round(sum(sent_lens) / len(sent_lens), 1) if sent_lens else 0,
        "sentenceLenStd": sent_std,
        "paragraphs": len(paras),
        "paragraphLenStd": para_std,
        "emDashes": dashes,
    }

    if args.json:
        print(json.dumps({"file": args.file, "issueCount": len(issues), "stats": stats, "issues": issues},
                         ensure_ascii=False, indent=2))
    else:
        print(f"🧭 去 AI 味自检: {args.file}")
        print(f"   字数 {stats['chars']} / 句数 {stats['sentences']} / 段数 {stats['paragraphs']}")
        print(f"   平均句长 {stats['avgSentenceLen']} / 句长标准差 {stats['sentenceLenStd']} / 段长标准差 {stats['paragraphLenStd']}")
        if not issues:
            print("\n✅ 未发现高置信 AI 句式")
        else:
            print(f"\n⚠️  高置信问题 ×{len(issues)}:")
            for item in issues[:40]:
                print(f"   • [{item['type']}]「{item['snippet']}」")
                print(f"     → {item['advice']}")
            if len(issues) > 40:
                print(f"   … 其余 {len(issues) - 40} 条省略")
        print("\n判读：脚本只查高置信句式；最后还要朗读一遍，像品牌宣言就重写。")

    if args.strict and issues:
        sys.exit(1)


if __name__ == "__main__":
    main()
