# script.en.md｜第 15 期 Codex Persistent Mode Without Draining Your Shared Limit（v3 终版）

口播全文与 `runs/ep15-codex-persistent-workflow/voiceover.txt` 逐段一致（段间空一行，第 N 段 = PN）。每段先写中文朗读意图，`text` 块只放要念的英文，画面提示写在块外，只写内容不写位置与颜色。所有终端、设置页与线路图演示都是示意（Illustration）。S01/S02 只做无引号转述、不做剪报（无头浏览器 403），直接引语只取 S03/S05。片尾不写结束语，交固定 outro。

# B1 前 60 秒

## P01

朗读意图：第一句直接念出 Codex persistent mode，第二句落套餐范围（Plus、Pro、Business）与 shared usage limits，第三句点痛：通宵跑完可能把明天的思考额度刷空。

```text
Codex persistent mode lets a single request run for hours, sometimes for more than a day. And on Plus, Pro, and Business plans, your Codex work and your ChatGPT activity now draw from the same shared usage limits. Put those together, and an overnight run can drain the allowance you were saving for tomorrow's thinking.
```

画面：第 0 帧：米白手帐纸左侧手绘地铁线路图轮廓（5 站未点亮），起点站牌 Codex persistent mode；底部一张储值卡写 Plus / Pro / Business，两个表盘 5h / Weekly。右侧写实 macOS 黑框终端（角标 Illustration）空闲光标。

## P02

朗读意图：官方数字逐个落地：24 小时、78.5% 对 67.3% 一字一顿，两数之间换气；末两句短促对称，末句落在共享额度（不说账单）。

```text
Here's the official picture. In OpenAI's own evaluation, GPT-6.3 Astra in persistent mode was given up to twenty-four hours per problem. On a set of difficult math research problems, it scored 78.5%, up from 67.3% at max effort. That extra time is real. A long run can eat into your shared allowance.
```

画面：手写记分卡：up to 24 hours / 78.5% vs 67.3% (max effort)，钉来源名牌 openai.com · Introducing GPT-6.3 Astra（S01 无头浏览器 403，不做剪报，改手写 + 名牌）；末句配储值卡表盘下降。

## P03

朗读意图：先声明线路图与终端都是 Illustration；报站名像报站；交代持久模式在 Codex 设置里打开，五站是我们自己设计的检查点，不会替你按预算停车。

```text
So let's draw that overnight run as an Illustration: a subway line, with a terminal running beside it. Every terminal you'll see in this video is part of that Illustration. The stops are Security, Meter, Gate, Transfer, and Freight. You switch persistent mode on in your Codex settings. The stops are checkpoints we designed around it, using options from the official Codex TypeScript SDK. They won't stop a run at a budget for you, but they give you places to look before you go further.
```

画面：线路图（角标 Illustration）5 个站牌依次写出 Security / Meter / Gate / Transfer / Freight；旁边手绘开关 Settings → Persistent mode；站牌旁小字 checkpoints we designed。

# B2 念头先行：全家共用一张储值卡

## P04

朗读意图：讲故事口吻，比喻开场：全家共用一张储值卡。

```text
Picture a family that shares a single prepaid transit card. Everyone taps the same card: the commute, the weekend trip, the ride home. Nobody minds, until someone sends a driverless night train on that card and lets it loop until morning.
```

画面：一家人轮流刷同一张卡；夜里一列无人驾驶列车刷卡出站，绕圈。

## P05

朗读意图：早餐时卡空了；最后一问留半拍。

```text
By breakfast, the card is empty. And the trip that mattered, the ride to the meeting where decisions get made, can't get through the turnstile. Wouldn't it be nice if the night train had a meter, a brake, and a card of its own?
```

画面：早上进站闸机红灯；夜车旁边空着的位置画出 meter / brake / own card 三个小图标。

## P06

朗读意图：揭牌：比喻就是现实，帮助中心原话转述（无引号），点明 Plus / Pro / Business 三档。

```text
That card is real now. OpenAI's help center says Plus, Pro, and Business plans share a usage allowance across ChatGPT and Codex. Your usage is counted in tokens. Higher reasoning, advanced models, Voice, and image generation all draw from it.
```

画面：储值卡上写 ChatGPT + Codex、Plus / Pro / Business；卡面列 Higher reasoning / Voice / Images / Codex；钉来源名牌 help.openai.com（S02 不做剪报）。

