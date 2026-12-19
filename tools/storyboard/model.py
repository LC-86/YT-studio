"""分镜字段校验和依照配音稿的时间锚点。"""
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'channel'))
from channel_config import active

ROLES = ("提问", "铺垫", "拆开", "举例", "对比", "结论", "回扣", "过渡")
METHODS = {
    "出场": ("画出", "擦出", "弹出", "淡入", "滑入", "序列帧"),
    "变化": ("长大", "缩小", "移位", "划掉", "圈出", "换图", "序列帧"),
    "退场": ("淡出", "滑出", "盖住"),
}
CAMERAS = ("停住", "跟走", "推近", "拉远")
TIERS = {"重音": (-16, -15), "轻声": (-24, -20)}
STAGE = Path(active().data['paths']['theme_dir'])
ANCHOR = re.compile(
    r"(P\d{2,3}|OUTRO):(?:(?P<edge>[\^$])|"
    r"(?:(?:\[(?P<index>\d+)\]|(?P<word>[^\s#~+\[\]^$]+?)(?:#(?P<nth>\d+))?)(?P<tail>~)?))"
    r"(?P<offset>[+-]\d+(?:\.\d+)?)?"
)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition, where, message):
    if not condition:
        raise ValueError(f"{where}：{message}")


def field(obj, key, where, typ=str, *, choices=None):
    label = f"{where}.{key}"
    require(isinstance(obj, dict) and key in obj, label, "缺少字段")
    value = obj[key]
    if typ is float:
        require(type(value) in (int, float) and math.isfinite(value), label, "应为有限数字")
    else:
        require(type(value) is typ, label, f"类型应为 {typ.__name__}")
    if typ is str:
        require(bool(value.strip()), label, "不能为空")
    if choices is not None:
        require(value in choices, label, f"应为 {' / '.join(choices)}")
    return value


def normalize(word):
    return re.sub(r"[^a-z0-9']", "", word.lower().replace("’", "'"))


def script_tokens(paragraph):
    words, lead = [], []
    for token in paragraph.split():
        if any(c.isalnum() for c in token):
            words.append(" ".join([*lead, token]))
            lead.clear()
        elif words:
            words[-1] += " " + token
        else:
            lead.append(token)
    return words


class WordTable:
    def __init__(self, script, words):
        paragraphs = [p.strip() for p in re.split(r"\n[ \t]*\n", script) if p.strip()]
        timed = []
        for sentence in field(words, "sentences", "逐词时间表", list):
            for line in field(sentence, "lines", "逐词时间表的一句", list):
                require(isinstance(line, list), "逐词时间表的一行", "应为数组")
                for word in line:
                    where = f"逐词时间表第 {len(timed) + 1} 个词"
                    start = field(word, "start", where, float)
                    end = field(word, "end", where, float)
                    require(0 <= start <= end, where, "词尾应在词头之后")
                    timed.append((field(word, "text", where), start, end))
        self.segments = {}
        cursor = 0
        for index, paragraph in enumerate(paragraphs, 1):
            tokens = script_tokens(paragraph)
            segment = f"P{index:02}"
            end = cursor + len(tokens)
            require(tokens and end <= len(timed), segment, "配音稿与逐词时间表的词数无法配对")
            self.segments[segment] = [(token, start, stop) for token, (_, start, stop)
                                      in zip(tokens, timed[cursor:end])]
            cursor = end
        require(cursor > 0, "配音稿", "没有词")
        if cursor < len(timed):
            self.segments["OUTRO"] = timed[cursor:]

    def resolve(self, expression, where):
        match = ANCHOR.fullmatch(expression)
        require(match, where, f"无效的时间表达式 {expression!r}")
        words = self.segments.get(match[1])
        require(words, where, f"配音稿没有 {match[1]} 段")
        edge = match["edge"]
        if edge:
            index = 1 if edge == "^" else len(words)
        elif match["index"]:
            index = int(match["index"])
        else:
            token = normalize(match["word"])
            require(token, where, f"无效的词 {match['word']!r}")
            words = [w for w in words if normalize(w[0]) == token]
            index = int(match["nth"] or 1)
        require(1 <= index <= len(words), where, f"找不到 {expression!r} 指定的词或次数")
        _, start, end = words[index - 1]
        result = (end if match["tail"] or edge == "$" else start) + float(match["offset"] or 0)
        require(math.isfinite(result), where, "时间应为有限数字")
        return round(result, 6)


def paras(obj, where, allowed):
    values = field(obj, "paras", where, list)
    require(values and all(isinstance(p, str) and p in allowed for p in values),
            f"{where}.paras", "应列出范围内的配音稿段号")
    require(len(values) == len(set(values)), f"{where}.paras", "段号重复")
    return values


def anchored(obj, where, words):
    obj["time"] = words.resolve(field(obj, "at", where), f"{where}.at")


