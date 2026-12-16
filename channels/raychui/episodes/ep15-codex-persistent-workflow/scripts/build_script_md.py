"""由 runs/<slug>/voiceover.txt 生成本期 script.en.md（段号、中文朗读意图、只含口播英文的 text 块、块外画面提示）。

    python3 build_script_md.py [输出路径]
"""
import re
import sys
from pathlib import Path

VO = Path('/Volumes/MySSD/80-Runtime/studio-b/runs/ep15-codex-persistent-workflow/voiceover.txt')
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'script.en.md'
paras = [p.strip() for p in re.split(r'\n\s*\n', VO.read_text(encoding='utf8').strip())]
assert len(paras) == 51, len(paras)
B = {1: 'B1 前 60 秒', 4: 'B2 念头先行：全家共用一张储值卡', 11: 'B3 主干：主案例上车（think → build → verify）',
     14: 'B3 主干：Security 站（工作目录 + Git + 权限覆写）', 21: 'B3 主干：Meter 站（JSONL 事件流 + event.usage）',
     26: 'B3 主干：Gate 站（outputSchema 结构化验收）', 29: 'B3 主干：Transfer 站（sessions + resumeThread）',
     35: 'B3 主干：Freight 站（env + CODEX_API_KEY）', 41: 'B4 泼冷水：不该开的场景 + 另一面', 49: 'B5 减法兜底', 51: 'B6 回扣'}
