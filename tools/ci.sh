#!/usr/bin/env bash
# 本机检查：tools/ci.sh quick [--all] | full；tools/ci.sh list 打印各档的组
set -euo pipefail
MODE="${1:-}"
if (($#)); then shift; fi
case "$MODE" in
  select) ;; # 给定路径时只输出选组，供测试和排查使用
  quick) [[ $# == 0 || ( $# == 1 && "$1" == --all ) ]] || MODE=invalid ;;
  full|list|check-mapping) [[ $# == 0 ]] || MODE=invalid ;;
  *) MODE=invalid ;;
esac
if [[ "$MODE" == invalid ]]; then
  echo "用法：tools/ci.sh quick [--all] | full | list | select [改动路径 ...]" >&2
  exit 2
fi
cd "$(dirname "${BASH_SOURCE[0]}")/.."

# group <名字> <函数> <说明> <路径前缀...>；目录前缀以 / 结尾，文件用完整路径。
# 跑哪些组、每组查什么和受哪些路径影响，都在这里登记。
run_groups() {
  local register="$1"
  "$register" 仓库规矩 repo_rules "装提交前钩子；浏览器无头、测试目录都进快检、排除项有效；功能地图与实际一致；这几个工具自己的测试" tools/repo-rules/ tools/verify/ tools/githooks/ tools/preflight tools/handoff AGENTS.md
  "$register" 频道配置 channel_test "双语言频道解析、优先级和非法配置" tools/channel/
  "$register" 审片工作台 review_desk "依赖安装、类型检查、接口测试；全量加无头浏览器检查" tools/review-desk/ .review-desk.json
  "$register" 画布底座 stage "依赖安装、类型检查、测试、第一期源数据一致性与平移自测、每期字幕排版；全量加渲染和读大文件库的测试" channels/raychui/stage/ channels/raychui/episodes/ channels/raychui/parts/ channels/raychui/outro/ channels/raychui/zig/
  "$register" 检查工具 checks "check test、每期署名检查（没登记 source-creator.json 的期只提醒）；全量加读大文件库和看成片的用例" channels/raychui/checks/ channels/raychui/episodes/ channels/raychui/stage/ channels/raychui/zig/ channels/raychui/voice/kit/
  "$register" 字幕 words_to_srt "字幕转换与原子写入" tools/words-to-srt/
  "$register" YouTube上传 youtube_upload "清单到请求体，对着本机假服务跑命令行，不联网" tools/youtube-upload/ channels/raychui/episodes/01-page-three/publish/
  "$register" 频道数据 youtube_analytics "频道授权匹配、统计范围与视频归属测试" tools/youtube-analytics/ tools/youtube-upload/
  "$register" 叠字工具 thumbnail_tool "缩略图叠字命令行测试，含定稿图逐像素回归" tools/thumbnail/ channels/raychui/thumbnail/
  "$register" Shorts封面 shorts_cover "竖版封面命令行测试，无头渲染" tools/shorts-cover/ channels/raychui/shorts-cover/ channels/raychui/thumbnail/expressions.json tools/review-desk/package.json tools/review-desk/package-lock.json
  "$register" 提示词检查 prompts_check "workflows/ 里没有要求真实复测、录屏、截图的指令" workflows/ tools/check-prompts/
  "$register" 分镜工具 storyboard_tool "分镜文件自查工具的测试" tools/storyboard/ channels/raychui/zig/actions.json channels/raychui/zig/zigkit/actions.py channels/raychui/zig/tests/test_actions_json.py
  "$register" YouTube调研 youtube_research "选题调研脚本的测试" tools/youtube-research/ tools/review-desk/package.json tools/review-desk/package-lock.json
  "$register" 审美双审 aesthetic_test "真片基准哈希、双盲任务与确定性裁决" tools/aesthetic/ channels/raychui/guide/aesthetic-refs.json
  "$register" 运营飞轮 flywheel_test "隔离 SQLite、六场景离线演练、整片租约与回退、假 YouTube 与本机审片台" tools/flywheel/ tools/render-dispatch/ tools/studio-b/src/orchestrator/ tools/aesthetic/ channels/raychui/guide/aesthetic-refs.json channels/raychui/stage/media.sha256 tools/review-desk/server/ channels/raychui/checks/checkkit/
  "$register" 制作编排 studio_b_test "临时制作库、离线剪报、前检与审批保护" tools/studio-b/ tools/render-dispatch/ tools/review-desk/package.json tools/review-desk/package-lock.json
  "$register" 渲染排队 render_queue "排队命令和跨机调度离线测试；全量加 v11 本地双目录实渲染" tools/render-queue/ tools/render-dispatch/
  if [[ "$MODE" == full ]]; then
    "$register" 小炸动作库 zig_lib "zig test（读大文件库）"
    "$register" 纸面部件库 parts_lib "parts test 全部"
  else
    "$register" "纸面部件库（不读大文件库的部分）" parts_quick "跑纸飞机与共享绘图测试；这里新增的测试默认只进全量" channels/raychui/parts/
  fi
}

if [[ "$MODE" == list ]]; then
  list_group() { printf '  %s：%s\n' "$1" "$3"; }
  echo "quick（快检，每次改动后跑；仅审美双审组只读四部基准，不渲染成片）"
  MODE=quick; run_groups list_group
  echo; echo "full（全量，每晚后台、正式对外发布成片之前跑；读大文件库、看成片）"
  MODE=full; run_groups list_group
  exit 0
fi
# 用同一份组定义验证映射，新增快检组缺少前缀时仓库规矩报错。
if [[ "$MODE" == check-mapping ]]; then
  invalid_mapping=0
  validate_group() {
    local group="$1" prefix
    if (($# < 4)) || [[ -z "$4" ]]; then
      printf '快检组 %s 缺少路径前缀\n' "$1"
      invalid_mapping=1
      return
    fi
    shift 3
    # select_groups 按字面匹配，不支持通配符；以 / 结尾的路径必须是目录。
    for prefix in "$@"; do
      if [[ "$prefix" == workflows/ && ! -e workflows ]]; then continue; fi
      if [[ "$prefix" == */ && -d "$prefix" || "$prefix" != */ && -f "$prefix" ]]; then continue; fi
      printf '快检组 %s 的触发路径不存在或类型错误：%s\n' "$group" "$prefix"
      invalid_mapping=1
    done
  }
  run_groups validate_group
  exit "$invalid_mapping"
fi

ALL_REASON=
CHANGED_PATHS=()
SELECTED_IDS=()
SELECTED_NAMES=()
SELECTED_REASONS=()
select_groups() {
  local path
  if [[ -z "$ALL_REASON" ]]; then
    for path in "$@"; do
      case "$path" in
        tools/ci.sh|.local-ci.json|tools/workdir/*|tools/channel/*)
          printf -v ALL_REASON '共用检查配置或工具改动 %q' "$path"
          break
          ;;
      esac
    done
  fi
  CHANGED_PATHS=("$@")
  run_groups select_group
}

select_group() {
  local name="$1" id="$2" prefix path reason escaped
  shift 3
  reason="$ALL_REASON"
  if [[ -z "$reason" ]]; then
    for path in ${CHANGED_PATHS[@]+"${CHANGED_PATHS[@]}"}; do
      case "$id:$path" in
        stage:channels/raychui/episodes/*/*.md|stage:channels/raychui/episodes/*/*.txt|checks:channels/raychui/episodes/*/*.md|checks:channels/raychui/episodes/*/*.txt) continue ;;
      esac
      for prefix in "$@"; do
        if [[ "$path" == "$prefix" || ( "$prefix" == */ && "$path" == "$prefix"* ) ]]; then
          printf -v escaped '%q' "$path"
          reason="${reason:+${reason}、}$escaped"
          break
        fi
      done
    done
    if [[ "$id" == repo_rules ]]; then
      reason="始终运行${reason:+，匹配 $reason}"
    fi
  fi
  if [[ -n "$reason" ]]; then
    SELECTED_IDS+=("$id")
    SELECTED_NAMES+=("$name")
    SELECTED_REASONS+=("$reason")
  fi
}

if [[ "$MODE" == select ]]; then
  select_groups "$@"
  printf '%s\n' "${SELECTED_NAMES[@]}"
  exit 0
fi

tools/render-queue/render-queue status --json | python3 -c '
import json, sys
from pathlib import Path
state = json.load(sys.stdin)
jobs = [state["current"], *state["preparing"], *state["waiting"], *state["outside"], *state["light"], *state["paused"]]
for job in jobs:
    if job and job.get("cwd") and Path(job["cwd"]).resolve().is_relative_to(Path.cwd()):
        sys.exit("当前工作树正在渲染或排队，请等渲染结束后再跑 CI，以免 npm ci 更换运行中的依赖")
'

CHANNEL_JSON="$(tools/channel/channel show --json)"
channel_value() { printf '%s' "$CHANNEL_JSON" | python3 -B -c 'import json, sys; print(json.load(sys.stdin)[sys.argv[1]][sys.argv[2]])' "$@"; }
RAY="$PWD/channels/$(channel_value engine stage)"
EPISODES="$(channel_value paths episodes_dir)"
EPISODE="$EPISODES/01-page-three"
export RAYCHUI_TMP="${RAYCHUI_TMP:-$(channel_value runtime tmp)}"

# 临时文件放哪由 tools/workdir 决定（RAYCHUI_TMP，默认在 MySSD；盘没挂载就报错），跑完删掉
WORK="$(PYTHONPATH="$PWD/tools/workdir" python3 -B -c 'from workroot import work_root; print(work_root())')"
TMPDIR="$(mktemp -d "$WORK/yt-studio-ci.XXXXXX")"
export TMPDIR
trap 'rm -rf "$TMPDIR"' EXIT
# CLI 的测试可自行另建隔离根；绝不让离线网关检查落到真实飞轮库或凭据目录。
export FLYWHEEL_ROOT="$TMPDIR/flywheel" YOUTUBE_SECRET_DIR="$TMPDIR/youtube-secrets"
# 不算失败、但要在结尾再说一遍的提醒
WARNINGS="$TMPDIR/warnings"
STARTED="$SECONDS"
read -r START_LOAD CORES <<< "$(python3 -B -c 'import os; print(os.getloadavg()[0], os.cpu_count())')"
echo "== 负载 $START_LOAD / 核数 $CORES"

if [[ "$MODE" == quick ]]; then
  paths=()
  if [[ "${1:-}" == --all ]]; then
    ALL_REASON='指定 --all'
  elif base="$(git merge-base HEAD origin/main)"; then
    # 分别收集已提交、暂存、未暂存和未跟踪路径。改名按删除及新增处理。
    {
      git diff --no-renames --name-only -z "$base" HEAD --
      git diff --cached --no-renames --name-only -z --
      git diff --no-renames --name-only -z --
      git ls-files --others --exclude-standard -z --
    } > "$TMPDIR/changed-paths"
    LC_ALL=C sort -zu "$TMPDIR/changed-paths" > "$TMPDIR/unique-paths"
    while IFS= read -r -d '' path; do paths+=("$path"); done < "$TMPDIR/unique-paths"
  else
    ALL_REASON='找不到与 origin/main 的共同基点'
  fi
  select_groups ${paths[@]+"${paths[@]}"}
  echo "== 快检选组：${SELECTED_NAMES[*]}"
  for index in "${!SELECTED_NAMES[@]}"; do
    printf '  %s：%s\n' "${SELECTED_NAMES[index]}" "${SELECTED_REASONS[index]}"
  done
fi

episode_selected() {
  if [[ "$MODE" == full || -n "$ALL_REASON" ]]; then return 0; fi
  local prefix="channels/raychui/episodes/$1/" path
  for path in ${CHANGED_PATHS[@]+"${CHANGED_PATHS[@]}"}; do
    if [[ "$path" == "$prefix"* ]]; then return 0; fi
  done
  return 1
}

PLAYWRIGHT_CHROMIUM_INSTALL=--only-shell
if [[ "$(uname -s)" == Darwin ]]; then
  # Headless Shell 偶尔停止派发动画帧，审片台与 Shorts 封面测试用完整版 Chromium 的无头模式。
  PLAYWRIGHT_CHROMIUM_INSTALL=--no-shell
  export YT_STUDIO_PLAYWRIGHT_CHANNEL=chromium
fi

if [[ "$MODE" == full ]]; then
  export RAYCHUI_MEDIA_ROOT="$(channel_value paths media_root)"
  [[ -d "$RAYCHUI_MEDIA_ROOT" ]] || { echo "频道大文件库不存在：$RAYCHUI_MEDIA_ROOT" >&2; exit 1; }
  export CHECKS_VIDEO=1
else
  # 常规快检不用大文件库、不渲染；审美双审单独按清单校验四部基准。
  unset RAYCHUI_MEDIA_ROOT CHECKS_VIDEO ZIG_V11_FRAMES
fi

# 每一组独立跑：一组失败不挡住后面的组，最后汇总并以非 0 退出
FAILED=()
TIMINGS=()
group() { # group <名字> <函数> <说明> <路径前缀...>
  if [[ "$MODE" == quick ]]; then
    local selected
    for selected in "${SELECTED_IDS[@]}"; do
      if [[ "$selected" == "$2" ]]; then break; fi
    done
    if [[ "$selected" != "$2" ]]; then return 0; fi
  fi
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
    npm test -- --testTimeout=30000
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
    local scoped=0
    if [[ -z "$ALL_REASON" ]]; then scoped=1; fi
    YT_STUDIO_SCOPED_QUICK="$scoped" npx vitest run --testTimeout=30000 \
      --exclude test/front-render.test.ts \
      --exclude test/previz.test.ts \
      --exclude test/previz-report.test.ts \
      --exclude test/render-library.test.ts \
      --exclude test/validate-zig-cli.test.ts \
      --exclude test/zig-library.test.ts
  fi
  if episode_selected "${EPISODE##*/}"; then
    npm run anchors -- check --episode "$EPISODE"
    npm run anchors -- check --episode "$EPISODE" --shift 10
  fi
  # 字幕排版：每一期的字幕块不超过 3 行、胶带在画面内、一句拆块不留尾巴（scripts/lib/caption-fit.ts）
  local data episode
  for data in "$EPISODES"/*/data; do
    episode="${data%/data}"
    episode_selected "${episode##*/}" || continue
    if [[ -f "$data/words.json" && -f "$data/route.json" ]]; then
      echo "字幕排版 ${data#"$EPISODES"/}"
      npm run --silent captions -- --data "$data"
    fi
  done
}

