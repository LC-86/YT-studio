#!/bin/bash
# 第七期整片：渲染（超过 30 秒自动排队）→ 重混音轨（人声第 3 版处理链 + 音效 + 母带 −14 LUFS、真峰值 ≤ −1 dBTP，画面流复制）→ 成片。
# 用法（期目录下）：bash scripts/render_film.sh <成片文件名，如 07-hooks-full-v4.mp4>
# 渲出的未处理文件放在 RAYCHUI_TMP 下，重混合格后删掉；不合格时退出码非 0，不写成片。
set -euo pipefail
: "${RAYCHUI_MEDIA_ROOT:?需要 RAYCHUI_MEDIA_ROOT}"
NAME="${1:?用法：bash scripts/render_film.sh <成片文件名>}"
EP="$(cd "$(dirname "$0")/.." && pwd)"
TMP="${RAYCHUI_TMP:-/Volumes/MySSD/80-Runtime/tmp}/ep07-render"
mkdir -p "$TMP"
RAW="$TMP/${NAME%.mp4}.raw.mp4"
OUT="$RAYCHUI_MEDIA_ROOT/episodes/07-hooks/film/$NAME"
(cd "$EP/../../stage" && npm run --silent render -- --data "$EP/${DATA:-data-final}" --assets "$RAYCHUI_MEDIA_ROOT" --out "$RAW")
uv run --quiet --with numpy python -I "$EP/scripts/mix.py" "$EP/${DATA:-data-final}" "$RAW" "$OUT"
rm -f "$RAW"
(cd "$RAYCHUI_MEDIA_ROOT" && shasum -a 256 "episodes/07-hooks/film/$NAME")
