// 登记待审版本：本机服务 POST /api/registrations 的薄封装，规则全在服务端。
// 用法见下面的 USAGE。服务没在运行时只给提示，不自己写任何状态文件。
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { parseArgs } from "node:util";

const USAGE = `用法：npm run register -- --video <视频绝对路径> --ticket <验收票号> --record-dir <记录目录> --repo <仓库检出路径> [--word-timing <逐词时间表路径>] [--episode-data <本期数据目录>] [--context-index <上下文索引.json>] [--audio-compare <compare.html>]
       [--previous-record <上一份验收意见的记录文件> [--previous-record <另一份>…] --responses <回应文件.json>] [--server <地址>]

  --video        成片 MP4 的绝对路径（必须是 H.264 + AAC）
  --ticket       验收票号，如 19 或 #19
  --record-dir   验收意见记录写到哪个目录，必须在 --repo 之内（提交时才创建）
  --repo         要提交到的仓库检出（Git 工作区）的路径
  --word-timing  逐词时间表路径，可不填
  --episode-data 本期数据目录（里面有底座格式的 words.json，必须在 --repo 之内）。带了才开放主编直接改动；
                 没带 --word-timing 时时间表就用其中的 words.json。可不填
  --audio-compare  可选：运行态目录下的声音对比页 compare.html。
  --context-index  上下文索引文件，可不填；带了，每条标注自动附上那一刻画面里有什么。
                 由频道层命令生成：cd channels/raychui/stage && npm run review-context -- --data <数据目录> --out <索引.json>
  --previous-record  返修版本：上一份验收意见的记录文件（review-….json）的路径。同一版本有多份意见（主编补充提交过）时
                 重复给：--previous-record a.json --previous-record b.json。给出的记录必须是同一版本；服务端若知道
                 该登记还有没给全的已提交意见，会拒绝并列出缺的记录
  --responses    返修版本：回应文件，JSON 对象 { "<上一份意见里的标注 id>": "改了什么或为什么没改" }。
                 所有给出的记录里每条去向为“本期修改”的标注都必须有一句回应，缺任何一条都会被拒；
                 对“频道规则建议”不要求回应。上一份意见没有本期修改时可以不带 --responses。
  --server       工作台地址，默认 $REVIEW_DESK_URL，再默认 http://127.0.0.1:5174

退出码：0 登记成功（标准输出打印登记标识）；1 登记被拒；2 参数不对或工作台服务没有运行。`;

const fail = (code: number, msg: string): never => {
  console.error(msg);
  process.exit(code);
};

let values: Record<string, string | undefined>;
let previousRecords: string[] = [];
try {
  const parsed = parseArgs({
    options: {
      video: { type: "string" },
      ticket: { type: "string" },
      "record-dir": { type: "string" },
      repo: { type: "string" },
      "word-timing": { type: "string" },
      "episode-data": { type: "string" },
      "context-index": { type: "string" },
      "audio-compare": { type: "string" },
      "previous-record": { type: "string", multiple: true },
      responses: { type: "string" },
      server: { type: "string" },
    },
    strict: true,
  }).values;
  previousRecords = parsed["previous-record"] ?? [];
  values = parsed as unknown as Record<string, string | undefined>;
} catch (e) {
  fail(2, `${(e as Error).message}\n\n${USAGE}`);
}
const missing = (["video", "ticket", "record-dir", "repo"] as const).filter((k) => !values![k]);
if (missing.length > 0) fail(2, `缺少参数：${missing.map((k) => `--${k}`).join("、")}\n\n${USAGE}`);

if (values!.responses && previousRecords.length === 0) fail(2, `--responses 要和 --previous-record 一起用\n\n${USAGE}`);
let responses: unknown;
if (values!.responses) {
  try {
    responses = JSON.parse(readFileSync(resolve(values!.responses), "utf8"));
  } catch (e) {
    fail(2, `读不了回应文件 ${values!.responses}（要是 JSON 对象 { 标注 id: 回应文字 }）：${(e as Error).message}`);
  }
}

const server = (values!.server ?? process.env.REVIEW_DESK_URL ?? "http://127.0.0.1:5174").replace(/\/$/, "");
// 相对路径按当前目录转成绝对路径再交给服务（服务端只认绝对路径）
const abs = (p: string | undefined) => (p === undefined ? undefined : resolve(p));

let res: Response;
try {
  res = await fetch(`${server}/api/registrations`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      videoPath: abs(values!.video),
      ticket: values!.ticket,
      recordDir: abs(values!["record-dir"]),
      repoPath: abs(values!.repo),
      wordTimingPath: abs(values!["word-timing"]),
      episodeDataDir: abs(values!["episode-data"]),
      contextIndexPath: abs(values!["context-index"]),
      audioCompareHtmlPath: abs(values!["audio-compare"]),
      previousRecordPaths: previousRecords.length > 0 ? previousRecords.map((p) => abs(p)) : undefined,
      responses,
    }),
  });
} catch {
  fail(2, `连不上审片工作台（${server}）。请先在 tools/review-desk 下运行 npm start 启动服务，再登记。`);
  process.exit(2);
}
const body = await res!.json().catch(() => null);
if (!res!.ok) fail(1, `登记被拒：${body?.error?.message ?? `服务返回 ${res!.status}`}${body?.error?.code ? `（${body.error.code}）` : ""}`);
console.log(`登记标识：${body.id}`);
if (body.previousReviewId) console.log(`返修版本：${body.previousReviewIds.length} 份上一份意见（最新 ${body.previousReviewId}），复审要核对 ${body.recheckItems.length} 条本期修改，已存回应 ${body.responses.length} 条`);
console.log(`${res!.status === 201 ? "已登记" : "已更新原登记"}：验收票 #${body.ticket}，校验值 ${String(body.sha256).slice(0, 12)}…，记录目录 ${body.recordDir}`);