repo_rules() {
  tools/githooks/install
  tools/repo-rules/check
  python3 -B tools/repo-rules/check_docs.py
  python3 -B -m unittest discover -s tools/repo-rules
  tools/verify/verify check-map
  python3 -B -m unittest discover -s tools/verify
  python3 -B -m unittest discover -s tools/githooks
}

checks() {
  "$RAY/checks/check" test
  # 署名检查：按选中的期跑。没登记的期只提醒；登记了的，命中或读不了都算失败。
  local episode
  for episode in "$EPISODES"/*/; do
    episode="${episode%/}"
    episode_selected "${episode##*/}" || continue
    echo "署名检查 ${episode##*/}"
    if [[ -f "$episode/source-creator.json" ]]; then
      "$RAY/checks/check" names --episode "$episode"
    else
      echo "== 警告：${episode##*/} 没有 source-creator.json，署名检查没做（登记方法见 channels/raychui/checks/README.md「署名检查」）" | tee -a "$WARNINGS"
    fi
  done
}
channel_test() { python3 -B -m unittest discover -s tools/channel; }
words_to_srt() { python3 -B -m unittest discover -s tools/words-to-srt; }
youtube_upload() { python3 -B -m unittest discover -s tools/youtube-upload; }
youtube_analytics() { python3 -B -m unittest discover -s tools/youtube-analytics; }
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
storyboard_tool() {
  python3 -B -m unittest discover -s tools/storyboard
  (cd "$RAY/zig" && python3 -B -m unittest discover -s tests -p test_actions_json.py)
}
aesthetic_test() { tools/aesthetic/test; }
flywheel_test() {
  [[ -d tools/review-desk/node_modules/tsx ]] || (cd tools/review-desk && install_node_dependencies)
  tools/flywheel/test
}
studio_b_test() {
  export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-/Volumes/MySSD/80-Runtime/dev-cache/playwright}"
  [[ -d tools/review-desk/node_modules/playwright ]] || (cd tools/review-desk && npm ci --no-audit --no-fund)
  (cd tools/review-desk && npx playwright install --only-shell chromium)
  tools/studio-b/bin/test
}
render_queue() {
  python3 -IB tools/render-queue/test_queue.py
  if [[ "$MODE" == full ]]; then
    python3 -IB tools/render-dispatch/tests/test_dispatch.py
  else
    python3 -IB tools/render-dispatch/tests/test_dispatch.py OfflineTests
  fi
}
zig_lib() { "$RAY/zig/zig" test; }
parts_lib() { "$RAY/parts/parts" test; }
parts_quick() {
  cd "$RAY/parts"
  PYTHONPATH="$PWD" uv run --project . --locked --quiet python -B -m unittest tests.test_plane tests.test_drawing
}

run_groups group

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
