# 第 15 期 v3 分镜自检（阶段 2C）
产物：`studio-b/runs/ep15-codex-persistent-workflow/v3/storyboard.json`（revision 3，309 拍，846.1 秒）、`sample.mp4`（41 秒定调小样）、`sample-context.json`、`keyframes.json`。场景由 `scripts/build_scene.py` 一次生成。
## 1. 视觉装置
- `category=tool` / `device=workflow_map_terminal` / `variant=subway_map`。
- 与第 13 期 `scoreboard_rewrite`、第 14 期 `paper_machine` 不重样：本期是一张米白方格手帐桌被走成一条地铁线，13 个站台在同一画布的真实相邻坐标（上排 OPEN→MAP→CARD→NIGHT→CASE，中排 SEC→METER→GATE→TRANSFER→FREIGHT→SKIP 反向折返，下排 SIDE→DO），镜头只沿手绘铁轨平移/推拉，0 整屏叠化。
- motion_gate 已读取第 14 期 v6 的 visual_device 作为上期装置对比，判定不重样。
**opening_layout**：modern terminal x magazine data card x journal collage on one rail: a dark macOS Codex terminal (HTML/CSS, Illustration, persistent mode running) on kraft with official tape is linked by a thick hand-drawn rail to a SHARED POOL transit card (Plus / Pro / Business, ChatGPT + Codex); Codex and ChatGPT pipes drain one allowance meter, a NIGHT RUN moon stamp drops it into red; Zig walks the rail to an OpenAI evaluation card where 24h lands and the bar grows from 67.3% to 78.5%, EXTRA TIME: REAL is ticked and the rail runs on to the 5-stop line

**art_rules**：terminals, settings panels, data and transit cards, stickies, stop signs and display type are HTML/CSS rendered at 2x by headless Chrome (no PIL-drawn UI or colour blocks); web evidence only as the 8 B5 clippings CL01-CL08; white torn paper, kraft underlays, official paper/tape and lower-right contact shadows; two font layers: native -apple-system / SF Mono inside terminals, UI cards and clippings, Permanent Marker + #FFD23F swipe for display titles and impact numbers, Kalam 700 for notes, stickies and source tags, Caveat captions from the stage; rings, strikes, ticks, crosses, arrows and the subway rail are paperkit hand-drawn paths; zero dashed placeholders
## 2. 拍类统计
| 类 | 拍数 |
|---|---|
| A_state | 177 |
| B_spatial | 26 |
| C_pan | 14 |
| D_swap | 92 |

## 3. 每 10 秒窗口（A/B 拍覆盖）

最长连续纯 C/D 秒数 = **0**（motion_gate 实测 `max_consecutive_cd_sec=0`，`cd_runs=[]`）。

