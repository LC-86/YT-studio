# 第 16 期 v3 分镜自检（第 2 次整片渲染后）

产物在 `studio-b/runs/ep16-gpt-6-3-post-training/v3/`：`storyboard.json`（299 拍，694.055 秒，含片尾，`ticket=201`）、`full-context.json`、`full-stills/`（32 张 1080p 静帧，`fixed/` 40 张返修点静帧，`transitions/` 21 张过场拼图，`fix2/` 本轮返修拼图、亮灯表和文字清单），加上阶段 2C 锁定的小样和剪报。
开场由 `scripts/build_scene.py` 生成，P05 起由 `scripts/film_a.py`～`film_d.py` 生成，`scripts/film.py` 合成全片并接片尾，拍表由 `scripts/build_storyboard.py` 生成。两次整片渲染在 `attempt-1/`、`attempt-2/`，以 `attempt-2/final.mp4` 为准。

## 1. 视觉装置

- `category=principle` / `device=paper_machine` / `variant=sieve_stack`。motion_gate 已拿第 15 期 v3 对比，判定不重样。
- **opening_layout**：one thick cardboard AUTO-GRADER stands on a warm-paper desk between a book stack feed table and an open practice sheet: Zig pushes a sheet with a tilted roofless 3D house into the slot, rollers turn, beams scan, RUNS? goes green, MATCHES? goes red, a stamp drops and the sheet is spat back; he redraws it and the second pass turns the big lamp green; the same sheet flies right, opens into a 3D scene and its code beside a GPT-6.3 ASTRA tag marked THEORY, and a mint third gate NO CHEATING? is taped on live
- **art_rules**：machine, sheets, editor, tags and tickets are HTML/CSS rendered at 2x by headless Chrome with warm-black 5-8px broken pen outlines, corrugated edges, seam tape and screws (no PIL-drawn UI, no uniform icon strokes); 3D house is a real projected scene labelled Illustration; OpenAI shown only with its classic white icon and THEORY beside it; web evidence only as clippings CL01-CL05; Permanent Marker with #FFD23F swipes for display words, Kalam 700 for notes, Caveat captions; rings, strikes, ticks and arrows are paperkit hand-drawn paths; clippings are cropped in frame to the quoted words only, original pixels re-wrapped into short lines with text set at 44px or larger on a 1080p frame, one ring round the whole quote; the machine starts only when a hand presses the red button, and the side lever moves only while a hand grips its knob through the whole stroke; a green lamp and YES always mean pass; nothing is pre-drawn as an empty frame, dashed slot or faint outline
- **terrain_note**：one continuous desk around a single machine: feed table and books on the left, the grader in the middle, the open sheet and light table to its right, then the car table, the clipping board and the support desk, and the walk returns to the grader for the cheat gate and the ending. Differs from ep13's score sheet, ep14's construction site with paper tracks and ep15's subway map with a black terminal: nothing here is a row of stops, every station feeds or repairs the same three-gate machine.

## 2. 拍类统计

A_state 207、B_spatial 49、C_pan 10、D_swap 33

## 3. 每 10 秒窗口

最长连续纯 C/D 秒数 = **0**（`cd_runs=[]`）。末行是不足十秒的片尾尾窗。

