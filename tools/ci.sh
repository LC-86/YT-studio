#!/usr/bin/env bash
# 本机检查：tools/ci.sh quick|full（.local-ci.json 调它）；tools/ci.sh list 打印两档各跑哪些组
set -euo pipefail
MODE="${1:-}"
[[ "$MODE" == quick || "$MODE" == full || "$MODE" == list ]] || { echo "用法：tools/ci.sh quick|full|list" >&2; exit 2; }
cd "$(dirname "${BASH_SOURCE[0]}")/.."

# 两档跑哪些组、每组查什么，只写在这里：新加一组就在这里加一行（list 打印的也是它）
run_groups() {
  group 仓库规矩 repo_rules "装提交前钩子；浏览器无头、测试目录都进快检、排除项有效；功能地图与实际一致；这几个工具自己的测试"
  group 审片工作台 review_desk "依赖安装、类型检查、接口测试；全量加无头浏览器检查"
  group 画布底座 stage "依赖安装、类型检查、测试、第一期源数据一致性与平移自测、每期字幕排版；全量加渲染和读大文件库的测试"
  group 检查工具 checks "check test、每期署名检查（没登记 source-creator.json 的期只提醒）；全量加读大文件库和看成片的用例"
  group YouTube上传 youtube_upload "清单到请求体，对着本机假服务跑命令行，不联网"
  group 叠字工具 thumbnail_tool "缩略图叠字命令行测试，含定稿图逐像素回归"
  group Shorts封面 shorts_cover "竖版封面命令行测试，无头渲染"
  group 提示词检查 prompts_check "prompts/ 里没有要求真实复测、录屏、截图的指令"
  group 分镜工具 storyboard_tool "分镜文件自查工具的测试"
  group 快轨计时 fasttrack_timing "计时记录与 M1–M5 指标的测试"
  group YouTube调研 youtube_research "选题调研脚本的测试"
  group 渲染排队 render_queue "整片渲染排队工具的命令行测试，用假任务"
  if [[ "$MODE" == full ]]; then
    group 小炸动作库 zig_lib "zig test（读大文件库）"
    group 纸面部件库 parts_lib "parts test 全部"
  else
    group "纸面部件库（不读大文件库的部分）" parts_quick "只跑 tests/test_plane.py；这里新增的测试默认只进全量"
  fi
}

if [[ "$MODE" == list ]]; then
  group() { printf '  %s：%s\n' "$1" "$3"; }
  echo "quick（快检，每次改动后跑；不用频道大文件库、不渲染成片）"
  MODE=quick; run_groups
  echo; echo "full（全量，每晚后台、发布或对外之前跑；读大文件库、看成片）"
  MODE=full; run_groups
  exit 0
fi
RAY="$PWD/channels/raychui"
EPISODE=../episodes/01-page-three

# 临时文件放哪由 tools/workdir 决定（RAYCHUI_TMP，默认在 MySSD；盘没挂载就报错），跑完删掉
WORK="$(PYTHONPATH="$PWD/tools/workdir" python3 -B -c 'from workroot import work_root; print(work_root())')"
TMPDIR="$(mktemp -d "$WORK/yt-studio-ci.XXXXXX")"
export TMPDIR
trap 'rm -rf "$TMPDIR"' EXIT
# 不算失败、但要在结尾再说一遍的提醒
WARNINGS="$TMPDIR/warnings"
STARTED="$SECONDS"
read -r START_LOAD CORES <<< "$(python3 -B -c 'import os; print(os.getloadavg()[0], os.cpu_count())')"
echo "== 负载 $START_LOAD / 核数 $CORES"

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
TIMINGS=()
group() { # group <名字> <函数> <说明>
  local started="$SECONDS" result=通过
  echo; echo "== $1 （已用 ${SECONDS}s）"
  # 不能写成 `( … ) || …`：那样子 shell 里的 set -e 会失效
  set +e; (set -e; "$2"); local rc=$?; set -e
  if ((rc)); then
    echo "== $1 失败（退出码 ${rc}）"
    FAILED+=("$1")
    result=失败
  fi
  TIMINGS+=("$1" "$((SECONDS - started))" "$result")
}

install_node_dependencies() {
  if [[ "$MODE" == full ]]; then
    npm ci --no-audit --no-fund
    return
  fi

  local stamp=node_modules/.yt-studio-ci-dependencies fingerprint
  fingerprint="$(node --version && npm --version && shasum -a 256 package.json package-lock.json)" || fingerprint=
  if [[ -n "$fingerprint" && -f node_modules/.package-lock.json && -f "$stamp" ]] &&
     [[ "$(<"$stamp")" == "$fingerprint"$'\n'"$(shasum -a 256 node_modules/.package-lock.json)" ]]; then
    echo "== npm 依赖已安装，跳过 npm ci"
    return
  fi
  npm ci --no-audit --no-fund
  if [[ -n "$fingerprint" ]]; then
    { printf '%s\n' "$fingerprint"; shasum -a 256 node_modules/.package-lock.json; } > "$stamp"
  fi
}