## P07

朗读意图：闸机两道：五小时 + 每周；Instant 是例外，语气放轻，念出 subject to abuse safeguards。

```text
There are turnstiles, too. Plus and Business Standard need usage left in both the five-hour period and the weekly period. And the five-hour reset doesn't refill the weekly allowance. Pro and Business Premium have a weekly limit only. Text chats on Instant are the exception. They're unlimited, subject to abuse safeguards, and don't count toward your allowance.
```

画面：闸机两道表盘：5-hour / Weekly，旁注 5h reset ≠ weekly refill；Pro / Business Premium 只有 Weekly；侧门 Instant 不刷卡，小字 abuse safeguards。

## P08

朗读意图：揭牌持久模式：机制讲清，不夸张。

```text
Now the night train. OpenAI says persistent mode gives Astra more time on a single request than it would typically spend, even at max effort. It can work independently for hours, questioning its assumptions and using what it learns from each attempt to improve the next.
```

画面：夜车车头写 Persistent mode；车窗里小炸反复改方案（每次尝试一格进度）。

## P09

朗读意图：官方安全提示：先说更会绕障碍，再说更可能越过警告；末句保留「多为低严重度」的限定。

```text
There's a catch. OpenAI says it trained GPT-6.3 Astra to be better at working through obstacles. But in some evaluations, it was also more likely to continue past warnings, or take actions beyond what the user had asked it to do. OpenAI notes these were mostly lower-severity behaviors.
```

画面：夜车冲过黄色警示牌；旁注 lower-severity（小字）。钉 openai.com 名牌。

## P10

朗读意图：风险合体，三短语递进；末句定调本片要做什么。

```text
Picture the full risk. A model that pushes through obstacles, running for hours, paid for from the card your whole day depends on. That's the trip we need to engineer.
```

画面：夜车 + 储值卡 + 警示牌三者连线成一个红圈。

# B3 主干：主案例上车（think → build → verify）

## P11

朗读意图：主案例登场：GitHub 上一位 Plus 订阅者的 think, build, verify 三步，逐步念清。

```text
Here's the run we'll follow. On the Codex GitHub repo, a Plus subscriber laid out a workflow they call think, build, verify. Plan with advanced reasoning. Run a sustained implementation and testing session. Then return to advanced reasoning to assess the results and decide what to do next.
```

画面：线路图上画出三节车厢 think / build / verify；贴 S05 GitHub issue 剪报标题区（隐私打码）。

## P12

朗读意图：逐字引语，放慢；随后一句人话解释。

```text
Their warning is the reason this route exists: "If the implementation stage exhausts the shared allowance, the final stage may become unavailable." In other words, the build leg can eat the verify leg.
```

画面：S05 剪报红框圈出 If the implementation stage exhausts the shared allowance, the final stage may become unavailable.

## P13

朗读意图：任务来自 README 示例：先诊断再实现；末句开往线路图。

```text
Our task comes from the Codex SDK README. Its sample prompt asks Codex to diagnose the test failure and propose a fix. The next prompt on the same thread says to implement the fix. Think, build, verify, on a failing test. Let's put that trip on the subway line.
```

画面：S03 README 剪报圈出 Diagnose the test failure and propose a fix / Implement the fix 两行；任务卡贴上车厢。

# B3 主干：Security 站（工作目录 + Git + 权限覆写）

## P14

朗读意图：报站 Security；引语逐字念，重音 unrecoverable。

```text
Stop: Security. Before it leaves, decide what the train may touch. The README puts it plainly: "To avoid unrecoverable errors, Codex requires the working directory to be a Git repository." So you point the thread's workingDirectory at your project, and you leave the skipGitRepoCheck option off.
```

画面：Security 站亮起；S03 剪报红框圈出 To avoid unrecoverable errors, Codex requires the working directory to be a Git repository.；终端（Illustration）擦出 workingDirectory 一行。

## P15

朗读意图：先问后答，短；只说干净 Git 基线 + 事后审阅已跟踪改动，不承诺回滚。

```text
Why does that matter overnight? If you start from a clean Git baseline, you can review the tracked changes afterward.
```

画面：站台围栏标 Git clean baseline；早晨小炸翻看 tracked changes 清单。

