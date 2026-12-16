# script.en.md｜第 15 期 Codex Persistent Mode Without Draining Your Shared Limit（v1 定稿）

口播全文与 `runs/ep15-codex-persistent-workflow/voiceover.txt` 逐段一致（段间空一行，第 N 段 = PN）。每段先写中文朗读意图，`text` 块只放要念的英文，画面提示写在块外，只写内容不写位置与颜色。所有终端、设置页与线路图演示都是示意（Illustration）。S01/S02 只做无引号转述、不做剪报（无头浏览器 403），直接引语只取 S03/S05。片尾不写结束语，交固定 outro。

# B1 前 60 秒

## P01

朗读意图：第一句直接念出 Codex persistent mode，第二句落 shared usage limits（15 秒内两个标题词都到），第三句点痛：通宵跑完把明天的思考额度刷空。

```text
Codex persistent mode lets a single request run for hours, sometimes for more than a day. And starting in December, your Codex work and your ChatGPT chats draw from the same shared usage limits. Put those together, and an overnight run can drain the allowance you were saving for tomorrow's thinking.
```

画面：第 0 帧：米白手帐纸左侧手绘地铁线路图轮廓（5 站未点亮），起点站牌 Codex persistent mode；底部一张储值卡，两个表盘 5h / Weekly。右侧写实 macOS 黑框终端（角标 Illustration）空闲光标。

## P02

朗读意图：官方数字逐个落地：24 小时、78.5% 对 67.3% 一字一顿，两数之间换气；末两句短促对称。

```text
Here's the official picture. In OpenAI's own evaluation, GPT-6.3 Astra in persistent mode was given up to twenty-four hours per problem. On a set of difficult math research problems, it scored 78.5%, up from 67.3% at max effort. That extra time is real. So is the bill it can run up.
```

画面：手写记分卡：up to 24 hours / 78.5% vs 67.3% (max effort)，钉来源名牌 openai.com · Introducing GPT-6.3 Astra（S01 无头浏览器 403，不做剪报，改手写 + 名牌）。

## P03

朗读意图：给路线图：念站名时逐个点名，语气像报站。

```text
So let's draw that overnight run as a subway line, with a terminal running beside it. The stops are Security, Meter, Gate, Transfer, and Freight. Each stop uses an option from the official Codex TypeScript SDK, and by the end of the line, a long run stays on a budget you chose.
```

画面：线路图 5 个站牌依次写出 Security / Meter / Gate / Transfer / Freight，终点站牌 Budget you chose。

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

朗读意图：揭牌：比喻就是现实，帮助中心原话转述（无引号）。

```text
That card is real now. OpenAI's help center says that starting in December, Plus, Pro, and Business plans share a usage allowance across ChatGPT and Codex. Your usage is counted in tokens. Higher reasoning, advanced models, Voice, and image generation all draw from it.
```

画面：储值卡上写 ChatGPT + Codex；卡面列 Higher reasoning / Voice / Images / Codex；钉来源名牌 help.openai.com（S02 不做剪报）。

## P07

朗读意图：闸机两道：五小时 + 每周；Instant 是例外，语气放轻。

```text
There are turnstiles, too. Plus and Business Standard need usage left in both the five-hour period and the weekly period. And the five-hour reset doesn't refill the weekly allowance. Pro and Business Premium have a weekly limit only. Text chats on Instant are the exception. They're unlimited and don't count toward your allowance.
```

画面：闸机两道表盘：5-hour / Weekly，旁注 5h reset ≠ weekly refill；Pro / Business Premium 只有 Weekly；侧门 Instant 不刷卡。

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

朗读意图：先问后答，短。

```text
Why does that matter overnight? With Git underneath, every change the train makes can be reviewed and rolled back in the morning.
```

画面：站台围栏标 Git；早晨小炸翻看变更清单。

## P16

朗读意图：权限收窄：config → dotted paths → --config；README 例子 audit + 拒读 .env。

```text
Next, narrow the permissions. The SDK takes a config option, flattens it into dotted paths, and passes each value to the CLI as a repeated --config flag. The README's own example sets default_permissions to audit. Then it adds a raw override that gives the project root read access, and denies the .env file.
```

画面：S03 剪报圈出 default_permissions: "audit" 与 configOverrides 那行；终端（Illustration）显示同款配置。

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

朗读意图：事件名念清：item.completed / turn.completed / event.usage；末句把 usage 和 token 计费挂钩。

```text
Watch for item.completed, which hands you each finished item, and turn.completed, where you read event.usage for that turn. Your shared allowance is counted in tokens, so a usage log on every turn is the closest thing to a fare meter.
```

画面：S03 剪报圈出 case "turn.completed": console.log("usage", event.usage)；车厢上装电表。

## P24

朗读意图：示意演示；最后一句给动作。

```text
Illustration only: after each turn, the terminal prints a usage line, and the map draws a fare meter filling up beside the train. If it keeps climbing while the test still fails, stop the run.
```

