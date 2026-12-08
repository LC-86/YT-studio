#!/usr/bin/env bash
# 第二期样片 P18–P22 从头重出：新素材 → 源数据和 data/ → 渲染 231.0–294.8 秒 → 音轨 → 样片。
#   cd channels/raychui/episodes/02-impeccable/sample-p18-p22 && RAYCHUI_MEDIA_ROOT=… scripts/make.sh [--skip-assets]
# 样片写到 $RAYCHUI_MEDIA_ROOT/episodes/02-impeccable/sample-p18-p22/02-impeccable-sample-p18-p22-<版本>.mp4（默认 v2，可设 SAMPLE_VERSION）；临时文件在 RAYCHUI_TMP，跑完删掉。
set -euo pipefail
: "${RAYCHUI_MEDIA_ROOT:?要设 RAYCHUI_MEDIA_ROOT}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
STAGE="$HERE/../../../stage"
TMP_ROOT="${RAYCHUI_TMP:-/Volumes/MySSD/80-Runtime/tmp}"
[[ "$TMP_ROOT" != /Volumes/* ]] || [ -d "/Volumes/$(echo "$TMP_ROOT" | cut -d/ -f3)" ] || { echo "临时目录所在的盘没挂载：$TMP_ROOT" >&2; exit 1; }
WORK="$(mktemp -d "$TMP_ROOT/ep02-sample-p18-XXXX")"
trap 'rm -rf "$WORK"' EXIT
VERSION="${SAMPLE_VERSION:-v2}"
FILM="$RAYCHUI_MEDIA_ROOT/episodes/02-impeccable/sample-p18-p22/02-impeccable-sample-p18-p22-$VERSION.mp4"
FROM=231.0 TO=294.8 FRAMES=13860-17687   # 帧 = 秒 × 60，共 3828 帧

cd "$HERE"
[ "${1:-}" = "--skip-assets" ] || uv run --quiet --with pillow --with numpy python -I scripts/make_assets.py
uv run --quiet --with numpy python -I scripts/build.py
grep -v '\.mp4$' media.sha256 > "$WORK/assets.sha256"   # 渲染只核对素材和音效（样片本身最后才登记）
(cd "$STAGE" && npm run --silent render -- --data "$HERE/data" --assets "$RAYCHUI_MEDIA_ROOT" --manifest "$WORK/assets.sha256" \
  --frames "$FRAMES" --out "$WORK/render.mp4")
uv run --quiet --with numpy python -I scripts/mix.py data/route.json "$WORK/mix.wav" --from "$FROM" --to "$TO" --video "$WORK/render.mp4" --film "$FILM"
# 样片也登记进 media.sha256（路径相对大文件库根）
REL_FILM="episodes/02-impeccable/sample-p18-p22/$(basename "$FILM")"
{ grep -v "  $REL_FILM\$" media.sha256 || true; (cd "$RAYCHUI_MEDIA_ROOT" && shasum -a 256 "$REL_FILM"); } > "$WORK/manifest" && mv "$WORK/manifest" media.sha256
grep "  $REL_FILM\$" media.sha256