| 窗口 | A | B | C | D | 有 A/B |
|---|---|---|---|---|---|
| 0–10 | 8 | 2 | 0 | 0 | 是 |
| 10–20 | 8 | 1 | 1 | 1 | 是 |
| 20–30 | 2 | 0 | 0 | 2 | 是 |
| 30–40 | 7 | 0 | 1 | 2 | 是 |
| 40–50 | 3 | 2 | 0 | 2 | 是 |
| 50–60 | 7 | 0 | 0 | 2 | 是 |
| 60–70 | 2 | 0 | 1 | 2 | 是 |
| 70–80 | 3 | 0 | 0 | 2 | 是 |
| 80–90 | 1 | 1 | 0 | 1 | 是 |
| 90–100 | 4 | 0 | 0 | 2 | 是 |
| 100–110 | 2 | 0 | 0 | 0 | 是 |
| 110–120 | 1 | 1 | 0 | 1 | 是 |
| 120–130 | 3 | 0 | 0 | 2 | 是 |
| 130–140 | 1 | 0 | 1 | 3 | 是 |
| 140–150 | 1 | 1 | 0 | 1 | 是 |
| 150–160 | 2 | 0 | 0 | 1 | 是 |
| 160–170 | 2 | 0 | 0 | 1 | 是 |
| 170–180 | 1 | 0 | 1 | 1 | 是 |
| 180–190 | 3 | 1 | 0 | 1 | 是 |
| 190–200 | 2 | 0 | 0 | 1 | 是 |
| 200–210 | 2 | 1 | 0 | 1 | 是 |
| 210–220 | 1 | 0 | 0 | 0 | 是 |
| 220–230 | 2 | 1 | 1 | 1 | 是 |
| 230–240 | 3 | 0 | 0 | 1 | 是 |
| 240–250 | 1 | 0 | 0 | 2 | 是 |
| 250–260 | 1 | 0 | 0 | 0 | 是 |
| 260–270 | 2 | 0 | 0 | 1 | 是 |
| 270–280 | 1 | 1 | 0 | 0 | 是 |
| 280–290 | 3 | 0 | 0 | 2 | 是 |
| 290–300 | 2 | 1 | 0 | 0 | 是 |
| 300–310 | 1 | 0 | 1 | 1 | 是 |
| 310–320 | 2 | 0 | 0 | 1 | 是 |
| 320–330 | 1 | 1 | 0 | 2 | 是 |
| 330–340 | 5 | 0 | 0 | 1 | 是 |
| 340–350 | 1 | 1 | 0 | 1 | 是 |
| 350–360 | 6 | 0 | 0 | 1 | 是 |
| 360–370 | 2 | 0 | 0 | 1 | 是 |
| 370–380 | 3 | 0 | 0 | 0 | 是 |
| 380–390 | 2 | 0 | 1 | 2 | 是 |
| 390–400 | 1 | 0 | 0 | 1 | 是 |
| 400–410 | 2 | 0 | 0 | 2 | 是 |
| 410–420 | 1 | 0 | 0 | 2 | 是 |
| 420–430 | 1 | 2 | 0 | 0 | 是 |
| 430–440 | 1 | 1 | 0 | 0 | 是 |
| 440–450 | 1 | 0 | 1 | 2 | 是 |
| 450–460 | 0 | 2 | 0 | 1 | 是 |
| 460–470 | 1 | 0 | 0 | 1 | 是 |
| 470–480 | 3 | 0 | 0 | 1 | 是 |
| 480–490 | 2 | 0 | 0 | 0 | 是 |
| 490–500 | 2 | 0 | 0 | 1 | 是 |
| 500–510 | 2 | 0 | 0 | 0 | 是 |
| 510–520 | 2 | 0 | 0 | 2 | 是 |
| 520–530 | 1 | 1 | 1 | 1 | 是 |
| 530–540 | 2 | 0 | 0 | 1 | 是 |
| 540–550 | 1 | 1 | 0 | 1 | 是 |
| 550–560 | 1 | 0 | 0 | 1 | 是 |
| 560–570 | 3 | 0 | 0 | 0 | 是 |
| 570–580 | 1 | 0 | 0 | 2 | 是 |
| 580–590 | 1 | 0 | 0 | 1 | 是 |
| 590–600 | 2 | 1 | 0 | 1 | 是 |
| 600–610 | 5 | 0 | 1 | 1 | 是 |
| 610–620 | 1 | 0 | 0 | 3 | 是 |
| 620–630 | 2 | 0 | 0 | 1 | 是 |
| 630–640 | 2 | 0 | 0 | 2 | 是 |
| 640–650 | 2 | 0 | 0 | 1 | 是 |
| 650–660 | 1 | 0 | 0 | 2 | 是 |
| 660–670 | 1 | 0 | 0 | 1 | 是 |
| 670–680 | 1 | 0 | 0 | 1 | 是 |
| 680–690 | 2 | 0 | 1 | 0 | 是 |
| 690–700 | 1 | 0 | 0 | 2 | 是 |
| 700–710 | 1 | 0 | 0 | 0 | 是 |
| 710–720 | 2 | 0 | 0 | 2 | 是 |
| 720–730 | 1 | 0 | 0 | 2 | 是 |
| 730–740 | 0 | 1 | 0 | 0 | 是 |
| 740–750 | 2 | 0 | 0 | 1 | 是 |
| 750–760 | 1 | 0 | 1 | 2 | 是 |
| 760–770 | 3 | 0 | 0 | 0 | 是 |
| 770–780 | 1 | 0 | 0 | 0 | 是 |
| 780–790 | 1 | 0 | 0 | 1 | 是 |
| 790–800 | 2 | 0 | 0 | 1 | 是 |
| 800–810 | 1 | 2 | 0 | 0 | 是 |
| 810–820 | 4 | 0 | 0 | 2 | 是 |
| 820–830 | 1 | 0 | 0 | 0 | 是 |
| 830–840 | 4 | 0 | 1 | 0 | 是 |
| 840–846.095 | 0 | 0 | 0 | 0 | 是 |

