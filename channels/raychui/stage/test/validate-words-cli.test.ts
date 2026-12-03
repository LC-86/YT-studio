// 逐词时间表可以先于画布布局和路线单独交付（第 05 步），所以要能单独校验。
import {spawnSync} from "node:child_process";
import {mkdtempSync, readFileSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";

const ROOT = path.resolve(import.meta.dirname, "..");
const WORDS = path.join(ROOT, "fixtures/v11/words.json");

const validateWords = (file: string) =>
  spawnSync("npx", ["tsx", "scripts/validate.ts", "--words", file], {cwd: ROOT, encoding: "utf8"});

const writeWords = (mutate: (d: any) => void) => {
  const d = JSON.parse(readFileSync(WORDS, "utf8"));
  mutate(d);
  const file = path.join(mkdtempSync(path.join(tmpdir(), "stage-words-")), "words.json");
  writeFileSync(file, JSON.stringify(d));
  return file;
};

describe("只校验逐词时间表", () => {
  it("合法时退出码 0，报出句数和词数", () => {
    const r = validateWords(WORDS);
    expect(r.status).toBe(0);
    expect(r.stdout).toMatch(/合法：\d+ 句 \d+ 词/);
  });

  it("词时间倒序：报出位置，退出码非 0", () => {
    const file = writeWords((d) => {
      d.sentences[1].lines[0][2].start = d.sentences[1].lines[0][1].start - 0.05;
    });
    const r = validateWords(file);
    expect(r.status).not.toBe(0);
    expect(r.stderr).toMatch(/words\.json › sentences\[1\]\.lines\[0\]\[2\]\.start：.*倒序/);
  });
});