def load_board(path, words):
    board = read_json(path)
    require(field(board, "version", "分镜", int) == 1, "分镜.version", "只支持版本 1")
    field(board, "episode", "分镜")
    field(field(board, "canvas", "分镜", dict), "note", "分镜.canvas")
    window = field(board, "window", "分镜", dict)
    start = field(window, "from", "window", float)
    end = field(window, "to", "window", float)
    require(0 <= start < end, "window", "起止秒数无效")
    window_paras = paras(window, "window", words.segments)
    catalog = json.loads((STAGE / "zig/actions.json").read_text(encoding="utf-8"))
    actions = {name: spec["gloss"] for name, spec in catalog.items()}
    units = field(board, "units", "分镜", list)
    require(units, "分镜.units", "至少需要一个讲述单元")
    seen_units, seen_beats = set(), set()
    previous = None
    for unit in units:
        uid = field(unit, "id", "单元")
        require(uid not in seen_units, uid, "单元编号重复")
        seen_units.add(uid)
        for key in ("title", "takeaway", "logic"):
            field(unit, key, uid)
        unit_paras = paras(unit, uid, window_paras)
        beats = field(unit, "beats", uid, list)
        require(beats, f"{uid}.beats", "至少需要一个节拍")
        for beat in beats:
            bid = field(beat, "id", uid)
            require(bid not in seen_beats, bid, "节拍编号重复")
            seen_beats.add(bid)
            field(beat, "para", bid, choices=unit_paras)
            anchored(beat, bid, words)
            require(start <= beat["time"] < end and (previous is None or previous < beat["time"]),
                    f"{bid}.at", "节拍应在范围内严格按时间排列")
            previous = beat["time"]
            validate_beat(beat, bid, words, actions, path.parent)
    beats = [beat for unit in units for beat in unit["beats"]]
    for i, beat in enumerate(beats):
        beat["end"] = beats[i + 1]["time"] if i + 1 < len(beats) else end
        link_earlier_move(beats, i)
    return board


def uncovered(board):
    """范围内没有任何节拍落在上面的配音稿段落。"""
    used = {beat["para"] for unit in board["units"] for beat in unit["beats"]}
    return [p for p in board["window"]["paras"] if p not in used]


def uncovered_line(board):
    return f"未覆盖的段落：{'、'.join(uncovered(board)) or '无'}"


def link_earlier_move(beats, i):
    """movedBy 写「节拍.动作」：跨拍延续的一段镜头，引出它的动作在前面某一拍。那一拍的镜头就由这个动作引出，
    从那一拍到本拍之间每一拍的镜头都没停住（同一段镜头从那个动作开始一直在动）。"""
    beat = beats[i]
    moved_by = beat["frame"]["movedBy"]
    if not isinstance(moved_by, str) or "." not in moved_by:
        return
    where = f"{beat['id']}.frame.movedBy"
    bid, aid = moved_by.split(".", 1)
    j = next((k for k in range(i) if beats[k]["id"] == bid), None)
    require(j is not None, where, f"{moved_by!r}：引用的节拍要在本拍之前")
    origin = beats[j]
    require(origin["frame"]["movedBy"] == aid and origin["frame"]["camera"] != "停住", where,
            f"{moved_by!r}：那一拍的镜头要由这个动作引出，这一段镜头从它开始")
    require(beat["frame"]["camera"] != "停住" and all(b["frame"]["camera"] != "停住" for b in beats[j + 1:i]), where,
            f"{moved_by!r}：从 {bid} 到本拍之间镜头不能停住")
    beat["frame"]["movedAction"] = origin["frame"]["movedAction"]


def validate_beat(beat, bid, words, actions, directory):
    field(beat, "role", bid, choices=ROLES)
    for key in ("says", "viewer", "leaves"):
        field(beat, key, bid)
    sketch = directory / field(beat, "sketch", bid)
    require(sketch.suffix.lower() in (".png", ".svg") and sketch.is_file(),
            f"{bid}.sketch", "找不到 SVG 或 PNG 草图")
    beat["sketch_file"] = sketch
    frame = field(beat, "frame", bid, dict)
    field(frame, "station", f"{bid}.frame")
    field(frame, "camera", f"{bid}.frame", choices=CAMERAS)
    require("zigHeightPx" in frame, f"{bid}.frame.zigHeightPx", "缺少字段")
    if frame["zigHeightPx"] is not None or frame["camera"] == "停住":
        field(frame, "zigHeightPx", f"{bid}.frame", float)
    require("movedBy" in frame, f"{bid}.frame.movedBy", "缺少字段")
    refs = set()
    for i, action in enumerate(field(beat, "zig", bid, list)):
        where = f"{bid}.zig[{i}]"
        aid = field(action, "id", where)
        require(aid not in refs, f"{where}.id", "节拍内的小炸动作编号重复")
        refs.add(aid)
        name = field(action, "action", where, choices=actions)
        action["label"] = actions[name]
        field(action, "facing", where, choices=("left", "right"))
        anchored(action, where, words)
    moved_by = frame["movedBy"]
    require(moved_by is None or isinstance(moved_by, str) and (moved_by in refs or "." in moved_by),
            f"{bid}.frame.movedBy", "找不到引用的小炸动作")
    if moved_by in refs:
        frame["movedAction"] = next(a for a in beat["zig"] if a["id"] == moved_by)
    for i, visual in enumerate(field(beat, "visuals", bid, list)):
        where = f"{bid}.visuals[{i}]"
        for key in ("id", "what", "note"):
            field(visual, key, where)
        change = field(visual, "change", where, choices=METHODS)
        field(visual, "how", where, choices=METHODS[change])
        field(visual, "trigger", where, choices=sorted(refs))
        asset = field(visual, "asset", where)
        require(re.match(r"(现有|新做)：\s*\S", asset), f"{where}.asset", "应以「现有：」或「新做：」开头")
        require(field(visual, "dur", where, float) >= 0, f"{where}.dur", "时长不能为负")
        anchored(visual, where, words)
    for i, sound in enumerate(field(beat, "sfx", bid, list)):
        where = f"{bid}.sfx[{i}]"
        field(sound, "tier", where, choices=TIERS)
        for key in ("kind", "src"):
            field(sound, key, where)
        field(sound, "relDb", where, float)
        anchored(sound, where, words)
