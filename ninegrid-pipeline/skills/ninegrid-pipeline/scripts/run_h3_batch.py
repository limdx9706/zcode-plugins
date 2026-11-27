# -*- coding: utf-8 -*-
"""本地 MiniMax H3 快速管道批量渲染:每拍关键帧锁定(AddGuide 链式钉单格)。

用法:
  python -I run_h3_batch.py --config pipeline.json --steps 4            # Pass1 快速(turbo LoRA,约 10-12 分/条)
  python -I run_h3_batch.py --config pipeline.json --steps 25           # Pass2 最高质量(无 LoRA,约 40-45 分/条)
  python -I run_h3_batch.py --config pipeline.json --steps 4 --clips c01a,c01b --dry-run

每条:refs = 身份 Sheet(token);五张单格按 clip.kfs 的帧号逐个 AddGuide 像素锚定(第一格 @0 由
chain_image 完成);refAudios = 音色锚(按出声顺序 = S1/S2)。单格不做 token 参考 —— 同一张图
"既是首帧像素又是 token"会产生姿态冲突(双刷头鬼影)。
断点续跑:输出文件已存在(>100KB)跳过。"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (utf8_stdout, load_config, Paths, sh, comfy_http,  # noqa: E402
                    gpu_free_mb, is_done, sheets_for, voices_for)


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--steps", required=True)
    ap.add_argument("--clips", default="")
    ap.add_argument("--dry-run", action="store_true", help="只检查环境与素材、打印计划,不上传不提交")
    a = ap.parse_args()
    cfg = load_config(a.config)
    P = Paths(cfg)
    H = cfg["h3"]
    steps = int(a.steps)
    tag = {4: "pass1", 25: "pass2"}.get(steps, f"s{steps}")
    outd = P.work_rel(H.get("out_dir", "out_h3") + os.sep + tag)
    pdir = P.work_rel(H.get("prompt_subdir", "prompts_h3"))
    only = [s for s in a.clips.split(",") if s]
    os.makedirs(outd, exist_ok=True)

    jobs = []
    for clip in cfg["clips"]:
        if only and clip["name"] not in only:
            continue
        seed = int(clip.get("seed_override", {}).get(str(steps), H.get("seed", 20261122)))
        out = os.path.join(outd, f"{clip['name']}_{tag}_keyframe_s{steps}_seed{seed}.mp4")
        pf = clip.get("h3_prompt_file")
        prompt_path = P.abs(pf) if pf else os.path.join(pdir, f"{clip['name']}_prompt.txt")
        jobs.append((clip, seed, out, prompt_path))

    # ---- 计划与体检 ----
    plan_ok = True
    for clip, seed, out, pp in jobs:
        state = "SKIP(已有)" if is_done(out) else "RENDER"
        print(f"{clip['name']:<6} {state:<10} seed={seed} kfs={clip['kfs']} sheets={clip['sheets']} "
              f"voices={clip['voices']}\n       -> {out}")
        if state == "SKIP(已有)":
            continue
        if not os.path.exists(pp):
            print("   !! 提示词不存在,先跑 gen_prompts.py:", pp)
            plan_ok = False
        for cell in {c for c, _ in clip["kfs"]}:
            if not os.path.exists(P.cell(cfg, cell)):
                print("   !! 单格不存在:", P.cell(cfg, cell))
                plan_ok = False
        for s in sheets_for(clip, "h3"):
            if not os.path.exists(P.sheet(cfg, s)):
                print("   !! Sheet 不存在:", P.sheet(cfg, s))
                plan_ok = False
        for v in voices_for(clip, "h3"):
            if not os.path.exists(P.voice(cfg, v)):
                print("   !! 音色锚不存在:", P.voice(cfg, v))
                plan_ok = False
    base = H.get("comfy_base", "http://127.0.0.1:8188")
    alive = comfy_http(base, "/system_stats") is not None
    todo = [j for j in jobs if not is_done(j[2])]
    print(f"ComfyUI {base}: {'在线' if alive else '离线'} | GPU 空闲 {gpu_free_mb()}MB | 待渲染 {len(todo)} 条")
    if not alive and todo:
        print("启动(必须 venv):cd /d/AI/image/ComfyUI && ./venv/Scripts/python.exe main.py "
              "--listen 127.0.0.1 --port 8188 --cache-none --disable-auto-launch")
    if a.dry_run or not plan_ok or not todo:
        print("==== DRY-RUN/计划结束 ====")
        sys.exit(0 if plan_ok else 1)

    # ---- 渲染 ----
    tools = H["comfy_tools"]
    sys.path.insert(0, os.path.dirname(tools))
    import comfy_gen as cg  # noqa: E402
    results, t0 = {}, time.time()
    for clip, seed, out, pp in jobs:
        if is_done(out):
            results[clip["name"]] = 0
            continue
        name = clip["name"]
        try:
            prompt = open(pp, encoding="utf-8").read()
            sheet_names = [cg.upload_image(P.sheet(cfg, s)) for s in sheets_for(clip, "h3")]
            audio_names = [cg.upload_audio(P.voice(cfg, v)) for v in voices_for(clip, "h3")]
            first_cell = clip["kfs"][0][0]
            chain_name = cg.upload_image(P.cell(cfg, first_cell))
            frames = int(clip.get("frames", H.get("frames", 243)))
            graph = cg.build_h3_r2v(prompt, sheet_names, H.get("w", 864), H.get("h", 480),
                                    frames, seed, steps=steps,
                                    use_lora=(steps == 4), ref_audio_names=audio_names,
                                    chain_image=chain_name)
            prev, nid, lid = "46", 50, 60
            for cell, fr in clip["kfs"][1:]:
                img = cg.upload_image(P.cell(cfg, cell))
                graph[str(lid)] = {"class_type": "LoadImage", "inputs": {"image": img}}
                graph[str(nid)] = {"class_type": "MiniMaxH3AddGuide", "inputs": {
                    "positive": [prev, 0], "latent": ["5", 1], "vae": ["3", 0],
                    "image": [str(lid), 0], "frame_idx": fr}}
                prev = str(nid)
                nid += 1
                lid += 1
            graph["11"]["inputs"]["conditioning"] = [prev, 0]
            print(f"=== {name} ({tag} s{steps} seed {seed}) start {time.time() - t0:.0f}s ===", flush=True)
            filename, subfolder, ftype = cg.run_graph(graph, H.get("timeout", 7200))
            n = cg.download(filename, subfolder, ftype, out)
            print(name, "OK", n, "bytes", flush=True)
            results[name] = 0
        except Exception as e:
            print(name, "FAIL:", str(e)[-300:], flush=True)
            results[name] = 1
    print(f"==== ALL DONE {(time.time() - t0) / 60:.0f} min ====", results, flush=True)
    sys.exit(1 if any(results.values()) else 0)


if __name__ == "__main__":
    main()
