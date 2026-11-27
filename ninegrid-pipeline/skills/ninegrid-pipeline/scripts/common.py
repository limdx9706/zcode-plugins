# -*- coding: utf-8 -*-
"""ninegrid-pipeline 共用工具:配置加载、路径解析、子进程、JSON、GPU/ComfyUI 探测。
所有脚本都读同一份 pipeline.json(结构见 references/pipeline-config.md)。"""
import json
import os
import subprocess
import sys
import urllib.request


def utf8_stdout():
    """python -I 会忽略 PYTHONIOENCODING,统一在这里把输出流切到 UTF-8。"""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def load_config(path):
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    for k in ("project", "clips"):
        if k not in cfg:
            raise SystemExit(f"配置缺字段: {k}")
    return cfg


def get_clip(cfg, name):
    for c in cfg["clips"]:
        if c["name"] == name:
            return c
    raise SystemExit(f"配置里没有片段: {name}")


def _for(clip, target, key):
    """某条目标(h3 / sd)自己的素材表;没单独指定就用 clip 顶层的默认值。
    两条线的 Sheet 可能不同:例 c05a 的 H3 版只挂小雨就够,SD 版必须补困困 Sheet。"""
    own = clip.get(target) or {}
    return own.get(key) or clip.get(key, [])


def sheets_for(clip, target):
    return _for(clip, target, "sheets")


def voices_for(clip, target):
    return _for(clip, target, "voices")


class Paths:
    """把配置里的路径解析成绝对路径。支持 <root> / <handoff_dir> / <work_dir> 占位,
    相对路径按项目根解析。"""

    def __init__(self, cfg):
        proj = cfg["project"]
        self.root = os.path.abspath(proj["root"])
        self.handoff, self.work = "", ""            # 先占位,abs() 里的替换才是空操作
        self.handoff = self.abs(proj.get("handoff_dir") or self.root)
        self.work = self.abs(proj.get("work_dir") or ".")

    def abs(self, p):
        p = (p.replace("<root>", self.root)
              .replace("<handoff_dir>", self.handoff)
              .replace("<work_dir>", self.work))
        if os.path.isabs(p):
            return os.path.normpath(p)
        return os.path.normpath(os.path.join(self.root, p))

    def work_rel(self, p):
        """输出目录类路径(prompt_subdir / out_dir):相对路径按 work_dir 解析,绝对路径与占位符照常。"""
        p = (p.replace("<root>", self.root)
              .replace("<handoff_dir>", self.handoff)
              .replace("<work_dir>", self.work))
        if os.path.isabs(p):
            return os.path.normpath(p)
        return os.path.normpath(os.path.join(self.work, p))

    # ---- 素材路径 ----
    def cell(self, cfg, cell):
        return self.abs(cfg["assets"]["cells_dir"] + os.sep + f"{cell}.png")

    def sheet(self, cfg, key):
        return self.abs(cfg["assets"]["sheets"][key]["path"])

    def voice(self, cfg, key):
        return self.abs(cfg["assets"]["voices"][key]["path"])


def sh(cmd, cwd=None, timeout=180):
    """Windows 默认 locale 是 GBK:子进程输出一律显式 UTF-8 解码,否则中文 prompt 直接炸。"""
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def jparse(s):
    """libtv 的 stdout 可能带尾随内容:取第一个完整 JSON 对象。"""
    i = (s or "").find("{")
    if i < 0:
        raise RuntimeError("输出里没有 JSON: " + str(s)[-200:])
    d, _ = json.JSONDecoder().raw_decode(s[i:])
    return d


def ffprobe_duration(path):
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "csv=p=0", path])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def ffprobe_fps(path):
    r = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
            "stream=r_frame_rate", "-of", "csv=p=0", path])
    try:
        a, b = r.stdout.strip().split("/")
        return abs(float(a) / float(b))
    except Exception:
        return 24.0


def gpu_free_mb():
    r = sh(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"])
    try:
        return int(r.stdout.strip().splitlines()[0])
    except Exception:
        return -1


def comfy_http(base, path, body=None, timeout=10):
    """ComfyUI REST;服务不可达返回 None。body 为 dict 时发 POST。"""
    try:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(base.rstrip("/") + path, data=data,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            t = r.read().decode("utf-8")
            return json.loads(t) if t.strip() else {}
    except Exception:
        return None


def comfy_queue(base):
    q = comfy_http(base, "/queue")
    if not q:
        return None
    return len(q.get("queue_running", [])), len(q.get("queue_pending", []))


def is_done(path, min_bytes=100000):
    """断点续跑判据:输出文件已存在且大于 min_bytes。"""
    return os.path.exists(path) and os.path.getsize(path) > min_bytes
