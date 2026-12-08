#!/usr/bin/env python3
"""第 08 步（整片制作）：由第 06、07 步的源数据生成本期正式源数据 source/layout.src.json、source/route.src.json，
编译出 data/layout.json、data/route.json。可重跑：输入固定取 git 里第 07 步交付时的源数据（BASE），结果只由本脚本决定。

做的事：
  1. 布局：112 个占位块换成《素材写法片段.json》；去掉第 06 步的中文站名和 PREVIZ 角标；贴片和便签的显现改成第一期的“拍上纸”
     （从上方落下、略转、略大缩回）；印章改成盖章。
  2. 路线：素材单第 4 节归第 08 步的 8 处长程改坐纸飞机（原地起落，飞机起飞前淡入到脚下、落地后淡出）；
     落地后紧跟的讲话改回原来的指 / 展示；指和展示之后站太久的补成讲话。
  3. 镜头：整片重排（scripts/camera08.py）：到站取景照第 06 步，站内按显现推近、缓移让要读的卡读得清，离站时跟走或跟飞。
  4. 音效：sound/sfx_plan.json 写进路线（电平按频道档案「频道声音」，sound/mix.py 量）。

用法（期目录下，需要 RAYCHUI_MEDIA_ROOT、uv、Node；stage 先 npm ci）：
  uv run --quiet --with numpy python -I scripts/build08.py [--work <临时目录>] [--no-write]
不写 --no-write 时写回 source/ 和 data/（layout.json、route.json）。
"""
import argparse, copy, json, math, os, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EP = HERE.parent
STAGE = EP.parent.parent / "stage"
REPO = EP.parents[3]
EP_REL = "channels/raychui/episodes/02-impeccable"
BASE = "4f1fd0a"  # 第 07 步交付（#69）时的源数据：占位块 + 第 06 步路线
MEDIA = Path(os.environ.get("RAYCHUI_MEDIA_ROOT", ""))
ASSET = "episodes/02-impeccable/assets"

sys.path.insert(0, str(HERE))


