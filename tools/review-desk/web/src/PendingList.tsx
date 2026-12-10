import type { PendingItem } from "./registrations.ts";

interface Props {
  items: PendingItem[] | null;
  error: string | null;
  busy: boolean;
  onWithdraw: (item: PendingItem) => void;
  onOpen: (item: PendingItem) => void;
}

/** 首页的待审版本列表：由交付成片的 Agent 登记，主编点一下就进入审片。 */
export function PendingList({ items, error, busy, onOpen, onWithdraw }: Props) {
  return (
    <section className="pending" data-testid="pending-list">
      <h2>待审版本</h2>
      {error && (
        <div role="alert" className="error" data-testid="pending-error">
          {error}
        </div>
      )}
      {items && items.length === 0 && (
        <p className="hint" data-testid="pending-empty">
          没有待审版本。Agent 登记后会出现在这里；也可以在下面手动选片。
        </p>
      )}
      {items && items.length > 0 && (
        <ul>
          {items.map((item) => (
            <li key={item.id} data-testid="pending-item">
              <b data-testid="pending-ticket">验收票 #{item.ticket}</b>
              <span className="path" title={item.videoPath}>
                {item.videoPath}
              </span>
              <span className="hint">校验值 {item.sha256.slice(0, 12)}… · 登记于 {new Date(item.registeredAt).toLocaleString()}</span>
              {item.videoMissing ? (
                <span className="error" data-testid="pending-missing">
                  视频文件找不到
                </span>
              ) : (
                <button className="primary" disabled={busy} data-testid="pending-open" onClick={() => onOpen(item)}>
                  审片
                </button>
              )}
              <button disabled={busy} onClick={() => onWithdraw(item)}>撤销登记</button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