画面：终端（Illustration）每回合打印 usage 行；电表指针上升，测试仍红 → 手绘停车牌。

## P25

朗读意图：第一处反例：设置页只给百分比，换不成能跑几趟；末句收在自己的日志。

```text
Here's where it gets stuck in practice, though. OpenAI tells you to open Settings, then Usage, to see your remaining allowance and reset time. But the help center also says the percentage left doesn't translate to a fixed number of messages or reports. Your own per-turn log is the meter you can trust.
```

画面：Settings → Usage 手绘界面（Illustration）只显示百分比；旁注 % ≠ messages left；钉 help.openai.com 名牌。

# B3 主干：Gate 站（outputSchema 结构化验收）

## P26

朗读意图：报站 Gate；先拆开「花了多少」和「走没走对」，引语逐字念。

```text
Stop: Gate. A meter tells you what the train spent. It doesn't tell you whether the train is on the right track. For that, the README offers structured output: "The Codex agent can produce a JSON response that conforms to a specified schema." And the schema can be provided for each turn, as a plain JSON object.
```

画面：Gate 站亮起；S03 剪报红框圈出 The Codex agent can produce a JSON response that conforms to a specified schema.

## P27

朗读意图：schema 字段念清：summary、status 只许 ok / action_required、不许多余字段。

```text
The README's example schema has a summary string, and a status field that can only be ok or action_required. Extra properties aren't allowed. You pass it as outputSchema on the run call. Now every turn ends with a verdict your script can read, not a paragraph to interpret.
```

画面：S03 剪报圈出 status: enum ["ok", "action_required"] 与 additionalProperties: false；终端（Illustration）outputSchema 一行。

## P28

朗读意图：示意演示：ok 过闸，action_required 进红叉道岔。

```text
Illustration only: the diagnose turn returns status ok with a summary, and the train rolls through the gate. If a turn returns action_required, the switch flips to a red siding, and your script stops the trip instead of feeding a shaky plan into the build.
```

画面：道岔：绿灯直行 / 红叉侧线；终端（Illustration）打印 {"status":"ok"}。

# B3 主干：Transfer 站（sessions + resumeThread）

## P29

朗读意图：报站 Transfer；先问后答；末句给做法。

```text
Stop: Transfer. This stop protects the shared card. Remember think, build, verify? The danger is running all of it as a single endless trip. Instead, you split it at a transfer station.
```

画面：Transfer 站亮起；长车拆成两段，中间画换乘站台。

## P30

朗读意图：先转述 sessions 位置，再逐字念 resumeThread 引语。

```text
The README says threads are persisted in the .codex sessions folder in your home directory. And it spells out the recovery: "If you lose the in-memory Thread object, reconstruct it with resumeThread() and keep going."
```

画面：S03 剪报红框圈出 If you lose the in-memory Thread object, reconstruct it with resumeThread() and keep going.；旁注 ~/.codex/sessions。

## P31

朗读意图：三步动作：诊断停车、存 thread ID、resumeThread 续跑实现。

```text
So the diagnose turn runs, passes the gate, and stops. You save the thread ID, the way the README's example reads it from CODEX_THREAD_ID. Later, codex.resumeThread() picks up that same conversation, and runs the next prompt: implement the fix.
```

画面：终端（Illustration）：export CODEX_THREAD_ID=… → codex.resumeThread(savedThreadId) → run("Implement the fix")。

## P32

朗读意图：先问后答；换乘就是检查点；末句落在「值不值这张票」。

```text
Why stop on purpose? The platform is a checkpoint. You read the plan and the usage log before you commit to the expensive leg. The build only starts when you decide it's worth the fare.
```

画面：站台长椅上小炸翻看计划卡和 usage 日志。

## P33

朗读意图：回扣主案例：verify 也被保住。

```text
And the verify leg gets protected too. When build is its own resumable leg, you can end it while there's still allowance left for that last decision, instead of finding an empty card at breakfast.
```

画面：verify 车厢座位亮绿灯，储值卡表盘仍有余量。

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

朗读意图：CODEX_API_KEY 就是货运卡；末句对比家庭卡。

```text
The SDK still injects its required variables on top of the environment you provide, such as CODEX_API_KEY. That's the freight card. Heavy work runs on an API key with its own per-token price, instead of quietly riding on the family card.
```

画面：货运卡卡面写 CODEX_API_KEY；终端（Illustration）new Codex({ env: { PATH, CODEX_API_KEY } })。

## P37

朗读意图：价格三个数逐个念，数字之间换气；再算一笔心算账：一百万输出 token 就是 40 美元。

```text
What does that freight card cost? In the API, OpenAI prices GPT-6.3 Astra at $8 per million input tokens, $0.40 for cached input, and $40 per million output tokens. So if a heavy overnight job writes a million output tokens, that's $40 on the freight bill.
```