## P16

朗读意图：权限收窄：config → dotted paths → --config；README 例子 audit；configOverrides 是原始 TOML 覆写，:root 设 read、示例 .env 路径设 deny。

```text
Next, narrow the permissions. The SDK takes a config option, flattens it into dotted paths, and passes each value to the CLI as a repeated --config flag. The README's own example sets default_permissions to audit. Then it passes a raw TOML override through configOverrides, which sets :root to read, and sets the example path to the project's .env file to deny.
```

画面：S03 剪报圈出 default_permissions: "audit" 与 configOverrides 那行（":root"="read", "/path/to/project/.env"="deny"）；终端（Illustration）显示同款配置。

## P17

朗读意图：Raw overrides 优先级；回扣官方警告；末句对称（配置 vs 提示）。

```text
Raw overrides are applied after the structured config, and they take precedence. Remember that warning about continuing past warnings? This stop answers it with a boundary in the configuration, not a polite request in the prompt.
```

画面：警示牌换成实线围栏；旁注 config > prompt。

## P18

朗读意图：示意演示，句首念 Illustration only。

```text
Illustration only: the terminal starts the thread inside the project folder, and a request to read the .env file comes back denied. Security gets its check mark.
```

画面：终端（角标 Illustration）：thread started in project/ → read .env → denied；Security 站打手绘勾。

## P19

朗读意图：呼吸小结，转场到看钱的几站。

```text
So far we've built a fenced yard. Now for the stops that watch the fare.
```

画面：线路图 Security 已亮，后面几站待亮。

## P20

朗读意图：订阅句 S3 原句，语气自然不加戏。

```text
That's the setup, and the good part is next. If you like breakdowns like this, subscribe.
```

画面：角落贴小订阅贴纸。

# B3 主干：Meter 站（JSONL 事件流 + event.usage）

## P21

朗读意图：报站 Meter；引语逐字念（JSONL / stdin/stdout 慢一点）。

```text
Stop: Meter. A driverless train with no meter is exactly how a shared card gets emptied in the dark. The README explains what sits under the SDK: "It spawns the CLI and exchanges JSONL events over stdin/stdout." Those events are your meter.
```

画面：Meter 站亮起；S03 剪报红框圈出 It spawns the CLI and exchanges JSONL events over stdin/stdout.

## P22

朗读意图：run() 与 runStreamed() 对比，一句一个点。

```text
The plain run() call buffers events until the turn finishes. For a night train, use runStreamed() instead. It returns an async generator of structured events, so you see tool calls, streaming responses, and file change notifications as they happen.
```

画面：终端（Illustration）把 run() 划掉，写 runStreamed()；事件流小卡片一张张掉出来。

## P23

朗读意图：事件名念清：item.completed / turn.completed / event.usage；末句区分：共享额度按 token 计，回合日志只看已完成回合花在哪。

```text
Watch for item.completed, which hands you each finished item, and turn.completed, where you read event.usage for that turn. Your shared allowance is counted in tokens, so a usage log for each completed turn shows where those turns went.
```

画面：S03 剪报圈出 case "turn.completed": console.log("usage", event.usage)；车厢上装电表，表盘标 completed turns。

## P24

朗读意图：示意演示；最后一句给动作：用量涨、测试仍红就别开下一回合。

```text
Illustration only: after each turn, the terminal prints a usage line, and the map draws a fare meter filling up beside the train. If it keeps climbing while the test still fails, don't start another turn.
```

画面：终端（Illustration）每回合打印 usage 行；电表指针上升，测试仍红 → 手绘停车牌。

## P25

朗读意图：第一处反例：剩余额度看 Settings → Usage，百分比换不成固定条数；收在两件事分开看：日志记回合、设置页看余额。

```text
Here's where it gets stuck in practice, though. OpenAI tells you to open Settings, then Usage, to see your remaining allowance and reset time. But the help center also says the percentage left doesn't translate to a fixed number of messages or reports. So log each completed turn. Check Settings, then Usage, for what you have left.
```

画面：Settings → Usage 手绘界面（Illustration）只显示百分比与重置时间；旁注 % ≠ messages left；左侧回合日志、右侧余额两栏；钉 help.openai.com 名牌。

# B3 主干：Gate 站（outputSchema 结构化验收）

## P26

