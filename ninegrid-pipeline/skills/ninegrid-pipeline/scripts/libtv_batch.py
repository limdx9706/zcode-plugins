# -*- coding: utf-8 -*-
"""LibTV 批量:上传素材 → 建视频节点 → 轮询 → 下载(SD2.5 Flash 等)。断点续跑,三段式跳过:
本地已有成片 → 跳过;画布已有节点且有产物 → 直接下载;都没有 → 上传 + 创建。

用法(在哪个目录运行都行:脚本内部把 cwd 切到 project.root,画布绑定在根目录的 .libtv):
  python -I libtv_batch.py --config pipeline.json --dry-run
  python -I libtv_batch.py --config pipeline.json                       # 全部
  python -I libtv_batch.py --config pipeline.json --clips c01a,c01b    # 指定
  python -I libtv_batch.py --config pipeline.json --clips c05a --suffix sd25f480_订正 --reuse-uploaded
                                                                     # 重抽:新节点名 + 订正后缀,复用已上传素材

素材顺序 = asset_map.json:@图片1..N(单格节拍序 + 身份 Sheet)在前,@音频1..M(按出声顺序)在后。
花积分的步骤:先 --dry-run 看条数与预算,用户点头再去掉 --dry-run。"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (utf8_stdout, load_config, Paths, sh, jparse, is_done,  # noqa: E402
                    sheets_for, voices_for)

FAILED = ("3", "4", "5")     # taskInfo.status:2=成功 3/4/5=失败


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--clips", default="")
    ap.add_argument("--suffix", default="", help="节点名后缀,默认取 sd.node_suffix;重抽用如 sd25f480_订正")
    ap.add_argument("--resolution", default="", help="覆盖配置里的分辨率(480p / 720p)")
    ap.add_argument("--reuse-uploaded", action="store_true",
                    help="不重复上传,--left 直接用素材显示名(同一批素材重抽时用)")
    ap.add_argument("--dry-run", action="store_true", help="只探测已有节点/本地文件并报预算,不上传不创建")
    a = ap.parse_args()
    cfg = load_config(a.config)
    P = Paths(cfg)
    S = cfg["sd"]
    root = P.root
    outd = P.work_rel(S.get("out_dir", "sd_out"))
    pdir = P.work_rel(S.get("prompt_subdir", "prompts_sd"))
    suffix = a.suffix or S.get("node_suffix", "sd25f480")
    resolution = a.resolution or S.get("resolution", "480p")
    only = [s for s in a.clips.split(",") if s]
    os.makedirs(outd, exist_ok=True)
    amap = json.load(open(os.path.join(pdir, "asset_map.json"), encoding="utf-8"))

    st = sh(["libtv", "status"], cwd=root)
    try:
        logged = bool(jparse(st.stdout).get("auth", {}).get("loggedIn"))
    except Exception:
        logged = False
    print("libtv:", "已登录" if logged else "未登录(先 libtv login web --open)", "| 项目根:", root)

    def upload(name, path, typ):
        p = sh(["libtv", "upload", name, "-t", typ, "-f", path], cwd=root)
        if p.returncode != 0:
            raise RuntimeError("上传失败: " + (p.stderr or p.stdout)[-200:])
        return jparse(p.stdout).get("nodeKey")

    def probe(name):
        p = sh(["libtv", "node", name], cwd=root)
        if p.returncode != 0 or "{" not in (p.stdout or ""):
            return None
        try:
            d = jparse(p.stdout)
        except Exception:
            return None
        # 节点不存在时 libtv 不报错,而是返回 {"count":0,"matches":[]} —— 退出码 0 不代表节点存在
        if "nodeKey" not in d:
            m = d.get("matches") or []
            if len(m) != 1:
                return None
            d = m[0]
        data = d.get("data") if isinstance(d.get("data"), dict) else d
        return data if isinstance(data, dict) else None

    def download(name, dst):
        p = sh(["libtv", "download", "-n", name, "--watermark", "false", "-o", outd], cwd=root, timeout=600)
        src = next((ln.strip() for ln in (p.stdout or "").splitlines() if ln.strip().endswith(".mp4")), None)
        if not src:
            raise RuntimeError("下载失败: " + (p.stderr or "")[-200:])
        if os.path.abspath(src) != os.path.abspath(dst):
            os.replace(src, dst)
        return dst

    todo = []
    for clip in cfg["clips"]:
        if only and clip["name"] not in only:
            continue
        node = f"{clip['name']}_{suffix}"
        dst = os.path.join(outd, f"{node}.mp4")
        if is_done(dst):
            print(f"{clip['name']:<6} SKIP 本地已有 -> {dst}")
            continue
        data = probe(node)
        if data and data.get("url"):
            print(f"{clip['name']:<6} 画布已有产物(直接回收下载)")
            todo.append((clip, node, dst, "recover"))
            continue
        state = "新建" if not data else f"节点已存在(status={(data.get('taskInfo') or {}).get('status')},无产物)"
        print(f"{clip['name']:<6} {state}")
        todo.append((clip, node, dst, "create"))
    n_new = sum(1 for t in todo if t[3] == "create")
    per = S.get("credit_per_clip")
    if per:
        print(f"预算:新建 {n_new} 条 × {per} 积分 ≈ {n_new * per} 积分(回收下载不计费)")
    if a.dry_run or not todo:
        print("==== DRY-RUN/无待办 ====")
        sys.exit(0 if logged else 1)

    results, t0 = {}, time.time()
    for clip, node, dst, action in todo:
        name = clip["name"]
        try:
            if action == "create":
                if a.reuse_uploaded:
                    lefts = [f"{name}_KF{i}" for i in range(1, len(clip["cells"]) + 1)]
                    lefts += [f"{name}_Sheet_{cfg['assets']['sheets'][s]['label']}" for s in sheets_for(clip, "sd")]
                    lefts += [f"{name}_音色_{cfg['assets']['voices'][v]['label']}" for v in voices_for(clip, "sd")]
                else:
                    lefts = []
                    m = amap[name]
                    n_cell = len(clip["cells"])
                    for i, path in enumerate(m["images"].values(), 1):
                        if i <= n_cell:
                            lefts.append(upload(f"{name}_KF{i}", path, "image"))
                        else:
                            s = sheets_for(clip, "sd")[i - n_cell - 1]
                            lefts.append(upload(f"{name}_Sheet_{cfg['assets']['sheets'][s]['label']}", path, "image"))
                    for v, path in zip(voices_for(clip, "sd"), m["audios"].values()):
                        lefts.append(upload(f"{name}_音色_{cfg['assets']['voices'][v]['label']}", path, "audio"))
                prompt = open(os.path.join(pdir, f"{name}_prompt.txt"), encoding="utf-8").read()
                cmd = ["libtv", "node", "create", node, "-t", "video", "--prompt", prompt,
                       "--set", f"model={S['model']}", "--set", f"modeType={S['modeType']}",
                       "--set", f"ratio={S['ratio']}", "--set", f"resolution={resolution}",
                       # 逐条时长:clip.sd.duration 优先(Seedance 2.5 取整数秒 4–15),否则用全局 sd.duration
                       "--set", f"duration={(clip.get('sd') or {}).get('duration') or S['duration']}",
                       "--set", f"enableSound={S.get('enableSound', 'on')}",
                       "--set", f"count={S.get('count', 1)}"]
                for l in lefts:
                    cmd += ["--left", l]
                cmd += ["--run"]
                p = sh(cmd, cwd=root)
                d = jparse(p.stdout)          # 报"已存在显示名"也可能其实建成功了 → 以 probe 为准
                print(name, "submitted", d.get("newNodeKey"), flush=True)
                shells = 0
                for _ in range(S.get("poll_max", 60)):
                    time.sleep(S.get("poll_sec", 12))
                    data = probe(node) or {}
                    ti = data.get("taskInfo") or {}
                    if data.get("url"):
                        break
                    if str(ti.get("status")) in FAILED:
                        raise RuntimeError("生成失败: " + json.dumps(ti, ensure_ascii=False)[:200])
                    if str(ti.get("status")) == "2":
                        shells += 1
                        if shells >= 3:
                            raise RuntimeError("空壳节点(状态成功但无产物)=生成静默失败 → 换节点名重提:--suffix "
                                               + suffix + "_r2")
                if not (probe(node) or {}).get("url"):
                    raise RuntimeError("轮询超时,节点仍在跑;稍后重跑本脚本会直接回收下载")
            download(node, dst)
            print(name, "OK", dst, f"{time.time() - t0:.0f}s", flush=True)
            results[name] = "ok"
        except Exception as e:
            print(name, "FAIL:", str(e)[-240:], flush=True)
            results[name] = "fail"
    print("==== LIBTV BATCH DONE", f"{(time.time() - t0) / 60:.1f} min ====", results, flush=True)
    sys.exit(1 if "fail" in results.values() else 0)


if __name__ == "__main__":
    main()