## 4. 静音可读（mute_reading，按段首次出现）

- **P01 @ 0.42s**：A dark Codex terminal (Illustration) keeps printing 'still running' turns; a hand-drawn rail links it to one SHARED POOL card for Plus / Pro / Business, Codex and ChatGPT pipes both drain the same allowance meter, a night-run moon stamp lands and the meter falls into red.
- **WALK @ 17.55s**：Next to it, an OpenAI evaluation card: up to 24h per problem, the bar grows from 67.3% at max effort to 78.5% in persistent mode and is ringed UP FROM 67.3%; EXTRA TIME: REAL is ticked while the shared card's meter drops again and the rail runs on.
- **WALK @ 39.95s**：Zig walks the rail and the camera follows to the next stop.
- **P03 @ 44.56s**：A 5-stop subway map (Security, Meter, Gate, Transfer, Freight) lights stop by stop while an Illustration terminal prints each stop; a Settings card flips persistent mode on, and a note says the stops are checkpoints, not an automatic budget stop.
- **P04 @ 73.13s**：A family's prepaid transit card is tapped for commute, weekend and ride home; a driverless night train loops until morning, the card hits EMPTY and the ride to the meeting is blocked at the turnstile; a wish list asks for a meter, a brake and a card of its own.
- **P06 @ 98.79s**：The family card becomes the real shared allowance (help center): Plus, Pro and Business share it across ChatGPT and Codex, counted in tokens; heavy features drain it; turnstile cards show the 5-hour and weekly windows, and Instant text chats are ticked as not counting.
- **P08 @ 136.97s**：The night train card: persistent mode gets more time than max effort and learns attempt by attempt in a loop.
- **P09 @ 148.84s**：A catch: working through obstacles also means more likely to continue past warnings; the full-risk sum (pushes through, runs for hours, paid from your card) is ringed: engineer this trip.
- **P11 @ 180.76s**：A real GitHub case: think, build, verify lights up as three legs; the real quote is circled and the build leg is shown eating the verify leg; the SDK README prompts (diagnose, then implement) are typed into the terminal.
- **P14 @ 226.36s**：Stop 1 Security lights: the real README line about requiring a Git repository is circled, the terminal sets workingDirectory and leaves skipGitRepoCheck off, and a clean git baseline is ticked.
- **P16 @ 248.34s**：Permissions are narrowed: config becomes repeated --config flags, default_permissions = audit, then a raw TOML override sets :root to read and the .env path to deny, and wins; 'polite request in the prompt' is struck out.
- **P18 @ 284.47s**：The Illustration terminal starts in the project folder and a read of .env comes back denied; Security gets a hand-drawn tick and a fence is drawn around the yard; a small subscribe sticky is tapped.
- **P21 @ 310.08s**：Stop 2 Meter lights: the real README line about JSONL events is circled; run() that buffers is struck and runStreamed() with live events is ticked.
- **P23 @ 337.36s**：The real code clipping is ringed at item.completed, turn.completed and event.usage; the terminal prints a usage line per turn while a fare meter climbs; a Settings > Usage card (Illustration) is checked, and 'percent left = fixed messages' is struck out.
- **P26 @ 386.31s**：Stop 3 Gate lights: the real README line about JSON output to a schema is circled; a schema card shows status ok or action_required; ok rolls the train through the gate, action_required sends it to a red siding, and 'valid status = proof' is struck.
- **P29 @ 448.31s**：Stop 4 Transfer lights: think, build, verify is split at a platform; the real README recovery line is circled; the thread ID is saved and resumeThread() brings the thread back to run 'implement the fix'.
- **P32 @ 491.55s**：At the platform the plan and the usage log are ticked before the expensive build leg; 'reserves allowance for verify' is struck; the build train pulls out with the same thread ID while the diagnose train waits.
- **P35 @ 527.28s**：Stop 5 Freight lights: inherited environment is struck and the env option is ticked; CODEX_API_KEY becomes a separate freight card with a question mark over who pays.
- **P37 @ 559.62s**：An API price card shows $8 in, $0.40 cached, $40 out per million tokens and $40 is ringed; a real GitHub quote about separate budgets is circled and labelled a suggestion, not an endorsement.
- **P39 @ 595.41s**：The freight train gets its own track and an API key badge (not a billing guarantee); five verbs are ticked: fence, meter, gate, split, know who pays.
- **P41 @ 610.20s**：Reality check: four skip cards are crossed in turn (no automatic check, small clear task, vague request, surprise API bill).
- **P46 @ 692.40s**：The other side: 3x Astra usage is ringed as Astra-only, Instant keeps working after the limit; the real quote welcoming a shared allowance is circled; a fork splits short occasional use from long agent sessions.
- **P49 @ 755.01s**：Do this today: a three-line checklist is ticked (Settings > Usage, runStreamed with event.usage, then gate and transfer); two questions before pressing Enter; the full subway line lights up and ends on 'decide where it stops'.
- **PANO @ 830.26s**：Pull-out to the full desk before the fixed outro.
- **OUTRO @ 835.80s**：EXEMPT: fixed channel outro; Zig jumps to the foreground and presses like / share / subscribe.