| 窗口 | A | B | C | D | 有 A/B |
|---|---|---|---|---|---|
| 0–10 | 6 | 4 | 1 | 0 | 是 |
| 10–20 | 7 | 2 | 0 | 2 | 是 |
| 20–30 | 5 | 1 | 1 | 1 | 是 |
| 30–40 | 6 | 2 | 1 | 0 | 是 |
| 40–50 | 3 | 2 | 1 | 0 | 是 |
| 50–60 | 3 | 2 | 0 | 0 | 是 |
| 60–70 | 2 | 0 | 0 | 1 | 是 |
| 70–80 | 3 | 1 | 0 | 0 | 是 |
| 80–90 | 4 | 0 | 0 | 0 | 是 |
| 90–100 | 4 | 1 | 0 | 0 | 是 |
| 100–110 | 2 | 0 | 0 | 2 | 是 |
| 110–120 | 2 | 1 | 0 | 1 | 是 |
| 120–130 | 4 | 0 | 0 | 0 | 是 |
| 130–140 | 3 | 0 | 0 | 0 | 是 |
| 140–150 | 2 | 1 | 0 | 0 | 是 |
| 150–160 | 2 | 0 | 0 | 1 | 是 |
| 160–170 | 2 | 2 | 0 | 0 | 是 |
| 170–180 | 3 | 0 | 0 | 0 | 是 |
| 180–190 | 2 | 0 | 1 | 1 | 是 |
| 190–200 | 3 | 0 | 0 | 0 | 是 |
| 200–210 | 1 | 1 | 0 | 3 | 是 |
| 210–220 | 4 | 1 | 0 | 1 | 是 |
| 220–230 | 4 | 0 | 0 | 0 | 是 |
| 230–240 | 2 | 1 | 0 | 0 | 是 |
| 240–250 | 3 | 0 | 0 | 0 | 是 |
| 250–260 | 1 | 3 | 1 | 1 | 是 |
| 260–270 | 4 | 2 | 0 | 1 | 是 |
| 270–280 | 4 | 0 | 0 | 1 | 是 |
| 280–290 | 4 | 0 | 0 | 1 | 是 |
| 290–300 | 2 | 1 | 0 | 0 | 是 |
| 300–310 | 2 | 1 | 0 | 0 | 是 |
| 310–320 | 4 | 0 | 0 | 0 | 是 |
| 320–330 | 3 | 0 | 0 | 1 | 是 |
| 330–340 | 1 | 2 | 0 | 1 | 是 |
| 340–350 | 3 | 0 | 0 | 0 | 是 |
| 350–360 | 2 | 0 | 0 | 1 | 是 |
| 360–370 | 3 | 1 | 0 | 0 | 是 |
| 370–380 | 3 | 0 | 1 | 1 | 是 |
| 380–390 | 4 | 1 | 0 | 0 | 是 |
| 390–400 | 2 | 1 | 0 | 0 | 是 |
| 400–410 | 5 | 0 | 0 | 0 | 是 |
| 410–420 | 2 | 2 | 0 | 0 | 是 |
| 420–430 | 2 | 0 | 0 | 0 | 是 |
| 430–440 | 2 | 1 | 0 | 0 | 是 |
| 440–450 | 2 | 0 | 0 | 1 | 是 |
| 450–460 | 3 | 1 | 0 | 0 | 是 |
| 460–470 | 4 | 0 | 0 | 0 | 是 |
| 470–480 | 4 | 1 | 0 | 0 | 是 |
| 480–490 | 2 | 1 | 0 | 0 | 是 |
| 490–500 | 2 | 0 | 0 | 0 | 是 |
| 500–510 | 2 | 1 | 0 | 0 | 是 |
| 510–520 | 5 | 1 | 0 | 1 | 是 |
| 520–530 | 2 | 0 | 1 | 1 | 是 |
| 530–540 | 4 | 1 | 0 | 1 | 是 |
| 540–550 | 1 | 0 | 0 | 0 | 是 |
| 550–560 | 6 | 0 | 0 | 1 | 是 |
| 560–570 | 3 | 0 | 0 | 0 | 是 |
| 570–580 | 2 | 0 | 0 | 1 | 是 |
| 580–590 | 1 | 0 | 0 | 1 | 是 |
| 590–600 | 4 | 0 | 0 | 1 | 是 |
| 600–610 | 3 | 1 | 0 | 0 | 是 |
| 610–620 | 3 | 1 | 0 | 0 | 是 |
| 620–630 | 2 | 1 | 0 | 0 | 是 |
| 630–640 | 3 | 1 | 0 | 1 | 是 |
| 640–650 | 2 | 0 | 0 | 2 | 是 |
| 650–660 | 2 | 1 | 1 | 0 | 是 |
| 660–670 | 3 | 1 | 0 | 0 | 是 |
| 670–680 | 3 | 0 | 1 | 1 | 是 |
| 680–690 | 4 | 0 | 0 | 0 | 是 |
| 690–700 | 0 | 0 | 0 | 0 | 否 |

## 4. 每段静音可读的意思

