import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { episodeSuite, LINES, TYPO } from "./support/episode.ts";

const suite = episodeSuite();
afterAll(() => suite.close());

describe("底座格式时间表", () => {
  it("视频旁的句子直接用文件里的句（不按标点归并）", async () => {
    const path = join(suite.work, "base-words.json");
    const w = (text: string, start: number) => ({ text, start, end: start + 0.2 });
    writeFileSync(
      path,
      JSON.stringify({ version: 1, sentences: [{ start: 0, end: 1, lines: [[w("One.", 0.1), w("Two.", 0.4)], [w("three", 0.7)]] }, { start: 1, end: 2, lines: [[w("four", 1.1)]] }] }),
    );
    const t = await suite.boot();
    await t.open();
    await t.call("PUT", `/api/videos/${t.sha}/transcript`, { path });
    const view = await (await t.call("GET", `/api/videos/${t.sha}/transcript`)).json();
    expect(view.sentences).toEqual([{ text: "One. Two. three", start: 0, end: 1 }, { text: "four", start: 1, end: 2 }]);

    writeFileSync(path, JSON.stringify({ version: 1, sentences: [{ start: 0, end: 1, lines: [] }] }));
    const bad = await (await t.call("GET", `/api/videos/${t.sha}/transcript`)).json();
    expect(bad.status).toBe("error");
  });
});

describe("改动校验", () => {
  it("换字：after 必须非空、不含换行、首尾无空白；指针和种类要对得上", async () => {
    const t = await suite.boot();
    const context = await t.open();
    for (const after of ["", " receive", "receive ", "re\nceive", "re\u2028ceive", 3, null]) {
      const r = await t.edit(context, TYPO, "recieve", after);
      expect([after, r.status, r.body.error.code]).toEqual([after, 400, "invalid_edit"]);
    }
    for (const body of [
      { kind: "caption-time", pointer: TYPO, before: "recieve", after: "x" },
      { kind: "caption-text", pointer: "/sentences/0/start", before: 0, after: "x" },
      { kind: "caption-text", pointer: LINES, before: "recieve", after: "x" },
    ]) {
      expect((await t.write("PUT", "draft/edits", context, body)).body.error.code).toBe("invalid_edit");
    }
    // 指到不存在的词：按改前值对不上处理，当前值为 null
    const missing = await t.edit(context, "/sentences/9/lines/0/0/text", "x", "y");
    expect(missing.body.error).toMatchObject({ code: "edit_preimage_mismatch", details: { edits: [{ current: null }] } });
    expect((await t.draft()).edits).toBeUndefined();
  });

  it("分行：1–3 行、每行至少一个词、总词数不变", async () => {
    const t = await suite.boot();
    const context = await t.open();
    for (const after of [[], [5, 0], [1, 1, 1, 2], [3, 3], [4], [2.5, 2.5], "5", [6, -1]]) {
      const r = await t.edit(context, LINES, [3, 2], after);
      expect([after, r.body.error?.code]).toEqual([after, "invalid_edit"]);
    }
    expect((await t.edit(context, LINES, [4, 1], [2, 3])).body.error.code).toBe("edit_preimage_mismatch");
    expect((await t.edit(context, LINES, [3, 2], [5])).status).toBe(200);
  });
});
