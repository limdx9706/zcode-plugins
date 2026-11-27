#!/usr/bin/env python3
"""gzh-craft · 官方 API 交付：HTML + 本地图片 -> 公众号草稿。

零第三方依赖（只用 Python 标准库）。

用法：
  export WECHAT_APPID=wx...
  export WECHAT_SECRET=...

  # 只建草稿
  python3 wechat_draft.py \
    --html article.html \
    --title "标题" \
    --author "作者" \
    --digest "摘要" \
    --cover cover.jpg

  # 认证服务号：建草稿并发布，拿 article_url
  python3 wechat_draft.py ... --publish

说明：
- 正文图逐张上传到 media/uploadimg，并替换 HTML 里的 src；
- 封面走 material/add_material，拿 thumb_media_id；
- 需要 AppID/AppSecret + 运行机器出口 IP 在公众号后台白名单；
- 个人订阅号通常只能建草稿，freepublish 会被 48001 拒绝；
- 不会打印 AppSecret。
"""

import argparse
import json
import mimetypes
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

API = "https://api.weixin.qq.com"
DEFAULT_CACHE = Path.home() / ".cache" / "gzh-craft-token.json"


def die(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    raise SystemExit(1)


def _request(req: urllib.request.Request, timeout: int = 90) -> dict:
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        raise RuntimeError(f"HTTP {e.code}: {body}") from e


def get_json(url: str, params: dict) -> dict:
    full = url + "?" + urllib.parse.urlencode(params)
    return _request(urllib.request.Request(full, method="GET"))


def post_json(url: str, params: dict, payload: dict) -> dict:
    full = url + "?" + urllib.parse.urlencode(params)
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        full,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    return _request(req)


def post_multipart(url: str, params: dict, file_path: Path, field: str = "media") -> dict:
    boundary = "----gzhcraft" + uuid.uuid4().hex
    mime = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    body = bytearray()
    body += f"--{boundary}\r\n".encode()
    body += (
        f'Content-Disposition: form-data; name="{field}"; '
        f'filename="{file_path.name}"\r\n'
    ).encode()
    body += f"Content-Type: {mime}\r\n\r\n".encode()
    body += file_path.read_bytes()
    body += f"\r\n--{boundary}--\r\n".encode()

    full = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(
        full,
        data=bytes(body),
        method="POST",
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Content-Length": str(len(body)),
        },
    )
    return _request(req, timeout=120)


