# RayChui · 按观看任务选做法

> **试验品，不是频道基准。** 本文件来自上一轮按段制作的试验，留作了解。频道规则见[频道章程](../频道章程.md)。

开工从[画面制作与验收](../guide/画面制作与验收.md)选定本期的观看任务。以下登记实现方式与适用范围，频道视觉基准仍是[实验室手账 v11](../../../samples/lab-notes-oneshot/ray-artifacts-oneshot-opening-v11.mp4)。样片与选题媒体保存在工作室本机。

| 观众的任务 | 从哪里开始 | 使用时保持什么 |
|---|---|---|
| 限时读页面，再凭记忆回答 | [首页剪报母版](../templates/homepage-recall/README.md) | 先明白任务再计时；按第一帧完整可读起算，盖住后再出现问题。 |
| 比较数字，辨别现状、原目标与挑战 | [时长比较母版](../templates/time-comparison/README.md)（2–3 个同单位时长 + 一条方法路径）；构图来源 [P31 同题制作实测](../../../samples/raychui/staging-validation/) | 共用单位与比例，数字和身份紧邻。把“尚待测”的目标和已发生的结果画清楚。 |
| 看完故事，理解“何时才知道” | [P35 故事揭晓实测](../../../samples/raychui/staging-validation/P35-故事揭晓/) | 把来源、当事人和小炸的讲述者身份放对位置；先让观众看见行动完成，再揭开先前未知的信息。 |

用过的片段可以提供构图和复做源码。有公开换稿参数的母版在“从哪里开始”列明确标“母版”。单期示例保留为案例，迁移到另一段时仍需核对语义、音轨和揭晓时机。

取用同版旁白时，从主编选定记录解析 WAV、实测时间表和纯英文稿，运行 `python3 channels/raychui/tools/prepare_segment.py --audio <WAV> --timeline <实测时间表> --script <英文配音稿.txt> --start P09 --out <新目录>`。多个连续短段可加 `--end`。输出的 voice.wav 和 segment.json 可直接交给制作人；段内关键触发词仍需对原声定位。

数值比较可从本机案例 `samples/raychui/staging-validation/P31-数值比较/source/` 复用纸张、字幕、镜头及有单位的标尺；从类别开始判断应该保留哪些，不必重演上一段的前情。开工时明确本期的数值、各自身份、要保留的关系和对应触发词。
