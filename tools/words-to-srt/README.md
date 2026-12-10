# words-to-srt：逐词时间表导出字幕 SRT

流程层工具，所有频道共用，发布包（`workflows/04-publish-retro.md`）用它导出上传 YouTube 的英文字幕文件。只用 Python 3 标准库，不用装依赖。

**输入**是本期数据目录里渲染成片用的逐词时间表 `words.json`。格式见频道画布底座的数据格式说明，也就是 `sentences[]`：每句有 `start`、`end` 和分行的 `lines`，每个词有 `text`、`start`、`end`。

**输出**是 UTF-8 的 SRT：

- 一句一条字幕。起止时间就是这句字幕胶带出现和撤下的时间。
- 分行与胶带上的分行相同。

所以 SRT 与烧录在画面里的字幕逐句对齐。时间取整到毫秒。

## 用法

```bash
python3 tools/words-to-srt/words_to_srt.py <本期数据目录>/words.json -o <输出>.srt \
  [--duration <成片秒数>] \
  [--check-text <英文配音稿.txt> [<结束语文字.txt> …]]
```

| 参数 | 作用 |
|---|---|
| `words.json` | 必填。取渲染成片用的那一份，也就是本期数据目录里的。别取只含正文的旧版：成片里如果接了结束语，字幕要包括结束语 |
| `-o` | 必填。输出路径，目录不存在会创建 |
| `--duration` | 可选。成片时长（秒），取路线数据的 `duration`。核对最后一条字幕不超出成片 |
| `--check-text` | 可选。按出现顺序给出成片口播的全部文稿。比对时统一大小写、引号和破折号，去掉标点，核对字幕与稿子逐词一致；不一致时打印从哪个词起不同 |

**导出前先核对输入**：句子不重叠、不倒序；每句有词；词不倒序，且落在本句起止之内。有问题就列出全部问题，退出码 1，不写文件。

**写出后回读核对**：条数、起止时间、分行文字与输入逐条相同。

**退出码**：0 是全部通过。1 是输入有问题，或 `--duration`、`--check-text` 的核对不通过；核对不通过时 SRT 已写出，按打印的位置查清再用。

## 实测：第一期 `01-page-three`

2026-12-06 在本仓库运行。输入是期目录 `data/words.json`，与大文件库 `episodes/01-page-three/full-v8/data/words.json` 逐字节相同（`cmp` 无输出），也就是渲染成片 v8 用的那份。

```console
$ python3 tools/words-to-srt/words_to_srt.py channels/raychui/episodes/01-page-three/data/words.json \
    -o /tmp/01-page-three.en.srt --duration 636.935 \
    --check-text channels/raychui/认可样稿/01-page-three.txt channels/raychui/outro/outro.txt
已写出 /tmp/01-page-three.en.srt
  字幕 168 条，1882 词，00:00:00,000 → 00:10:35,436
  回读核对：条数、起止时间、分行文字与 words.json 逐条相同
  最长一条 6.87 秒（从 00:08:09,070 起）；每条最多 2 行，最长一行 59 个字符
  时长核对：最后一条结束于 635.436 秒，不超出成片 636.935 秒
  文稿核对：与 01-page-three.txt + outro.txt 逐词一致（1882 词）
$ echo $?
0
```

- 用时 0.04 秒。`ffprobe` 把输出识别为 `subrip`。
- 168 条里，前 165 条是正文，与认可样稿的 1,849 词逐词一致；后 3 条是结束语，与 `outro.txt` 的 33 词逐词一致。

输出开头和结尾：

```srt
1
00:00:00,000 --> 00:00:04,920
Say you ask AI to fill in last quarter’s
template with this quarter’s numbers.

2
00:00:05,120 --> 00:00:10,100
Your boss turns to page three, points at
a number, and asks, “Why did this drop?”

…

168
00:10:34,370 --> 00:10:35,436
See you next time.
```

**报错的样子**：

只给配音稿、漏了结束语文字时，退出码 1：

```text
  不通过：与稿子不一致：字幕 1882 词，稿子 1849 词，第 1850 个词起不同
  字幕：…you're ready to hand over if you enjoyed this video…
  稿子：…you're ready to hand over…
```

把第 6 句的 `start` 改成 1.0 时，退出码 1，不写文件：

```text
错误：…/bad.json: 逐词时间表有 1 处问题：
  sentences[5]：start 1.0 早于上一句的 end 16.65（句子重叠或倒序）
```
