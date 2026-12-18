import path from "node:path";
import {parseArgs} from "node:util";
import {renderEpisode} from "./lib/render-episode";

const {values: a} = parseArgs({options: {
  data: {type: "string"}, assets: {type: "string"}, out: {type: "string"}, frames: {type: "string"}, "zig-cache": {type: "string"},
  "job-id": {type: "string"}, epoch: {type: "string"}, platform: {type: "string"},
  "machine-name": {type: "string"}, "browser-version": {type: "string"}, "master-out": {type: "string"},
}});
if (!a.data || !a.assets || !a.out || !a["job-id"] || !a["machine-name"] || !a["browser-version"]) throw Error("缺数据、素材、输出目录或目标机标识");
const result = await renderEpisode({
  dataDir: path.resolve(a.data), assetsDir: path.resolve(a.assets), out: path.resolve(a.out), videoOnly: true,
  zigCache: a["zig-cache"] && path.resolve(a["zig-cache"]),
  masterOut: a["master-out"] && path.resolve(a["master-out"]), frames: a.frames ? a.frames.split("-").map(Number) as [number, number] : null,
  target: {job_id: a["job-id"], epoch: Number(a.epoch ?? 1), platform: a.platform ?? "win32", machine_name: a["machine-name"], browser_version: a["browser-version"]},
});
if (!result.ok) throw Error(result.message);