def git_json(rel):
    out = subprocess.run(["git", "-C", str(REPO), "show", f"{BASE}:{EP_REL}/{rel}"], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def r3(v):
    return round(v + 0.0, 3)


# ---------------------------------------------------------------- 布局

DROP = {"opacity": [(0, 0), (0.3, 1)], "scale": [(0, 1.12), (0.3, 1)], "translateY": [(0, -36), (0.3, 0)]}


def keys(pairs, ease="cubic"):
    out = []
    for i, (t, v) in enumerate(pairs):
        k = {"t": t, "v": v}
        if i:
            k["ease"] = ease
        out.append(k)
    return {"keys": out}


def is_default_fade(op):
    return (isinstance(op, dict) and list(op) == ["keys"] and len(op["keys"]) == 2
            and op["keys"][0] == {"t": 0, "v": 0} and op["keys"][1].get("t") == 0.35 and op["keys"][1].get("v") == 1)


def restyle_reveal(el):
    """第一期的“拍上纸”：0.3 秒从上方 36 像素落下，1.12 倍缩回，转角从 −6° 落到原角（ep01 72 处同此写法）。
    只改用默认淡入（0 → 1，0.35 秒）的贴片和便签；印章组改成盖章（1.5 倍压下）。"""
    if not is_default_fade(el.get("opacity")):
        return el
    kind = el.get("part") if el["type"] == "part" else el["type"]
    if kind in ("patch", "sticky-note"):
        base = el.get("rotate", 0)
        el["opacity"] = keys(DROP["opacity"])
        el["scale"] = keys(DROP["scale"])
        el["translateY"] = keys(DROP["translateY"])
        el["rotate"] = keys([(0, r3(base - 6)), (0.3, base)])
    return el


def stamp_style(group):
    """C-r34：印章那张图盖下去（1.5 → 1，0.16 秒），其余字照片段淡入。"""
    for ch in group.get("children", []):
        if ch.get("type") == "image" and "stamp" in str(ch.get("src", "")):
            ch["scale"] = keys([(0, 1.5), (0.16, 1)], ease="linear")
            ch["opacity"] = keys([(0, 0), (0.08, 1)], ease="linear")


# ---------------------------------------------------------------- v2 返修：换态和撤卡不在一帧之内完成（第 09 步 v1 退回项 2，R1）

EXIT = 0.35  # 撤下：最后 0.35 秒淡出并略微抬起（像揭下来），不一帧消失
EXIT_STAGGER = 0.1  # 同一刻撤下的几张错开 0.1 秒
XFADE = 0.3  # 大面积换图：新图在旧图上 0.3 秒淡入，再换底图（同一帧像素相同）
XFADE_IDS = ("F-head", "I-track")  # 整页换态（横幅、进度条），R1-003、R1-005、R1-006
REVEAL_MOVES = {"D-dot": "P16:happens"}  # 退回项 5：P16 绿点在读图留白前揭出，与胶囊同框（原 P16:green）
# 退回项 5：P26 读图留白里删前删后同框。删后的页（原 F-lumina 第二张图）单独贴在左下（盖住上一段 P25 已讲完的耳机页），
# 在“what do you think we'll lose?”之后小炸想的时候贴上；F-lumina 留在删前，不再换图（R1-004 的一部分）。
# v3 退回 3：删后图改在 “lose?” 起音时拍上纸（0.3 秒落稳，早于 5:40.20 留白开始），由一个展示动作引出（ACTION_INSERTS）。
F_AFTER = {"type": "part", "part": "patch", "id": "F-after", "at": "P26:lose", "x": 541.1, "y": 400.0, "show": [{"from": 0}],
           "params": {"src": "episodes/02-impeccable/assets/F-lumina-after.png", "width": 691.0,
                      "tapes": [{"color": "kraft", "x": -2.0, "y": 7.5, "width": 92, "rotate": -22.4, "z": 4},
                                {"color": "cream", "x": 601.0, "y": 9.5, "width": 92, "rotate": 24.2, "z": 4}]},
           "opacity": {"keys": [{"t": 0, "v": 0}, {"t": 0.35, "v": 1}]}}


# ---------------------------------------------------------------- v3 返修（第 09 步 v2 退回清单）
# 退回 3：P26 删后图（F-after）拍上纸时小炸做展示（插在讲话 a099 之后、想 a100 之前）。
ACTION_INSERTS = [("a100", {"id": "a100p", "action": "present", "facing": "right", "start": "@F-after-0.35"})]
# 退回 4：P38 读图留白（8:08.56–8:12.60）结束前小炸不离开 I 站。离站推迟到 8:12.40（动作库起步先转身约 0.2 秒，实际挪脚约 8:12.6）；
# I→C 横向 961 画布像素，原来 3.81 秒走完，到站不变的话只剩 1.67 秒（575 像素/秒，超过动作库能踩实的 420）。
# 所以 C 站便签 C-r39 的显现从 “asked” 挪到 “colors” 词尾（“It never asked about colors| or fonts.”），到站跟着晚 1.08 秒，
# 走 2.75 秒（349 像素/秒）。回 I 站的离站、到站时刻不变。C-r39 的路线引用（到站点 k030）跟着它走。
REVEAL_SHIFTS = {"C-r39": "P39:colors~"}
# 退回 1：A→B1（0:50–0:54）原来从 (536, 2650) 斜穿 A 站卡片区直奔 B1。这时 A-generic、A-teaser 都在纸上，字幕胶带
# （画面里 1098 像素宽、两行高）必须从卡片下方换到上方，而胶带比卡片间任何空隙都宽、左边又贴着画布边，
# 只有 50.45–51.52 两句之间没有字幕时才换得过去；原路线这时小炸脚底还在 2250 以下，镜头一换上去他就出画（v2 0:53.70 丢人）。
# 所以小炸提前约 1 秒起步（“more than an hour”时，实际挪脚约 0:49.3），先沿 A-generic 左侧往上走到 (700, 1800)，
# 再拐向 B1；匀速约 386 像素/秒，横向分速第一段约 73、第二段约 320 像素/秒（动作库踩得实的 60–420 之间）。到站点、到站时刻不变。
# 回程 B1→A（14:08–14:12，v2 退回 1 点名的 14:09）同理：原路线要在 848.91–849.69 的字幕空隙里把胶带从卡片上方换到下方，
# 小炸那时还在 1600 以上，只能先拉远到 0.55 再推回 A 站（整段缩放来回 0.39）。改为提前约 0.65 秒起步（实际挪脚约 14:08.2），
# 先往下走到 (1500, 2000)（A-generic 右上角前面）再拐向 A；匀速约 460 像素/秒，横向分速约 100、380。到站点、到站时刻不变。
PATH_TIMES = {"k029": "@k030-2.75", "k001": "@k002-5.35", "k057": "@k058-4.42"}
PATH_INSERTS = [("k002", {"id": "k001w", "t": "@k002-3.09", "x": 700, "y": 1800, "ease": "linear"}),
                ("k058", {"id": "k057w", "t": "@k058-2.53", "x": 1500, "y": 2000, "ease": "linear"})]


def shift(expr, delta):
    """时间加减秒数：数字直接加；表达式合并末尾的偏移（'@k049+0.6' − 0.35 → '@k049+0.25'）。"""
    if isinstance(expr, (int, float)):
        return round(expr + delta, 3)
    m = re.match(r"^(.*?)([+-]\d+(?:\.\d+)?)?$", expr)
    base, off = m.group(1), float(m.group(2) or 0)
    off = round(off + delta, 3)
    return base if off == 0 else f"{base}{'+' if off > 0 else '-'}{abs(off):g}"


def crossfade(el):
    """贴片按时间换图（params.src.steps）时，每一步先让新图在旧图上淡入 XFADE 秒，淡完再换底图。"""
    p = el["params"]
    steps = p["src"]["steps"]
    kids = p.setdefault("children", [])
    for st in steps[1:]:
        t = st["t"]
        kids.append({"type": "image", "src": st["v"], "width": p["width"], "x": 0, "y": 0,
                     "show": [{"from": t, "to": shift(t, XFADE)}],
                     "opacity": {"keys": [{"t": t, "v": 0}, {"t": shift(t, XFADE), "v": 1}]}})
        st["t"] = shift(t, XFADE)


def soft_exits(layout, compiled):
    """有撤下时刻（show[].to）的站点元素：撤下前 EXIT 秒淡出、抬起 16 像素；同一刻撤下的几张按版面顺序错开 EXIT_STAGGER 秒。
    要编译后的时刻判断错开顺序和够不够长，所以在第一遍编译之后做。"""
    shown = {}
    for st in compiled["stations"]:
        for el in st["elements"]:
            if el.get("id") and el.get("show"):
                shown[el["id"]] = el["show"]
    groups = {}
    for st in layout["stations"]:
        for el in st["elements"]:
            sh = el.get("show") or []
            if len(sh) == 1 and "to" in sh[0] and el.get("id") in shown:
                c = shown[el["id"]][0]
                groups.setdefault(round(c["to"], 3), []).append((el, c))
    n = 0
    for to, items in groups.items():
        for rank, (el, c) in enumerate(items):
            lead = EXIT_STAGGER * (len(items) - 1 - rank)
            if c["to"] - lead - EXIT < c["from"] + 0.6:
                continue  # 出现得太短，不加
            t_to = el["show"][0]["to"]
            a, b = shift(t_to, -(lead + EXIT)), shift(t_to, -lead) if lead else t_to
            op = el.get("opacity")
            if isinstance(op, dict) and "keys" in op:
                op["keys"] += [{"t": a, "v": 1}, {"t": b, "v": 0}]
            else:
                el["opacity"] = {"keys": [{"t": a, "v": 1}, {"t": b, "v": 0}]}
            ty = el.get("translateY")
            if isinstance(ty, dict) and "keys" in ty:
                ty["keys"] += [{"t": a, "v": 0}, {"t": b, "v": -16}]
            n += 1
    return n


def build_layout(base, snippets):
    lay = copy.deepcopy(base)
    lay["decor"] = [d for d in lay.get("decor", []) if d["id"] != "previz-mark"]
    if not lay["decor"]:
        del lay["decor"]
    used = set()
    for st in lay["stations"]:
        st.pop("title", None)
        out = []
        for el in st["elements"]:
            eid = el.get("id", "")
            if eid.endswith("-title") and el["type"] == "text":
                continue  # 第 06 步的中文站名（预演用）
            if el["type"] == "placeholder":
                if eid not in snippets:
                    raise SystemExit(f"占位块 {eid} 没有写法片段")
                el = copy.deepcopy(snippets[eid])
                used.add(eid)
                el = restyle_reveal(el)
                if eid == "C-r34":
                    stamp_style(el)
            if eid in REVEAL_MOVES:
                el["at"] = REVEAL_MOVES[eid]
            if eid in REVEAL_SHIFTS:
                el["at"] = REVEAL_SHIFTS[eid]
            if eid in XFADE_IDS:
                crossfade(el)
            if eid == "F-lumina":
                el["params"]["src"] = el["params"]["src"]["steps"][0]["v"]  # 留在删前（删后另贴 F-after）
            out.append(el)
            if eid == "F-tags":
                out.append(restyle_reveal(copy.deepcopy(F_AFTER)))
        st["elements"] = out
    missing = set(snippets) - used
    if missing:
        raise SystemExit(f"片段没用上：{sorted(missing)}")
    return lay


# ---------------------------------------------------------------- 纸飞机

# 素材单第 4 节「留给第 08 步的问题」第 1 条：8 处长程（离站路径点、到站路径点），按全片顺序
PLANES = [("k011", "k012", "#6 A→C"), ("k013", "k014", "#7 C→E"), ("k017", "k018", "#9 A→C"), ("k019", "k020", "#10 C→F"),
          ("k039", "k040", "#20 J→I"), ("k047", "k048", "#24 I→A"), ("k049", "k050", "#25 A→I"), ("k055", "k056", "#28 C→B1")]
PLANE_ITEM = {"anchor": "feet", "dx": -285.13, "dy": -173.0, "width": 538.22, "transformOrigin": "52.976% 83.026%"}  # parts make plane --zig-height 500
TAKEOFF_STILL = 0.9  # plane_takeoff 前 0.9 秒原地蹲下、起跳（parts/plane.md）
TAKEOFF = 1.2
LAND = 1.2


def flight_seconds(dist):
    return round(max(3.0, 0.9 + dist / 1600), 2)


def smooth(x):
    return x * x * (3 - 2 * x)


def plane_path(p0, p2, dur):
    """二次贝塞尔弧线（中点抬高），时间按 smoothstep，每 0.2 秒左右一个点。返回 [(相对起飞的秒, x, y, 俯仰角)]"""
    dx, dy = p2[0] - p0[0], p2[1] - p0[1]
    dist = math.hypot(dx, dy)
    lift = 380 + 0.22 * dist
    p1 = ((p0[0] + p2[0]) / 2, min(p0[1], p2[1]) - lift)
    facing = 1 if dx >= 0 else -1
    n = max(10, int(round(dur / 0.2)))
    out = []
    for i in range(1, n + 1):
        x = i / n
        u = smooth(x)
        px = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0]
        py = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]
        tx = 2 * (1 - u) * (p1[0] - p0[0]) + 2 * u * (p2[0] - p1[0])
        ty = 2 * (1 - u) * (p1[1] - p0[1]) + 2 * u * (p2[1] - p1[1])
        ang = math.degrees(math.atan2(ty, tx * facing)) * 0.35
        ang = max(-14.0, min(14.0, ang)) if i < n else 0.0
        out.append((round(dur * x, 3), round(px, 1), round(py, 1), round(ang, 2)))
    return out, facing