I = {
    1: ('第一句直接念出 Codex persistent mode，第二句落套餐范围（Plus、Pro、Business）与 shared usage limits，第三句点痛：通宵跑完可能把明天的思考额度刷空。',
        '第 0 帧：米白手帐纸左侧手绘地铁线路图轮廓（5 站未点亮），起点站牌 Codex persistent mode；底部一张储值卡写 Plus / Pro / Business，两个表盘 5h / Weekly。右侧写实 macOS 黑框终端（角标 Illustration）空闲光标。'),
    2: ('官方数字逐个落地：24 小时、78.5% 对 67.3% 一字一顿，两数之间换气；末两句短促对称，末句落在共享额度（不说账单）。',
        '手写记分卡：up to 24 hours / 78.5% vs 67.3% (max effort)，钉来源名牌 openai.com · Introducing GPT-6.3 Astra（S01 无头浏览器 403，不做剪报，改手写 + 名牌）；末句配储值卡表盘下降。'),
    3: ('先声明线路图与终端都是 Illustration；报站名像报站；交代持久模式在 Codex 设置里打开，五站是我们自己设计的检查点，不会替你按预算停车。',
        '线路图（角标 Illustration）5 个站牌依次写出 Security / Meter / Gate / Transfer / Freight；旁边手绘开关 Settings → Persistent mode；站牌旁小字 checkpoints we designed。'),
    4: ('讲故事口吻，比喻开场：全家共用一张储值卡。', '一家人轮流刷同一张卡；夜里一列无人驾驶列车刷卡出站，绕圈。'),
    5: ('早餐时卡空了；最后一问留半拍。', '早上进站闸机红灯；夜车旁边空着的位置画出 meter / brake / own card 三个小图标。'),
    6: ('揭牌：比喻就是现实，帮助中心原话转述（无引号），点明 Plus / Pro / Business 三档。',
        '储值卡上写 ChatGPT + Codex、Plus / Pro / Business；卡面列 Higher reasoning / Voice / Images / Codex；钉来源名牌 help.openai.com（S02 不做剪报）。'),
    7: ('闸机两道：五小时 + 每周；Instant 是例外，语气放轻，念出 subject to abuse safeguards。',
        '闸机两道表盘：5-hour / Weekly，旁注 5h reset ≠ weekly refill；Pro / Business Premium 只有 Weekly；侧门 Instant 不刷卡，小字 abuse safeguards。'),
    8: ('揭牌持久模式：机制讲清，不夸张。', '夜车车头写 Persistent mode；车窗里小炸反复改方案（每次尝试一格进度）。'),
    9: ('官方安全提示：先说更会绕障碍，再说更可能越过警告；末句保留「多为低严重度」的限定。', '夜车冲过黄色警示牌；旁注 lower-severity（小字）。钉 openai.com 名牌。'),
    10: ('风险合体，三短语递进；末句定调本片要做什么。', '夜车 + 储值卡 + 警示牌三者连线成一个红圈。'),
    11: ('主案例登场：GitHub 上一位 Plus 订阅者的 think, build, verify 三步，逐步念清。', '线路图上画出三节车厢 think / build / verify；贴 S05 GitHub issue 剪报标题区（隐私打码）。'),
    12: ('逐字引语，放慢；随后一句人话解释。', 'S05 剪报红框圈出 If the implementation stage exhausts the shared allowance, the final stage may become unavailable.'),
    13: ('任务来自 README 示例：先诊断再实现；末句开往线路图。', 'S03 README 剪报圈出 Diagnose the test failure and propose a fix / Implement the fix 两行；任务卡贴上车厢。'),
    14: ('报站 Security；引语逐字念，重音 unrecoverable。', 'Security 站亮起；S03 剪报红框圈出 To avoid unrecoverable errors, Codex requires the working directory to be a Git repository.；终端（Illustration）擦出 workingDirectory 一行。'),
    15: ('先问后答，短；只说干净 Git 基线 + 事后审阅已跟踪改动，不承诺回滚。',
        '站台围栏标 Git clean baseline；早晨小炸翻看 tracked changes 清单。'),
    16: ('权限收窄：config → dotted paths → --config；README 例子 audit；configOverrides 是原始 TOML 覆写，:root 设 read、示例 .env 路径设 deny。',
        'S03 剪报圈出 default_permissions: "audit" 与 configOverrides 那行（":root"="read", "/path/to/project/.env"="deny"）；终端（Illustration）显示同款配置。'),
    17: ('Raw overrides 优先级；回扣官方警告；末句对称（配置 vs 提示）。', '警示牌换成实线围栏；旁注 config > prompt。'),
    18: ('示意演示，句首念 Illustration only。', '终端（角标 Illustration）：thread started in project/ → read .env → denied；Security 站打手绘勾。'),
    19: ('呼吸小结，转场到看钱的几站。', '线路图 Security 已亮，后面几站待亮。'),
    20: ('订阅句 S3 原句，语气自然不加戏。', '角落贴小订阅贴纸。'),
    21: ('报站 Meter；引语逐字念（JSONL / stdin/stdout 慢一点）。', 'Meter 站亮起；S03 剪报红框圈出 It spawns the CLI and exchanges JSONL events over stdin/stdout.'),
    22: ('run() 与 runStreamed() 对比，一句一个点。', '终端（Illustration）把 run() 划掉，写 runStreamed()；事件流小卡片一张张掉出来。'),
    23: ('事件名念清：item.completed / turn.completed / event.usage；末句区分：共享额度按 token 计，回合日志只看已完成回合花在哪。',
        'S03 剪报圈出 case "turn.completed": console.log("usage", event.usage)；车厢上装电表，表盘标 completed turns。'),
    24: ('示意演示；最后一句给动作：用量涨、测试仍红就别开下一回合。',
        '终端（Illustration）每回合打印 usage 行；电表指针上升，测试仍红 → 手绘停车牌。'),
    25: ('第一处反例：剩余额度看 Settings → Usage，百分比换不成固定条数；收在两件事分开看：日志记回合、设置页看余额。',
        'Settings → Usage 手绘界面（Illustration）只显示百分比与重置时间；旁注 % ≠ messages left；左侧回合日志、右侧余额两栏；钉 help.openai.com 名牌。'),
    26: ('报站 Gate；先拆开「已完成回合花了多少」和「走没走对」，引语逐字念。',
        'Gate 站亮起；S03 剪报红框圈出 The Codex agent can produce a JSON response that conforms to a specified schema.'),
    27: ('schema 字段念清：summary、status 只许 ok / action_required、不许多余字段；末句限定「请求了结构化输出并返回时」。',
        'S03 剪报圈出 status: enum ["ok", "action_required"] 与 additionalProperties: false；终端（Illustration）outputSchema 一行。'),
    28: ('示意演示：ok 过闸，action_required 由你自己的脚本停车；末句提醒仍要真测试或人工复核。',
        '道岔：绿灯直行 / 红叉侧线（旁注 your script stops）；终端（Illustration）打印 {"status":"ok"}；角落小字 still run real tests。'),
    29: ('报站 Transfer；给一次花钱前检查的机会，不承诺保住座位；末句给做法。',
        'Transfer 站亮起；长车拆成两段，中间画换乘站台。'),
    30: ('先转述 sessions 位置，再逐字念 resumeThread 引语。', 'S03 剪报红框圈出 If you lose the in-memory Thread object, reconstruct it with resumeThread() and keep going.；旁注 ~/.codex/sessions。'),
    31: ('首句念出 In this Illustration（自写脚本在诊断过闸后暂停，不是 SDK 自动停）；再三步：读出存好的 CODEX_THREAD_ID；resumeThread 取回 thread，再单独 run 下一句。',
        '终端（角标 Illustration）：脚本打印 diagnosis passed gate → paused；随后 const savedThreadId = process.env.CODEX_THREAD_ID → codex.resumeThread(savedThreadId) → thread.run("Implement the fix")。'),
    32: ('先问后答；换乘就是检查点；末句落在「值不值这张票」。', '站台长椅上小炸翻看计划卡和 usage 日志。'),
    33: ('回扣主案例：拆开后 verify 前多一个检查点，不保证预留额度。',
        'verify 车厢前画检查站台：测试结果 + Settings → Usage 两张卡，旁注 go on?'),
    34: ('示意演示：同一 thread ID 换乘。', '换乘站台（Illustration）：diagnose 车停靠，build 车带同一 thread ID 出站。'),
    35: ('报站 Freight；env 默认继承 → 显式传 env 完全控制。', 'Freight 站亮起；S03 剪报圈出 By default, the Codex CLI inherits the Node.js process environment.'),
    36: ('CODEX_API_KEY 注入；货运卡是本片示意概念；README 只展示注入，不说明谁付钱、是否动共享额度。',
        '货运卡（角标 Illustration）卡面写 CODEX_API_KEY；终端（Illustration）new Codex({ env: { PATH, CODEX_API_KEY } })；旁注 README: injection only。'),
    37: ('价格三个数逐个念，数字之间换气；只说 Astra：一百万输出 token 光输出就 40 美元，不含输入。',
        '手写价目牌 GPT-6.3 Astra：$8 / $0.40 cached / $40 per 1M tokens，钉 openai.com 名牌；货运账单 1M output tokens (Astra) = $40。'),
    38: ('引 S05 原话，先交代语境（Plus 的 dots 段落），再说明这是对 Plus 的建议，不是为 API key 背书。',
        'S05 剪报红框圈出 Compute-intensive work can reasonably have separate budgets, while Pro can offer greater capacity and concurrency.；旁注 about Plus dots。'),
    39: ('示意演示：货车走自己的轨道；末句强调示意不等于计费保证。',
        '货车（Illustration）带 API key 徽章驶上独立轨道；家庭卡停在 verify 站台；小字 not a billing guarantee。'),
    40: ('B3 对称锚点句，五个动作一拍一个。',
        '五站全亮，站牌依次闪一下。'),
    41: ('泼冷水路标，语气转冷。', '线路图旁画出 Y 形分叉：Skip persistent mode。'),
    42: ('不该开 ①：没有自动检查；先讲机制再讲官方原话；末句「难以确认额外时长有没有进展」，定性风险。',
        '分叉支线 ①：No automatic check，空白测试框；夜里无人看守的列车。'),
    43: ('不该开 ②：小而清楚的任务，medium effort 就够。', '分叉支线 ②：Small, clear task → medium effort 小车。'),
    44: ('不该开 ③：需求模糊；可能浪费额度，语气平实不夸张。',
        '分叉支线 ③：Vague goal，问号云团把列车绕晕。'),
    45: ('货运卡也有代价：只按这里列出的 Astra API 价格；引 S05 订阅者对可预期成本的态度；末句对称。',
        '账单雪片飞出；旁注 predictable > surprise。'),
    46: ('另一面：共享池不全是坏事；事实逐个落地（多数人不会更常等重置、Astra 用量 3 倍——不是整个共享额度、Instant 用完额度还能聊）。',
        '储值卡另一面翻过来：most people: no extra waits / 3x Astra usage / Instant still open；钉 openai.com、help.openai.com 名牌。'),
    47: ('发起者也不是反对共享：转述（无引号）他的条件与认可成本，末句点出他真正担心的。', 'S05 剪报相应段落（只圈 C788 一句作画面参考，不念成引语）。'),
    48: ('诚实分流：轻用户 vs 长会话重度用户。', 'Y 形分叉两边分别写 Short & occasional → shared card fine / Long agent sessions → use the route。'),
    49: ('减法兜底：两个动作，口吻像清单；第三句只说这条日志记的是刚跑完那一回合的用量；末句说明借用 README 的 outputSchema / resumeThread 示例，整条路线是本片示意设计。',
        '手帐便签：① Settings → Usage ② runStreamed + log event.usage，小炸逐条打勾；usage 行旁注 this turn only；底注 route = our Illustration。'),
    50: ('按回车前问两问；末句给动作：加闸、拆段、提前定好检查点。',
        '回车键上方两张问题卡；答 no → 指向 Gate 与 Transfer 站。'),
    51: ('回到储值卡和夜车，整条线跑一遍（Illustration）；末句：长跑之前先定停车点和验证方式，放慢收住。之后交固定 outro。',
        '镜头拉回整张手帐：五站全亮，夜车按站运行，储值卡表盘仍有余量；小炸跳到前景交接固定结束语。'),
}
out = ['# script.en.md｜第 15 期 Codex Persistent Mode Without Draining Your Shared Limit（v3 终版）', '',
       '口播全文与 `runs/ep15-codex-persistent-workflow/voiceover.txt` 逐段一致（段间空一行，第 N 段 = PN）。每段先写中文朗读意图，`text` 块只放要念的英文，画面提示写在块外，只写内容不写位置与颜色。所有终端、设置页与线路图演示都是示意（Illustration）。S01/S02 只做无引号转述、不做剪报（无头浏览器 403），直接引语只取 S03/S05。片尾不写结束语，交固定 outro。', '']
for n, p in enumerate(paras, 1):
    if n in B:
        out += [f'# {B[n]}', '']
    intent, vis = I[n]
    out += [f'## P{n:02d}', '', f'朗读意图：{intent}', '', '```text', p, '```', '', f'画面：{vis}', '']
OUT.write_text('\n'.join(out), encoding='utf8')
print('写入', OUT)