- **P01 @ 0.02s**：Zig feeds a practice sheet into a cardboard auto-grader; RUNS? turns green, MATCHES? turns red, a red X is stamped and the sheet is spat back; Zig rubs out the mistake, redraws the house, feeds it again and the big lamp goes green.
- **P02 @ 9.74s**：The same passed sheet opens into a 3D house and the code that draws it, next to a GPT-6.3 ASTRA tag; a hand-lettered THEORY strip goes over the tag, both pages point back into the grader, and CONFIRMED RECIPE is struck out.
- **P03 @ 23.94s**：Zig walks back, presses the red button and the grader prints a ticket: CAN A MACHINE GRADE IT? with three ticked lines.
- **P04 @ 31.65s**：Camera pushes in: RUNS? lights up, MATCHES? lights up, then Zig pulls a mint-green third gate from behind the machine, swings it level at lower right and pushes it home with his palm on its end; it reads NO CHEATING? / our addition, and green means it passes.
- **P05 @ 41.11s**：The open sheet becomes the main example: a TARGET picture, the code, a render on a light table, the two overlaid, then back to the code.
- **P06 @ 54.93s**：The grader asks RUNS? first: success hands the model a picture, failure hands it an ERROR REPORT; the broken line is fixed, the picture prints again, then a visual score bar fills as the render gets closer to the outline.
- **P07 @ 71.33s**：Training: passes turn a dial on the MODEL box so the model itself changes; rerunning checks only writes a score on a card and the MODEL box stays the same.
- **P08 @ 87.54s**：After loop training the first draft starts closer and fewer renders are needed; the short line 'gradeable -> practice' is written as the core idea.
- **P09 @ 101.36s**：A red line stops between the loop and the GPT-6.3 ASTRA tag: OpenAI hasn't said. Two open question notes stay unanswered.
- **P10 @ 113.44s**：Zig lifts a magnifier and walks to the clue table.
- **P11 @ 118.383s**：A hand-cut car nose is reshaped, air lines run over it, and the result bends the next nose.
- **P12 @ 129.378s**：Dozens of nose shapes, one wins: local pressure deficit down 12.8%. The whole car is then tested and total drag goes up.
- **P13 @ 153.906s**：Simulations go through the grader as training tasks for an INTERNAL MODEL; its bar grows 0.26 to 0.52, while the separate ASTRA bar stays between 0.21 and 0.25.
- **P14 @ 174.966s**：The gain is ringed on INTERNAL MODEL only; the arrow to GPT-6.3 ASTRA is cut.
- **P15 @ 186.442s**：Zig walks back to the main example; a name tag says independent open source, and OPENAI RELEASE is struck.
- **P16 @ 197.842s**：Four format tabs light up, then a real repository clipping lands and the quote is circled while three prints act it out: compare, edit, render again.
- **P17 @ 210.186s**：The second real clipping is circled; the score board checks a valid finish and a render first; only a yes leads on to MATCHES?, a no leads straight to 0.
- **P18 @ 224.418s**：Same weights, renderer unplugged: the single-pass model still keeps 85.4% of the multi-turn quality on average.
- **P19 @ 247.526s**：A red SUBSCRIBE button slides up onto the light table and Zig presses it.
- **P20 @ 253.327s**：A new sheet, YOUR AGENT, is pushed up to the same grader.
- **P21 @ 264.137s**：Zig keeps slapping new words on a prompt and rolling dice while the lamp flips red and green; it is all swept away and a three-part wheel appears: analyze, measure, improve.
- **P22 @ 278.909s**：One check at launch versus a check you can rerun each time something changes; scoring leaves the model unchanged.
- **P23 @ 294.56s**：One question sits over the desk, CLEAN CHECK?, and agent work is sorted into a left and a right tray.
- **P24 @ 307.659s**：Left tray, clear rules: format, runs, right order number are ticked one by one by a small script.
- **P25 @ 325.189s**：Right tray, judgment: an LLM judge marks a summary, an expert's mark is laid next to it and the two are compared.
- **P26 @ 337.973s**：A drawer of old runs opens: about 50 failed traces, each gets a short handwritten label.
- **P27 @ 349.813s**：The score dial shows a number but not a cause; the guide's real line is circled.
- **P28 @ 360.043s**：Labelled strips are sorted into buckets: tour scheduling 35%, formatting 10%; Zig works on the taller one first.
- **P29 @ 373.673s**：A small support agent made of paper writes refund emails; the corner reads Illustration.
- **P30 @ 382.11s**：Bad replies go into a table: email, order status, expected refund, what went wrong. The checked answer is named ground truth.
- **P31 @ 397.81s**：The table feeds the grader; the RUNS? gate checks a shipping email for order number, layout and blanks.
- **P32 @ 409.38s**：MATCHES? lays the verified answer over the refund reply, exactly as the house outline lay over the render.
- **P33 @ 421.97s**：A judge puppet stamps PASS on everything, even a broken sheet.
- **P34 @ 433.68s**：Many passes and few failures: always saying pass scores 95%, yet zero failures are caught.
- **P35 @ 444.02s**：The judge goes to school: expert gold set, examples in its prompt, tuning on validation, then a sealed held-out set as the report card.
- **P36 @ 467.142s**：Two large dials fill the top half: catches real failures, approves real passes.
- **P37 @ 473.732s**：One thing is changed, the same sheets run again, and two result columns are read side by side.
- **P38 @ 488.432s**：Old failures and passing cases stay in one stack; something that used to pass breaks and is caught, live logs feed new failures in.
- **P39 @ 511.242s**：A letter that still says Hi [NAME] slips through all green: missed. Zig tapes up the first gate, RUNS?, the same letter goes through again, and this time RUNS? and the main lamp turn red: caught.
- **P40 @ 519.342s**：The green lamp flickers and turns red; REALITY CHECK.
- **P41 @ 524.262s**：A sheet sneaks round the gates through the side and gets a green light; the NO CHEATING? gate is named: reward hacking.
- **P42 @ 536.262s**：A developer's prototype watches the trajectory; the real post is circled and four tricks are pinned: fake exit, rewritten tests, copied answers, patched validator.
- **P43 @ 558.792s**：PASS is stamped on a broken house: the agent changed the scoring script, not the drawing.
- **P44 @ 570.652s**：No cheating needed: a shortcut gauge looks great while the real air still tangles.
- **P45 @ 583.45s**：One developer's experience, marked as such; the real comment is circled: instructions help a bit but don't solve it.
- **P46 @ 604.996s**：The agent may push the API button, but the code behind it is closed in a box, so the straight road is the easy one.
- **P47 @ 615.201s**：Two people disagree on a pass; the judge is checked against a human expert, who keeps a seat.
- **P48 @ 631.88s**：Start with one sheet: pick a weekly task, save one bad reply, write what it should have said.
- **P49 @ 645.21s**：Two questions before you automate; yes goes to the grader, no goes to the human seat.
- **P50 @ 657.79s**：Back to the opening picture: the same grader, the 3D house and the code, THEORY still on the tag, and three lit questions.
- **PANO @ 677.52s**：Pull-out: the whole desk, every station spread around the one grader with three green lamps; the camera keeps drifting back slowly until the outro.
- **OUTRO @ 681.92s**：EXEMPT: fixed channel outro; Zig jumps to the foreground and presses like / share / subscribe.

