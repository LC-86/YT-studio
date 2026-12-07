// 竖版 Shorts（流程第 12 步）：从全片数据按一份 Shorts 设计（short.json）改排、渲染、配上成片的音轨。全片数据不动。
//
//   npm run short -- list   --data <全片数据目录> --from <秒> --to <秒>
//   npm run short -- sheet  --film <成片.mp4> (--cands <候选表> | --from <秒> --to <秒> [--id <段号>]) --out <目录>
//   npm run short -- data   --data <全片数据目录> --spec <short.json> --out <新目录>
//   npm run short -- stills --data <全片数据目录> --spec <short.json> --assets <素材根> (--at <秒,秒,…> | --every <秒>) [--ui] --out <目录>
//   npm run short -- make   --data <全片数据目录> --spec <short.json> --assets <素材根> --film <成片.mp4> --out <输出目录>
//
// list：这一段里镜头看过的站点和其中的顶层元素（画布坐标、出现和第一次看得见的时刻、移入和段内移动的起止）、小炸的位置
//       和 to 那一刻的位置朝向，写 moves 和 camera 时对照（算法在 scripts/lib/short-list.ts）。
// sheet：选段打分时的候选对照图。每段从成片截 4 帧（起点后 1.5 秒、35%、65%、终点前 1 秒），横拼成 <out>/<段号>.jpg。
//        候选表每行“段号 起 止”（空格、制表符或逗号分隔，# 开头是注释）；单段用 --from --to --id。
// data：只写出 Shorts 的三份数据并校验（改排规则见 scripts/lib/short.ts），打印渲染的帧范围和提醒。
// stills：按 Shorts 设计渲出几个时刻（全片时间轴的秒；分区版式是成片时间轴的秒，含冷开场）的单帧，另拼一张总览 sheet.jpg（每帧缩到 360 宽，每行 8 张）。
//         --every <秒>（分区版式）：从 0 起每隔这么多秒一帧，再加片尾引导的最后一帧。总览默认按安全区涂红；
//         --ui（分区版式）：改为在画面上叠 Shorts 播放界面示意（src/ShortsUi.tsx），看字和小炸有没有被按钮压住、平台白字清不清楚。
// 分区版式（Shorts 设计里写了 zones）：渲 Short 合成（src/ShortLayout.tsx），画布镜头画进左右贴边的画面条，冷开场在最前面。
// 删句（Shorts 设计里写了 drop）：去掉段内整句，正文拆成几截首尾相接；data、stills、make 都打印每处接缝在成片里的秒、
//       全片里的剪点和停顿，make 另写进报告的 plan.joints。画面和声音用同一份分截（src/shortZones.ts 的 pieceFrames）。
// make：data（写在临时目录，用完删掉；要留就另跑 data）→ 渲染 → 音轨（scripts/lib/short-audio.ts）→ <输出目录>/<name>.mp4，
//       报告（帧范围、提醒、时长、响度、片尾音效电平、渲染用时）写进 <name>.report.json。
//
// 需要环境变量 RAYCHUI_MEDIA_ROOT。临时文件（打包、帧、音轨中间件）放 MySSD 的 /Volumes/MySSD/80-Runtime/tmp，用完删掉。
import {existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import path from "node:path";
import {parseArgs} from "node:util";
import {formatProblems, validateEpisode} from "../src/contract/validate";
import {SHORTS} from "../src/theme";
import {loadEpisode} from "./lib/episode";
import {buildShort, ShortError, type ShortPlan, shortSpecSchema} from "./lib/short";
import {listSegment, sheetTimes} from "./lib/short-list";
import {mixShort, writeJson} from "./lib/short-audio";

const fail = (msg: string): never => {
  console.error(msg);
  process.exit(1);
};

const TMP_ROOT = process.env.RAYCHUI_TEST_TMP_ROOT ?? "/Volumes/MySSD/80-Runtime/tmp";

/** 打包和渲染的临时文件跟着 TMPDIR 走：指到 MySSD，MySSD 没挂载时报错，不写内置盘 */
const useSsdTmp = (): string => {
  if (TMP_ROOT.startsWith("/Volumes/MySSD/") && !existsSync("/Volumes/MySSD")) fail("MySSD 没挂载：临时文件只放 MySSD，不写内置盘");
  mkdirSync(TMP_ROOT, {recursive: true});
  const dir = mkdtempSync(path.join(TMP_ROOT, "raychui-short-"));
  process.env.TMPDIR = dir;
  return dir;
};

const [cmd, ...rest] = process.argv.slice(2);
const {values: a} = parseArgs({
  args: rest,
  options: {
    data: {type: "string"},
    spec: {type: "string"},
    out: {type: "string"},
    assets: {type: "string"},
    film: {type: "string"},
    at: {type: "string"},
    from: {type: "string"},
    to: {type: "string"},
    concurrency: {type: "string"},
    every: {type: "string"},
    ui: {type: "boolean"},
    id: {type: "string"},
    cands: {type: "string"},
  },
});

const loadFull = () => {
  if (!a.data) fail("缺少 --data <全片数据目录>");
  const loaded = loadEpisode(path.resolve(a.data as string));
  if (!loaded.ok) fail(`全片数据不合法：\n${formatProblems(loaded.problems)}`);
  return (loaded as {raw: any}).raw as {layout: any; route: any; words: any};
};

const build = () => {
  if (!a.spec) fail("缺少 --spec <short.json>");
  const full = loadFull();
  const spec = JSON.parse(readFileSync(path.resolve(a.spec as string), "utf8"));
  let built: ReturnType<typeof buildShort>;
  try {
    built = buildShort(full, spec);
  } catch (err) {
    if (err instanceof ShortError) fail(err.message);
    throw err;
  }
  const r = validateEpisode(built!.data);
  if (!r.ok) fail(`改排出的数据不合法：\n${formatProblems(r.problems)}`);
  return {...built!, spec: shortSpecSchema.parse(spec)};
};

const writeData = (dir: string, data: {layout: any; route: any; words: any}) => {
  mkdirSync(dir, {recursive: true});
  for (const [name, v] of Object.entries({"layout.json": data.layout, "route.json": data.route, "words.json": data.words})) {
    writeFileSync(path.join(dir, name), `${JSON.stringify(v, null, 1)}\n`);
  }
};

const printPlan = (p: ShortPlan) => {
  console.log(
    `${p.name}：全片 ${p.from}–${p.to} 秒${p.coldOpen ? `，冷开场 ${p.coldOpen.from}–${p.coldOpen.to} 秒` : ""}，成片共 ${p.length.toFixed(2)} 秒；字幕 ${p.captions} 条` +
      (p.coldOpen === undefined && p.length === p.duration - p.from ? `；渲染帧 ${p.frames[0]}-${p.frames[1]}` : ""),
  );
  for (const j of p.joints) console.log(`  删句：成片 ${j.at.toFixed(2)} 秒处接缝（全片 ${j.cut[0]} → ${j.cut[1]}，停顿 ${j.pause} 秒），删了 “${j.dropped}”：${j.why}`);
  for (const w of p.warnings) console.log(`  提醒：${w}`);
};

const fmt = (v: unknown) => (typeof v === "number" ? Math.round(v) : v === undefined ? "-" : "轨道");
const win = (w: [number, number]) => `${w[0]}–${w[1]}`;

const list = () => {
  const full = loadFull();
  const from = Number(a.from);
  const to = Number(a.to);
  if (!Number.isFinite(from) || !Number.isFinite(to) || to <= from) fail("用法：npm run short -- list --data <全片数据目录> --from <秒> --to <秒>");
  const r = listSegment(full, from, to);
  console.log(`全片镜头在 ${from}–${to} 秒看过的画布范围：(${r.view.x0}, ${r.view.y0}) 到 (${r.view.x1}, ${r.view.y1})`);
  console.log("元素的时刻（全片秒）：出现 = 加进画布；看得见 = 第一次画出来（淡入、划开、移入都算进去）；移入 = 先偏开原位、再滑回原位的起止，滑出来之前可能藏在别的元素后面；移动 = 段内其他位置动画。镜头按“看得见”到位，挡没挡住以截帧为准。");
  for (const s of r.stations) {
    console.log(`\n站点 ${s.id}${s.title ? `（${s.title}）` : ""}：区域 (${s.region.x}, ${s.region.y}) ${s.region.width}×${s.region.height}`);
    for (const el of s.elements) {
      const seen = el.visible === undefined ? "到 to 都看不见" : `看得见 ${el.visible <= from ? `${el.visible}（段前）` : `${el.visible}（段内）`}`;
      console.log(
        `  ${el.id.padEnd(28)} ${el.kind.padEnd(12)} 画布 (${fmt(el.x)}, ${fmt(el.y)}) ${fmt(el.width)}×${fmt(el.height)}  出现 ${el.added ?? "开头"}；${seen}` +
          (el.enter ? `；移入 ${win(el.enter)}` : "") +
          (el.moves.length ? `；段内移动 ${el.moves.map(win).join("、")}` : ""),
      );
    }
  }
  console.log(`\n页边装饰组：${r.decor.map((g) => `${g.id}（${g.count}）`).join("、")}`);
  console.log(`\n小炸脚底（画布）：${r.zig.keys.map((k) => `${k.t}s (${Math.round(k.x)}, ${Math.round(k.y)})`).join("  ")}；显示高 ${r.zig.height}`);
  const z = r.zig.atTo;
  console.log(
    `to（${to} 秒）时小炸：脚底 (${z.x}, ${z.y})，朝${z.facing === "left" ? "左" : z.facing === "right" ? "右" : "（无动作）"}，动作 ${z.action ?? "-"}；` +
      (z.walking
        ? `正在走（这段路 ${z.walking.from.t}–${z.walking.to.t} 秒，从 (${z.walking.from.x}, ${z.walking.from.y}) 到 (${z.walking.to.x}, ${z.walking.to.y})），Shorts 里他停在 (${z.x}, ${z.y})`
        : "站着") +
      "。片尾引导按这个位置取景（再加上设计文件 zig 的平移）。",
  );
  console.log(`\n段内成片音效（片尾引导别再用同一个）：${r.sfx.map((x) => `${x.at}s ${path.basename(x.src)}`).join("  ") || "无"}`);
};

/** 候选对照图：每段截 4 帧（sheetTimes）横拼成一张 <out>/<段号>.jpg，每帧缩到 480 宽 */
const candSheet = () => {
  if (!a.film || !a.out) fail("用法：npm run short -- sheet --film <成片.mp4> (--cands <候选表> | --from <秒> --to <秒> [--id <段号>]) --out <目录>");
  const film = path.resolve(a.film as string);
  if (!existsSync(film)) fail(`成片不存在：${film}`);
  type Cand = {id: string; from: number; to: number};
  let cands: Cand[];
  if (a.cands) {
    cands = readFileSync(path.resolve(a.cands as string), "utf8")
      .split("\n")
      .map((l) => l.trim())
      .filter((l) => l && !l.startsWith("#"))
      .map((l, i) => {
        const [id, f, t] = l.split(/[\s,]+/);
        if (!id || !Number.isFinite(Number(f)) || !Number.isFinite(Number(t))) fail(`候选表第 ${i + 1} 个有效行写成“段号 起 止”，如 C01 0 37.23：${l}`);
        return {id, from: Number(f), to: Number(t)};
      });
  } else {
    cands = [{id: String(a.id ?? `${a.from}-${a.to}`), from: Number(a.from), to: Number(a.to)}];
  }
  for (const c of cands) {
    if (!/^[A-Za-z0-9._-]+$/.test(c.id)) fail(`段号只用字母、数字、点、短横、下划线：${c.id}`);
    if (!Number.isFinite(c.from) || !Number.isFinite(c.to) || !(c.to > c.from) || c.from < 0) fail(`${c.id} 的起止不对：${c.from}–${c.to}`);
  }
  const out = path.resolve(a.out as string);
  mkdirSync(out, {recursive: true});
  for (const c of cands) {
    const ts = sheetTimes(c.from, c.to);
    const inputs = ts.flatMap((t) => ["-ss", String(t), "-i", film]);
    const chains = ts.map((_, i) => `[${i}:v]scale=480:-2[v${i}]`).join(";");
    const file = path.join(out, `${c.id}.jpg`);
    try {
      execFileSync("ffmpeg", ["-v", "error", "-y", ...inputs, "-filter_complex", `${chains};[v0][v1][v2][v3]hstack=inputs=4`, "-frames:v", "1", file]);
    } catch (err) {
      fail(`${c.id}（${c.from}–${c.to}）截帧失败：${err instanceof Error ? err.message : err}`);
    }
    console.log(`${c.id}：${c.from}–${c.to} 秒，截 ${ts.join("、")} 秒 → ${file}`);
  }
};

/** 总览：每帧缩到 360 宽，每行最多 8 张。不叠界面示意时按平台界面的安全区（频道档案「Shorts」）涂红 */
const sheet = (files: string[], out: string, red: boolean) => {
  const {top, bottom, right, left} = SHORTS.safe;
  const box = `drawbox=x=0:y=0:w=iw:h=${top}:color=red@0.25:t=fill,drawbox=x=0:y=ih-${bottom}:w=iw:h=${bottom}:color=red@0.25:t=fill,` +
    `drawbox=x=iw-${right}:y=${top}:w=${right}:h=ih-${top + bottom}:color=red@0.18:t=fill,drawbox=x=0:y=${top}:w=${left}:h=ih-${top + bottom}:color=red@0.12:t=fill,`;
  const inputs = files.flatMap((f) => ["-i", f]);
  const cols = Math.min(8, files.length);
  const chains = files.map((_, i) => `[${i}]${red ? box : ""}scale=360:-1,pad=376:656:8:8:color=0x2b2b2b[v${i}]`).join(";");
  const layout = files.map((_, i) => `${(i % cols) * 376}_${Math.floor(i / cols) * 656}`).join("|");
  const stack = files.length > 1 ? `${files.map((_, i) => `[v${i}]`).join("")}xstack=inputs=${files.length}:layout=${layout}:fill=0x2b2b2b` : "[v0]null";
  execFileSync("ffmpeg", ["-v", "error", "-y", ...inputs, "-filter_complex", `${chains};${stack}`, "-frames:v", "1", out]);
};

/** --every：0、n、2n…（不到片尾），再加片尾引导的最后一帧（成片时间轴的秒） */
const everyTimes = (length: number, every: number): number[] => {
  const ts: number[] = [];
  for (let t = 0; t < length - 0.5; t += every) ts.push(+t.toFixed(3));
  ts.push(+(length - 0.2).toFixed(3));
  return ts;
};

const main = async () => {
  if (cmd === "list") return list();
  if (cmd === "sheet") return candSheet();
  if (cmd === "data") {
    if (!a.out) fail("缺少 --out <新目录>");
    const out = path.resolve(a.out as string);
    if (existsSync(out) && readdirSync(out).length) fail(`输出目录不是空的，不覆盖：${out}`);
    const {data, plan} = build();
    writeData(out, data);
    printPlan(plan);
    console.log(`→ ${out}`);
    return;
  }
  if (cmd === "stills" || cmd === "make") {
    if (!a.assets || !a.out) fail(`缺少 --assets <素材根> 或 --out <目录>`);
    const {data, plan, spec, zones} = build();
    printPlan(plan);
    // 分区版式渲 Short 合成（整条，帧号从成片开头数）；否则渲 Stage 合成里全片时间轴上的这一段
    if ((a.ui || a.every) && !zones) fail("--ui、--every 只用于分区版式（Shorts 设计里写了 zones）");
    const comp = zones ? {composition: "Short" as const, props: {short: zones, ...(cmd === "stills" && a.ui ? {ui: true} : {})}} : {};
    const out = path.resolve(a.out as string);
    mkdirSync(out, {recursive: true});
    const tmp = useSsdTmp();
    const {renderEpisode} = await import("./lib/render-episode");
    try {
      const dataDir = path.join(tmp, "data");
      writeData(dataDir, data);
      if (cmd === "stills") {
        const every = a.every === undefined ? undefined : Number(a.every);
        if (every !== undefined && !(every > 0)) fail("--every 要写一个正的秒数，如 3");
        const times = every ? everyTimes(plan.length, every) : String(a.at ?? "").split(",").filter(Boolean).map(Number);
        if (!times.length || times.some((t) => !Number.isFinite(t))) fail("--at 要写几个秒数，逗号分隔，如 0.5,8,20（分区版式也可以写 --every 3）");
        const range: [number, number] = zones ? [0, Math.round(plan.length * 60) - 1] : plan.frames;
        const frames = times.map((t) => Math.min(range[1], Math.max(range[0], Math.round(t * 60))));
        const r = await renderEpisode({dataDir, assetsDir: path.resolve(a.assets as string), out, stills: frames, ...comp});
        if (!r.ok) fail(r.message);
        const files = frames.map((f) => path.join(out, `${String(f).padStart(6, "0")}.png`));
        sheet(files, path.join(out, "sheet.jpg"), !a.ui);
        console.log(`完成：${files.length} 张单帧和总览 ${path.join(out, "sheet.jpg")}（${a.ui ? "叠了 Shorts 播放界面示意" : "红色是平台界面会盖住的地方"}；每行 8 张，依次是 ${times.join("、")} 秒）`);
        return;
      }
      if (!a.film) fail("缺少 --film <成片.mp4>");
      const video = path.join(tmp, `${plan.name}.video.mp4`);
      const r = await renderEpisode({
        dataDir,
        assetsDir: path.resolve(a.assets as string),
        out: video,
        frames: zones ? null : plan.frames,
        concurrency: a.concurrency ? Number(a.concurrency) : null,
        ...comp,
      });
      if (!r.ok) return fail(r.message);
      console.log("音轨：取成片这一段，接片尾引导的音效，母带 −14 LUFS…");
      const media = process.env.RAYCHUI_MEDIA_ROOT;
      if (!media) fail("需要环境变量 RAYCHUI_MEDIA_ROOT");
      const final = path.join(out, `${plan.name}.mp4`);
      const audio = mixShort({
        film: path.resolve(a.film as string),
        mediaRoot: media as string,
        from: plan.from,
        to: plan.to,
        duration: plan.duration,
        audioTo: plan.audioTo,
        sfx: spec.tail.sfx,
        ...(plan.coldOpen ? {coldOpen: plan.coldOpen} : {}),
        ...(plan.pieces ? {pieces: plan.pieces} : {}),
        video,
        out: final,
        tmpRoot: tmp,
      });
      const report = {plan, audio, render: r.timings, frame: spec.frame};
      writeJson(path.join(out, `${plan.name}.report.json`), report);
      console.log(
        `完成：${final}\n  时长 ${audio.duration.toFixed(3)} 秒；综合响度 ${audio.integrated_lufs} LUFS，真峰值 ${audio.true_peak_dbtp} dBTP，响度范围 ${audio.lra_lu} LU；` +
          `片尾音效 ${audio.sfx.map((s) => `${path.basename(s.src)} @${s.at}s ${s.rel_db} dB`).join("、") || "无"}`,
      );
      return;
    } finally {
      rmSync(tmp, {recursive: true, force: true});
    }
  }
  fail("用法：npm run short -- list|sheet|data|stills|make …（见 scripts/short.ts 开头）");
};

main().catch((err) => {
  console.error(err instanceof Error ? err.message : err);
  process.exit(1);
});