## 5. 禁用项自查

- 自动排版：无，所有坐标由 `build_scene.py` 显式给出（`data/layout.json`）。
- 网页标注库 / 外部图标包：无；圈、划、勾、叉、箭头、铁轨均为 paperkit 手绘路径；未用 `→ ✓ ✗` 字形。
- 动态章节切换 / 整屏淡入淡出：无，一镜到底，章节靠走轨换站。
- 虚线占位：data json 中 `dasharray`/`dashed` 计数 = 0（脚本中 "dash" 仅出现在 `&mdash;` 与 art_rules 说明文字）。
- PIL 画界面/平色色块：无；235 张 HTML/CSS 2x 素材由无头 Chrome 渲染（`html_kit.py`，含 160px 外扩裁回防破洞），另 1 张官方 Codex 贴纸。

## 6. §5.2 双层字体 / §5.3 小炸站位

- §5.2：终端、设置面板、UI 卡、剪报内部用 `-apple-system` / `SF Mono`；`SHARED POOL`、`24h`、`78.5%`、`5-STOP SUBWAY` 与站牌用 Permanent Marker（冲击数字配 `#FFD23F` 扫光）；便签、红笔批注、来源签用 Kalam 700；字幕走底座 Caveat + `cream-tape-fill.png`。字体均从 `stage/fonts/` 真实 TTF 加载。
- §5.3：小炸按站台进出场（ZPLAN），默认站位在内容左/中车道（ZL/ZR/ZC），新元素落纸前 0.5–1.0 秒 walk 让位；0–41 秒脚在画面右侧 ≥72% 宽度的占比 **0%**，远低于 45% 上限。手势用 point/talk/nod 显式段，指向目标卡片边缘。

## 7. 硬检结果

- `npm run validate`：合法，素材齐全。
- `check names`：rc=0（仅“未归类”提示，与第 14 期一致；`source-creator.json` 登记 GitHub issue 作者，片中只称 "a Plus subscriber"）。
- `check rules`：第 1、2、3、4、5、8、9 条通过；第 7 条（字幕区遮挡）数据预检 0% 遮挡，另有 8 张样片外剪报胶带列入人工复核；第 6 条为人工项。
- `motion_gate.check_storyboard`：pass，`max_consecutive_cd_sec=0`，dash=0。

## 8. 小样实测

- `v3/sample.mp4`（副审精修后重渲）：41.003 s，12,622,376 字节，SHA-256 `f94355de2eea89b506dd93131579b507c4815f513297b92f380a3141c995a472`，H.264 1920×1080 60fps + AAC 48kHz 立体声，I = −14.0 LUFS，LRA 2.1。
- 配音复用锁定 `voiceover.wav`；片尾挂本期 `data/assets/outro/outro-matched.wav`；公共 `outro.wav` 校验与清单一致、未改动。

## 9. 肉眼复核修正

