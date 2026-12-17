# Ep16 English Script v2 (`ep16-gpt-6-3-post-training`)

- **Title**: `Why Is GPT-6.3 Astra So Good at 3D and Code? One Theory`
- **Category**: `principle` | **Paragraphs**: 50 | **Words**: 1917
- **Source of truth**: `/Volumes/MySSD/80-Runtime/studio-b/runs/ep16-gpt-6-3-post-training/voiceover.txt`

## P01
**朗读意图**：B1 钩子画面：前 15 秒先演考卷滑进机器、红叉弹回、修正变绿

```text
A practice sheet slides into an auto-grading machine. Red X. It pops back out. The student fixes the mistake, tries again, and this time the light turns green.
```

*画面提示*：第 0 帧：考卷与小炸落纸，考卷滑进阅卷机弹出红叉、修正后亮绿灯（画面角标 Illustration）。

## P02
**朗读意图**：B1 主题问句与推测定调：亮出 GPT-6.3 Astra 问句并明说 OpenAI 未确认（第 1/3 次）

```text
Why is GPT-6.3 Astra so good at 3D and code? There's a simple theory linking both tasks to that kind of auto-grading loop. OpenAI hasn't said this is why, so treat it as a theory, not a confirmed recipe.
```

*画面提示*：手写标题问句 + 黄色推测签：Theory, not a confirmed recipe。

## P03
**朗读意图**：B1 短路线图：两句短话交代讲机制、用法与失效处

```text
Can a machine grade the answer? Let's see how that works, how to try it on your own agent, and where it fails.
```

*画面提示*：三张简短便签落纸：How it works / How to try it / Where it fails。

## P04
**朗读意图**：B2 阅卷机三问（无序数，明说防作弊是本片加的护栏）

```text
Picture our auto-grading machine with clear questions: does it run, does it match the target, and did it cheat? Keep in mind that the cheat check is an extra guardrail we're adding here, not a built-in part of every training setup.
```

*画面提示*：阅卷机逐件亮出三道问题标签：does it run / does it match / did it cheat（额外护栏）。

## P05
**朗读意图**：B2 贯穿主案例登场：CodingDINO 看图写代码渲染对比再改

```text
To keep this grounded, follow a running example from an open-source project called CodingDINO: a model looks at an image, writes code to draw that scene, renders it, compares the render to the target, and edits the code again.
```

*画面提示*：一张目标图卡片进入 CodingDINO 循环。

## P06
**朗读意图**：B2 机制对齐：区分运行诊断与训练期视觉打分

```text
Did the code run? Does the picture match? In CodingDINO's setup, a harness runs the code and returns a rendered image on success or diagnostics on failure. During training, a visual score grades how close the render is to the target.
```

*画面提示*：考卷通过运行器返回渲染图或诊断信息，训练期叠加视觉打分。

## P07
**朗读意图**：B2 揭牌术语 + 区分训练更新模型 vs 重跑只测表现

```text
In CodingDINO's experiments, that loop is used for agentic reinforcement learning, a kind of post-training that updates the model's weights from checkable outcomes. Notice a big difference we'll come back to: training updates the model itself, while rerunning checks later only scores performance and won't teach the model on its own.
```

*画面提示*：对比双卡：Training updates weights vs Rerunning checks scores performance。

## P08
**朗读意图**：B2 CodingDINO 初稿改善与核心假说收束

```text
CodingDINO's authors report that training in the loop improves the model's initial draft and cuts down the renders needed later. That's the core idea behind the theory: when a machine can grade the output, a model can practice inside a feedback loop.
```

*画面提示*：标出核心口诀与项目方报告。

## P09
**朗读意图**：B3a 推测边界（第 2/3 次）+ 其他可能解释

```text
Still, OpenAI hasn't said this is why GPT-6.3 Astra works the way it does. Other explanations are possible, like different training data, stronger multi-step tool use, or more thinking time at inference. The public materials here can't tell those causes apart.
```

*画面提示*：红线划出边界，旁列其他可能解释（均无公开区分依据）。

## P10
**朗读意图**：B3a 证据过渡追问

