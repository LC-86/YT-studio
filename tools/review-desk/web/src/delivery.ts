/** 送达（Git 推送 + 验收票评论）的接口客户端。规则都在服务端。 */
export interface StepView {
  /** unknown：发评论的结果不明（超时、被终止、连接中断），评论可能已经发出。 */
  state: "done" | "failed" | "pending" | "waiting" | "unknown";
  error: string | null;
  code?: string;
}
export interface DeliveryView {
  reviewId: string;
  ticket: number;
  verdict: "approved" | "needs-revision";
  annotationCount: number;
  submittedAt: string;
  recordPath: string;
  relPath: string | null;
  delivered: boolean;
  git: StepView & { commit: string | null; branch: string | null; remote: string | null };
  comment: StepView & { needsConfirm: boolean };
  hook: { state: "done" | "failed" | "skipped" | "waiting"; error: string | null };
}

/** 记录落盘之后没做完的后续步骤（清草稿、移出待审、记下待送达、截图）。 */
export type FollowUpStep = "draft" | "registration" | "delivery" | "screenshots";
export interface FollowUpView {
  reviewId: string;
  kind: "manual" | "registered";
  ticket: number | null;
  recordPath: string;
  steps: Record<FollowUpStep, boolean>;
  errors: Partial<Record<FollowUpStep, string>>;
  complete: boolean;
}
export const FOLLOWUP_LABEL: Record<FollowUpStep, string> = { draft: "清空草稿", registration: "移出待审列表", delivery: "记下待送达", screenshots: "截图" };

async function json(res: Response) {
  const body = await res.json();
  if (!res.ok) throw new Error(body?.error?.message ?? `请求失败（${res.status}）`);
  return body;
}

export const loadUndelivered = async (): Promise<DeliveryView[]> => (await json(await fetch("/api/deliveries"))).deliveries;
/** confirmResend：主编确认“上次发评论结果不明、查不到、确认它没发出”，才会再发一次。 */
export const retryDelivery = async (id: string, confirmResend = false): Promise<DeliveryView> =>
  json(await fetch(`/api/deliveries/${id}/retry`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ confirmResend }) }));
export const loadFollowups = async (): Promise<FollowUpView[]> => (await json(await fetch("/api/followups"))).followups;
export const retryFollowup = async (id: string): Promise<FollowUpView> =>
  json(await fetch(`/api/followups/${id}/retry`, { method: "POST", headers: { "content-type": "application/json" } }));
export const loadGithubStatus = async (): Promise<{ loggedIn: boolean; message: string }> => json(await fetch("/api/github/status"));
