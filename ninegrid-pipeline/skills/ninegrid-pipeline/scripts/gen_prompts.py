# -*- coding: utf-8 -*-
"""提示词生成 + 体检:一份 pipeline.json → H3 关键帧版(本地快速管道)与 SD2.5 标准版(LibTV)。

用法:
  python -I gen_prompts.py --config pipeline.json --target both
  python -I gen_prompts.py --config pipeline.json --target sd --clips c05a,c02a

产出(在 <work_dir> 下):
  <h3.prompt_subdir>/<clip>_prompt.txt            H3 Ref2VA 六段(关键帧锁定版)
  <sd.prompt_subdir>/<clip>_prompt.txt            SD2.5 六段(多关键帧顺序控制)
  <sd.prompt_subdir>/asset_map.json               素材编号 → 本地路径(上传顺序依据)

体检把踩过的坑写成规则:错误阻断写出并返回码 1;警告照常写出但列出来。
  E 读音锁丢失 / 素材文件不存在 / 画内角色缺身份 Sheet / 无人物镜头缺相机主约束
  W 定格措辞 / 关键帧帧号与切点秒数不一致 / 悬空的 <Picture N> 标签"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import utf8_stdout, load_config, Paths, get_clip, sheets_for, voices_for  # noqa: E402

ORD = ["二", "三", "四", "五", "六", "七", "八", "九"]
NUM = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}
ORDINAL = ["first", "second", "third", "fourth", "fifth"]
STATIC_WORDS = ["定格", "静止一拍", "保持不动", "保持稳定", "holding still", "holds to the end",
                "static frame", "remains still", "still frame"]
CAMERA_RE = re.compile(r"(镜头全程|全程镜头|全程.*(推近|横移|后拉|运动)|不得固定机位|任何一秒都不静止|不得停顿)")


def join_pictures(n):
    names = [f"<Picture {i}>" for i in range(1, n + 1)]
    return names[0] if n == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def h3_text(cfg, clip):
    """H3 Ref2VA 六段。台词原文与读音锁字符原样进 <d>[语言] …</d>。"""
    h3, kfs = clip["h3"], clip["kfs"]
    sheets, voices = sheets_for(clip, "h3"), voices_for(clip, "h3")
    kd = {c: f for c, f in kfs}                      # 同格重复钉取最后一次
    kf_line = ", ".join(f"{c}@{f}" for c, f in kfs)
    frames_line = ", ".join(str(f) for _, f in kfs)
    n_shots = len(h3["shots"])
    kind = cfg["h3"].get("clip_kind", "3D collectible-figure animation clip")
    lang = cfg["h3"].get("language", "Chinese")
    dur = round(clip.get("frames", cfg["h3"]["frames"]) / cfg["h3"].get("fps", 24))
    num = NUM.get(len(kfs), str(len(kfs)))
    n_spk = len(set(voices))

    L = ["subject_definitions:", f"<Subject 1> is {h3['s1']}."]
    for i, s in enumerate(sheets, 1):
        L.append(f"<Subject {i + 1}> is {cfg['assets']['sheets'][s]['h3']}, identity locked by <Picture {i}>.")
    if sheets:
        verb = "is the identity reference sheet" if len(sheets) == 1 else "are the identity reference sheets"
        who = "character(s)" if len(sheets) == 1 else "characters"
        L.append(f"{join_pictures(len(sheets))} {verb} for the on-screen {who}, locking face, hair, body and outfit.")
    L.append(f"Keyframe locks: the {num} storyboard cells {kf_line} are pixel-anchored at frames {frames_line} "
             "respectively, one cell per story beat.")
    for i, v in enumerate(voices, 1):
        L.append(f"<Audio {i}> is the voice-timbre reference for the {ORDINAL[i - 1]} speaking role (S{i}), "
                 f"{cfg['assets']['voices'][v]['h3']}.")

    L += ["", "summary:"]
    if n_spk == 0:
        aud = ""
    elif n_spk == 1:
        aud = "<Audio 1> is the voice-timbre reference for (S1), not a copied signal."
    else:
        names = ", ".join(f"<Audio {i}>" for i in range(1, n_spk)) + f" and <Audio {n_spk}>"
        roles = ", ".join(f"(S{i})" for i in range(1, n_spk)) + f" and (S{n_spk})"
        aud = f"{names} are voice-timbre references for {roles}, not copied signals."
    tail = f" {aud}" if aud else ""
    L.append(f"[reference generation + audio reference] The target video is a {dur}-second {kind}. "
             f"{h3['story']} The {num} storyboard cells are pixel-keyframe-locked at frames {kf_line};{tail}")

    L += ["", "retention_analysis:",
          f"<Subject 1> (appears in [Shot 1]–[Shot {n_shots}]): fully_preserved - scene, lighting and prop positions are retained."]
    for cell, shot_i, _desc in h3["anchors"]:
        L.append(f"Cell {cell} (keyframe-locked at frame {kd.get(cell, '?')}, [Shot {shot_i}]): "
                 "fully_preserved - viewpoint and placement follow the cell pixels.")
    if sheets:
        L.append(f"{join_pictures(len(sheets))}: fully_preserved - identity reference"
                 + ("." if len(sheets) == 1 else "s."))
    for i in range(1, n_spk + 1):
        L.append(f"<Audio {i}>: reference - (S{i}) follows its timbre without copying the signal.")

    L += ["", "detailed_description:", cfg["h3"]["style"]]
    for j, (cut, prose) in enumerate(h3["shots"]):
        if cut is None:
            L.append(f"[Shot {j + 1}] {prose}")
        else:
            L.append(f"[Shot {j + 1}] At 00:{int(cut):02d}.{int(round((cut - int(cut)) * 100)):02d}, {prose}")
        for shot_i, who, mode, text, tail in h3["dlg"]:
            if shot_i != j + 1:
                continue
            if mode == "vo":
                L.append(f"{who} says in an off-screen voiceover: <d>[{lang}] {text}</d> "
                         f"while the visible characters keep their lips closed. {tail}".rstrip())
            elif mode == "screen":
                L.append(f"{who} speaks through its face screen in its referenced timbre, the cyan eyes pulsing "
                         f"with every syllable: <d>[{lang}] {text}</d> {tail}".rstrip())
            else:
                L.append(f"{who} says on-screen in their referenced timbre, lip movement matching every syllable: "
                         f"<d>[{lang}] {text}</d> {tail}".rstrip())
    L += ["", f"overall_soundscape: {h3['snd']}", "", "non_diegetic_music: N/A"]
    return "\n".join(L)


def sd_text(cfg, clip):
    """SD2.5 六段(多关键帧顺序控制):@图片1 首帧 … @图片N 尾帧,阶段制事件脚本,{} 台词。"""
    sd, cells = clip["sd"], clip["cells"]
    n = len(cells)
    A, K = cfg["assets"]["sheets"], cfg["assets"]["voices"]
    L = ["【生成目标】", f"{sd['goal']} {cfg['sd']['style']}。", "", "【参考素材职责】",
         f"以@图片1至@图片{n}的顺序作为关键帧。", "@图片1作为首帧。", f"该首帧定义{sd['first']}"]
    for i, st in enumerate(sd["kf"][:n - 2]):
        L.append(f"@图片{i + 2}定义第{ORD[i]}个关键帧：{st}")
    L += [f"@图片{n}作为尾帧。", f"该尾帧定义{sd['kf'][n - 2]}"]
    for i, s in enumerate(sheets_for(clip, "sd"), n + 1):
        L.append(f"@图片{i}用于{A[s]['sd']}的{A[s].get('sd_role', '五官、发型和服装身份')}，不改变各关键帧构图。")
    for i, v in enumerate(voices_for(clip, "sd"), 1):
        L.append(f"@音频{i}用于{K[v]['label']}的音色参考，只提供音色与语气，不采用音频中的台词内容。")
    # 场景句:教学镜用全局 scene_note_macro;否则逐条 sd.scene 优先(一条片里换了场景就写逐条的),再退回全局 sd.scene
    scene = (cfg["sd"]["scene_note_macro"] if sd.get("teaching")
             else f"场景为{sd.get('scene') or cfg['sd']['scene']}。")
    L += ["", "【主体与关系】", scene,
          f"关键帧顺序即镜头推进顺序：画面依次经过@图片1至@图片{n}定义的状态；关键帧之间必须是连续可见的具体动作或镜头运动，"
          "每个关键帧状态内部也持续存在微动作（水珠滑动、毛尖颤动、光效流动、镜头极缓推近），全片没有任何超过一秒的完全静止画面。",
          "", "【事件脚本】"] + list(sd["beats"]) + ["", "【保持一致】", sd["keep"], "", "【声音】", sd["sound"]]
    return "\n".join(L)


def audio_text(clip, target, paths=None):
    """这条片里"会被念出来"的文字:读音锁字符必须出现在这里。
    H3 若用了固定的现成提示词文件(h3_prompt_file),以文件内容为准。"""
    if target == "h3":
        if clip.get("h3_prompt_file") and paths:
            return open(paths.abs(clip["h3_prompt_file"]), encoding="utf-8").read()
        return "".join(d[3] for d in clip["h3"]["dlg"])
    return "".join(re.findall(r"\{([^}]*)\}", " ".join(clip["sd"]["beats"])))


def lint(cfg, clip, paths, target):
    E, W = [], []
    fps = cfg["h3"].get("fps", 24)
    for cell in sorted({c for c in clip["cells"]} | {c for c, _ in clip["kfs"]}):
        if not os.path.exists(paths.cell(cfg, cell)):
            E.append(f"单格不存在: {paths.cell(cfg, cell)}")
    for s in sheets_for(clip, target):
        if not os.path.exists(paths.sheet(cfg, s)):
            E.append(f"身份 Sheet 不存在: {paths.sheet(cfg, s)}")
    for v in voices_for(clip, target):
        if not os.path.exists(paths.voice(cfg, v)):
            E.append(f"音色锚不存在: {paths.voice(cfg, v)}")
    said = audio_text(clip, target, paths)
    sub = clip.get("subtitle", "")
    for orig, lock in cfg.get("pronunciation_locks", []):
        if orig in sub and lock not in said:
            E.append(f"读音锁丢失: 字「{orig}」在原文里,但替身「{lock}」没出现在 {target} 台词中")
    if not said.strip():
        E.append(f"{target} 台词为空")

    if target == "h3":
        if clip["kfs"][0][1] != 0:
            E.append(f"第一格 {clip['kfs'][0][0]} 必须钉在第 0 帧(首帧锚),现在是 {clip['kfs'][0][1]}")
        if clip.get("h3_prompt_file"):
            if not os.path.exists(paths.abs(clip["h3_prompt_file"])):
                E.append("现成提示词不存在: " + paths.abs(clip["h3_prompt_file"]))
            return E, W
        h3, kd = clip["h3"], {c: f for c, f in clip["kfs"]}
        for cell, shot_i, _ in h3["anchors"]:
            if cell not in kd:
                E.append(f"anchors 的格 {cell} 不在关键帧表里")
            elif shot_i <= len(h3["shots"]):
                cut = h3["shots"][shot_i - 1][0]
                if cut is not None and kd[cell] != round(cut * fps):
                    W.append(f"{cell} 钉在帧 {kd[cell]},但 [Shot {shot_i}] 切点 {cut}s×{fps}={round(cut * fps)}")
        for shot_i, *_ in h3["dlg"]:
            if shot_i > len(h3["shots"]):
                E.append(f"台词挂在 [Shot {shot_i}],但只有 {len(h3['shots'])} 个 Shot")
        for n in re.findall(r"<Picture (\d+)>", h3["s1"]):
            if int(n) > len(sheets_for(clip, "h3")):
                W.append(f"s1 里引用了 <Picture {n}>,但本条只挂 {len(sheets_for(clip, 'h3'))} 张 Sheet(标签悬空)")
    else:
        sd = clip["sd"]
        if len(sd["kf"]) < len(clip["cells"]) - 1:
            E.append(f"sd.kf 只有 {len(sd['kf'])} 条,需要 {len(clip['cells']) - 1} 条(首/中间/尾状态)")
        cast = sd.get("cast", list(sheets_for(clip, "sd")))
        for c in cast:
            if c not in sheets_for(clip, "sd"):
                E.append(f"画内角色 {c} 没有挂身份 Sheet(缺锚会画成另一个人或第三个小孩)")
        blob = " ".join([sd["goal"], sd["first"], sd["keep"]] + list(sd["kf"]) + list(sd["beats"]))
        hits = [w for w in STATIC_WORDS if w in blob]
        n_sh = len(sheets_for(clip, "sd"))
        if not cast and not CAMERA_RE.search(sd["goal"]):
            W.append("无人物镜头且未写相机主约束:本身持续有动作的镜头可以不加;若体检出定格,"
                     "首选在【生成目标】最前加「镜头全程缓慢连续推近…不得固定机位」(实测只补微动作仍 2 段定格)")
        if hits:
            W.append(f"含定格措辞 {hits}(人物镜头/持续动作镜头可保留;体检出定格时按 static-prevention.md 改写)")
        n_img = len(clip["cells"]) + n_sh
        if n_img > 10 or len(voices_for(clip, "sd")) > 5:
            E.append(f"参考超限: 图 {n_img}/10, 音 {len(voices_for(clip, 'sd'))}/5 (mixed2video)")
    return E, W


def lint_overlap(cfg, allow=False):
    """拆条原则:同一张板拆成多条视频时,相邻两条必须共用一格(重叠),且后一条首格钉在第 0 帧。
    这是剪辑能消重、接缝不跳的结构前提;没有它,两条独立渲染之间只能硬切。"""
    if allow:
        return []
    E, by_grid = [], {}
    for clip in cfg["clips"]:
        g = clip.get("grid")
        if g:
            by_grid.setdefault(g, []).append(clip)
    for g, clips in by_grid.items():
        for prev, cur in zip(clips, clips[1:]):
            if not prev.get("cells") or not cur.get("cells"):
                continue
            overlap = prev["cells"][-1]
            if cur["cells"][0] != overlap:
                E.append(f"板 {g}:{prev['name']} 末格 {overlap} 与 {cur['name']} 首格 {cur['cells'][0]} 不重合"
                         f" —— 拆条必须共用一格(a=P01–P05 / b=P05–P09)")
            elif cur.get("kfs") and list(cur["kfs"][0]) != [overlap, 0]:
                E.append(f"板 {g}:{cur['name']} 的首格 {overlap} 没钉在第 0 帧(现为 {cur['kfs'][0]})")
    return E


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--target", default="both", choices=["h3", "sd", "both"])
    ap.add_argument("--clips", default="")
    ap.add_argument("--strict", action="store_true", help="警告也按失败处理")
    ap.add_argument("--allow-no-overlap", action="store_true",
                    help="跳过拆条重叠校验(默认:同板相邻两条必须共用一格)")
    a = ap.parse_args()
    cfg = load_config(a.config)
    P = Paths(cfg)
    targets = ["h3", "sd"] if a.target == "both" else [a.target]
    only = [s for s in a.clips.split(",") if s]
    dirs = {"h3": P.work_rel(cfg["h3"].get("prompt_subdir", "prompts_h3")),
            "sd": P.work_rel(cfg["sd"].get("prompt_subdir", "prompts_sd"))}
    bad, amap = 0, {}
    pair_E = lint_overlap(cfg, allow=a.allow_no_overlap)
    if pair_E and not only:
        bad += len(pair_E)
        print("[FAIL] 拆条重叠校验")
        for e in pair_E:
            print("   E:", e)
    for clip in cfg["clips"]:
        name = clip["name"]
        if only and name not in only:
            continue
        for t in targets:
            E, W = lint(cfg, clip, P, t)
            if a.strict:
                E, W = E + W, []
            tag = f"{name}/{t}"
            if E:
                bad += 1
                print(f"[FAIL] {tag}")
                for e in E:
                    print("   E:", e)
                continue
            custom = clip.get("h3_prompt_file") if t == "h3" else None
            if custom:
                src = P.abs(custom)
                if not os.path.exists(src):
                    print(f"[FAIL] {tag} 现成提示词不存在: {src}")
                    bad += 1
                    continue
                txt = open(src, encoding="utf-8").read()
            else:
                txt = h3_text(cfg, clip) if t == "h3" else sd_text(cfg, clip)
            os.makedirs(dirs[t], exist_ok=True)
            out = os.path.join(dirs[t], f"{name}_prompt.txt")
            open(out, "w", encoding="utf-8").write(txt)
            print(f"[OK] {tag} -> {out} ({len(txt)} 字)")
            for w in W:
                print("   W:", w)
            if t == "sd":
                pics = {f"@图片{i + 1}": P.cell(cfg, c) for i, c in enumerate(clip["cells"])}
                for i, s in enumerate(sheets_for(clip, "sd"), len(clip["cells"]) + 1):
                    pics[f"@图片{i}"] = P.sheet(cfg, s)
                auds = {f"@音频{i + 1}": P.voice(cfg, v) for i, v in enumerate(voices_for(clip, "sd"))}
                amap[name] = {"images": pics, "audios": auds}
    if "sd" in targets:
        os.makedirs(dirs["sd"], exist_ok=True)
        old = {}
        amap_path = os.path.join(dirs["sd"], "asset_map.json")
        if only and os.path.exists(amap_path):
            old = json.load(open(amap_path, encoding="utf-8"))
        old.update(amap)
        json.dump(old, open(amap_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("asset_map:", amap_path)
    print("==== GEN DONE ====", "全部通过" if not bad else f"{bad} 项未通过")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
