/** 复审对照的接口客户端。规则（全部标完才能提交、仍有问题时不能通过等）都在服务端。 */
export type CheckResult = "resolved" | "unresolved";

export interface RecheckItem {
  annotationId: string;
  text: string;
  startFrame: number;
  startSeconds: number | null;
  endFrame: number | null;
  response: string;
  /** 点击旧标注要跳到的新版本帧（新版本更短时是最后一帧），由服务端算。 */
  jumpFrame: number;
  result: CheckResult | null;
  carriedAnnotationId: string | null;
}

export interface RecheckView {
  active: boolean;
  previousReviewId: string | null;
  items: RecheckItem[];
}

export const CHECK_LABEL: Record<CheckResult, string> = { resolved: "已解决", unresolved: "仍有问题" };

export async function loadRecheck(sha: string, contextId: string): Promise<RecheckView> {
  const res = await fetch(`/api/videos/${sha}/recheck?context=${encodeURIComponent(contextId)}`);
  const body = await res.json();
  if (!res.ok) throw new Error(body?.error?.message ?? `读取复审对照失败（${res.status}）`);
  return body;
}

export async function putCheck(sha: string, contextId: string, annotationId: string, result: CheckResult | null): Promise<void> {
  const res = await fetch(`/api/videos/${sha}/recheck/${annotationId}?context=${encodeURIComponent(contextId)}`, {
    method: "PUT",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ result }),
  });
  if (!res.ok) throw new Error((await res.json().catch(() => null))?.error?.message ?? `保存核对结果失败（${res.status}）`);
}