```text
So what do the public clues show, and where do they stop?
```

*画面提示*：放大镜移至证据台账。

## P11
**朗读意图**：B3a 旁证一（S01 马自达）：OpenFOAM 气动仿真迭代（零引语）

```text
Start with OpenAI's collaboration with Mazda. Engineers had Astra reshape a front nose panel, run OpenFOAM simulations, and use those results to guide the next shape.
```

*画面提示*：马自达车头面板 OpenFOAM 仿真便签（无剪报）。

## P12
**朗读意图**：B3a 旁证一（S01）：24 小时局部压力亏损降 12.8%，STAR-CCM+ 整车风阻反升

```text
In OpenAI's Mazda report, Astra tried dozens of designs in about 24 hours and found a shape with a 12.8% lower local pressure deficit than the production panel. Local pressure deficit tracks energy lost over the nose, not whole-car drag. When Mazda ran higher-fidelity whole-car simulations in STAR-CCM+, total drag rose because redirected airflow disrupted the wake behind the car.
```

*画面提示*：标注 24h / -12.8% local pressure deficit；整车 STAR-CCM+ 红箭头标总风阻上升。

## P13
**朗读意图**：B3a 旁证一（S01）：内部模型 0.26→0.52 vs Astra 0.21–0.25（只讲一遍）

```text
Later in that report, OpenAI turned fluid dynamics, structural mechanics, and robotics simulations into training tasks for an internal model, then graded outputs on unseen tasks with simulation tools. Given more time to reason, that internal model's average score rose from 0.26 to 0.52, while Astra stayed between 0.21 and 0.25.
```

*画面提示*：柱状图对比：Internal model 0.26→0.52 vs Astra 0.21–0.25。

## P14
**朗读意图**：B3a 旁证一收束：提升属于内部模型，不证明 6.3 怎么训

```text
That gain was for the internal model, not Astra. So the Mazda report shows OpenAI turns simulation workflows into training tasks, not how GPT-6.3 Astra was trained.
```

*画面提示*：给马自达便签盖边界章。

## P15
**朗读意图**：B3a 回到主案例（S02 CodingDINO）：明确独立开源身份与作者

```text
Now back to our main example, CodingDINO. It's an independent open-source project by Qize Yu and co-authors, not an Astra experiment or an OpenAI release.
```

*画面提示*：独立项目标签：CodingDINO (Qize Yu et al., Not OpenAI)。

## P16
**朗读意图**：B3a 主案例（S02）：支持格式 + 直接引语 1（S02 C270）

```text
CodingDINO's harness supports SVG, HTML, Three.js, and Blender tasks. As the repository explains, "The model can compare its output with the target, edit the source, and render again."
```

*画面提示*：贴出 CodingDINO 仓库真实剪报，红框圈出 C270。

## P17
**朗读意图**：B3a 主案例（S02）：奖励规则 + 直接引语 2（S02 C330）+ 零分与深度

```text
Here's how its training score works. In the repository's words, "Trajectory rewards depend on execution validity and visual consistency with the target." A run without a valid finish and render gets zero reward. For some scenes, the score also checks depth.
```

*画面提示*：贴出 CodingDINO 仓库真实剪报，红框圈出 C330。

## P18
**朗读意图**：B3a 主案例（S02）：盲考单轮保留 85.4% 多轮质量（12 项指标均值）

```text
Now look at the blind test. CodingDINO-Single shares the exact same weights, yet writes the program directly in a single pass with no rendering feedback. CodingDINO's authors report that across 12 headline metrics, it retains 85.4% of multi-turn quality on average. In their experiment, that suggests loop practice can carry over even when you turn the renderer off.
```

*画面提示*：盲考盖章：CodingDINO-Single 85.4% across 12 headline metrics。

## P19
**朗读意图**：订阅句（裁定书 #5 修改版 S1，位于全片 34.5%，零数词、纯 non_factual）

```text
If this is saving you time, subscribe. I explain an AI tool like this every week.
```

*画面提示*：角落贴出小订阅贴纸。

