#!/bin/bash
# 第五期：从逐词时间表重建全部本期数据和分镜（gen_spec → build → 道具 → 片尾 → 结束语 → 分镜 → lint）。
# 用法：bash scripts/rebuild.sh（在任意目录）。中间产物 data/、data-pre/ 不进仓库；data-final/ 是渲染用的本期数据。
set -e
: "${RAYCHUI_MEDIA_ROOT:=/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media}"
export RAYCHUI_MEDIA_ROOT
EP=$(cd "$(dirname "$0")/.." && pwd)
R=$(cd "$EP/../../../.." && pwd)
cd "$EP" && python3 -I scripts/gen_spec.py
cd "$R/channels/raychui/stage" && npm run --silent fasttrack -- build --spec "$EP/fasttrack/spec.json" --out "$EP/data" | head -1
cd "$R/channels/raychui/fasttrack" && uv run --quiet --with pillow --with numpy python -I tools/make_props.py "$EP/data/props.json" --props-dir "$RAYCHUI_MEDIA_ROOT/fasttrack/ep05" | tail -1
cd "$EP" && AT=$(python3 -I scripts/post_route.py | python3 -c "import json,sys;print(json.load(sys.stdin)['outroAt'])")
rm -rf "$EP/data-final"; cd "$R/channels/raychui/stage" && npm run --silent outro -- --data "$EP/data-pre" --outro ../outro/outro.json --at "$AT" --out "$EP/data-final"
cd "$EP" && python3 -I scripts/make_storyboard.py
cd "$R" && tools/storyboard/storyboard lint "$EP/storyboard/storyboard.json" --words "$EP/逐词时间表.json" --script "$EP/英文配音稿.txt" > "$EP/storyboard/lint.txt"; echo "lint rc=$?"
cd "$R" && tools/storyboard/storyboard page "$EP/storyboard/storyboard.json" --words "$EP/逐词时间表.json" --script "$EP/英文配音稿.txt" --out "$EP/storyboard/分镜页.html"
