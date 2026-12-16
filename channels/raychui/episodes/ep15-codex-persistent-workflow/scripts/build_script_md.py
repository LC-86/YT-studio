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
    1: ('第一句直接念出 Codex persistent mode，第二句落 shared usage limits（15 秒内两个标题词都到），第三句点痛：通宵跑完把明天的思考额度刷空。',
        '第 0 帧：米白手帐纸左侧手绘地铁线路图轮廓（5 站未点亮），起点站牌 Codex persistent mode；底部一张储值卡，两个表盘 5h / Weekly。右侧写实 macOS 黑框终端（角标 Illustration）空闲光标。'),
    2: ('官方数字逐个落地：24 小时、78.5% 对 67.3% 一字一顿，两数之间换气；末两句短促对称。',
        '手写记分卡：up to 24 hours / 78.5% vs 67.3% (max effort)，钉来源名牌 openai.com · Introducing GPT-6.3 Astra（S01 无头浏览器 403，不做剪报，改手写 + 名牌）。'),
    3: ('给路线图：念站名时逐个点名，语气像报站。',
        '线路图 5 个站牌依次写出 Security / Meter / Gate / Transfer / Freight，终点站牌 Budget you chose。'),
    4: ('讲故事口吻，比喻开场：全家共用一张储值卡。', '一家人轮流刷同一张卡；夜里一列无人驾驶列车刷卡出站，绕圈。'),
    5: ('早餐时卡空了；最后一问留半拍。', '早上进站闸机红灯；夜车旁边空着的位置画出 meter / brake / own card 三个小图标。'),
    6: ('揭牌：比喻就是现实，帮助中心原话转述（无引号）。', '储值卡上写 ChatGPT + Codex；卡面列 Higher reasoning / Voice / Images / Codex；钉来源名牌 help.openai.com（S02 不做剪报）。'),
    7: ('闸机两道：五小时 + 每周；Instant 是例外，语气放轻。', '闸机两道表盘：5-hour / Weekly，旁注 5h reset ≠ weekly refill；Pro / Business Premium 只有 Weekly；侧门 Instant 不刷卡。'),
    8: ('揭牌持久模式：机制讲清，不夸张。', '夜车车头写 Persistent mode；车窗里小炸反复改方案（每次尝试一格进度）。'),
    9: ('官方安全提示：先说更会绕障碍，再说更可能越过警告；末句保留「多为低严重度」的限定。', '夜车冲过黄色警示牌；旁注 lower-severity（小字）。钉 openai.com 名牌。'),
    10: ('风险合体，三短语递进；末句定调本片要做什么。', '夜车 + 储值卡 + 警示牌三者连线成一个红圈。'),
    11: ('主案例登场：GitHub 上一位 Plus 订阅者的 think, build, verify 三步，逐步念清。', '线路图上画出三节车厢 think / build / verify；贴 S05 GitHub issue 剪报标题区（隐私打码）。'),
    12: ('逐字引语，放慢；随后一句人话解释。', 'S05 剪报红框圈出 If the implementation stage exhausts the shared allowance, the final stage may become unavailable.'),
    13: ('任务来自 README 示例：先诊断再实现；末句开往线路图。', 'S03 README 剪报圈出 Diagnose the test failure and propose a fix / Implement the fix 两行；任务卡贴上车厢。'),
    14: ('报站 Security；引语逐字念，重音 unrecoverable。', 'Security 站亮起；S03 剪报红框圈出 To avoid unrecoverable errors, Codex requires the working directory to be a Git repository.；终端（Illustration）擦出 workingDirectory 一行。'),
    15: ('先问后答，短。', '站台围栏标 Git；早晨小炸翻看变更清单。'),
    16: ('权限收窄：config → dotted paths → --config；README 例子 audit + 拒读 .env。', 'S03 剪报圈出 default_permissions: "audit" 与 configOverrides 那行；终端（Illustration）显示同款配置。'),
    17: ('Raw overrides 优先级；回扣官方警告；末句对称（配置 vs 提示）。', '警示牌换成实线围栏；旁注 config > prompt。'),
    18: ('示意演示，句首念 Illustration only。', '终端（角标 Illustration）：thread started in project/ → read .env → denied；Security 站打手绘勾。'),
    19: ('呼吸小结，转场到看钱的几站。', '线路图 Security 已亮，后面几站待亮。'),
    20: ('订阅句 S3 原句，语气自然不加戏。', '角落贴小订阅贴纸。'),
    21: ('报站 Meter；引语逐字念（JSONL / stdin/stdout 慢一点）。', 'Meter 站亮起；S03 剪报红框圈出 It spawns the CLI and exchanges JSONL events over stdin/stdout.'),
    22: ('run() 与 runStreamed() 对比，一句一个点。', '终端（Illustration）把 run() 划掉，写 runStreamed()；事件流小卡片一张张掉出来。'),
    23: ('事件名念清：item.completed / turn.completed / event.usage；末句把 usage 和 token 计费挂钩。', 'S03 剪报圈出 case "turn.completed": console.log("usage", event.usage)；车厢上装电表。'),
    24: ('示意演示；最后一句给动作。', '终端（Illustration）每回合打印 usage 行；电表指针上升，测试仍红 → 手绘停车牌。'),
    25: ('第一处反例：设置页只给百分比，换不成能跑几趟；末句收在自己的日志。', 'Settings → Usage 手绘界面（Illustration）只显示百分比；旁注 % ≠ messages left；钉 help.openai.com 名牌。'),
    26: ('报站 Gate；先拆开「花了多少」和「走没走对」，引语逐字念。', 'Gate 站亮起；S03 剪报红框圈出 The Codex agent can produce a JSON response that conforms to a specified schema.'),
    27: ('schema 字段念清：summary、status 只许 ok / action_required、不许多余字段。', 'S03 剪报圈出 status: enum ["ok", "action_required"] 与 additionalProperties: false；终端（Illustration）outputSchema 一行。'),
    28: ('示意演示：ok 过闸，action_required 进红叉道岔。', '道岔：绿灯直行 / 红叉侧线；终端（Illustration）打印 {"status":"ok"}。'),
    29: ('报站 Transfer；先问后答；末句给做法。', 'Transfer 站亮起；长车拆成两段，中间画换乘站台。'),
    30: ('先转述 sessions 位置，再逐字念 resumeThread 引语。', 'S03 剪报红框圈出 If you lose the in-memory Thread object, reconstruct it with resumeThread() and keep going.；旁注 ~/.codex/sessions。'),
    31: ('三步动作：诊断停车、存 thread ID、resumeThread 续跑实现。', '终端（Illustration）：export CODEX_THREAD_ID=… → codex.resumeThread(savedThreadId) → run("Implement the fix")。'),
    32: ('先问后答；换乘就是检查点；末句落在「值不值这张票」。', '站台长椅上小炸翻看计划卡和 usage 日志。'),
    33: ('回扣主案例：verify 也被保住。', 'verify 车厢座位亮绿灯，储值卡表盘仍有余量。'),
    34: ('示意演示：同一 thread ID 换乘。', '换乘站台（Illustration）：diagnose 车停靠，build 车带同一 thread ID 出站。'),
    35: ('报站 Freight；env 默认继承 → 显式传 env 完全控制。', 'Freight 站亮起；S03 剪报圈出 By default, the Codex CLI inherits the Node.js process environment.'),
    36: ('CODEX_API_KEY 就是货运卡；末句对比家庭卡。', '货运卡卡面写 CODEX_API_KEY；终端（Illustration）new Codex({ env: { PATH, CODEX_API_KEY } })。'),
    37: ('价格三个数逐个念，数字之间换气；再算一笔心算账：一百万输出 token 就是 40 美元。', '手写价目牌 $8 / $0.40 cached / $40 per 1M tokens，钉 openai.com 名牌；货运账单 1M output tokens = $40。'),
    38: ('引 S05 原话，语气认同。', 'S05 剪报红框圈出 Compute-intensive work can reasonably have separate budgets, while Pro can offer greater capacity and concurrency.'),
    39: ('示意演示：货车走自己的轨道。', '货车（Illustration）带 API key 徽章驶上独立轨道；家庭卡停在 verify 站台。'),
    40: ('B3 对称锚点句，五个动作一拍一个。', '五站全亮，站牌依次闪一下。'),
    41: ('泼冷水路标，语气转冷。', '线路图旁画出 Y 形分叉：Skip persistent mode。'),
    42: ('不该开 ①：没有自动检查；先讲机制再讲官方原话；末句定性风险。', '分叉支线 ①：No automatic check，空白测试框；夜里无人看守的列车。'),
    43: ('不该开 ②：小而清楚的任务，medium effort 就够。', '分叉支线 ②：Small, clear task → medium effort 小车。'),
    44: ('不该开 ③：需求模糊；末句冷幽默。', '分叉支线 ③：Vague goal，问号云团把列车绕晕。'),
    45: ('货运卡也有代价：引 S05 订阅者对可预期成本的态度；末句对称。', '账单雪片飞出；旁注 predictable > surprise。'),
    46: ('另一面：共享池不全是坏事；三个事实逐个落地（多数人不会更常等重置、3 倍额度、Instant 用完额度还能聊）。', '储值卡另一面翻过来：most people: no extra waits / 3x usage / Instant still open；钉 openai.com、help.openai.com 名牌。'),
    47: ('发起者也不是反对共享：转述（无引号）他的条件与认可成本，末句点出他真正担心的。', 'S05 剪报相应段落（只圈 C788 一句作画面参考，不念成引语）。'),
    48: ('诚实分流：轻用户 vs 长会话重度用户。', 'Y 形分叉两边分别写 Short & occasional → shared card fine / Long agent sessions → use the route。'),
    49: ('减法兜底：两个动作，口吻像清单。', '手帐便签：① Settings → Usage ② runStreamed + log event.usage，小炸逐条打勾。'),
    50: ('按回车前问两问；末句给动作。', '回车键上方两张问题卡；答 no → 指向 Gate 与 Transfer 站。'),
    51: ('回到储值卡和夜车，整条线跑一遍；末三句放慢，最后一句收住。之后交固定 outro。', '镜头拉回整张手帐：五站全亮，夜车按站运行，储值卡表盘仍有余量；小炸跳到前景交接固定结束语。'),
}
out = ['# script.en.md｜第 15 期 Codex Persistent Mode Without Draining Your Shared Limit（v1 定稿）', '',
       '口播全文与 `runs/ep15-codex-persistent-workflow/voiceover.txt` 逐段一致（段间空一行，第 N 段 = PN）。每段先写中文朗读意图，`text` 块只放要念的英文，画面提示写在块外，只写内容不写位置与颜色。所有终端、设置页与线路图演示都是示意（Illustration）。S01/S02 只做无引号转述、不做剪报（无头浏览器 403），直接引语只取 S03/S05。片尾不写结束语，交固定 outro。', '']
for n, p in enumerate(paras, 1):
    if n in B:
        out += [f'# {B[n]}', '']
    intent, vis = I[n]
    out += [f'## P{n:02d}', '', f'朗读意图：{intent}', '', '```text', p, '```', '', f'画面：{vis}', '']
OUT.write_text('\n'.join(out), encoding='utf8')
print('写入', OUT)