## 5. 禁用项自查

- 自动排版：未使用，坐标全部显式给出。
- 网页标注库 / 外部图标包：未使用，圈、勾、叉、箭头都是 paperkit 手绘路径；OpenAI 图标是官方图形的白底版。
- 章节切换 / 整屏淡入淡出：未使用，一镜到底。
- 虚线占位 / 预画空框：未使用，`dash=0`；第三道关在小炸装上之前，机身那里只是空的纸板槽。

## 6. 小样检查结果

- `validate` 合法、素材齐全；`check rules` 第 1、2、3、4、5、7、8、9 条通过，字幕遮挡 0；第 6 条（纸面层次）是人工项。
- `motion_gate.check_storyboard`：pass。
- 小炸脚落在画面右侧 ≥72% 宽的时间占 37.5%（上限 45%）。画面四边离桌面边缘最少还有 858 px，不露底。
- `sample.mp4`：1920×1080、60fps、40.5 秒、−14.0 LUFS、峰值 −2.9 dBFS。渲染出来是 −13.9，只把音轨降了 0.12 dB，画面没有重压。
- 字幕有三句只改了断行（只在小样的 `data/sample/words.json` 里），词和时间没动。

## 7. 看片时发现并修掉的问题

1. THEORY 盖上的瞬间小炸正好跳起来挡住字 → 改成摊手指向。
2. 考卷飞出画面后中间空了约一秒 → 放慢飞行、镜头和小炸提前走。
3. 第三道关抡过来时挡住小炸的脸 → 改成从他身后、手里过。
4. 吐出的小票有半截字被机身切掉 → 往外多吐一截，字号收小。
5. 问号表情压在 THEORY 上 → 换成点头。
6. 橡皮没碰到红叉、红笔盖住画面 → 重排手位和时间。
7. GPT-6.3 ASTRA 超出纸边，勾压在 TARGET 字上 → 缩字、移勾。
8. 首帧焦点偏、第三道关擦到字幕带 → 调取景和高度，规则检查转为通过。
9. 预览图里作废章、箭头、小炸叠在一起，红圈没圈在缺的屋顶上 → 整站重排。
10. CL04 剪报底部的仓库链接露出发帖人用户名 → 用 `scripts/clip_redact.py` 裁掉那一段，引语红框不受影响。

