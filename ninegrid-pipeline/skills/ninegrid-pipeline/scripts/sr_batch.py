# -*- coding: utf-8 -*-
"""超分队列:等 GPU 空闲(ComfyUI 队列清空 + 显存够)→ 逐条 sr_video.py 超分。断点续跑。

用法:
  python -I sr_batch.py --config pipeline.json --dry-run
  python -I sr_batch.py --config pipeline.json                       # sd.out_dir 下匹配 pattern 的全部
  python -I sr_batch.py --config pipeline.json --files a480.mp4 b480.mp4
  python -I sr_batch.py --config pipeline.json --pattern "*订正*.mp4"

为什么这样写(都是实测):
  · sr_video.py 依赖的 spandrel/torch 只装在 ComfyUI 的 venv 里 → 必须用 venv 的 python 跑;
  · 超分和 ComfyUI 渲染抢同一张卡:ComfyUI 在渲时跑超分会被饿成 2 分钟/帧 → 先 /free 卸模型、
    等队列为空且显存空闲 ≥ min_free_mb 再开始;
  · 每条 10s 片约 243 帧,实测 3 秒/帧上下(≈12-17 分钟/条),看进度数临时目录 up/ 里的帧数;
  · sr_video.py 的临时帧默认落 C 盘 TEMP → 配 sr.tmp_dir 指到 D 盘(需先建目录),避免 C 盘余量不足;
  · 输出强制 yuv420p(sr_video.py 内已断言),多数播放器才打得开。"""
import argparse
import glob
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (utf8_stdout, load_config, Paths, comfy_http,  # noqa: E402
                    comfy_queue, gpu_free_mb, is_done)


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--src-dir", default="")
    ap.add_argument("--pattern", default="", help="默认取 sr.pattern(*480*.mp4)")
    ap.add_argument("--files", nargs="*", default=[])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-wait", action="store_true", help="不等 GPU 空闲立即开始")
    a = ap.parse_args()
    cfg = load_config(a.config)
    P = Paths(cfg)
    R = cfg["sr"]
    srcd = P.work_rel(a.src_dir or cfg["sd"].get("out_dir", "sd_out"))
    outd = os.path.join(srcd, R.get("out_subdir", "sr720"))
    pattern = a.pattern or R.get("pattern", "*480*.mp4")
    srcs = [P.abs(f) for f in a.files] if a.files else sorted(glob.glob(os.path.join(srcd, pattern)))
    os.makedirs(outd, exist_ok=True)

    todo = []
    for src in srcs:
        name = os.path.splitext(os.path.basename(src))[0]
        dst = os.path.join(outd, f"{name}{R.get('out_suffix', '_sr720')}.mp4")
        if is_done(dst):
            print(f"{name:<36} SKIP 已有 -> {dst}")
        else:
            print(f"{name:<36} TODO")
            todo.append((src, dst))
    print(f"超分 {len(todo)} 条: {R.get('scale', 1.5)}x, batch={R.get('batch', 4)}, 输出 {outd}")
    if a.dry_run or not todo:
        print("==== DRY-RUN/无待办 ====")
        sys.exit(0)

    env = os.environ.copy()
    if R.get("tmp_dir"):
        tmp = P.abs(R["tmp_dir"])
        os.makedirs(tmp, exist_ok=True)
        env["TEMP"] = env["TMP"] = tmp
    if not a.no_wait:
        base = cfg["h3"].get("comfy_base", "http://127.0.0.1:8188")
        deadline = time.time() + R.get("wait_max_min", 240) * 60
        comfy_http(base, "/free", {"unload_models": True, "free_memory": True})
        while True:
            q = comfy_queue(base)
            free = gpu_free_mb()
            idle = (q is None or q == (0, 0))
            if idle and free >= R.get("min_free_mb", 3000):
                print(f"GPU 就绪: 队列 {q}, 空闲 {free}MB", flush=True)
                break
            if time.time() > deadline:
                sys.exit(f"等待 GPU 超时: 队列 {q}, 空闲 {free}MB")
            print(f"等待 GPU: 队列 {q}, 空闲 {free}MB", flush=True)
            time.sleep(30)

    py, tool = R["venv_python"], R["sr_video"]
    results, t0 = {}, time.time()
    for src, dst in todo:
        name = os.path.splitext(os.path.basename(src))[0]
        try:
            r = subprocess.run([py, "-I", tool, src, dst, str(R.get("scale", 1.5)), str(R.get("batch", 4))],
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=R.get("timeout_sec", 1800), env=env)
            tail = (r.stdout or "") + (r.stderr or "")
            if r.returncode == 0 and os.path.exists(dst):
                print(name, "OK", f"{os.path.getsize(dst) // 1024}KB", f"{time.time() - t0:.0f}s", flush=True)
                results[name] = "ok"
            else:
                print(name, "FAIL:", tail[-250:], flush=True)
                results[name] = "fail"
        except Exception as e:
            print(name, "FAIL:", str(e)[:200], flush=True)
            results[name] = "fail"
    print(f"==== SR DONE {(time.time() - t0) / 60:.1f} min ====", results, flush=True)
    sys.exit(1 if "fail" in results.values() else 0)


if __name__ == "__main__":
    main()