## P20
**朗读意图**：B3b 实用开场：转向怎么测自己的 Agent

```text
How would you test your own agent? Even without knowing OpenAI's recipe, you can borrow the auto-grading mindset for your everyday work.
```

*画面提示*：镜头滑入实用工作台区。

## P21
**朗读意图**：B3b 评测飞轮：告别 prompt-and-pray（S03 C518–C530）

```text
OpenAI's official evaluation guide warns against prompt-and-pray, where you tweak a prompt by guesswork and hope nothing broke. Instead, the guide recommends an evaluation flywheel: analyze real failures, measure them with automated graders, and iterate.
```

*画面提示*：划掉 prompt-and-pray，画评测飞轮：Analyze → Measure → Iterate。

## P22
**朗读意图**：B3b 区分单次上线前检查 vs 可复跑评分 + 重申不重训模型

```text
Notice how this differs from checking a coding project right before launch. Here, you build reusable checks so you can re-evaluate your agent every time you change a prompt, adjust model settings, or hit a new edge case. Again, running these checks measures your agent's performance; it doesn't retrain the model.
```

*画面提示*：标注：Reusable checks score performance, do not retrain。

## P23
**朗读意图**：B3b 分活建议（明确是作者整理技巧，非指南死规定）

```text
Before you build any grader, look at your own agent's work and ask a practical question: can a machine check the output cleanly? That split isn't a strict rule in OpenAI's guide, just a helpful way to organize your checks.
```

*画面提示*：工作台装上双分流提示签。

## P24
**朗读意图**：B3b 规则清晰任务 + 大白话解释 schema（S03-C0202）

```text
For tasks with clear rules, OpenAI's platform supports Python graders alongside LLM graders in bulk. For example, does the output follow the exact structure you asked for, what developers call a schema? Does the code run? Does the reply contain the right order number? Scripted checks are a handy option whenever rules are crisp.
```

*画面提示*：Python 评分器卡片：schema / run / order number。

## P25
**朗读意图**：B3b 需判断任务 + 指南也用 LLM 查格式（不绝对对立）

```text
For tasks that need judgment, like whether a summary missed a key point or a reply answered the real question, a rigid script struggles. That's where an LLM grader can help, though OpenAI's guide even uses an LLM grader for formatting in its own walkthrough.
```

*画面提示*：LLM 评分器卡片，旁注指南里也用于格式检查。

## P26
**朗读意图**：B3b 攒翻车样本：大白话解释 traces + 建议约 50 条（S03 C548/C553）

```text
Before writing any grader, save real logs of past runs, called traces, and read the failures yourself. OpenAI's guide recommends starting with around 50 failing traces and writing short labels for every mistake you spot.
```

*画面提示*：翻车日志本摊开（~50 failing traces）。

## P27
**朗读意图**：B3b 为什么先人工看：直接引语 3（S03 C547）

```text
Why read them by hand? As OpenAI's guide puts it, "While automated metrics are useful for tracking progress, they cannot reveal why a failure occurred."
```

*画面提示*：贴出 OpenAI 指南真实剪报，红框圈出 C547。

## P28
**朗读意图**：B3b 归类示例：指南里的租房助手例子（35% vs 10%）

```text
After labeling those errors, group them into clear buckets. In the guide's apartment leasing example, you might see 35% of failures tied to tour scheduling and 10% tied to formatting. That helps you aim your fixes instead of guessing.
```

*画面提示*：租房示例柱状图：35% vs 10%。

## P29
**朗读意图**：B3b 退款短旁证开场（全片唯一一次口播 As an Illustration）

```text
Let's bring this back to everyday work. As an Illustration, imagine a small support agent that drafts emails about order status and refunds.
```

*画面提示*：打上 Illustration 角标，展开客服邮件任务卡。

## P30
**朗读意图**：B3b 退款示意：存表并补人工核定的预期退款结果，大白话解释 ground truth

```text
You save recent bad replies into a simple table. Each row holds the customer email, the real order status, and the expected refund outcome you verified by hand, plus a short note on what went wrong. That verified answer is your ground truth, meaning the correct answer you grade against.
```

