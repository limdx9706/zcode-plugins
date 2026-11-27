#!/usr/bin/env python3
"""中英混排自检（公众号 HTML）。

检查高置信问题，不追求“语言学上绝对正确”：
- 汉字与英文之间缺空格：微信iPhone / AI推文
- 中文后面跟半角标点：你好,世界 / 如下:
- 中文文本里用直引号："你好" / it's
- 中文标点两侧有空格：你好 ，世界
- 中文里用 ... 代替 ……；重复 ！！！/？？？
- 中文里用 - 连接两个中文词：北京-上海
- 中文里混入全角英文字母/数字：ＡＩ

用法:
    python3 mixed_text_check.py article.html
    python3 mixed_text_check.py article.html --strict   # 有问题时退出码 1
    python3 mixed_text_check.py article.html --json

默认只警告、退出码 0；--strict 才作为硬门禁。
"""

import argparse
import json
import re
import sys
from html.parser import HTMLParser

CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
# URL / email 先替换掉，避免把 https:// 里的字母当成英文
URL_OR_EMAIL = re.compile(
    r"(?:https?://|www\.)\S+|\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", re.I
)
SKIP_TAGS = {"script", "style", "pre", "code", "svg"}
# 单字母 + 中文的固定写法，不强制加空格（多字母缩写仍检查）
LEXICAL = {"U型", "T恤", "X光", "B超", "B型", "O型", "A股", "H股", "B站", "A站", "U盘"}

CHECKS = [
    (
        "汉字-英文缺空格",
        re.compile(r"(?:[A-Za-z][\u3400-\u4dbf\u4e00-\u9fff]|"
                   r"[\u3400-\u4dbf\u4e00-\u9fff][A-Za-z])"),
        "汉字与英文之间加一个半角空格：微信 iPhone、AI 推文。",
    ),
    (
        "中文后半角标点",
        re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff][,;!?:]"),
        "中文句子用全角标点：，；！？：。",
    ),
    (
        "直引号",
        re.compile(r"[\"']"),
        "中文文本用弯引号“”/’，不要用直引号 \" '。",
    ),
    (
        "中文标点两侧空格",
        re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff][ \t\u00a0]+[，。！？；：、]|"
                   r"[，。！？；：、][ \t\u00a0]+[\u3400-\u4dbf\u4e00-\u9fff]"),
        "中文标点与汉字之间不要加空格。",
    ),
    (
        "中文里的英文省略号",
        re.compile(r"\.\.\."),
        "中文省略号用 ……（两个 U+2026），英文才用 ...。",
    ),
    (
        "重复标点",
        re.compile(r"([！？])\1+"),
        "不要连续重复 ！！！/？？？，一个就够。",
    ),
    (
        "中文词之间用连字符",
        re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]-[\u3400-\u4dbf\u4e00-\u9fff]"),
        "中文范围/连接用 — 或 ～，不要用 -。",
    ),
    (
        "全角英文/数字",
        re.compile(r"[Ａ-Ｚａ-ｚ０-９]"),
        "英文/数字用半角字符，不要用全角 ＡＢＣ１２３。",
    ),
]


class TextCollector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.texts = []  # (line, text)

    def handle_starttag(self, tag, attrs):
        self.stack.append(tag.lower())

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        tag = tag.lower()
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if any(t in SKIP_TAGS for t in self.stack):
            return
        text = data.replace("\u00a0", " ")
        if not CJK.search(text):
            return
        line, _ = self.getpos()
        self.texts.append((line, text))


def snippet(text, start, end, width=14):
    s = max(0, start - width)
    e = min(len(text), end + width)
    out = text[s:e].replace("\n", " ").replace("\t", " ")
    return re.sub(r"\s+", " ", out).strip()


def check_text(text):
    cleaned = URL_OR_EMAIL.sub(lambda m: " " * len(m.group(0)), text)
    found = []
    for name, rx, advice in CHECKS:
        for m in rx.finditer(cleaned):
            if m.group(0) in LEXICAL:
                continue
            found.append({
                "type": name,
                "match": m.group(0),
                "snippet": snippet(cleaned, m.start(), m.end()),
                "advice": advice,
            })
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", help="HTML 文件路径")
    ap.add_argument("--strict", action="store_true", help="有问题时退出码 1")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    with open(args.file, encoding="utf-8", errors="replace") as f:
        html = f.read()

    parser = TextCollector()
    parser.feed(html)

    issues = []
    seen = set()
    for line, text in parser.texts:
        for item in check_text(text):
            key = (item["type"], item["snippet"])
            if key in seen:
                continue
            seen.add(key)
            item["line"] = line
            issues.append(item)

    if args.json:
        print(json.dumps({
            "file": args.file,
            "textNodes": len(parser.texts),
            "issueCount": len(issues),
            "issues": issues,
        }, ensure_ascii=False, indent=2))
    else:
        print(f"📐 中英混排自检: {args.file}")
        print(f"   含中文文本节点: {len(parser.texts)}")
        if not issues:
            print("\n✅ 未发现高置信问题")
        else:
            print(f"\n⚠️  高置信问题 ×{len(issues)}（建议逐条确认）:")
            for item in issues[:40]:
                print(f"   • [{item['type']}] 第 {item['line']} 行「{item['snippet']}」")
                print(f"     → {item['advice']}")
            if len(issues) > 40:
                print(f"   … 其余 {len(issues) - 40} 条省略")
        print("\n判读：脚本只查高置信问题；品牌名/固定搭配/代码/URL 需人工确认。")
        print("      发布前再复制到公众号看一遍空格、引号、英文拆行。")

    if args.strict and issues:
        sys.exit(1)


if __name__ == "__main__":
    main()