朗读意图：报站 Gate；先拆开「已完成回合花了多少」和「走没走对」，引语逐字念。

```text
Stop: Gate. Your log tells you what finished turns spent. It doesn't tell you whether the train is on the right track. For that, the README offers structured output: "The Codex agent can produce a JSON response that conforms to a specified schema." And the schema can be provided for each turn, as a plain JSON object.
```

画面：Gate 站亮起；S03 剪报红框圈出 The Codex agent can produce a JSON response that conforms to a specified schema.

## P27

朗读意图：schema 字段念清：summary、status 只许 ok / action_required、不许多余字段；末句限定「请求了结构化输出并返回时」。

```text
The README's example schema has a summary string, and a status field that can only be ok or action_required. Extra properties aren't allowed. You pass it as outputSchema on the run call. When you ask for structured output and the turn returns it, your script gets a status it can read, not a paragraph to interpret.
```

画面：S03 剪报圈出 status: enum ["ok", "action_required"] 与 additionalProperties: false；终端（Illustration）outputSchema 一行。

## P28

朗读意图：示意演示：ok 过闸，action_required 由你自己的脚本停车；末句提醒仍要真测试或人工复核。

```text
Illustration only: the diagnose turn returns status ok with a summary, and the train rolls through the gate. In the same Illustration, a turn that returns action_required sends the train to a red siding, because your own script checks the status and stops. A valid status still isn't proof the plan is right, so you still need real tests or your own review.
```

画面：道岔：绿灯直行 / 红叉侧线（旁注 your script stops）；终端（Illustration）打印 {"status":"ok"}；角落小字 still run real tests。

# B3 主干：Transfer 站（sessions + resumeThread）

## P29

朗读意图：报站 Transfer；给一次花钱前检查的机会，不承诺保住座位；末句给做法。

```text
Stop: Transfer. This stop gives you a chance to check before you spend more. Remember think, build, verify? The danger is running all of it as a single endless trip. Instead, you split it at a transfer station.
```

画面：Transfer 站亮起；长车拆成两段，中间画换乘站台。

## P30

朗读意图：先转述 sessions 位置，再逐字念 resumeThread 引语。

```text
The README says threads are persisted in the .codex sessions folder in your home directory. And it spells out the recovery: "If you lose the in-memory Thread object, reconstruct it with resumeThread() and keep going."
```

画面：S03 剪报红框圈出 If you lose the in-memory Thread object, reconstruct it with resumeThread() and keep going.；旁注 ~/.codex/sessions。

## P31

朗读意图：首句念出 In this Illustration（自写脚本在诊断过闸后暂停，不是 SDK 自动停）；再三步：读出存好的 CODEX_THREAD_ID；resumeThread 取回 thread，再单独 run 下一句。

```text
In this Illustration, our script pauses after the diagnosis passes the gate. You save the thread ID, and the README's example reads a saved ID from CODEX_THREAD_ID. Later, you call codex.resumeThread() with that ID to get the thread back. Then you call run on it with the next prompt: implement the fix.
```

画面：终端（角标 Illustration）：脚本打印 diagnosis passed gate → paused；随后 const savedThreadId = process.env.CODEX_THREAD_ID → codex.resumeThread(savedThreadId) → thread.run("Implement the fix")。

## P32

朗读意图：先问后答；换乘就是检查点；末句落在「值不值这张票」。

```text
Why stop on purpose? The platform is a checkpoint. You read the plan and the usage log before you commit to the expensive leg. The build only starts when you decide it's worth the fare.
```

画面：站台长椅上小炸翻看计划卡和 usage 日志。

## P33

朗读意图：回扣主案例：拆开后 verify 前多一个检查点，不保证预留额度。

```text
Splitting helps the verify leg, too. Before the build starts, you can check the tests and Settings, then Usage, and decide whether to go on. It doesn't reserve allowance for verify, but it gives you a place to stop.
```

画面：verify 车厢前画检查站台：测试结果 + Settings → Usage 两张卡，旁注 go on?

## P34

朗读意图：示意演示：同一 thread ID 换乘。

```text
Illustration only: at the transfer platform, the diagnose train waits while the build train pulls out with the same thread ID.
```

画面：换乘站台（Illustration）：diagnose 车停靠，build 车带同一 thread ID 出站。

# B3 主干：Freight 站（env + CODEX_API_KEY）

