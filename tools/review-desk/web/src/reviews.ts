import type { DeliveryView, FollowUpView } from "./delivery.ts";
import type { Annotation } from "./drafts.ts";
import type { PendingEdit } from "./edits.ts";

/** 提交验收意见的接口客户端。规则都在服务端，这里只发请求并把拒绝原因带回来。 */
export type Verdict = "approved" | "needs-revision";

export const VERDICT_LABEL: Record<Verdict, string> = {
  approved: "通过",
  "needs-revision": "需返修",
};

export interface ReviewResult {
  id: string;
  verdict: Verdict;
  submittedAt: string;
  recordPath: string;
  recordDir: string;
  /** 落盘的记录（成功后界面只读展示以它为准）。 */
  record: { annotations: Annotation[]; edits?: (PendingEdit & { file: string })[] };
  screenshotErrors: { annotationId: string; message: string }[];
  /** 从待审列表进入的提交才有：Git 推送与评论的送达状态；手动选片为 null。 */
  delivery?: DeliveryView | null;
  /** 落盘后的后续步骤（清草稿、移出待审、记下待送达、截图）是否都做完了；没做完的在首页“待补做”里可重试。 */
  followUps?: FollowUpView;
}

export interface RejectedAnnotation {
  id: string;
  startFrame: number;
  startSeconds: number;
}

export class SubmitError extends Error {
  constructor(
    public code: string,
    message: string,
    public annotations: RejectedAnnotation[] = [],
  ) {
    super(message);
  }
}

export async function submitReview(sha: string, contextId: string, draftRevision: number, verdict: Verdict): Promise<ReviewResult> {
  const res = await fetch(`/api/videos/${sha}/reviews`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ verdict, contextId, draftRevision }),
  });
  const json = await res.json();
  if (!res.ok) {
    const e = json?.error;
    throw new SubmitError(e?.code ?? "error", e?.message ?? `提交失败（${res.status}）`, e?.details?.annotations ?? []);
  }
  return json as ReviewResult;
}
