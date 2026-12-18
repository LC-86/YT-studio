import {execFileSync} from "node:child_process";
import {mkdtempSync, readFileSync, readdirSync, rmSync, symlinkSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {afterEach, beforeEach, describe, expect, it} from "vitest";
import {windowsRoot} from "../../../../tools/workdir/work-root";
import {copyPicture, fingerprint, finishJob, pictureFiles} from "../scripts/lib/video-job";
import {atomic, checkPlan, type Job, read, verifySegment, verifyVideo} from "../scripts/remote-agent";
import {loadEpisode} from "../scripts/lib/episode";
import {ROOT} from "./support";

let tmp: string;
beforeEach(() => { tmp = mkdtempSync(path.join(tmpdir(), "stage-job-")); });
afterEach(() => rmSync(tmp, {recursive: true, force: true}));

it("Windows 拒绝 C、UNC、相对路径、缺盘与指回系统盘的 junction", () => {
  for (const p of ["", "C:\\tmp", "c:/TMP", "E:tmp", "\\\\server\\tmp", "E:\\x:bad"]) expect(() => windowsRoot(p)).toThrow();
  expect(() => windowsRoot("E:\\tmp", () => {throw Error("缺盘");})).toThrow("缺盘");
  expect(() => windowsRoot("E:\\tmp", () => "C:\\tmp")).toThrow();
  expect(windowsRoot("D:/data/tmp", () => "D:\\")).toBe("D:\\data\\tmp");
});

const meta = {schema: "raychui.render_job.v1" as const, epoch: 1, job_id: "smoke", frames: 2, segments: [[0, 1]] as Job["segments"],
  width: 1280, height: 720, fps: 60, platform: "win32", machine_name: "host", browser_version: "a", remotion_version: "b"};
const job = {...meta, fingerprint: fingerprint(meta, "assets")};

it("指纹隔离平台、机器、浏览器以及数据；拒收异机、旧代次或断帧", async () => {
  for (const field of ["platform", "machine_name", "browser_version", "epoch"] as const) {
    expect(fingerprint({...meta, [field]: "changed"}, "assets")).not.toBe(job.fingerprint);
    atomic(path.join(tmp, "seg-0-1.json"), {...job, [field]: "changed"});
    await expect(verifySegment(tmp, job, 0)).rejects.toThrow(field);
  }
  expect(fingerprint(meta, "other")).not.toBe(job.fingerprint);
  expect(() => checkPlan({...job, segments: [[0, 0], [2, 2]]})).toThrow("不连续");
});

it("素材白名单展开中间帧；不复制整库、音轨、证据、伪装文件和越界链接", () => {
  const loaded = loadEpisode(path.join(ROOT, "fixtures/v11"));
  if (!loaded.ok) throw Error("fixture");
  const refs = pictureFiles(loaded.data);
  expect(refs.has("zig/frames/00045.png")).toBe(true);
  expect([...refs].some((name) => name.endsWith(".wav"))).toBe(false);
  writeFileSync(path.join(tmp, "bad.png"), "PRIVATE KEY");
  symlinkSync(path.join(ROOT, "package.json"), path.join(tmp, "link.png"));
  for (const name of ["bad.png", "link.png", "../x.png", "voice.wav", "evidence/a.png", ".env"]) {
    expect(() => copyPicture(tmp, name, path.join(tmp, "out"))).toThrow();
  }
});

it("finish-job 拒绝伪造的帧数及偏移 PTS", async () => {
  const f = path.join(tmp, "bad.mp4");
  execFileSync("ffmpeg", ["-v", "error", "-f", "lavfi", "-i", "color=size=1280x720:rate=60", "-frames:v", "2", "-c:v", "libx264", "-output_ts_offset", "1", f]);
  await expect(verifyVideo(f, job)).rejects.toThrow("PTS");
  await expect(verifyVideo(f, {...job, frames: 1})).rejects.toThrow("帧数");
});

const media = process.env.RAYCHUI_MEDIA_ROOT;
describe.skipIf(!media)("真实纯画面包", () => {
  it("--video-only 导出无链接、无声音的两段；finish-job 校验再拼接，不接受篡改", async () => {
    const dir = path.join(tmp, "job");
    const out = path.join(tmp, "final.mp4");
    execFileSync(process.execPath, ["--import", "tsx", "scripts/render.ts", "--video-only", "--data", "fixtures/v11", "--assets", path.join(media!, "reference/v11/assets"), "--frames", "0-29", "--out", dir],
      {cwd: ROOT, env: {...process.env, RAYCHUI_RENDER_CHROME_MODE: "headless-shell", RAYCHUI_RENDER_SEGMENT_FRAMES: "15", RAYCHUI_TMP: tmp}});
    const j = read(path.join(dir, "job.json"));
    expect(j.segments).toEqual([[0, 14], [15, 29]]);
    expect(read(path.join(dir, "props.json")).route).toMatchObject({audio: [], sfx: []});
    expect(readFileSync(path.join(dir, "manifest.sha256"), "utf8")).not.toMatch(/\.wav|\.mp3|\.env|\.map\n/);
    expect(readdirSync(dir, {recursive: true, withFileTypes: true}).some((e) => e.isSymbolicLink())).toBe(false);
    await finishJob(dir, out);
    await verifyVideo(out, j);
    expect(read(path.join(tmp, "finish-receipt.json")).parts).toHaveLength(2);
    writeFileSync(path.join(dir, "seg-0-14.mp4"), "corrupt");
    await expect(finishJob(dir, out)).rejects.toThrow("sha256");
  }, 120000);
});