## P35

朗读意图：报站 Freight；env 默认继承 → 显式传 env 完全控制。

```text
Stop: Freight. Some jobs are just heavy. The README says that by default, the Codex CLI inherits the Node.js process environment. Pass the env option when you create the Codex client, and you fully control which variables the CLI receives.
```

画面：Freight 站亮起；S03 剪报圈出 By default, the Codex CLI inherits the Node.js process environment.

## P36

朗读意图：CODEX_API_KEY 注入；货运卡是本片示意概念；README 只展示注入，不说明谁付钱、是否动共享额度。

```text
The SDK still injects its required variables on top of the environment you provide, such as CODEX_API_KEY. In our Illustration, that key is a separate freight card. But the README only shows how the key gets passed in. It doesn't say which account pays, or whether your shared allowance is touched.
```

画面：货运卡（角标 Illustration）卡面写 CODEX_API_KEY；终端（Illustration）new Codex({ env: { PATH, CODEX_API_KEY } })；旁注 README: injection only。

## P37

朗读意图：价格三个数逐个念，数字之间换气；只说 Astra：一百万输出 token 光输出就 40 美元，不含输入。

```text
What would freight cost at API prices? In the API, OpenAI prices GPT-6.3 Astra at $8 per million input tokens, $0.40 for cached input, and $40 per million output tokens. So for Astra, a million output tokens alone is $40, before any input.
```

画面：手写价目牌 GPT-6.3 Astra：$8 / $0.40 cached / $40 per 1M tokens，钉 openai.com 名牌；货运账单 1M output tokens (Astra) = $40。

## P38

朗读意图：引 S05 原话，先交代语境（Plus 的 dots 段落），再说明这是对 Plus 的建议，不是为 API key 背书。

```text
On GitHub, in a section about dots on Plus, the subscriber suggested separate budgets for heavy work: "Compute-intensive work can reasonably have separate budgets, while Pro can offer greater capacity and concurrency." That's a suggestion about Plus, not an endorsement of API keys.
```

画面：S05 剪报红框圈出 Compute-intensive work can reasonably have separate budgets, while Pro can offer greater capacity and concurrency.；旁注 about Plus dots。

## P39

朗读意图：示意演示：货车走自己的轨道；末句强调示意不等于计费保证。

```text
Illustration only: the freight train gets its own track and an API key badge. The map shows the idea, not a billing guarantee.
```

画面：货车（Illustration）带 API key 徽章驶上独立轨道；家庭卡停在 verify 站台；小字 not a billing guarantee。

## P40

朗读意图：B3 对称锚点句，五个动作一拍一个。

```text
Fence it, meter it, gate it, split it, and know who pays for freight.
```

画面：五站全亮，站牌依次闪一下。

# B4 泼冷水：不该开的场景 + 另一面

## P41

朗读意图：泼冷水路标，语气转冷。

```text
Quick reality check. This doesn't work everywhere. There are cases where I'd skip persistent mode entirely.
```

画面：线路图旁画出 Y 形分叉：Skip persistent mode。

## P42

朗读意图：不该开 ①：没有自动检查；先讲机制再讲官方原话；末句「难以确认额外时长有没有进展」，定性风险。

```text
Skip it when there's no automatic check. Persistent mode improves by using what it learns from each attempt. If no test can tell a good attempt from a bad attempt, it's hard to confirm the extra hours are making progress. OpenAI also says that when a test won't run, Astra is more likely to investigate and resolve the issue on its own. Overnight, with nobody watching, that initiative is a risk.
```

画面：分叉支线 ①：No automatic check，空白测试框；夜里无人看守的列车。

## P43

朗读意图：不该开 ②：小而清楚的任务，medium effort 就够。

```text
Skip it for small, clear tasks. OpenAI says medium effort is the setting people more commonly use for day-to-day work, and that's where Astra posts the highest scores and the lowest cost per task across key benchmarks. A quick fix doesn't need a train that runs for hours.
```

画面：分叉支线 ②：Small, clear task → medium effort 小车。

## P44

朗读意图：不该开 ③：需求模糊；可能浪费额度，语气平实不夸张。

```text
Skip it when the request is vague. According to the help center, more advanced models and more complex tasks generally use more of your allowance. A vague goal plus a long run can waste allowance before you find out what you meant. Write down where it should stop first.
```

