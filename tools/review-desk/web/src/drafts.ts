/** 标注草稿的接口客户端。规则都在服务端，这里只发请求。写草稿要带“基于的修订号”，响应头带回写入后的修订号。 */
export type Destination = "this-episode" | "channel-rule";

export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Annotation {
  id: string;
  startFrame: number;
  startSeconds: number;
  endFrame: number | null;
  endSeconds: number | null;
  rect: Rect | null;
  text: string;
  destination: Destination;
  /** 起始帧所在的口播句子原文；服务端填入，没有时为 null。 */
  spokenSentence: string | null;
  /** 复审：从“仍有问题”的旧标注带入时，旧标注的 id；否则 null。带入的标注在有效的复审上下文里不能改去向、不能单独删除。 */
  carriedFrom: string | null;
  /** 没有上下文索引时为 null。 */
  context?: FrameContext | null;
}

/** 起点帧那一刻画面里有什么（服务端按上下文索引算，只读）；这里只列网页要显示的字段。 */
export interface FrameContext {
  station: string | null;
  camera: { kind: "hold" | "move" } | null;
  recent: { id: string }[];
  inRect: string[];
}

export const DESTINATION_LABEL: Record<Destination, string> = {
  "this-episode": "本期修改",
  "channel-rule": "频道规则建议",
};

/** 请求失败：status 为 0 表示没有连上服务（网络问题），其余是服务返回的状态码。 */
export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public code: string,
    /** 服务端 error.details（如改前值冲突时的当前值）。 */
    public details?: unknown,
  ) {
    super(message);
  }
  /** 值得重试、内容应当保留的失败：没连上、服务内部错误。4xx 是服务端按规则拒绝，重试没有用。 */
  get retryable() {
    return this.status === 0 || this.status >= 500;
  }
}

export async function call<T>(method: string, url: string, body?: unknown): Promise<{ data: T; revision: number | null }> {
  let res: Response;
  try {
    res = await fetch(url, {
      method,
      headers: { "content-type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (e) {
    throw new ApiError(`没有连上审片工作台服务（${(e as Error).message}）`, 0, "network");
  }
  const rev = res.headers.get("x-draft-revision");
  const revision = rev === null ? null : Number(rev);
  if (res.status === 204) return { data: undefined as T, revision };
  const json = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(json?.error?.message ?? `请求失败（${res.status}）`, res.status, json?.error?.code ?? "error", json?.error?.details);
  return { data: json as T, revision };
}

const base = (sha: string) => `/api/videos/${sha}/draft`;
/** opId 是客户端生成的操作标识：服务端据此识别“已经写成功、只是回执丢了”的重试，不重复应用也不报陈旧。 */
const q = (contextId: string, baseRevision: number, opId: string) =>
  `?context=${encodeURIComponent(contextId)}&baseRevision=${baseRevision}&opId=${encodeURIComponent(opId)}`;

export interface DraftView {
  revision: number;
  annotations: Annotation[];
}
export const loadDraft = async (sha: string): Promise<DraftView> => (await call<DraftView>("GET", base(sha))).data;
export const createAnnotation = (sha: string, contextId: string, baseRevision: number, opId: string, body: Partial<Annotation>) =>
  call<Annotation>("POST", `${base(sha)}/annotations${q(contextId, baseRevision, opId)}`, body);
// ?context= 让服务端知道这次改动是在哪个审片上下文里：带入标注的锁定只在有效的复审上下文里生效
export const patchAnnotation = (sha: string, contextId: string, baseRevision: number, opId: string, id: string, body: Partial<Annotation>) =>
  call<Annotation>("PATCH", `${base(sha)}/annotations/${id}${q(contextId, baseRevision, opId)}`, body);
export const deleteAnnotation = (sha: string, contextId: string, baseRevision: number, opId: string, id: string) =>
  call<void>("DELETE", `${base(sha)}/annotations/${id}${q(contextId, baseRevision, opId)}`);

/** “在这里继续编辑”：重新取得这个版本的编辑权（后开的接管），之后要重新载入完整草稿。 */
export const acquireEdit = (sha: string, contextId: string) => call<{ ok: true }>("POST", `/api/videos/${sha}/edit`, { contextId });