画面：手写价目牌 $8 / $0.40 cached / $40 per 1M tokens，钉 openai.com 名牌；货运账单 1M output tokens = $40。

## P38

朗读意图：引 S05 原话，语气认同。

```text
The subscriber on GitHub argued for this kind of split: "Compute-intensive work can reasonably have separate budgets, while Pro can offer greater capacity and concurrency."
```

画面：S05 剪报红框圈出 Compute-intensive work can reasonably have separate budgets, while Pro can offer greater capacity and concurrency.

## P39

朗读意图：示意演示：货车走自己的轨道。

```text
Illustration only: the freight train leaves on its own track with an API key badge, while the family card stays parked at the platform for the verify leg.
```

画面：货车（Illustration）带 API key 徽章驶上独立轨道；家庭卡停在 verify 站台。

## P40

朗读意图：B3 对称锚点句，五个动作一拍一个。

```text
Fence it, meter it, gate it, split it, and give freight its own card.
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

朗读意图：不该开 ①：没有自动检查；先讲机制再讲官方原话；末句定性风险。

```text
Skip it when there's no automatic check. Persistent mode improves by using what it learns from each attempt. If no test can tell a good attempt from a bad attempt, the extra hours have nothing to learn from. OpenAI also says that when a test won't run, Astra is more likely to investigate and resolve the issue on its own. Overnight, with nobody watching, that initiative is a risk.
```

画面：分叉支线 ①：No automatic check，空白测试框；夜里无人看守的列车。

## P43

朗读意图：不该开 ②：小而清楚的任务，medium effort 就够。

```text
Skip it for small, clear tasks. OpenAI says medium effort is the setting people more commonly use for day-to-day work, and that's where Astra posts the highest scores and the lowest cost per task across key benchmarks. A quick fix doesn't need a train that runs for hours.
```

画面：分叉支线 ②：Small, clear task → medium effort 小车。

## P44

朗读意图：不该开 ③：需求模糊；末句冷幽默。

```text
Skip it when the request is vague. According to the help center, more advanced models and more complex tasks generally use more of your allowance. A vague goal plus endless persistence is the most expensive way to find out what you meant.
```

画面：分叉支线 ③：Vague goal，问号云团把列车绕晕。

## P45

朗读意图：货运卡也有代价：引 S05 订阅者对可预期成本的态度；末句对称。

```text
And remember, the freight card has a cost of its own. Every API token is billed. The same subscriber said predictable subscription costs matter to individual creators, and that a fixed add-on would be preferable to unpredictable credit purchases. A surprise API bill is not a fix for a surprise empty card.
```

画面：账单雪片飞出；旁注 predictable > surprise。

## P46

朗读意图：另一面：共享池不全是坏事；三个事实逐个落地（多数人不会更常等重置、3 倍额度、Instant 用完额度还能聊）。

```text
Now the other side, because the shared card isn't all bad news. OpenAI says it expects the vast majority of people won't need to wait for a reset more often than before. It's increasing GPT-6.3 Astra usage by three times compared to GPT-6.2 Astra for Plus, Pro, and Business users. And you can keep chatting on Instant even after you reach your limit.
```

画面：储值卡另一面翻过来：most people: no extra waits / 3x usage / Instant still open；钉 openai.com、help.openai.com 名牌。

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

朗读意图：减法兜底：两个动作，口吻像清单。

```text
If you only remember a single thing, or you've got a few minutes before work, do this. Open Settings, then Usage, and check what's left in each window, along with the reset time. Then run the README's diagnose prompt with runStreamed(), and log event.usage when the turn completes. That reading tells you more about your own night train than any average. The gate and the transfer come next, and both are copied from the README's own examples.
```

画面：手帐便签：① Settings → Usage ② runStreamed + log event.usage，小炸逐条打勾。

## P50

朗读意图：按回车前问两问；末句给动作。

```text
And before you press Enter on a long persistent run, ask yourself this. Is there a check that can tell a good attempt from a bad attempt? And if this run emptied the card tonight, could you still verify tomorrow? If either answer is no, don't switch on persistent mode yet. Add the gate, split the trip, and then let the train run.
```

画面：回车键上方两张问题卡；答 no → 指向 Gate 与 Transfer 站。

# B6 回扣

## P51

朗读意图：回到储值卡和夜车，整条线跑一遍；末三句放慢，最后一句收住。之后交固定 outro。

```text
Back to the family card, and that overnight run we started with. The night train still runs all night. But now it leaves from a fenced yard, carries a meter, stops at a gate, changes trains at a transfer, and sends heavy freight on its own card. So when you wake up, you know exactly where the fare went, and what's left for tomorrow's thinking. Think, build, verify, and the verify leg still gets a seat. Long runs were never the problem. Blind runs, on a shared card, are.
```

画面：镜头拉回整张手帐：五站全亮，夜车按站运行，储值卡表盘仍有余量；小炸跳到前景交接固定结束语。
