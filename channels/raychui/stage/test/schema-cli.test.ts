import {execFileSync, spawnSync} from "node:child_process";
import {expect, test} from "vitest";

test("schema exports all contracts or one selected JSON Schema", () => {
  const read = (...args: string[]) => JSON.parse(execFileSync("npm",
    ["run", "--silent", "schema", "--", ...args], {encoding: "utf8"}));
  const all = read();
  expect(Object.keys(all)).toEqual(["layout", "route", "words", "source", "shortSpec"]);
  for (const name of Object.keys(all)) expect(all[name].$schema).toContain("json-schema.org");
  expect(read("--only", "words")).toEqual(all.words);
}, 15000);

test("software Chrome requires explicit opt-in outside vitest", () => {
  const run = (vitest: string, ...args: string[]) => spawnSync(process.execPath,
    ["--import", "tsx", "scripts/render.ts", ...args], {encoding: "utf8",
      env: {...process.env, VITEST: vitest, RAYCHUI_RENDER_CHROME_MODE: "chrome-for-testing"}}).stderr;
  expect(run("")).toContain("--allow-software-chrome");
  expect(run("", "--allow-software-chrome")).toContain("用法");
  expect(run("true")).toContain("用法");
}, 15000);
