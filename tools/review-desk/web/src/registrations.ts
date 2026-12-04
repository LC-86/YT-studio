/** 待审版本登记的接口客户端。规则都在服务端。 */
export interface PendingItem {
  id: string;
  ticket: number;
  sha256: string;
  videoPath: string;
  recordDir: string;
  repoPath: string;
  registeredAt: string;
  updatedAt: string;
  videoMissing: boolean;
}

export async function loadPending(): Promise<PendingItem[]> {
  const res = await fetch("/api/registrations");
  const body = await res.json();
  if (!res.ok) throw new Error(body?.error?.message ?? `读取待审列表失败（${res.status}）`);
  return body.registrations;
}

export const openRegistration = (id: string) => fetch(`/api/registrations/${id}/open`, { method: "POST", headers: { "content-type": "application/json" } });