def get_token(appid: str, secret: str, cache_path: Path) -> str:
    now = int(time.time())
    if cache_path.exists():
        try:
            data = json.loads(cache_path.read_text(encoding="utf-8"))
            if data.get("appid") == appid and int(data.get("expires_at", 0)) > now + 60:
                return data["access_token"]
        except Exception:
            pass

    data = get_json(
        f"{API}/cgi-bin/token",
        {"grant_type": "client_credential", "appid": appid, "secret": secret},
    )
    if "access_token" not in data:
        die(f"get token failed: {data}")

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps(
            {
                "appid": appid,
                "access_token": data["access_token"],
                "expires_at": now + int(data.get("expires_in", 7200)),
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    os.chmod(cache_path, 0o600)
    return data["access_token"]


def upload_body_image(token: str, path: Path) -> str:
    data = post_multipart(
        f"{API}/cgi-bin/media/uploadimg",
        {"access_token": token},
        path,
    )
    if "url" not in data:
        die(f"uploadimg failed for {path}: {data}")
    return data["url"]


def upload_cover(token: str, path: Path) -> str:
    data = post_multipart(
        f"{API}/cgi-bin/material/add_material",
        {"access_token": token, "type": "image"},
        path,
    )
    if "media_id" not in data:
        die(f"add_material failed for {path}: {data}")
    return data["media_id"]


def download_remote(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=60) as resp:
        dest.write_bytes(resp.read())


def resolve_image(src: str, html_dir: Path, tmpdir: Path) -> Path:
    if src.startswith(("http://", "https://")):
        suffix = Path(urllib.parse.urlparse(src).path).suffix or ".jpg"
        dest = tmpdir / f"remote-{abs(hash(src))}{suffix}"
        download_remote(src, dest)
        return dest
    p = Path(src)
    if not p.is_absolute():
        p = html_dir / p
    if not p.exists():
        die(f"image not found: {src} (resolved: {p})")
    return p


def replace_src(html: str, old: str, new: str) -> str:
    return html.replace(f'src="{old}"', f'src="{new}"').replace(f"src='{old}'", f"src='{new}'")


def create_draft(token: str, article: dict) -> str:
    data = post_json(f"{API}/cgi-bin/draft/add", {"access_token": token}, {"articles": [article]})
    if "media_id" not in data:
        die(f"draft/add failed: {data}")
    return data["media_id"]


def publish(token: str, media_id: str) -> str:
    data = post_json(
        f"{API}/cgi-bin/freepublish/submit",
        {"access_token": token},
        {"media_id": media_id},
    )
    if data.get("errcode"):
        die(f"freepublish/submit failed: {data}")
    publish_id = data.get("publish_id")
    if not publish_id:
        die(f"freepublish/submit returned no publish_id: {data}")

    for _ in range(30):
        time.sleep(2)
        d = post_json(
            f"{API}/cgi-bin/freepublish/get",
            {"access_token": token},
            {"publish_id": publish_id},
        )
        status = d.get("publish_status")
        if status == 0:
            return d["article_detail"]["item"][0]["article_url"]
        if status in (2, 3, 4, 5, 6):
            die(f"publish failed: {d}")
    die("publish timeout")


def main() -> None:
    ap = argparse.ArgumentParser(description="HTML + 本地图片 -> 公众号草稿（官方 API，零依赖）")
    ap.add_argument("--html", required=True, help="正文 HTML 片段（纯 section）")
    ap.add_argument("--title", required=True)
    ap.add_argument("--author", default="")
    ap.add_argument("--digest", default="")
    ap.add_argument("--cover", required=True, help="封面图路径")
    ap.add_argument("--source-url", default="", help="阅读原文 URL")
    ap.add_argument("--publish", action="store_true", help="认证号发布并取 article_url")
    ap.add_argument("--appid", default=os.environ.get("WECHAT_APPID", ""))
    ap.add_argument("--secret", default=os.environ.get("WECHAT_SECRET", ""))
    ap.add_argument("--token-cache", default=str(DEFAULT_CACHE))
    args = ap.parse_args()

    if not args.appid or not args.secret:
        die("缺少 AppID/Secret：设置 WECHAT_APPID / WECHAT_SECRET，或传 --appid/--secret")

    html_path = Path(args.html).expanduser().resolve()
    cover_path = Path(args.cover).expanduser().resolve()
    if not html_path.exists():
        die(f"html not found: {html_path}")
    if not cover_path.exists():
        die(f"cover not found: {cover_path}")

    html = html_path.read_text(encoding="utf-8")
    if len(html) >= 20000:
        die(f"content {len(html)} chars >= 20000; minify/trim first")
    if len(args.title) > 32:
        print(f"WARN: title {len(args.title)} chars > 32", file=sys.stderr)
    if len(args.author) > 16:
        print(f"WARN: author {len(args.author)} chars > 16", file=sys.stderr)
    if len(args.digest) > 120:
        print(f"WARN: digest {len(args.digest)} chars > 120", file=sys.stderr)

    token = get_token(args.appid, args.secret, Path(args.token_cache).expanduser())

    srcs = []
    for m in re.finditer(r'<img\b[^>]*?\bsrc=["\']([^"\']+)["\']', html, flags=re.I):
        s = m.group(1)
        if "mmbiz.qpic.cn" in s:
            continue
        if s not in srcs:
            srcs.append(s)

    with tempfile.TemporaryDirectory(prefix="gzh-craft-") as td:
        tmpdir = Path(td)
        for i, src in enumerate(srcs, 1):
            print(f"[{i}/{len(srcs)}] upload body image: {src}")
            local = resolve_image(src, html_path.parent, tmpdir)
            url = upload_body_image(token, local)
            html = replace_src(html, src, url)
            print(f"  -> {url}")

        print("[cover] upload permanent material")
        thumb_media_id = upload_cover(token, cover_path)
        print(f"  -> media_id {thumb_media_id}")

    article = {
        "title": args.title,
        "author": args.author,
        "digest": args.digest,
        "content": html,
        "thumb_media_id": thumb_media_id,
        "need_open_comment": 0,
        "only_fans_can_comment": 0,
    }
    if args.source_url:
        article["content_source_url"] = args.source_url

    print("[draft] draft/add")
    draft_media_id = create_draft(token, article)
    print(f"OK draft media_id: {draft_media_id}")
    print("下一步：登录公众号后台 -> 草稿箱 -> 预览/手动发布。")

    if args.publish:
        print("[publish] freepublish/submit + poll")
        article_url = publish(token, draft_media_id)
        print(f"OK article_url: {article_url}")


if __name__ == "__main__":
    main()
