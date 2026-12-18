import { serveAudio } from "../audio-compare.ts";
import { readJson, sendJson } from "../http.ts";
import { MediaError } from "../media.ts";
import type { Route } from "./context.ts";

/** 待审版本登记：登记命令和网页首页都只经这组接口工作。 */
export const registrationRoutes: Route = async (ctx, req, res, url) => {
  const path = url.pathname;
  if (path === "/api/registrations") {
    if (req.method === "POST") {
      const { registration, created } = await ctx.registrations.register(await readJson(req));
      sendJson(res, created ? 201 : 200, ctx.registrations.view(registration));
      return true;
    }
    if (req.method === "GET") {
      sendJson(res, 200, { registrations: ctx.registrations.list(url.searchParams.get("status") === "all") });
      return true;
    }
    return false;
  }
  const audio = /^\/api\/registrations\/(reg-\d+-[a-f0-9]{12})\/audio-compare\/(.+)$/.exec(path);
  if (audio && (req.method === "GET" || req.method === "HEAD")) {
    const reg = ctx.registrations.get(audio[1]);
    if (!reg?.audioCompareHtmlPath || ctx.registrations.view(reg).status === "withdrawn")
      throw new MediaError("audio_not_found", "未登记声音对比页", 404);
    serveAudio(req, res, reg.audioCompareHtmlPath, audio[2]);
    return true;
  }
  const withdraw = /^\/api\/registrations\/(reg-\d+-[a-f0-9]{12})\/withdraw$/.exec(path);
  if (withdraw && req.method === "POST") {
    const id = withdraw[1];
    if (ctx.submissions.hasRegistration(id)) throw new MediaError("review_exists", "该登记已有提交日志，不能撤销", 409);
    sendJson(res, 200, ctx.registrations.withdraw(id));
    return true;
  }
  const m = /^\/api\/registrations\/([\w-]+)\/open$/.exec(path);
  if (m && req.method === "POST") {
    const reg = ctx.registrations.get(m[1]);
    if (!reg) throw new MediaError("registration_not_found", "没有这条登记", 404);
    ctx.registrations.assertActive(reg.id);
    const video = await ctx.openRegistered(reg); // 含这次审片上下文标识 contextId
    sendJson(res, 200, { video, registration: ctx.registrations.view(reg) });
    return true;
  }
  return false;
};
