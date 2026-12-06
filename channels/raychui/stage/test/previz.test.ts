// 预演：十二个站点、约十分钟的占位数据（fixtures/previz-12），带本期最终整轨旁白和逐词时间表；
// 一条命令从本期数据渲出预演片并写预演报告。需要 RAYCHUI_MEDIA_ROOT、uv 和 ffmpeg。
// 首次运行要从动作库取用约 18,000 帧小炸（几分钟），之后用缓存。
import {spawnSync} from "node:child_process";
import {existsSync, mkdtempSync, readFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {beforeAll, describe, expect, it} from "vitest";
import type {EpisodeData} from "../src/contract/schema";
import type {ZigPlan} from "../src/zigPlan";
import {loadEpisode} from "../scripts/lib/episode";
import {analyzeRoute} from "../scripts/lib/previz-report";
import {takeZig} from "../scripts/lib/zig-take";
import {ROOT} from "./support";

const MEDIA = process.env.RAYCHUI_MEDIA_ROOT ?? "";
const DATA = path.join(ROOT, "fixtures/previz-12");
const EPISODE = path.resolve(ROOT, "../episodes/01-page-three");

describe("十二站点占位预演数据", () => {
  let data: EpisodeData;
  let plan: ZigPlan;
  beforeAll(async () => {
    const r = loadEpisode(DATA, MEDIA);
    if (!r.ok) throw new Error(r.problems.map((p) => `${p.file} › ${p.path}：${p.message}`).join("\n"));
    data = r.data;
    plan = await takeZig(data.route);
  }, 1_800_000);

  it("十二个站点、约十分钟，旁白是本期最终整轨，字幕是本期逐词时间表", () => {
    expect(data.layout.stations).toHaveLength(12);
    expect(data.route.duration).toBeGreaterThan(9.5 * 60);
    expect(data.route.duration).toBeLessThan(10.5 * 60);
    expect(data.route.audio.map((a) => a.src)).toEqual(["episodes/01-page-three/narration/full-final-paced.wav"]);
    expect(data.words).toEqual(JSON.parse(readFileSync(path.join(EPISODE, "words.json"), "utf8")));
    expect(data.route.zig.source.kind).toBe("library");
  });

  it("小炸走遍十二个站点；回访的站点每次回到同一个位置和取景", () => {
    const a = analyzeRoute(data.layout, data.route, plan);
    expect(new Set(a.stops.map((s) => s.station))).toEqual(new Set(data.layout.stations.map((s) => s.id)));
    expect(a.revisits.length).toBeGreaterThanOrEqual(2);
    for (const v of a.revisits) expect(v.problems, v.station).toEqual([]);
  });

  it("每段路都由动作库按步子走到，没有滑步", () => {
    const a = analyzeRoute(data.layout, data.route, plan);
    expect(a.walks.length).toBeGreaterThanOrEqual(14);
    expect(a.slides).toEqual([]);
  });
});

describe("预演命令", () => {
  it("从本期数据渲出预演片，旁边写预演报告（耗时、滑步、回访）", () => {
    const out = path.join(mkdtempSync(path.join(tmpdir(), "stage-previz-")), "previz.mp4");
    const r = spawnSync(
      "npx",
      ["tsx", "scripts/previz.ts", "--data", DATA, "--assets", MEDIA, "--manifest", path.join(EPISODE, "media.sha256"), "--out", out, "--frames", "0-119"],
      {cwd: ROOT, encoding: "utf8"},
    );
    expect(r.status, r.stderr).toBe(0);
    expect(existsSync(out)).toBe(true);
    const report = readFileSync(out.replace(/\.mp4$/, ".report.md"), "utf8");
    expect(report).toMatch(/渲染耗时 \d+:\d\d\.\d/);
    expect(report).toContain("## 滑步路段");
    expect(report).toMatch(/- a：到访 2 次，每次回到同一个位置和取景/);
  }, 1_800_000);
});