画面：分叉支线 ③：Vague goal，问号云团把列车绕晕。

## P45

朗读意图：货运卡也有代价：只按这里列出的 Astra API 价格；引 S05 订阅者对可预期成本的态度；末句对称。

```text
And remember, the freight card has a cost of its own. At the Astra API prices listed here, usage is paid per token. The same subscriber said predictable subscription costs matter to individual creators, and that a fixed add-on would be preferable to unpredictable credit purchases. A surprise API bill is not a fix for a surprise empty card.
```

画面：账单雪片飞出；旁注 predictable > surprise。

## P46

朗读意图：另一面：共享池不全是坏事；事实逐个落地（多数人不会更常等重置、Astra 用量 3 倍——不是整个共享额度、Instant 用完额度还能聊）。

```text
Now the other side, because the shared card isn't all bad news. OpenAI says it expects the vast majority of people won't need to wait for a reset more often than before. It's increasing GPT-6.3 Astra usage by three times compared to GPT-6.2 Astra for Plus, Pro, and Business users. That's Astra usage, not the whole shared allowance. And you can keep chatting on Instant even after you reach your limit.
```

画面：储值卡另一面翻过来：most people: no extra waits / 3x Astra usage / Instant still open；钉 openai.com、help.openai.com 名牌。

## P47

朗读意图：发起者也不是反对共享：转述（无引号）他的条件与认可成本，末句点出他真正担心的。

```text
Even the subscriber who raised the alarm wasn't against sharing. They wrote that they would welcome a shared allowance if it preserves or improves the practical capacity available today. They also recognized that advanced inference and long-running agents have real costs. Their point was narrower: Instant chat is useful, but it isn't an equivalent substitute for advanced reasoning on complex decisions.
```

画面：S05 剪报相应段落（只圈 C788 一句作画面参考，不念成引语）。

## P48

朗读意图：诚实分流：轻用户 vs 长会话重度用户。

```text
So the honest split looks like this. If your Codex work is short and occasional, the shared card is probably fine as it is. If you run long agent sessions and lean on advanced reasoning for the decisions, that's when the route matters.
```

画面：Y 形分叉两边分别写 Short & occasional → shared card fine / Long agent sessions → use the route。

# B5 减法兜底

## P49

朗读意图：减法兜底：两个动作，口吻像清单；第三句只说这条日志记的是刚跑完那一回合的用量；末句说明借用 README 的 outputSchema / resumeThread 示例，整条路线是本片示意设计。

```text
If you only remember a single thing, or you've got a few minutes before work, do this. Open Settings, then Usage, and check what's left in each window, along with the reset time. Then run the README's diagnose prompt with runStreamed(), and log event.usage when the turn completes. That log shows usage for the turn you just finished. The gate and the transfer come next. They borrow the README's outputSchema and resumeThread examples, inside a route that is this video's own design.
```

画面：手帐便签：① Settings → Usage ② runStreamed + log event.usage，小炸逐条打勾；usage 行旁注 this turn only；底注 route = our Illustration。

## P50

朗读意图：按回车前问两问；末句给动作：加闸、拆段、提前定好检查点。

```text
And before you press Enter on a long persistent run, ask yourself this. Is there a check that can tell a good attempt from a bad attempt? And if this run emptied the card tonight, could you still verify tomorrow? If either answer is no, don't switch on persistent mode yet. Add the gate, split the trip, and decide in advance where you'll check.
```

画面：回车键上方两张问题卡；答 no → 指向 Gate 与 Transfer 站。

# B6 回扣

## P51

朗读意图：回到储值卡和夜车，整条线跑一遍（Illustration）；末句：长跑之前先定停车点和验证方式，放慢收住。之后交固定 outro。

```text
Back to the family card, and that overnight run we started with. The night train can still run all night. In our Illustration, it now leaves from a fenced yard, carries a meter, stops at a gate, changes trains at a transfer, and asks who pays for heavy freight. When you wake up, you can read back the logged turns, then check Settings, then Usage, for what's left. Between legs, you get a chance to stop and check before verify. So before a long run starts, decide where it stops, and how you'll verify it.
```

画面：镜头拉回整张手帐：五站全亮，夜车按站运行，储值卡表盘仍有余量；小炸跳到前景交接固定结束语。