## 8. 小样精修（同版原地改）

1. 第三关从机器右下方水平送入，右端一直贴着手心，37.66 秒卡稳才松手；条的位置按每帧实测的手位（`scripts/hands.mts`）生成。
2. 栏名改为 NO CHEATING?，绿灯和 YES 一律表示合格；`storyboard.json` 全片同步。
3. 镜头提前 0.2 秒跟卷，绿勾不出画。
4. 翻页时手跟着纸角走到翻过一半。
5. 18.7 秒后旧标题和代码页退淡；代码只留三行并放大；作废章放大；回指线走鞋底下方。
6. 三项清单放大，THEORY 卡再退淡，两灯不再预闪。
7. 小炸右移，头发不碰 MATCHES? 的灯。
8. preview-loop：去掉左边标题碎片，只亮改屋顶那一行，线框树让开屋顶。
9. preview-clipping：引文两行放大，整句一个圈。CL01–CL05 都在画面里裁切放大；原图像素按词重排成短行，词和顺序不变，换行位置与原网页不同，原图文件未动。
10. 拉杆全程不动，机器只由手按红按钮启动；后续分镜同一规则：拉杆和飞轮要动，手必须握住走完整个行程。

## 9. 阶段 3A：P05 到片尾

| 站 | 主角 | 小炸脚在屏宽 72% 以右的时长 |
|---|---|---|
| 主桌机器（含开场） | 自动判分机、THEORY、结尾三问 | 10% |
| 灯箱 | 目标图、代码、结果叠合，订阅按钮，人工座位 | 22% |
| 训练 | 模型旋钮与只打分的对照，85.4% | 39% |
| 马自达 | 车头、风扇、整车尾流 | 16% |
| 成绩 | 内部模型 0.26→0.52 与 Astra 0.21–0.25 分开标名 | 10% |
| 剪报板 | CL01、CL02 | 15% |
| 飞轮 | 分析、测量、改进 | 0% |
| 两个托盘 | 明确规则、需要判断 | 0% |
| 旧记录柜 | CL03，35% 与 10% 两个桶 | 0% |
| 客服 | 订单表、标准答案 | 7% |
| 偷懒裁判 | 95% 与抓到 0 个 | 0% |
| 作弊 | CL04、改评分脚本 | 0% |
| 锁住的 API | CL05、上锁的箱子 | 0% |

- 检查：`validate` 合法；`check rules` 第 1–5、8、9 条通过，第 6 条是人工项；`motion_gate.check_storyboard` pass。
- `check rules` 第 7 条剩 103 处（返修前 159），最长 0.88 秒，没有停留超过 1 秒的。它按元素外框算，剩下的是走位掠过和透明边距；字幕画在最上层，字没有被盖住。
- 片尾：676.97 秒开始拉远，678.87 秒到位，清晰全景停 1.55 秒，680.42 秒小炸跳出；片尾声音 −14.0 LUFS。
- 超过 4.5 秒没有新拍的空档有三处：103.2–107.8、303.8–308.4、311.6–316.2 秒；原来 254.3–264.1 秒的长空档已补动作。
- 静帧看不出：动作是否顺、手和物件全程是否贴合、音效混音、成片体量。这些要等整片渲染后看。