review_desk() {
  cd tools/review-desk
  install_node_dependencies
  npm run typecheck
  if [[ "$MODE" == full ]]; then
    npm test
    export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-/Volumes/MySSD/80-Runtime/dev-cache/playwright}"
    npx playwright install "$PLAYWRIGHT_CHROMIUM_INSTALL" chromium
    npm run test:e2e
  else
    npm test -- --testTimeout=30000
  fi
}

stage() {
  cd "$RAY/stage"
  install_node_dependencies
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

repo_rules() {
  tools/githooks/install
  tools/repo-rules/check
  python3 -B -m unittest discover -s tools/repo-rules
  tools/verify/verify check-map
  python3 -B -m unittest discover -s tools/verify
  python3 -B -m unittest discover -s tools/githooks
}

checks() {
  "$RAY/checks/check" test
  # 署名检查：每一期都查。还在制作、没登记的期只提醒；登记了的，命中或读不了都算失败
  for episode in "$RAY"/episodes/*/; do
    episode="${episode%/}"
    echo "署名检查 ${episode##*/}"
    if [[ -f "$episode/source-creator.json" ]]; then
      "$RAY/checks/check" names --episode "$episode"
    else
      echo "== 警告：${episode##*/} 没有 source-creator.json，署名检查没做（登记方法见 channels/raychui/checks/README.md「署名检查」）" | tee -a "$WARNINGS"
    fi
  done
}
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
zig_lib() { "$RAY/zig/zig" test; }
parts_lib() { "$RAY/parts/parts" test; }
parts_quick() {
  cd "$RAY/parts"
  PYTHONPATH="$PWD" uv run --project . --locked --quiet python -B -m unittest tests.test_plane
}

run_groups

TOTAL="$((SECONDS - STARTED))"
python3 -B - "$WORK" "$MODE" "$TOTAL" "$START_LOAD" "$CORES" "${TIMINGS[@]}" <<'PY'
import fcntl
import json
import os
import sys
import tempfile
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

root, mode, total, start_load, cores, *timings = sys.argv[1:]
total, start_load, cores = int(total), float(start_load), int(cores)
end_load = os.getloadavg()[0]
groups = sorted(
    ((name, int(seconds), status)
     for name, seconds, status in zip(timings[::3], timings[1::3], timings[2::3])),
    key=lambda group: group[1],
    reverse=True,
)
print("\n== 每组耗时")
print("组名\t秒数\t结果")
for name, seconds, status in groups:
    print(f"{name}\t{seconds}s\t{status}")

if mode == "quick":
    try:
        budget = int(os.environ.get("CI_QUICK_BUDGET") or "120")
    except ValueError:
        budget = 120
    if total > budget:
        slowest = "、".join(f"{name} {seconds}s" for name, seconds, _ in groups[:3])
        print(f"== 提醒：快检用了 {total}s，超过 {budget}s。最慢的组：{slowest}")
if max(start_load, end_load) > cores and any(status == "失败" for _, _, status in groups):
    print(f"== 注意：机器很忙（开跑 {start_load:g}，结束 {end_load:g} / 核数 {cores}）。"
          "超时类失败可能是假红，建议空闲时重跑。")

path = Path(root) / "yt-studio-ci-timing.jsonl"
record = {
    "at": datetime.now(timezone.utc).isoformat(),
    "mode": mode,
    "total": total,
    "groups": {name: seconds for name, seconds, _ in groups},
    "load1": start_load,
}
# 共用日志要串行更新，读日志时只会看到完整的一版。
with path.with_suffix(".lock").open("a") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    lines = deque(maxlen=200)
    if path.exists():
        with path.open(encoding="utf-8") as previous:
            lines.extend(previous)
    lines.append(json.dumps(record, ensure_ascii=False) + "\n")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=root, delete=False) as output:
        temporary = Path(output.name)
        try:
            output.writelines(lines)
            output.close()
            temporary.replace(path)
        finally:
            if temporary.exists():
                temporary.unlink()
PY

echo
if [[ -s "$WARNINGS" ]]; then cat "$WARNINGS"; fi
if ((${#FAILED[@]})); then
  echo "== $MODE 失败：${FAILED[*]} （共 ${TOTAL}s）"
  exit 1
fi
echo "== $MODE 通过（共 ${TOTAL}s）"
