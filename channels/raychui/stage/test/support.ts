// 测试共用：v11 的数据改成按动作库取用小炸。
import {readFileSync} from "node:fs";
import path from "node:path";
import {type Route, routeSchema} from "../src/contract/schema";

export const ROOT = path.resolve(import.meta.dirname, "..");
export const readFixture = (dir: string, name: string) => JSON.parse(readFileSync(path.join(ROOT, "fixtures", dir, name), "utf8"));

/** v11 的路线原样，只把小炸的画面来源换成动作库（笔挂在做动作的那只手上） */
export const v11LibraryRouteRaw = () => {
  const r = readFixture("v11", "route.json");
  r.zig.source = {kind: "library", items: {pen: {src: "props/pen.png", dx: -14, dy: -18, width: 92, rotate: -8, transformOrigin: "14% 55%"}}};
  return r;
};

export const v11LibraryRoute = (): Route => routeSchema.parse(v11LibraryRouteRaw());