1. SHARED POOL 荧光条偏移 26px → 对齐到标题。
2. 终端胶带压住 ILLUSTRATION 角标 → 胶带改贴右下角。
3. 套餐圈注过窄 → 加宽；月牙章上移不压卡头。
4. "up" 词锚错到第一处 → 改锚第二处，67.3% 横条与口播对齐。
5. "per problem"、persistent mode 签、UP FROM 批注、EXTRA TIME 便签互相挤压 → 逐个挪位。
6. 小炸在接缝处横穿卡片 → 迈步提前到 17.55s；在数据卡处遮正文 → 站位 x 改 1885。
7. OPEN 段通用 present 姿势 → 改成显式 point / talk / nod 手势段。
8. 终端过高贴近字幕带 → 缩短；开场推镜 1.28→1.25 让铁轨不进字幕带。
9. MAP 终端进字幕带 → 上移并减高；SEC 暗站牌在斜走时穿过字幕带 → 暗站牌改为到站前 0.7 秒才出现。
10. 站台取景切边 → 站台镜头 (880,1.21) 改 (890,1.15)；SEC 入场车道右移 20。
11. 补 18b 额外 A/B 拍（箭头/圈/划线），把 motion_gate 原先 340–750s 多个纯 C/D 窗口清零；40.05s 铁轨延展记为 B 拍。

## 10. 与规范的偏差（如实记录）

- 规范写 20.9s 落 `24h`、28.9s 横条长到 78.5%。实测锁定配音里 "twenty-four" 在约 27.2s、"seventy-eight" 在约 31.5s，为口型同步：20.9s 先落红笔划线 OpenAI OWN EVALUATION 抬头，23.1s 画出 67.3% 横条，26.9s 落 `24h`（领先口播 0.3s），31.2s 横条长到 78.5%。22s 关键帧里 24h 位置因此暂空。

## 11. 副审精修（Codex 视频理解审美对标，2 必修 + 4 精修）

不动口播、配音、剪报与拍表结构（仍 309 拍），原地精修后重渲。

1. **18.0–19.2s 穿卡**：共享卡及其卡面批注（余额条、SHARED POOL 荧光、套餐圈、月牙章、红尾圈）复制一份到 z=40 的前景层（小炸层 z=30），只在 17.30–19.75s 显示，小炸沿轨从卡后走过、脚留在卡下沿轨道上；进出窗口时小炸与卡不重叠，无跳变。复核帧 18.5s / 18.95s：标题、红框、ILLUSTRATION 角标全部可读，字幕零遮挡。
2. **顶部露底**：整张桌子四周外扩 MARGIN=160 px 纸纹（画布 11200×6300，所有站区、镜头、小炸路径同步平移）；全景系数 0.995→1.002。按镜头关键帧计算：0–41s 画面边缘外至少还有 120 px 纸纹，全片最小 1.2 px（片尾全景），无一帧越界；成片 0–41s 每秒 6 帧逐帧量顶部 80 行，无网格行数 = 0。
3. **终端与数据卡**：终端正文 17→20.4 px（+20%）、行距 30→36；首行 `$ codex` 提前到 0.12s，不再出现第二行先于首行。评测卡左移 70、下移 80、加高 30，横条下移到小炸手高；来源签移到卡头右侧；小炸指读段改 `point_buttons`（抬手前指），站位 2140/2150：24s 手尖与横条同高、距起点约 20 px，33.8s 手尖落在横条起点。67.3% 与 max effort 标签与横条长到 67.3% 同拍亮出（t_gpt+0.75/0.8）。
4. **评测卡微瑕**：左上绿胶带上移 20 px，离开 OPENAI 眉标；横条缩短为 530 px、EXTRA TIME 便签右移 54 px 并上移 46 px，不压 100% 刻度，也避开了换站行走时的字幕带；绿勾右移 24 px，离开 REAL 的 L。
5. **五站地铁图**：去掉五站同权红圈，改为只给第 1 站 Security（"places to look" 时下一站）套双层强红圈，其余站保持实心彩色站标。
6. **CL01 剪报**：上带剪报 CL01/CL02/CL03/CL06 统一放大 1.22x（950→1159 px），填实右侧空白；代码卡下移 40 px，SEC 站相关三拍改 `point_buttons`，手尖与 skipGitRepoCheck 红圈同高。顺查其余剪报：下带 CL04/CL05/CL08 与高代码剪报 CL07 若放大会与小炸 ZC 车道（x≈1170）重叠，维持原宽；METER 的 me_meter 右移 58、GATE 的 ga_log 上移 24，避开放大后的剪报。剪报 PNG 本身未改，CL01 关键句末词折行属原截图版式。

