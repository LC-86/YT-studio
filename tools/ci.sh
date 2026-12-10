#!/usr/bin/env bash
# 本机检查：tools/ci.sh quick|full（.local-ci.json 调它；两档各跑什么见 AGENTS.md「检查」）
set -euo pipefail
MODE="${1:-}"
[[ "$MODE" == quick || "$MODE" == full ]] || { echo "用法：tools/ci.sh quick|full" >&2; exit 2; }
cd "$(dirname "${BASH_SOURCE[0]}")/.."
RAY="$PWD/channels/raychui"
EPISODE=../episodes/01-page-three

# 临时文件放哪由 tools/workdir 决定（RAYCHUI_TMP，默认在 MySSD；盘没挂载就报错），跑完删掉
WORK="$(PYTHONPATH="$PWD/tools/workdir" python3 -B -c 'from workroot import work_root; print(work_root())')"
TMPDIR="$(mktemp -d "$WORK/yt-studio-ci.XXXXXX")"
export TMPDIR
trap 'rm -rf "$TMPDIR"' EXIT

PLAYWRIGHT_CHROMIUM_INSTALL=--only-shell
if [[ "$(uname -s)" == Darwin ]]; then
  # Headless Shell 偶尔停止派发动画帧，审片台与 Shorts 封面测试用完整版 Chromium 的无头模式。
  PLAYWRIGHT_CHROMIUM_INSTALL=--no-shell
  export YT_STUDIO_PLAYWRIGHT_CHANNEL=chromium
fi

if [[ "$MODE" == full ]]; then
  export RAYCHUI_MEDIA_ROOT="${RAYCHUI_MEDIA_ROOT:-/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media}"
  [[ -d "$RAYCHUI_MEDIA_ROOT" ]] || { echo "频道大文件库不存在：$RAYCHUI_MEDIA_ROOT" >&2; exit 1; }
  export CHECKS_VIDEO=1
else
  # 快检不用大文件库、不渲染：环境里设了也清掉，结果不随机器环境变
  unset RAYCHUI_MEDIA_ROOT CHECKS_VIDEO ZIG_V11_FRAMES
fi

# 每一组独立跑：一组失败不挡住后面的组，最后汇总并以非 0 退出
FAILED=()
group() { # group <名字> <函数>
  echo; echo "== $1 （已用 ${SECONDS}s）"
  # 不能写成 `( … ) || …`：那样子 shell 里的 set -e 会失效
  set +e; (set -e; "$2"); local rc=$?; set -e
  if ((rc)); then echo "== $1 失败（退出码 ${rc}）"; FAILED+=("$1"); fi
}

review_desk() {
  cd tools/review-desk
  npm ci --no-audit --no-fund
  npm run typecheck
  npm test
  if [[ "$MODE" == full ]]; then
    export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-/Volumes/MySSD/80-Runtime/dev-cache/playwright}"
    npx playwright install "$PLAYWRIGHT_CHROMIUM_INSTALL" chromium
    npm run test:e2e
  fi
}

stage() {
  cd "$RAY/stage"
  npm ci --no-audit --no-fund
  npm run typecheck
  if [[ "$MODE" == full ]]; then
    # 全部测试文件；逐个文件跑，渲染和小炸取用本身已占满 CPU
    npx vitest run --no-file-parallelism --testTimeout=120000
  else
    # 排除要大文件库或要渲染的文件；新增的测试文件默认进快检
    npx vitest run --testTimeout=30000 \
      --exclude test/front-render.test.ts \
      --exclude test/previz.test.ts \
      --exclude test/previz-report.test.ts \
      --exclude test/render-library.test.ts \
      --exclude test/validate-zig-cli.test.ts \
      --exclude test/zig-library.test.ts
  fi
  npm run anchors -- check --episode "$EPISODE"
  npm run anchors -- check --episode "$EPISODE" --shift 10
  # 字幕排版：每一期的字幕块不超过 3 行、胶带在画面内、一句拆块不留尾巴（scripts/lib/caption-fit.ts）
  for data in "$RAY"/episodes/*/data; do
    if [[ -f "$data/words.json" && -f "$data/route.json" ]]; then
      echo "字幕排版 ${data#"$RAY"/episodes/}"
      npm run --silent captions -- --data "$data"
    fi
  done
}

checks() { "$RAY/checks/check" test; }
youtube_upload() { python3 -B -m unittest discover -s tools/youtube-upload; }
thumbnail_tool() { uv run --quiet --with pillow==13.0.0 python -B -m unittest discover -s tools/thumbnail; }
shorts_cover() {
  # 用审片工作台装好的 Playwright 和无头 Chromium；单独跑这一组时自己装
  export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-/Volumes/MySSD/80-Runtime/dev-cache/playwright}"
  [[ -d tools/review-desk/node_modules/playwright ]] || (cd tools/review-desk && npm ci --no-audit --no-fund)
  (cd tools/review-desk && npx playwright install "$PLAYWRIGHT_CHROMIUM_INSTALL" chromium)
  node --test tools/shorts-cover/test/*.test.mjs
}
prompts_check() {
  python3 -B -m unittest discover -s tools/check-prompts
  python3 -B tools/check-prompts/check_prompts.py
}
youtube_research() {
  # 同 shorts_cover：单独跑这一组时自己装依赖和对应渠道的 Chromium
  export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-/Volumes/MySSD/80-Runtime/dev-cache/playwright}"
  [[ -d tools/review-desk/node_modules/playwright ]] || (cd tools/review-desk && npm ci --no-audit --no-fund)
  (cd tools/review-desk && npx playwright install "$PLAYWRIGHT_CHROMIUM_INSTALL" chromium)
  node --test tools/youtube-research/test/*.test.mjs
}
fasttrack_timing() { python3 -B -m unittest discover -s tools/fasttrack-timing; }
storyboard_tool() { python3 -B -m unittest discover -s tools/storyboard; }
render_queue() { python3 -IB tools/render-queue/test_queue.py; }
verify_map() { python3 -B -m unittest discover -s tools/verify; }
zig_lib() { "$RAY/zig/zig" test; }
parts_lib() { "$RAY/parts/parts" test; }
parts_quick() {
  cd "$RAY/parts"
  PYTHONPATH="$PWD" uv run --project . --locked --quiet python -B -m unittest tests.test_plane
}

group 审片工作台 review_desk
group 画布底座 stage
group 检查工具 checks
group YouTube上传 youtube_upload
group 叠字工具 thumbnail_tool
group Shorts封面 shorts_cover
group 提示词检查 prompts_check
group 分镜工具 storyboard_tool
group 快轨计时 fasttrack_timing
group YouTube调研 youtube_research
group 功能地图 verify_map
group 渲染排队 render_queue
if [[ "$MODE" == full ]]; then
  group 小炸动作库 zig_lib
  group 纸面部件库 parts_lib
else
  group "纸面部件库（不读大文件库的部分）" parts_quick
fi

echo
if ((${#FAILED[@]})); then
  echo "== $MODE 失败：${FAILED[*]} （共 ${SECONDS}s）"
  exit 1
fi
echo "== $MODE 通过（共 ${SECONDS}s）"
