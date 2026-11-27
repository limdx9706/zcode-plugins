#!/usr/bin/env bash
set -euo pipefail

FILE="${1:-}"
if [ -z "$FILE" ] || [ ! -f "$FILE" ]; then
  echo "用法: check_all.sh <article.html>" >&2
  exit 2
fi

DIR="$(cd "$(dirname "$0")" && pwd)"

echo "== 1/4 本地合规校验 =="
python3 "$DIR/validate_gzh_html.py" "$FILE"

echo "== 2/4 中英混排自检 =="
python3 "$DIR/mixed_text_check.py" "$FILE"

echo "== 3/4 字符/大小限制 =="
python3 - "$FILE" <<'PY'
import os, sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
chars = len(s)
size = os.path.getsize(p)
print(f"chars={chars} bytes={size}")
if chars >= 20000:
    raise SystemExit("ERROR: content must be < 20000 chars")
if size >= 1024 * 1024:
    raise SystemExit("ERROR: file must be < 1MB")
PY

echo "== 4/4 微信官方结构检测 =="
if command -v npx >/dev/null 2>&1; then
  if [ -z "${PUPPETEER_EXECUTABLE_PATH:-}" ] && [ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]; then
    export PUPPETEER_EXECUTABLE_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
  fi
  npx -y verify-article-structure check "$FILE" --json
else
  echo "WARN: npx not found, skipped official structure check" >&2
  exit 1
fi

echo "OK: all gates passed"
