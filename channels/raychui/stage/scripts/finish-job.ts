import path from "node:path";
import {parseArgs} from "node:util";
import {finishJob} from "./lib/video-job";
import {useWorkTmp} from "../../../../tools/workdir/work-root";

const {values: a} = parseArgs({options: {job: {type: "string"}, audio: {type: "string"}, out: {type: "string"}, epoch: {type: "string"}}});
if (!a.job) throw Error("需要 --job <任务目录>");
const tmp = useWorkTmp("finish-");
try {
  await finishJob(path.resolve(a.job), path.resolve(a.out ?? "final.mp4"), a.audio, a.epoch ? Number(a.epoch) : undefined);
} finally {
  tmp.done();
}
