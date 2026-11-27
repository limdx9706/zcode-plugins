# -*- coding: utf-8 -*-
"""新建一个 task 的目录骨架 + pipeline.json:参考共享、产出隔离。

用法:
  python -I new_task.py --name "task2 口腔护理进阶" --chars K=kunkun X=xiaoyu --dry-run
  python -I new_task.py --name "task2 口腔护理进阶" --chars K=kunkun X=xiaoyu
  python -I new_task.py --name "task3 …" --chars K=kunkun --refs D:/AI/task/refs --root D:/AI/task

做的事:
  1. 建 <root>/<name>/{work/{boards,cells,prompts_h3,prompts_sd,asr,qc},out}
  2. 读 refs/characters/<角色>/角色卡.json,生成 pipeline.json:
     - assets.sheets / assets.voices 指向 refs 里的绝对路径(共享,不复制)
     - cells_dir / 提示词 / 渲染 / 超分 全部落在本 task 的 work/ 下(隔离)
  3. 逐项校验被引用的文件存在,打印清单
不生成任何素材、不调用任何模型。之后按 SKILL.md 的①→④推进。"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import utf8_stdout  # noqa: E402

H3_BLOCK = {
    "w": 864, "h": 480, "frames": 243, "fps": 24, "seed": 20261122,
    "clip_kind": "3D collectible-figure animation clip", "language": "Chinese",
    "style": "",                      # 步骤②时按项目风格填(一句英文)
    "comfy_tools": "D:/AI/manju/tools/comfy_gen.py",
    "comfy_base": "http://127.0.0.1:8188", "timeout": 7200,
    "prompt_subdir": "prompts_h3", "out_dir": "h3",
}
SD_BLOCK = {
    "model": "Seedance 2.5 Flash", "modeType": "mixed2video", "ratio": "16:9",
    "resolution": "480p", "duration": 10, "enableSound": "on", "count": 1,
    "node_suffix": "sd25f480", "credit_per_clip": 130,
    "style": "", "scene": "", "scene_note_macro": "",
    "prompt_subdir": "prompts_sd", "out_dir": "sd", "poll_sec": 12, "poll_max": 60,
}
SR_BLOCK = {
    "scale": 1.5, "batch": 4,
    "sr_video": "D:/AI/manju/tools/sr_video.py",
    "venv_python": "D:/AI/image/ComfyUI/venv/Scripts/python.exe",
    "min_free_mb": 3000, "wait_max_min": 240, "timeout_sec": 1800,
    "pattern": "*480*.mp4", "out_subdir": "sr720", "out_suffix": "_sr720",
}
SUBDIRS = ["work/boards", "work/cells", "work/prompts_h3", "work/prompts_sd",
           "work/asr", "work/qc", "out"]


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True, help="task 目录名,如 \"task2 口腔护理进阶\"")
    ap.add_argument("--chars", nargs="+", required=True, help="配置键=角色目录,如 K=kunkun X=xiaoyu")
    ap.add_argument("--refs", default="D:/AI/task/refs", help="共享参考库")
    ap.add_argument("--root", default="D:/AI/task", help="task 的父目录")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    refs = os.path.abspath(a.refs)
    root = os.path.abspath(os.path.join(a.root, a.name))
    sheets, voices, problems = {}, {}, []

    for pair in a.chars:
        if "=" not in pair:
            sys.exit(f"--chars 每项要写成 键=角色目录,收到 {pair}")
        key, cname = pair.split("=", 1)
        cdir = os.path.join(refs, "characters", cname)
        card_path = os.path.join(cdir, "角色卡.json")
        if not os.path.exists(card_path):
            problems.append(f"缺角色卡: {card_path}")
            continue
        card = json.load(open(card_path, encoding="utf-8"))
        f_sheet = os.path.join(cdir, card["sheet"])
        f_voice = os.path.join(cdir, card["voice"])
        for f in (f_sheet, f_voice):
            if not os.path.exists(f):
                problems.append(f"缺文件: {f}")
        sheets[key] = {"label": card["label"], "path": f_sheet.replace("\\", "/"),
                       "h3": card["h3_appearance"], "sd": card["sd_appearance"]}
        # 音色键用角色目录名(kunkun/xiaoyu):clips[].voices 里写这个,与历史项目一致
        voices[cname] = {"label": card["label"], "path": f_voice.replace("\\", "/"),
                         "h3": card.get("voice_h3", "a clean Mandarin vocal")}

    cfg = {
        "project": {"name": a.name, "root": root.replace("\\", "/"),
                    "script_docx": "", "work_dir": "work"},
        "assets": {"cells_dir": "<root>/work/cells", "sheets": sheets, "voices": voices},
        "pronunciation_locks": [],
        "h3": H3_BLOCK, "sd": SD_BLOCK, "sr": SR_BLOCK,
        "clips": [],
    }
    print(f"task 根目录: {root}")
    print(f"共享参考: {refs}")
    for key, s in sheets.items():
        print(f"  sheets[{key}] {s['label']:<4} -> {s['path']}")
    for key, v in voices.items():
        print(f"  voices[{key}] {v['label']:<4} -> {v['path']}")
    print("  隔离目录: work/{boards,cells,prompts_h3,prompts_sd,asr,qc}  out/")
    if problems:
        print("\n!! 参考文件有问题(先修好再生成):")
        for p in problems:
            print("   -", p)
        sys.exit(1)
    if a.dry_run:
        print("\n==== DRY-RUN:未写盘 ====")
        return
    for sub in SUBDIRS:
        os.makedirs(os.path.join(root, sub), exist_ok=True)
    out = os.path.join(root, "pipeline.json")
    json.dump(cfg, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n已写 {out}")
    print("下一步:①放剧本/分镜板与单格 → 填 clips[] → 跑 gen_prompts.py 做体检")


if __name__ == "__main__":
    main()
