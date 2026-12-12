#!/bin/bash
# 第九期整片：渲染（超过 30 秒自动进本机整片队列，caffeinate 防睡眠）→ 重混音轨（结束语过人声处理链、整轨旁白已处理不重复 + 音效 + 母带 −14 LUFS、真峰值 ≤ −1.2 dBTP，画面流复制）→ 成片。
# 用法（期目录下）：bash scripts/render_film.sh <成片文件名，如 09-impeccable-workflow-full-v1.mp4>
# 渲出的未处理文件放在 RAYCHUI_TMP 下，重混合格后删掉；不合格时退出码非 0，不写成片。
set -euo pipefail
: "${RAYCHUI_MEDIA_ROOT:?需要 RAYCHUI_MEDIA_ROOT}"
NAME="${1:?用法：bash scripts/render_film.sh <成片文件名>}"
EP="$(cd "$(dirname "$0")/.." && pwd)"
TMP="${RAYCHUI_TMP:-/Volumes/MySSD/80-Runtime/tmp}/ep09-render"
mkdir -p "$TMP" "$RAYCHUI_MEDIA_ROOT/episodes/09-impeccable-workflow/film"
RAW="$TMP/${NAME%.mp4}.raw.mp4"
OUT="$RAYCHUI_MEDIA_ROOT/episodes/09-impeccable-workflow/film/$NAME"
(cd "$EP/../../stage" && caffeinate -dims npm run --silent render -- --data "$EP/data" --assets "$RAYCHUI_MEDIA_ROOT" \
  --manifest ../outro/media.sha256 --out "$RAW")
uv run --quiet --with numpy python -I "$EP/scripts/mix.py" "$EP/data" "$RAW" "$OUT"
rm -f "$RAW"
(cd "$RAYCHUI_MEDIA_ROOT" && shasum -a 256 "episodes/09-impeccable-workflow/film/$NAME")
