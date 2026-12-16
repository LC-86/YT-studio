"""第 15 期 claim_map 生成（v2：按 v1 独立审稿返修）：按「段.句」显式登记每一句（studio_b.claim_map.v1）。

    /Volumes/MySSD/10-Projects/apps/studio-b/.venv/bin/python build_claim_map.py [voiceover.txt] [claim_map.json]

规则（writing.yaml five_locks + writer.md §5）：
- 每句至少一行；数字逐个 number 行（written_value 在 claim.numbers[] 与 quote_text 都逐字存在）；
- 引语只取 S03/S05（双通源），整句逐字；S01/S02 只做无引号转述；S04 不引用；
- 判断句一律 judgment，counterexample_ref=0；示意句 illustration，source/claim 为 null，attribution_spoken 含 Illustration。
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, '/Volumes/MySSD/10-Projects/apps/studio-b')
from src.factcheck import BOUNDARY  # noqa: E402

RUN = Path('/Volumes/MySSD/80-Runtime/studio-b/runs/ep15-codex-persistent-workflow')
VO = Path(sys.argv[1]) if len(sys.argv) > 1 else RUN / 'voiceover.txt'
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else RUN / 'claim_map.json'

F, N, Q, J, I, X = 'fact', 'number', 'quote', 'judgment', 'illustration', 'non_factual'
ILL = 'Illustration only'
# (段.句, 口播片段, kind, source_id, claim_id, written_value, attribution_spoken)
SPEC = [
    ('P02.1', "Here's the official picture.", X, None, None, None, None),
    ('P02.2', 'GPT-6.3', N, 'S01', 'S01-C0196', '-6.3', None),
    ('P02.2', 'twenty-four', N, 'S01', 'C177', '24', None),
    ('P02.2', "In OpenAI's own evaluation", F, 'S01', 'C176', None, "In OpenAI's own evaluation"),
    ('P02.2', 'in persistent mode was given up to twenty-four hours per problem', F, 'S01', 'C177', None, None),
    ('P02.3', '78.5%', N, 'S01', 'C177', '78.5%', None),
    ('P02.3', '67.3%', N, 'S01', 'C177', '67.3%', None),
    ('P02.3', 'difficult math research problems', F, 'S01', 'C177', None, None),
    ('P02.3', 'at max effort', F, 'S01', 'C177', None, None),
    ('P02.4', 'That extra time is real.', J, 'S01', 'C176', None, None),
    ('P02.5', 'So is the bill it can run up.', J, 'S02', 'C203', None, None),
    ('P04.1', 'Picture a family that shares a single prepaid transit card.', X, None, None, None, None),
    ('P04.2', 'Everyone taps the same card', X, None, None, None, None),
    ('P04.3', 'lets it loop until morning', X, None, None, None, None),
    ('P05.1', 'By breakfast, the card is empty.', X, None, None, None, None),
    ('P05.2', "can't get through the turnstile", X, None, None, None, None),
    ('P05.3', "Wouldn't it be nice if the night train had a meter, a brake, and a card of its own?", X, None, None, None, None),
    ('P08.1', 'Now the night train.', X, None, None, None, None),
    ('P08.2', 'persistent mode gives Astra more time on a single request than it would typically spend, even at max effort', F, 'S01', 'C172', None, 'OpenAI says'),
    ('P08.3', 'It can work independently for hours, questioning its assumptions and using what it learns from each attempt to improve the next.', F, 'S01', 'C173', None, None),
    ('P09.1', "There's a catch.", J, 'S01', 'C187', None, None),
    ('P09.2', 'GPT-6.3', N, 'S01', 'C185', '-6.3', None),
    ('P09.2', 'trained GPT-6.3 Astra to be better at working through obstacles', J, 'S01', 'C185', None, 'OpenAI says'),
    ('P09.3', 'more likely to continue past warnings, or take actions beyond what the user had asked it to do', F, 'S01', 'C187', None, None),
    ('P09.4', 'mostly lower-severity behaviors', F, 'S01', 'C188', None, 'OpenAI notes'),
    ('P10.1', 'Picture the full risk.', J, 'S01', 'C187', None, None),
    ('P10.2', 'A model that pushes through obstacles', F, 'S01', 'C185', None, None),
    ('P10.2', 'running for hours', F, 'S01', 'C173', None, None),
    ('P10.2', 'paid for from the card your whole day depends on', J, 'S05', 'C787', None, None),
    ('P10.3', "That's the trip we need to engineer.", X, None, None, None, None),
    ('P11.1', "Here's the run we'll follow.", X, None, None, None, None),
    ('P11.2', 'On the Codex GitHub repo, a Plus subscriber', F, 'S05', 'C830', None, 'On the Codex GitHub repo, a Plus subscriber'),
    ('P11.2', 'think, build, verify', F, 'S05', 'C789', None, None),
    ('P11.3', 'Plan with advanced reasoning.', F, 'S05', 'C784', None, None),
    ('P11.4', 'Run a sustained implementation and testing session.', F, 'S05', 'C785', None, None),
    ('P11.5', 'return to advanced reasoning to assess the results and decide what to do next', F, 'S05', 'C786', None, None),
    ('P12.1', 'If the implementation stage exhausts the shared allowance, the final stage may become unavailable.', Q, 'S05', 'C787', None, 'Their warning'),
    ('P12.2', 'the build leg can eat the verify leg', J, 'S05', 'C787', None, None),
    ('P13.1', 'Our task comes from the Codex SDK README.', F, 'S03', 'C505', None, None),
    ('P13.2', 'diagnose the test failure and propose a fix', F, 'S03', 'C516', None, None),
    ('P13.3', 'implement the fix', F, 'S03', 'C520', None, None),
    ('P13.3', 'on the same thread', F, 'S03', 'C519', None, None),
    ('P13.4', 'Think, build, verify, on a failing test.', X, None, None, None, None),
    ('P13.5', "Let's put that trip on the subway line.", X, None, None, None, None),
    ('P14.1', 'Stop: Security.', X, None, None, None, None),
    ('P14.2', 'decide what the train may touch', J, 'S01', 'C187', None, None),
    ('P14.3', 'To avoid unrecoverable errors, Codex requires the working directory to be a Git repository.', Q, 'S03', 'C568', None, 'The README puts it plainly:'),
    ('P14.4', 'workingDirectory', F, 'S03', 'S03-C0191', None, None),
    ('P14.4', 'skipGitRepoCheck option', F, 'S03', 'C569', None, None),
    ('P14.4', 'you leave the skipGitRepoCheck option off', J, 'S03', 'C568', None, None),
    ('P17.1', 'Raw overrides are applied after the structured config, and they take precedence.', F, 'S03', 'S03-C0218', None, None),
    ('P17.2', 'continuing past warnings', F, 'S01', 'C187', None, None),
    ('P17.3', 'a boundary in the configuration, not a polite request in the prompt', J, 'S03', 'S03-C0218', None, None),
    ('P18.1', ILL, I, None, None, None, ILL),
    ('P18.2', 'Security gets its check mark.', X, None, None, None, None),
    ('P19.1', "So far we've built a fenced yard.", X, None, None, None, None),
    ('P19.2', 'Now for the stops that watch the fare.', X, None, None, None, None),
    ('P20.1', "That's the setup, and the good part is next.", X, None, None, None, None),
    ('P20.2', 'If you like breakdowns like this, subscribe.', X, None, None, None, None),
    ('P21.1', 'Stop: Meter.', X, None, None, None, None),
    ('P21.2', 'A driverless train with no meter is exactly how a shared card gets emptied in the dark.', J, 'S05', 'C787', None, None),
    ('P21.3', 'It spawns the CLI and exchanges JSONL events over stdin/stdout.', Q, 'S03', 'C508', None, 'The README explains what sits under the SDK:'),
    ('P21.4', 'Those events are your meter.', J, 'S03', 'C531', None, None),
    ('P22.1', 'The plain run() call buffers events until the turn finishes.', F, 'S03', 'C522', None, None),
    ('P22.2', 'use runStreamed() instead', F, 'S03', 'C523', None, None),
    ('P22.2', 'For a night train', J, 'S03', 'C523', None, None),
    ('P22.3', 'an async generator of structured events', F, 'S03', 'C523', None, None),
    ('P22.3', 'tool calls, streaming responses, and file change notifications', F, 'S03', 'C523', None, None),
    ('P30.1', 'threads are persisted in the .codex sessions folder in your home directory', F, 'S03', 'C561', None, 'The README says'),
    ('P30.2', 'If you lose the in-memory Thread object, reconstruct it with resumeThread() and keep going.', Q, 'S03', 'C562', None, 'it spells out the recovery:'),
    ('P32.1', 'Why stop on purpose?', X, None, None, None, None),
    ('P32.2', 'The platform is a checkpoint.', J, 'S03', 'C562', None, None),
    ('P32.3', 'You read the plan and the usage log before you commit to the expensive leg.', J, 'S05', 'C787', None, None),
    ('P32.4', "The build only starts when you decide it's worth the fare.", J, 'S03', 'C565', None, None),
    ('P34.1', ILL, I, None, None, None, ILL),
    ('P35.1', 'Stop: Freight.', X, None, None, None, None),
    ('P35.2', 'Some jobs are just heavy.', J, 'S05', 'C820', None, None),
    ('P35.3', 'by default, the Codex CLI inherits the Node.js process environment', F, 'S03', 'S03-C0194', None, 'The README says'),
    ('P35.4', 'Pass the env option when you create the Codex client', F, 'S03', 'S03-C0195', None, None),
    ('P35.4', 'you fully control which variables the CLI receives', F, 'S03', 'S03-C0196', None, None),
    ('P41.1', 'Quick reality check.', X, None, None, None, None),
    ('P41.2', "This doesn't work everywhere.", J, 'S01', 'C58', None, None),
    ('P41.3', "There are cases where I'd skip persistent mode entirely.", J, 'S01', 'C58', None, None),
    ('P43.1', 'Skip it for small, clear tasks.', J, 'S01', 'C58', None, None),
    ('P43.2', 'medium effort is the setting people more commonly use for day-to-day work', F, 'S01', 'C58', None, 'OpenAI says'),
    ('P43.2', 'the highest scores and the lowest cost per task across key benchmarks', F, 'S01', 'C58', None, None),
    ('P43.3', "A quick fix doesn't need a train that runs for hours.", J, 'S01', 'C58', None, None),
    ('P47.1', "Even the subscriber who raised the alarm wasn't against sharing.", J, 'S05', 'C765', None, None),
    ('P47.2', 'would welcome a shared allowance if it preserves or improves the practical capacity available today', F, 'S05', 'C765', None, 'They wrote'),
    ('P47.3', 'advanced inference and long-running agents have real costs', F, 'S05', 'C808', None, 'They also recognized'),
    ('P47.4', "Instant chat is useful, but it isn't an equivalent substitute for advanced reasoning on complex decisions", F, 'S05', 'C788', None, 'Their point was narrower'),
    ('P48.1', 'So the honest split looks like this.', X, None, None, None, None),
    ('P48.2', 'the shared card is probably fine as it is', J, 'S02', 'C215', None, None),
    ('P48.3', "that's when the route matters", J, 'S05', 'C787', None, None),
    # ── v2 返修（按 v1/critic_report）：改写段整段重登记 + 15 处宽口径判断补登 ──
    ('P02.3', 'up from 67.3% at max effort', J, 'S01', 'C177', None, None),
    ('P08.2', 'more time on a single request than it would typically spend, even at max effort', J, 'S01', 'C172', None, None),
    ('P09.3', 'more likely to continue past warnings', J, 'S01', 'C187', None, None),
    ('P09.4', 'mostly lower-severity behaviors', J, 'S01', 'C188', None, None),
    ('P12.1', 'If the implementation stage exhausts the shared allowance, the final stage may become unavailable.', J, 'S05', 'C787', None, None),
    ('P22.3', 'so you see tool calls, streaming responses, and file change notifications as they happen', J, 'S03', 'C523', None, None),
    ('P47.4', "it isn't an equivalent substitute for advanced reasoning on complex decisions", J, 'S05', 'C788', None, None),
    ('P01.1', 'Codex persistent mode', F, 'S01', 'C171', None, None),
    ('P01.1', 'run for hours, sometimes for more than a day', F, 'S01', 'C173', None, None),
    ('P01.2', 'on Plus, Pro, and Business plans', F, 'S02', 'C200', None, None),
    ('P01.2', 'your Codex work and your ChatGPT activity now draw from the same shared usage limits', F, 'S02', 'C210', None, None),
    ('P01.3', 'an overnight run can drain the allowance', J, 'S05', 'C787', None, None),
    ('P03.1', 'as an Illustration', I, None, None, None, 'as an Illustration'),
    ('P03.2', 'part of that Illustration', I, None, None, None, 'part of that Illustration'),
    ('P03.3', 'The stops are Security, Meter, Gate, Transfer, and Freight.', X, None, None, None, None),
    ('P03.4', 'You switch persistent mode on in your Codex settings.', F, 'S01', 'S01-C0201', None, None),
    ('P03.5', 'checkpoints we designed around it', J, 'S03', 'C531', None, None),
    ('P03.5', 'options from the official Codex TypeScript SDK', F, 'S03', 'C507', None, None),
    ('P03.6', "They won't stop a run at a budget for you", J, 'S03', 'C531', None, None),
    ('P06.1', 'That card is real now.', J, 'S02', 'C200', None, None),
    ('P06.2', "OpenAI's help center says", F, 'S02', 'C200', None, "OpenAI's help center says"),
    ('P06.2', 'Plus, Pro, and Business plans share a usage allowance across ChatGPT and Codex', F, 'S02', 'C200', None, None),
    ('P06.3', 'Your usage is counted in tokens.', F, 'S02', 'C202', None, None),
    ('P06.4', 'Higher reasoning, advanced models, Voice, and image generation all draw from it.', F, 'S02', 'C211', None, None),
    ('P07.1', 'There are turnstiles, too.', X, None, None, None, None),
    ('P07.2', 'five', N, 'S02', 'C231', 'five', None),
    ('P07.2', 'Plus and Business Standard need usage left in both the five-hour period and the weekly period', F, 'S02', 'C231', None, None),
    ('P07.3', 'five', N, 'S02', 'C232', 'five', None),
    ('P07.3', "the five-hour reset doesn't refill the weekly allowance", F, 'S02', 'C232', None, None),
    ('P07.4', 'Pro', F, 'S02', 'C218', None, None),
    ('P07.4', 'Business Premium have a weekly limit only', F, 'S02', 'C233', None, None),
    ('P07.5', 'Text chats on Instant are the exception.', F, 'S02', 'C207', None, None),
    ('P07.6', "They're unlimited, subject to abuse safeguards, and don't count toward your allowance.", F, 'S02', 'C207', None, None),
    ('P15.1', 'Why does that matter overnight?', X, None, None, None, None),
    ('P15.2', 'If you start from a clean Git baseline, you can review the tracked changes afterward.', J, 'S03', 'C568', None, None),
    ('P16.1', 'Next, narrow the permissions.', J, 'S01', 'C187', None, None),
    ('P16.2', 'The SDK takes a config option', F, 'S03', 'S03-C0205', None, None),
    ('P16.2', 'flattens it into dotted paths', F, 'S03', 'S03-C0206', None, None),
    ('P16.2', 'as a repeated --config flag', F, 'S03', 'S03-C0207', None, None),
    ('P16.3', 'sets default_permissions to audit', F, 'S03', 'S03-C0216', None, None),
    ('P16.4', 'a raw TOML override through configOverrides', F, 'S03', 'S03-C0212', None, None),
    ('P16.4', "sets :root to read, and sets the example path to the project's .env file to deny", F, 'S03', 'S03-C0217', None, None),
    ('P23.1', 'item.completed', F, 'S03', 'C527', None, None),
    ('P23.1', 'each finished item', F, 'S03', 'C528', None, None),
    ('P23.1', 'turn.completed', F, 'S03', 'C530', None, None),
    ('P23.1', 'event.usage', F, 'S03', 'C531', None, None),
    ('P23.2', 'Your shared allowance is counted in tokens', F, 'S02', 'C202', None, None),
    ('P23.2', 'a usage log for each completed turn shows where those turns went', J, 'S03', 'C531', None, None),
    ('P24.1', ILL, I, None, None, None, ILL),
    ('P24.2', "If it keeps climbing while the test still fails, don't start another turn.", J, 'S03', 'C531', None, None),
    ('P25.1', "Here's where it gets stuck in practice, though.", X, None, None, None, None),
    ('P25.2', 'open Settings, then Usage, to see your remaining allowance and reset time', F, 'S02', 'C217', None, 'OpenAI tells you'),
    ('P25.3', "the percentage left doesn't translate to a fixed number of messages or reports", F, 'S02', 'C219', None, 'the help center also says'),
    ('P25.3', "doesn't translate to a fixed number", J, 'S02', 'C219', None, None),
    ('P25.4', 'So log each completed turn.', J, 'S03', 'C531', None, None),
    ('P25.5', 'Check Settings, then Usage, for what you have left.', F, 'S02', 'C217', None, None),
    ('P26.1', 'Stop: Gate.', X, None, None, None, None),
    ('P26.2', 'Your log tells you what finished turns spent.', J, 'S03', 'C531', None, None),
    ('P26.3', "It doesn't tell you whether the train is on the right track.", J, 'S03', 'C534', None, None),
    ('P26.4', 'The Codex agent can produce a JSON response that conforms to a specified schema.', Q, 'S03', 'C534', None, 'the README offers structured output:'),
    ('P26.5', 'the schema can be provided for each turn, as a plain JSON object', F, 'S03', 'C535', None, None),
    ('P27.1', 'a summary string', F, 'S03', 'C539', None, None),
    ('P27.1', 'a status field that can only be ok or action_required', F, 'S03', 'C540', None, None),
    ('P27.2', "Extra properties aren't allowed.", F, 'S03', 'C542', None, None),
    ('P27.3', 'You pass it as outputSchema on the run call.', F, 'S03', 'C544', None, None),
    ('P27.4', 'When you ask for structured output and the turn returns it, your script gets a status it can read', J, 'S03', 'C534', None, None),
    ('P28.1', ILL, I, None, None, None, ILL),
    ('P28.2', 'In the same Illustration', I, None, None, None, 'In the same Illustration'),
    ('P28.2', 'because your own script checks the status and stops', J, 'S03', 'C540', None, None),
    ('P28.3', "A valid status still isn't proof the plan is right, so you still need real tests or your own review.", J, 'S03', 'C534', None, None),
    ('P29.1', 'Stop: Transfer.', X, None, None, None, None),
    ('P29.2', 'This stop gives you a chance to check before you spend more.', J, 'S03', 'C562', None, None),
    ('P29.3', 'Remember think, build, verify?', F, 'S05', 'C789', None, None),
    ('P29.4', 'The danger is running all of it as a single endless trip.', J, 'S05', 'C787', None, None),
    ('P29.5', 'Instead, you split it at a transfer station.', J, 'S03', 'C562', None, None),
    ('P31.1', 'So the diagnose turn runs, passes the gate, and stops.', J, 'S03', 'C535', None, None),
    ('P31.2', 'reads a saved ID from CODEX_THREAD_ID', F, 'S03', 'C563', None, None),
    ('P31.3', 'codex.resumeThread() with that ID to get the thread back', F, 'S03', 'C564', None, None),
    ('P31.4', 'Then you call run on it with the next prompt: implement the fix.', F, 'S03', 'C565', None, None),
    ('P33.1', 'Splitting helps the verify leg, too.', J, 'S05', 'C787', None, None),
    ('P33.2', 'check the tests and Settings, then Usage, and decide whether to go on', J, 'S02', 'C217', None, None),
    ('P33.3', "It doesn't reserve allowance for verify, but it gives you a place to stop.", J, 'S05', 'C787', None, None),
    ('P36.1', 'The SDK still injects its required variables on top of the environment you provide, such as CODEX_API_KEY.', F, 'S03', 'S03-C0200', None, None),
    ('P36.2', 'In our Illustration', I, None, None, None, 'In our Illustration'),
    ('P36.2', 'that key is a separate freight card', J, 'S03', 'S03-C0200', None, None),
    ('P36.3', 'But the README only shows how the key gets passed in.', J, 'S03', 'S03-C0200', None, None),
    ('P36.4', "It doesn't say which account pays, or whether your shared allowance is touched.", J, 'S03', 'S03-C0200', None, None),
    ('P37.1', 'What would freight cost at API prices?', X, None, None, None, None),
    ('P37.2', 'GPT-6.3', N, 'S01', 'S01-C0196', '-6.3', None),
    ('P37.2', '$8', N, 'S01', 'S01-C0197', '$8', None),
    ('P37.2', 'per million input tokens', N, 'S01', 'S01-C0197', 'million', None),
    ('P37.2', '$0.40', N, 'S01', 'S01-C0197', '$0.40', None),
    ('P37.2', '$40', N, 'S01', 'S01-C0197', '$40', None),
    ('P37.2', 'per million output tokens', N, 'S01', 'S01-C0197', 'million', None),
    ('P37.2', 'In the API, OpenAI prices', F, 'S01', 'S01-C0197', None, 'In the API, OpenAI prices'),
    ('P37.3', 'a million output tokens', N, 'S01', 'S01-C0197', 'million', None),
    ('P37.3', '$40', N, 'S01', 'S01-C0197', '$40', None),
    ('P37.3', 'alone is $40, before any input', J, 'S01', 'S01-C0197', None, None),
    ('P38.1', 'Compute-intensive work can reasonably have separate budgets, while Pro can offer greater capacity and concurrency.', Q, 'S05', 'C820', None, 'On GitHub, in a section about dots on Plus, the subscriber suggested separate budgets for heavy work:'),
    ('P38.1', 'in a section about dots on Plus', F, 'S05', 'C817', None, None),
    ('P38.1', 'suggested separate budgets for heavy work', J, 'S05', 'C820', None, None),
    ('P38.2', "That's a suggestion about Plus, not an endorsement of API keys.", J, 'S05', 'C820', None, None),
    ('P39.1', ILL, I, None, None, None, ILL),
    ('P39.2', 'The map shows the idea, not a billing guarantee.', J, 'S03', 'S03-C0200', None, None),
    ('P40.1', 'Fence it, meter it, gate it, split it, and know who pays for freight.', J, 'S03', 'S03-C0200', None, None),
    ('P42.1', "Skip it when there's no automatic check.", J, 'S01', 'C173', None, None),
    ('P42.2', 'Persistent mode improves by using what it learns from each attempt.', F, 'S01', 'C173', None, None),
    ('P42.2', 'improves by using what it learns', J, 'S01', 'C173', None, None),
    ('P42.3', "it's hard to confirm the extra hours are making progress", J, 'S01', 'C173', None, None),
    ('P42.4', "when a test won't run, Astra is more likely to investigate and resolve the issue on its own", F, 'S01', 'C72', None, 'OpenAI also says'),
    ('P42.4', 'more likely to investigate and resolve the issue on its own', J, 'S01', 'C72', None, None),
    ('P42.5', 'that initiative is a risk', J, 'S01', 'C187', None, None),
    ('P44.1', 'Skip it when the request is vague.', J, 'S02', 'C203', None, None),
    ('P44.2', 'more advanced models and more complex tasks generally use more of your allowance', F, 'S02', 'C203', None, 'According to the help center'),
    ('P44.2', 'generally use more of your allowance', J, 'S02', 'C203', None, None),
    ('P44.3', 'A vague goal plus a long run can waste allowance before you find out what you meant.', J, 'S02', 'C203', None, None),
    ('P44.4', 'Write down where it should stop first.', J, 'S02', 'C203', None, None),
    ('P45.1', 'the freight card has a cost of its own', J, 'S01', 'S01-C0197', None, None),
    ('P45.2', 'At the Astra API prices listed here, usage is paid per token.', F, 'S01', 'S01-C0197', None, None),
    ('P45.3', 'predictable subscription costs matter to individual creators', F, 'S05', 'C813', None, 'The same subscriber said'),
    ('P45.3', 'a fixed add-on would be preferable to unpredictable credit purchases', F, 'S05', 'C814', None, None),
    ('P45.3', 'would be preferable to unpredictable credit purchases', J, 'S05', 'C814', None, None),
    ('P45.4', 'A surprise API bill is not a fix for a surprise empty card.', J, 'S05', 'C814', None, None),
    ('P46.1', "the shared card isn't all bad news", J, 'S02', 'C215', None, None),
    ('P46.2', "the vast majority of people won't need to wait for a reset more often than before", F, 'S02', 'C215', None, 'OpenAI says it expects'),
    ('P46.2', 'more often than before', J, 'S02', 'C215', None, None),
    ('P46.3', 'GPT-6.3', N, 'S01', 'C60', '-6.3', None),
    ('P46.3', 'three times', N, 'S01', 'C60', '3x', None),
    ('P46.3', 'GPT-6.2', N, 'S01', 'C60', '-6.2', None),
    ('P46.3', 'for Plus, Pro, and Business users', F, 'S01', 'C60', None, None),
    ('P46.3', 'increasing GPT-6.3 Astra usage', J, 'S01', 'C60', None, None),
    ('P46.4', "That's Astra usage, not the whole shared allowance.", J, 'S01', 'C60', None, None),
    ('P46.5', 'you can keep chatting on Instant even after you reach your limit', F, 'S02', 'C213', None, None),
    ('P49.1', 'If you only remember a single thing', X, None, None, None, None),
    ('P49.2', 'Open Settings, then Usage', F, 'S02', 'C217', None, None),
    ('P49.2', 'along with the reset time', F, 'S02', 'C217', None, None),
    ('P49.2', 'each window', F, 'S02', 'C231', None, None),
    ('P49.3', "the README's diagnose prompt with runStreamed()", F, 'S03', 'C524', None, None),
    ('P49.3', 'log event.usage when the turn completes', F, 'S03', 'C531', None, None),
    ('P49.4', 'That reading tells you more about your own night train than any average.', J, 'S05', 'C790', None, None),
    ('P49.5', 'The gate and the transfer come next.', X, None, None, None, None),
    ('P49.6', "borrow the README's outputSchema and resumeThread examples", F, 'S03', 'C544', None, None),
    ('P49.6', "resumeThread", F, 'S03', 'C562', None, None),
    ('P49.6', "inside a route that is this video's own design", J, 'S03', 'C506', None, None),
    ('P50.1', 'ask yourself this', X, None, None, None, None),
    ('P50.2', 'Is there a check that can tell a good attempt from a bad attempt?', X, None, None, None, None),
    ('P50.3', 'could you still verify tomorrow?', X, None, None, None, None),
    ('P50.4', "If either answer is no, don't switch on persistent mode yet.", J, 'S01', 'S01-C0201', None, None),
    ('P50.5', "Add the gate, split the trip, and decide in advance where you'll check.", J, 'S03', 'C562', None, None),
    ('P51.1', 'Back to the family card', X, None, None, None, None),
    ('P51.2', 'The night train can still run all night.', J, 'S01', 'C173', None, None),
    ('P51.3', 'In our Illustration', I, None, None, None, 'In our Illustration'),
    ('P51.3', 'asks who pays for heavy freight', J, 'S03', 'S03-C0200', None, None),
    ('P51.4', 'you can read back the logged turns', J, 'S03', 'C531', None, None),
    ('P51.4', 'check Settings, then Usage, for what', F, 'S02', 'C217', None, None),
    ('P51.5', 'Between legs, you get a chance to stop and check before verify.', J, 'S05', 'C787', None, None),
    ('P51.6', 'decide where it stops, and how you', J, 'S05', 'C787', None, None),
]


def sentences(text):
    out = {}
    for p, para in enumerate(re.split(r'\n\s*\n', text.strip()), 1):
        for i, s in enumerate(BOUNDARY.sub(r'\1\n', para.replace('\n', ' ')).splitlines(), 1):
            out[f'P{p:02}.{i}'] = s
    return out


def main():
    sents = sentences(VO.read_text(encoding='utf8'))
    rows, errors = [], []
    for key, excerpt, kind, sid, cid, written, attr in SPEC:
        s = sents.get(key)
        if s is None or excerpt not in s:
            errors.append(f'{key}: 片段不在句中：{excerpt!r}')
            continue
        if attr and kind != I and attr not in s:
            errors.append(f'{key}: 归属不在句中：{attr!r}')
        para, idx = key.split('.')
        rows.append(dict(para=para, sentence_index=int(idx), text_excerpt=excerpt, kind=kind, source_id=sid,
                         claim_id=cid, **({'written_value': written} if kind == N else {}),
                         counterexample_ref=0 if kind == J else None, attribution_spoken=attr))
    missing = sorted(set(sents) - {k for k, *_ in SPEC})
    if missing:
        errors.append(f'漏句：{missing}')
    if any(r['kind'] == Q and r['source_id'] not in ('S03', 'S05') for r in rows):
        errors.append('引语出现在非双通源')
    if any(r['source_id'] == 'S04' for r in rows):
        errors.append('出现 S04')
    if errors:
        sys.exit('\n'.join(errors))
    OUT.write_text(json.dumps(dict(schema='studio_b.claim_map.v1', episode_slug='ep15-codex-persistent-workflow',
                                   rows=rows), ensure_ascii=False, indent=1) + '\n', encoding='utf8')
    from collections import Counter
    print(len(sents), '句', len(rows), '行', dict(Counter(r['kind'] for r in rows)))


if __name__ == '__main__':
    main()