ARRIVALS = {}  # 落地占掉的到站动作：id → 原来的动作（指 / 展示）


def add_planes(route, report):
    z = route["zig"]
    acts, path = z["actions"], z["path"]
    pk = {p["id"]: p for p in path}
    z["source"]["items"]["plane-back"] = {"src": f"{ASSET}/plane/back.png", "behind": True, **PLANE_ITEM}
    z["source"]["items"]["plane-front"] = {"src": f"{ASSET}/plane/front.png", **PLANE_ITEM}
    holds = z.setdefault("holds", [])
    for ko, ke, name in PLANES:
        a, b = pk[ko], pk[ke]
        src, dst = (a["x"], a["y"]), (b["x"], b["y"])
        dist = math.hypot(dst[0] - src[0], dst[1] - src[1])
        fly = flight_seconds(dist)
        samples, facing = plane_path(src, dst, fly)
        face = "right" if facing > 0 else "left"
        # 路径：离站点改成起飞离地的时刻（到站前 fly 秒），中间每 0.2 秒一个点，到站点不动
        a["t"] = f"@{ke}-{fly:g}"
        i = path.index(b)
        mids = [{"id": f"{ke}p{j:02d}", "t": f"@{ke}-{r3(fly - t):g}", "x": x, "y": y, "ease": "linear"}
                for j, (t, x, y, _) in enumerate(samples[:-1])]
        path[i:i] = mids
        b["ease"] = "linear"
        # 动作：walk 换成起飞 + 飞；到站那个触发动作换成落地（id 和起点不变，后面引用它的照旧）
        wi = next(j for j, x in enumerate(acts) if x["start"] == f"@{ko}" and x["action"] == "walk")
        walk = acts[wi]
        acts[wi:wi + 1] = [
            {"id": walk["id"], "action": "plane_takeoff", "facing": face, "start": f"@{ko}-{TAKEOFF_STILL:g}"},
            {"id": f"{walk['id']}f", "action": "plane_fly", "facing": face, "start": f"@{ko}+{r3(TAKEOFF - TAKEOFF_STILL):g}"},
        ]
        # 到站那个触发动作（指 / 展示）换成落地（id 和起点不变，后面引用它的照旧）；落地后要不要补回指 / 展示由 restore_arrivals 定
        arrive = next(x for x in acts if x["start"] == f"@{ke}")
        report.append(dict(flight=name, from_=ko, to=ke, dist=round(dist), fly=fly, facing=face, replaced=arrive["action"]))
        ARRIVALS[arrive["id"]] = arrive["action"]
        arrive["action"] = "plane_land"
        arrive["facing"] = face
        rot = [{"t": f"@{ko}", "v": 0}] + [{"t": f"@{ke}-{r3(fly - t):g}", "v": ang} for (t, _, _, ang) in samples]
        for item in ("plane-back", "plane-front"):
            holds.append({"item": item, "start": f"@{ko}-{TAKEOFF_STILL:g}", "end": f"@{ke}+{LAND:g}", "onPage": True,
                          "from": f"@{ko}-{TAKEOFF_STILL + 0.7:g}", "fadeIn": 0.45, "until": f"@{ke}+{LAND + 1.0:g}", "fade": 0.8,
                          "rotate": {"keys": rot}})
    return route