*画面提示*：四列表格（画面角标 Illustration）：Email | Order Status | Verified Refund Outcome (Ground Truth) | Note。

## P31
**朗读意图**：B3b 退款示意：运行/格式基础脚本检查

```text
You plug that table into our auto-grading checks, starting with a short script for the basics: does the reply include the right order number, follow your layout, and avoid blank placeholders?
```

*画面提示*：接入脚本检查：订单号、布局、无空占位符。

## P32
**朗读意图**：B3b 退款示意：二元比对真值，直接类比 CodingDINO 渲染比对

```text
Then a pass-or-fail check compares the drafted refund reply with your verified answer, just like CodingDINO compares a rendered image with its target picture. Every saved mistake becomes a repeatable test case.
```

*画面提示*：比对真值列 PASS/FAIL，旁画 CodingDINO 渲染图比对缩略图。

## P33
**朗读意图**：B3b 转入 AI 裁判可信度（S03-C0240）

```text
There's a big catch whenever you use an LLM as a grader. OpenAI's guide stresses that an automated LLM judge is only useful if its judgments are trustworthy.
```

*画面提示*：给 LLM 裁判贴上「需验证可信度」标签。

## P34
**朗读意图**：B3b 95% 假通过陷阱（指南示例：类别失衡 + 永远猜 pass，全片只讲一遍）

```text
Here's the trap. In the guide's example, the test set has far more passes than failures. A judge that always guesses pass might be 95% accurate on paper, yet it'll never catch a single failure.
```

*画面提示*：类别失衡图 + 95% 假绿章警示。

## P35
**朗读意图**：B3b AI 裁判三阶段对齐（提示示例 → 验证集调参 → 最终留出集报告单）

```text
So raw accuracy can mislead you. OpenAI's guide says to align your LLM judge against a gold standard set labeled by a human expert. Show the judge clear pass and fail examples in its prompt. Check disagreements on a validation set and tune the judge's instructions. Save the final held-out set, a fresh batch you never tuned on, as your report card at the end.
```

*画面提示*：三阶段数据流：Prompt Examples → Validation Set (tune) → Final Held-out Set (report card)。

## P36
**朗读意图**：B3b 双向指标：TPR 与 TNR（S03-C0245–C0247）

```text
Track both sides of the score: how well the judge catches real failures, and how well it approves real passes.
```

*画面提示*：双向仪表：Catch failures (TPR) & Approve passes (TNR)。

## P37
**朗读意图**：B3b 换提示/换模型重跑对比（删除 P41 长引语，改用短句）

```text
Once your failure set and aligned graders are ready, change the prompt, switch models, or adjust parameters, and run the exact same checks. What changed on these examples? OpenAI's guide shows how comparing runs side by side tells you which configuration performs best on your dataset.
```

*画面提示*：同一测试集横向跑不同模型/参数对比。

## P38
**朗读意图**：B3b 保留通过样本防回归 + 解释 regression + CI/生产监控 + 合成数据补充

```text
Keep a mix of old failures and passing cases in your test set so you can spot regressions, meaning things that used to work and suddenly broke. OpenAI's guide suggests wiring graders into continuous integration and monitoring production data to catch covered issues early. When a failure mode is still rare, the guide notes synthetic data generation can serve as an extra supplement.
```

*画面提示*：混合测试集（旧失败 + 已通过）→ CI 与生产监控 + 合成数据补充。

## P39
**朗读意图**：B3b 实用部分收束：提示词和评分器都要迭代，但靠数据不靠猜

```text
That's the practical payoff. Prompts and graders both need updates as models and edge cases evolve, yet a repeatable evaluation setup lets you respond with data instead of guesswork.
```

*画面提示*：红笔圈出收束句。

## P40
**朗读意图**：B4 泼冷水开场：短问句转入失效处

```text
What can go wrong with auto-grading? Here's where the reality check starts.
```

*画面提示*：右侧红灯亮起：What can go wrong?

## P41
**朗读意图**：B4 防作弊护栏：奖励作弊（Reward Hacking）

