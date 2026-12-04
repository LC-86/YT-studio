/** 标注草稿的接口客户端。规则都在服务端，这里只发请求。 */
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
}

export const DESTINATION_LABEL: Record<Destination, string> = {
  "this-episode": "本期修改",
  "channel-rule": "频道规则建议",
};

async function call<T>(method: string, url: string, body?: unknown): Promise<T> {
  const res = await fetch(url, {
    method,
    headers: { "content-type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (res.status === 204) return undefined as T;
  const json = await res.json();
  if (!res.ok) throw new Error(json?.error?.message ?? `请求失败（${res.status}）`);
  return json as T;
}

const base = (sha: string) => `/api/videos/${sha}/draft`;

export const loadDraft = async (sha: string) => (await call<{ annotations: Annotation[] }>("GET", base(sha))).annotations;
export const createAnnotation = (sha: string, body: Partial<Annotation>) => call<Annotation>("POST", `${base(sha)}/annotations`, body);
// ?context= 让服务端知道这次改动是在哪个审片上下文里：带入标注的锁定只在有效的复审上下文里生效
export const patchAnnotation = (sha: string, contextId: string, id: string, body: Partial<Annotation>) =>
  call<Annotation>("PATCH", `${base(sha)}/annotations/${id}?context=${encodeURIComponent(contextId)}`, body);
export const deleteAnnotation = (sha: string, contextId: string, id: string) =>
  call<void>("DELETE", `${base(sha)}/annotations/${id}?context=${encodeURIComponent(contextId)}`);
