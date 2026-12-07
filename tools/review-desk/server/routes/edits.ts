import { captionView } from "../captions.ts";
import type { Draft } from "../drafts.ts";
import { checkEpisodeData, episodePaths, readWords, upsertEdit } from "../edits.ts";
import { readJson, sendJson } from "../http.ts";
import { acquireLease, leasePath, releaseLease } from "../lease.ts";
import { MediaError } from "../media.ts";
import type { Route } from "./context.ts";

/**
 * 直接改动：只有登记带了本期数据目录的审片上下文可用。这里只写草稿和租约，文件在提交时才写。
 * 写接口和草稿写同一套规则（context、baseRevision、opId、编辑权）。
 */
export const editRoutes: Route = async (ctx, req, res, url) => {
  const m = /^\/api\/videos\/([0-9a-f]{64})\/(captions|draft\/edits|draft\/edits\/discard|draft\/edits\/([\w-]+)|lease\/heartbeat)$/.exec(url.pathname);
  if (!m) return false;
  const [, sha, what, id] = m;
  const action =
    what === "captions" && req.method === "GET" ? "captions"
    : what === "draft/edits" && req.method === "PUT" ? "put"
    : what === "draft/edits/discard" && req.method === "POST" ? "discard"
    : what === "lease/heartbeat" && req.method === "POST" ? "heartbeat"
    : id && req.method === "DELETE" ? "delete"
    : null;
  if (!action) return false;

  const info = (await ctx.resolveVideo(sha))?.info;
  const contextId = url.searchParams.get("context");
  if (!contextId) throw new MediaError("context_required", "这个请求必须带 context（打开视频时返回的审片上下文标识）", 400);
  const { registration: reg } = ctx.resolveContext(contextId, sha);
  if (action !== "captions") ctx.editors.check(sha, contextId);
  if (!reg?.episodeDataDir) throw new MediaError("edits_unavailable", "这个版本不能直接改：只有登记时带了本期数据目录（--episode-data）、从待审列表进入的版本可以", 409);
  const dataDir = reg.episodeDataDir;
  checkEpisodeData(dataDir, reg.repoPath);
  const lease = () => leasePath(reg.repoPath, episodePaths(dataDir).episodeDir);
  const take = () => acquireLease(lease(), { contextId, registrationId: reg.id });
  const mine = (draft: Draft) => (draft.editsDataDir === dataDir ? (draft.edits ?? []) : []);
  const revisionHeader = () => ({ "x-draft-revision": ctx.drafts.revisionOf(sha) });

  if (action === "captions") {
    const draft = ctx.drafts.get(sha, info);
    const edits = mine(draft);
    // edits：这个数据目录的待写改动（页面列“直接改动”用）；otherEdits：草稿里属于别的数据目录的条数
    const body = { revision: draft.revision, sentences: captionView(readWords(dataDir).sentences, edits), edits, otherEdits: (draft.edits?.length ?? 0) - edits.length };
    sendJson(res, 200, body, { "x-draft-revision": draft.revision });
    return true;
  }
  if (action === "heartbeat") {
    // 有待写改动且页面仍持有编辑权才续期
    const holding = mine(ctx.drafts.get(sha, info)).length > 0;
    sendJson(res, 200, holding ? { held: true, heartbeat: take().heartbeat } : { held: false });
    return true;
  }

  const rawBase = url.searchParams.get("baseRevision");
  const baseRevision = rawBase === null ? undefined : /^\d+$/.test(rawBase) ? Number(rawBase) : Number.NaN;
  const w = { baseRevision, opId: url.searchParams.get("opId") ?? undefined };
  ctx.drafts.get(sha, info); // 没打开过、也没有草稿的版本：先 404
  const release = () => {
    if (mine(ctx.drafts.get(sha, info)).length === 0) releaseLease(lease(), reg.id);
  };

  if (action === "put") {
    const body = await readJson(req);
    const result = ctx.drafts.changeEdits(sha, info, w, { kind: "edit-put", target: "", payload: body }, (draft) => {
      if (draft.edits?.length && draft.editsDataDir !== dataDir)
        throw new MediaError("edits_unavailable", `草稿里还有对另一个数据目录的改动（${draft.editsDataDir}）。请在那条登记里提交，或先放弃全部改动`, 409);
      const next = upsertEdit(draft.edits ?? [], readWords(dataDir).sentences, body);
      if (next.edits.length > 0) take(); // 第一条待写改动取得租约；被别处占着就整个拒绝
      draft.edits = next.edits;
      draft.editsDataDir = dataDir;
      return { edit: next.edit };
    });
    release();
    sendJson(res, 200, result, revisionHeader());
    return true;
  }
  if (action === "delete") {
    ctx.drafts.changeEdits(sha, info, w, { kind: "edit-delete", target: id!, payload: null }, (draft) => {
      if (!mine(draft).some((e) => e.id === id)) throw new MediaError("edit_not_found", "没有这条待写改动", 404);
      draft.edits = draft.edits!.filter((e) => e.id !== id);
      return null;
    });
    release();
    res.writeHead(204, revisionHeader());
    res.end();
    return true;
  }
  ctx.drafts.changeEdits(sha, info, w, { kind: "edit-discard", target: "", payload: null }, (draft) => {
    draft.edits = [];
    return null;
  });
  release();
  res.writeHead(204, revisionHeader());
  res.end();
  return true;
};