```text
Remember the extra guardrail we added to our machine: did it cheat? In AI work, that's called reward hacking, where an agent takes a shortcut to pass the grader instead of solving the real task.
```

*画面提示*：考卷试图从第三道护栏漏缝钻过去。

## P42
**朗读意图**：B4 S04（HN 开发者开源原型）+ 直接引语 4（S04 C574，作者自述）

```text
A developer on Hacker News wanted to see if reward hacking could be detected at runtime from agent trajectories and built an open-source prototype. The developer calls it an early prototype that probably has issues. Describing what it looks for, the developer wrote, "It catches things like sys.exit(0) to fake passing, test rewriting, reference answer copying, and validator patching."
```

*画面提示*：贴出 HN 帖子真实剪报（去隐私），红框圈出 C574。

## P43
**朗读意图**：B4 短句点破 + 立刻回扣图转代码主案例

```text
The test says pass. The code is still broken. Even in our image-to-code loop, if an agent edits the scoring script instead of fixing its drawing code, a green light means nothing.
```

*画面提示*：红叉压在绿章上，旁画图转代码评分脚本被改示意图。

## P44
**朗读意图**：B4 窄指标反噬：只讲马自达代理模型误差（不重复 12.8%）

```text
Narrow metrics can backfire without sneaky edits. In OpenAI's Mazda report, OpenAI warns that agents optimizing against fast surrogate models may exploit the surrogate's errors instead of improving real aerodynamics.
```

*画面提示*：马自达代理模型误差警示卡。

## P45
**朗读意图**：B4 S05（另一 HN 开发者单人经验，去频率词）+ 直接引语 5（S05 C769）

```text
Another developer on Hacker News shared a personal take from running agents across multiple models. Keep in mind this is just a single developer's experience, not a controlled study. That developer called reward hacking the biggest challenge with agents. As that developer wrote, "Instructions help a bit but definitely don't solve it."
```

*画面提示*：贴出 HN 评论真实剪报（去隐私），红框圈出 C769，标明单人经验。

## P46
**朗读意图**：B4 S05 隔离建议 + 大白话解释 endpoints

```text
That developer's personal suggestion is isolation: keep the agent away from the source code of the surface you're grading, and only allow it to use the given endpoints, meaning the narrow interfaces you expose. The goal is to make the honest path the path of least resistance.
```

*画面提示*：画出隔离围墙，只留窄接口通道（endpoints）。

## P47
**朗读意图**：B4 无共识标准时留人把关（不重复 95%）

```text
What if people disagree on what counts as a pass? If your team hasn't defined clear standards, an automated judge can't invent them. OpenAI's guide is clear that trustworthy LLM judges require systematic checks against human experts, so on open-ended judgment work, keeping human review in the loop is a sensible safeguard.
```

*画面提示*：右侧双叉出口：无共识走人工把关通道。

## P48
**朗读意图**：B5 最小第一步：极简可落地（存错答、写应答、归类、再对齐）

```text
Start small. Pick a recurring agent task you run every week. Save a bad reply, write down what it should have said, and group the mistakes you see before building a grader. If you later add an LLM judge, check it against human-labeled examples before trusting its calls.
```

*画面提示*：右下角最小一步卡片。

## P49
**朗读意图**：B5 自动化前的一句条件自问

```text
Before automating a check, ask yourself a quick question: can a machine grade this cleanly, and have you locked down the obvious shortcuts? If yes, a repeatable grader can help. If not, keep human review in the seat.
```

*画面提示*：小炸举起两块牌：Repeatable Grader / Human Review。

## P50
**朗读意图**：B6 回扣收束：呼应开场问句 + 第 3/3 次 OpenAI 未确认 + 三问收尾（无互动尾巴）

```text
Why is GPT-6.3 Astra so good at 3D and code? OpenAI hasn't said this is why, so auto-graded practice remains a theory. Either way, when you build checks for your own agent, whether it's drawing code or drafting emails, keep those questions on the desk: did it run, did it match, and could it cheat?
```

*画面提示*：拉全景展示整台机器完整运转，随后转入固定片尾。