精修后实测：validate 合法；check names rc=0；check rules 第 1–5、8、9 条通过，第 7 条数据预检 0 遮挡（8 处剪报胶带列人工复核，同前）；motion_gate pass，max_consecutive_cd_sec=0，cd_runs=[]，dash=0。

## 12. 阶段 3A：Leo 两处图标 + 开场三处微调 + 全片 Zig 走位与静帧验收

不动口播、配音、字幕、剪报清单与锁定文件；拍表 308 拍（去掉 MAP 终端 ILLUSTRATION 红圈一拍）。

**Leo 两处图标**
1. 全片删除蓝色 `>_` codex 贴纸；青色管线上方改为 Kalam Bold 手写 "Codex"，与 "ChatGPT" 对称。
2. "ChatGPT" 左侧加白底圆角徽章，内画六瓣花结图标（HTML/CSS 2x）。全片其余 ChatGPT 字样都在卡片正文里，没有独立品牌标签。

**开场三处**
- 18.5 s：共享卡下沿到脚底垫一块与桌面纸纹逐像素对齐的纸片，从卡下沿内 8 px 起铺，过卡时不露脚。
- 40.7–41.0 s：MAP_T0 推迟 0.5 s，线路延展改为 40.6 s 起，Zig 不再擦到 UP FROM 67.3%。
- 开场终端绿胶带上移 22 px，落在三色圆点之外。
- P03 线路图去掉终端 ILLUSTRATION 角标外的多余红圈。

**全片 Zig 走位**
- 13 站右侧占比全部 0.0%。
- 零挡字：cs_ver_n、se_wins 移位；TRANSFER、FREIGHT 末段站位调整；换站行走时被 Zig 身体压到的 51 个元素复制到 z=40 前景层，只在穿行窗口显示。
- 最长无动作空档 7.73 s：5 段超过 8 s 的空档补小动作，另有 1 段补指读。

**静帧验收**
26 张 1080p 静帧逐张看完。新发现并修好 9 类问题：
1. 收尾全景和片尾虚化背景头重脚轻。三行站点只占画布上半部，加 MARGIN_Y=1680，整桌纵向居中。
2. 卡片小标题被左上胶带压住（PREPAID、OPENAI ×3、README）。hpaper 透明边 26→40，凡横向落在小标题范围内的胶带一律上移到 y=-30。
3. 案例站终端胶带压住 "advanced reasoning"，后来又压到 ILLUSTRATION 角标。改贴到两段手写注之间的空隙。
4. METER 红箭头比红字早 13 s 出现，且尾巴横穿 github.com。改为红字写完 0.7 s 后再画，从卡右外侧绕进圈住的句子，剪报撤走时一起撤。青色箭头同理，挪到 tokens 红字之后。
5. ht() 只按 \n 拆行，调用处写 `<br>`，导致两行批注只算一行高、第二行被裁一半。受影响的是 ga_log、me_tok、si_narrow。
6. hcard 里 ui 字行宽少估 5–6%，导致红圈切掉末字、打勾压住末字母。系数 1.04→1.11。
7. 列车车身字贴着车轮，上移 3 px。
8. SIDE 岔道伸进 Zig 身体，从 x1000 收短到 770。
9. GATE 批注和剪报上沿挤在一起，上移 26 px。

**实测**
- validate 合法。
- check names rc=0。
- check rules 第 1–5、8、9 条通过；第 7 条数据预检 0 遮挡（8 处剪报胶带列人工复核，同前）。
- motion_gate pass，max_consecutive_cd_sec=0，cd_runs=[]，ticket 201。
- 全文无破折号。
- route 片尾音轨挂 outro-matched.wav，实测 -14.0 LUFS。

Zig 审计的 op_data 重叠 7.7 s 是误报：透明边加大后，按整框算的容差变小了。实渲 32 s 帧确认 Zig 与评测卡纸面不重叠。
