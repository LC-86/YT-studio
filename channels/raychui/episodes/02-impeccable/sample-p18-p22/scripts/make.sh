#!/usr/bin/env bash
# 第二期样片 P18–P22 从头重出：新素材 → 源数据和 data/ → 渲染开头 + 231.0–294.8 秒 → 音轨 → 样片。
#   cd channels/raychui/episodes/02-impeccable/sample-p18-p22 && RAYCHUI_MEDIA_ROOT=… scripts/make.sh [--skip-assets]
# 样片写到 $RAYCHUI_MEDIA_ROOT/episodes/02-impeccable/sample-p18-p22/02-impeccable-sample-p18-p22-<版本>.mp4（默认 v6，可设 SAMPLE_VERSION）；临时文件在 RAYCHUI_TMP，跑完删掉。
# v4 起：画面是美术方向 B2「剪报拼贴」（art/scripts/build.py b2 --sample 写进 source/layout.src.json），
#        开头 00-hook（全片 0–3.45 秒，207 帧，画面在 art/b2-open/data）接在 231.0–294.8 秒前面，样片 67.25 秒。
#        路线（镜头、小炸、音效、节拍）仍由 scripts/build.py 写，时间一处不变。
# v6：开头最后约 0.48 秒镜头沿纸面平移到主体第一镜，和主体一镜到底（不切、不淡）；拼接改成重新编码、按帧号重写时间戳，
#     出来是严格 60 帧/秒的恒定帧率（v5 用 concat 直接复制码流，接缝处时间戳有空档，成了可变帧率，审片工作台不收）。
set -euo pipefail
: "${RAYCHUI_MEDIA_ROOT:?要设 RAYCHUI_MEDIA_ROOT}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
STAGE="$HERE/../../../stage"
TMP_ROOT="${RAYCHUI_TMP:-/Volumes/MySSD/80-Runtime/tmp}"
[[ "$TMP_ROOT" != /Volumes/* ]] || [ -d "/Volumes/$(echo "$TMP_ROOT" | cut -d/ -f3)" ] || { echo "临时目录所在的盘没挂载：$TMP_ROOT" >&2; exit 1; }
WORK="$(mktemp -d "$TMP_ROOT/ep02-sample-p18-XXXX")"
trap 'rm -rf "$WORK"' EXIT
VERSION="${SAMPLE_VERSION:-v6}"
FILM="$RAYCHUI_MEDIA_ROOT/episodes/02-impeccable/sample-p18-p22/02-impeccable-sample-p18-p22-$VERSION.mp4"
FROM=231.0 TO=294.8 FRAMES=13860-17687   # 帧 = 秒 × 60，共 3828 帧
HEAD=0-3.45 HEAD_FRAMES=0-206            # 开头 207 帧（口播 0.04–3.44 秒那一句）
PY="uv run --quiet --with pillow --with numpy python -I"

cd "$HERE"
if [ "${1:-}" != "--skip-assets" ]; then
  $PY scripts/make_assets.py                        # 样片 assets/
  (cd journal && $PY scripts/make_assets.py)        # 手帐 journal/assets/（报纸、咖啡渍等）
  (cd art && $PY scripts/make_art.py && $PY scripts/make_b2.py)   # art/assets/、art/assets-b2/
fi
uv run --quiet --with numpy python -I scripts/build.py   # 路线 source/route.src.json（和旧版画面，下一步换掉）
(cd art && $PY scripts/build.py b2 --sample --no-render)  # B2 画面 → source/layout.src.json、data/；开头 → art/b2-open/data
# 渲染只核对素材和音效（样片、静帧、对照页不算；样片本身最后才登记）
grep -hv '\.mp4$' media.sha256 journal/media.sha256 art/media.sha256 | grep -v '/stills/' | grep -v '\.html$' | grep -v '^$' > "$WORK/assets.sha256"
render() { (cd "$STAGE" && npm run --silent render -- --data "$1" --assets "$RAYCHUI_MEDIA_ROOT" --manifest "$WORK/assets.sha256" --frames "$2" --out "$3"); }
render "$HERE/art/b2-open/data" "$HEAD_FRAMES" "$WORK/head.mp4"
render "$HERE/data" "$FRAMES" "$WORK/main.mp4"
# 开头 207 帧 + 主体 3828 帧接成一条：时间戳按帧号重写（第 n 帧 = n/60 秒），恒定 60 帧/秒；画质按 CRF 14 重编一次
ffmpeg -v error -y -i "$WORK/head.mp4" -i "$WORK/main.mp4" \
  -filter_complex "[0:v][1:v]concat=n=2:v=1:a=0,setpts=N/(60*TB)[v]" -map "[v]" \
  -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p -color_range tv -r 60 -fps_mode cfr "$WORK/render.mp4"
uv run --quiet --with numpy python -I scripts/mix.py data/route.json "$WORK/mix.wav" --head "$HEAD" --from "$FROM" --to "$TO" \
  --video "$WORK/render.mp4" --film "$FILM"
# 样片也登记进 media.sha256（路径相对大文件库根）
REL_FILM="episodes/02-impeccable/sample-p18-p22/$(basename "$FILM")"
{ grep -v "  $REL_FILM\$" media.sha256 || true; (cd "$RAYCHUI_MEDIA_ROOT" && shasum -a 256 "$REL_FILM"); } > "$WORK/manifest" && mv "$WORK/manifest" media.sha256
grep "  $REL_FILM\$" media.sha256