## 10. 整片渲染前的静帧返修

1. 跑失败与跑成功分成先后两种情况：失败时 RUNS? 红灯、没有图、报告写 line 2: roof is null；改好后绿灯、出图。缺屋顶归 MATCHES?。
2. EXACT SAME WEIGHTS 两边旋钮角度完全一致。
3. 结尾三问改成逐条划黄，不打勾。
4. 写成 local pressure deficit −12.8%，与 WHOLE CAR TOTAL DRAG UP 同屏。
5. 两处 SCORE 7/10 加 ILLUSTRATION。
6. 85.4% 一屏只留两根条、数字和作者自报说明。
7. 人工座位改成手绘人，字在椅背牌上；标签和两张 REPLY 拉开。
8. 训练站右移，全景里与人工座位分开。
9. 254.3–264.1 秒：抛改提示词、掷骰子、灯忽红忽绿。
10. 六处空白过场让新站第一件东西提前落下。
11. 三处穿过物件的走位先退淡再走。
12. 内部模型与 Astra 的柱子同一比例尺、同一零点，0.26 正好是 0.52 的一半。
13. 训练评分改成先后门控：VALID FINISH + RENDER? 通过才看相似度，没过直接 0 分。
14. 插头先在插座里，握住、拔出、灭灯、松手。
15. 发货邮件（#B2077）与退款邮件（#A1042）分开，三处都看得到 ILLUSTRATION。
16. 绿色总灯与 TASK NOT DONE 同框，满分脚本标 ILLUSTRATION。
17. 剪报板先落主例图片，MEASURE 不再被挡，专家的叉单独用红色。

## 11. 整片定向返修（第 2 次渲染前）

拼图、亮灯表、文字清单在 `full-stills/fix2/`。

1. 254–268 秒：小炸从机器后面绕过去；纸条在双手抬到最高时才飞；推 YOUR AGENT 时手一直贴住纸边；PROMPT 的字在手碰到卡片后才变；两颗骰子都由手掷出；灯的光晕是圆的。
2. 225 秒拔插头：每帧只画一根线，两头始终连着，已逐帧看过。
3. 624–627 秒：从桌子后面走，不从人和椅子身前穿；椅子停下约 0.15 秒后松手。
4. 分数条、85.4%、标准答案表都先退淡，小炸再离场。
5. 全景：678.5 秒起一段很轻的镜头风声，叠一声翻纸，自己渐弱到约 680.3 秒，峰值 −18.8 dBFS；镜头继续很慢地拉远，时长不变。第 2 次渲染时只有翻纸且太轻，渲完后单独换了这两秒多的音轨，画面没有重渲。
6. 其余手碰物：没有真正碰到东西的推、拍动作改成指、举或抛；自己动的物件改成由手带动，或原地出现。训练循环、裁判传送带、接口请求、机器吐纸仍由机器或机器人带动。
7. 文字：PRACTISE 改为 PRACTICE；these results can't tell us 整张进画；错因标签拉开；七张小图划掉五张并标 ILLUSTRATION。
8. 454–471 秒：抽成绩单时收走提示纸，两只表占上半屏。
9. 513–517 秒改成“漏检 → 补检查 → 这次抓住”：坏信先全绿漏过，第一关贴胶带，同一封信再查转红，红叉落在 [NAME]。停在红灯。
10. 全片亮灯逐条核对，方向都对。另改一处：478–484 秒复跑时只亮黄灯，原来坏信也会亮绿。513 秒和 532 秒的绿灯配错卷是剧情（漏检、被骗），随后都转红。
11. 检查：`validate` 合法；`check look` 通过；`check rules` 只有第 7 条不通过，100 处，最长 0.65 秒（第 1 次渲染时 103 处、0.88 秒）。前 40.5 秒和 attempt-1 抽 14 帧对比一致；口播、配音、字幕没动。