# ---------------------------------------------------------------- 编译

def run(cmd, cwd, check=True):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and p.returncode != 0:
        sys.stdout.write(p.stdout[-6000:]); sys.stderr.write(p.stderr[-6000:])
        raise SystemExit(f"命令失败（{p.returncode}）：{' '.join(map(str, cmd))}")
    return p


def compile_to(work, layout, route, name):
    ep = work / name
    if ep.exists():
        shutil.rmtree(ep)
    (ep / "source").mkdir(parents=True)
    (ep / "data").mkdir()
    (ep / "source" / "layout.src.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1) + "\n")
    (ep / "source" / "route.src.json").write_text(json.dumps(route, ensure_ascii=False, indent=1) + "\n")
    shutil.copy(EP / "source" / "script.txt", ep / "source" / "script.txt")
    shutil.copy(EP / "data" / "words.json", ep / "data" / "words.json")
    out = work / f"{name}-data"
    if out.exists():
        shutil.rmtree(out)
    p = run(["npm", "run", "-s", "anchors", "--", "compile", "--episode", str(ep), "--out", str(out), "--report", str(work / f"{name}-report")], STAGE)
    return out, p.stdout


# ---------------------------------------------------------------- 动作整理

def restore_arrivals(route):
    """落地占掉了到站的指 / 展示；落地后紧跟的那个讲话（@落地+1.4）改回原来的指 / 展示：小炸落地后指向刚出现的卡，镜头才有推近的理由。"""
    acts = route["zig"]["actions"]
    n = 0
    for i, a in enumerate(acts):
        if a.get("id") in ARRIVALS and i + 1 < len(acts):
            nxt = acts[i + 1]
            if nxt["action"] == "talk" and nxt["start"] == f"@{a['id']}+1.4":
                nxt["action"] = ARRIVALS[a["id"]]
                n += 1
    return n


def fill_long_triggers(route, compiled):
    """指、展示之后站得太久（> 2.6 秒）的，1.4 秒后补一个讲话（纸飞机让离站变晚后多出来的那些）。"""
    acts = route["zig"]["actions"]
    times = [a["start"] for a in compiled["zig"]["actions"]]
    ends = [a["end"] for a in compiled["zig"]["actions"]]
    out, added = [], 0
    for a, t0, t1 in zip(acts, times, ends):
        out.append(a)
        if a["action"] in ("point", "present") and t1 - t0 > 2.6 and a.get("id"):
            out.append({"id": f"{a['id']}t", "action": "talk", "facing": a["facing"], "start": f"@{a['id']}+1.4"})
            added += 1
    route["zig"]["actions"] = out
    return added


# ---------------------------------------------------------------- 主流程

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default=os.path.join(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"), "ep02-build08"))
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--no-camera", action="store_true")
    args = ap.parse_args()
    if not MEDIA.is_dir():
        raise SystemExit("需要环境变量 RAYCHUI_MEDIA_ROOT（频道大文件库）")
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)

    base_layout, base_route = git_json("source/layout.src.json"), git_json("source/route.src.json")
    snippets = json.loads((EP / "素材写法片段.json").read_text())["elements"]
    layout = build_layout(base_layout, snippets)
    route = copy.deepcopy(base_route)
    # 提前揭出的元素：路线里挂在它上面的动作（原来的触发动作）留在原时刻，改挂到它原来的 at 上
    old_at = {el["id"]: el["at"] for st in base_layout["stations"] for el in st["elements"] if el.get("id") in REVEAL_MOVES}
    for a in route["zig"]["actions"]:
        m = re.match(r"^@([A-Za-z0-9-]+?)([+-]\d+(?:\.\d+)?)?$", str(a.get("start", "")))
        if m and m.group(1) in old_at:
            a["start"] = shift(old_at[m.group(1)], float(m.group(2) or 0))
    for p in route["zig"]["path"]:  # v3 退回 4、退回 1
        if p["id"] in PATH_TIMES:
            p["t"] = PATH_TIMES[p["id"]]
    for before, key in PATH_INSERTS:  # v3 退回 1
        path = route["zig"]["path"]
        path.insert(next(i for i, p in enumerate(path) if p["id"] == before), key)
    for before, act in ACTION_INSERTS:  # v3 退回 3
        acts = route["zig"]["actions"]
        acts.insert(next(i for i, a in enumerate(acts) if a.get("id") == before), act)
    plane_report = []
    add_planes(route, plane_report)
    # 前两遍编译只为拿绝对时刻：镜头先放一个停在 A 站的停留段（第 06 步的运动段时长跟着旧的走路时间，换成纸飞机后会相撞）
    route["camera"] = {"segments": [{"id": "c000", "kind": "hold", "drift": [[0, 1400.0, 2272.0, 0.8, "linear"], [1, 1400.0, 2272.0, 0.8]]}]}

    # 第一遍编译：拿到绝对时刻（飞机、动作），再补讲话、排镜头、放音效
    data1, _ = compile_to(work, layout, route, "pass1")
    c1 = json.loads((data1 / "route.json").read_text())
    exits = soft_exits(layout, json.loads((data1 / "layout.json").read_text()))
    restored = restore_arrivals(route)
    added = fill_long_triggers(route, c1)
    data2, _ = compile_to(work, layout, route, "pass2")

    import sfx08  # 先放音效（按 data2 的动作对时；镜头规划会插“退一步”的动作）
    sfx_report = sfx08.apply(route, data2, work)

    if not args.no_camera:
        import camera08
        # v3 退回 1：跟走、跟飞按动作库的实际脚底规划。第二遍编译的数据镜头是占位停留段，走路、飞行和最终一致
        # （镜头规划只在站内插“退一步”，不碰离站到站之间），所以先对它跑底座 validate --zig 拿逐帧脚底。
        zig2 = work / "pass2-zig.json"
        run(["npm", "run", "-s", "validate", "--", "--data", str(data2), "--zig", str(zig2)], STAGE)
        cam_report = camera08.plan(route, layout, data2, work, zig_json=zig2)
    else:
        cam_report = None

    data3, log = compile_to(work, layout, route, "final")
    summary = dict(planes=plane_report, arrivals_restored=restored, talk_added=added, soft_exits=exits, camera=cam_report, sfx=sfx_report)
    (work / "build08-report.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    print(log.strip()[-1500:])
    if not args.no_write:
        (EP / "source" / "layout.src.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1) + "\n")
        (EP / "source" / "route.src.json").write_text(json.dumps(route, ensure_ascii=False, indent=1) + "\n")
        for f in ("layout.json", "route.json"):
            shutil.copy(data3 / f, EP / "data" / f)
        (EP / "sound").mkdir(exist_ok=True)
        shutil.copy(work / "sfx_plan.json", EP / "sound" / "sfx_plan.json")
        print("已写回 source/ 和 data/")
    print(json.dumps(dict(planes=len(plane_report), arrivals_restored=restored, talk_added=added, soft_exits=exits, camera=cam_report), ensure_ascii=False))


if __name__ == "__main__":
    main()
