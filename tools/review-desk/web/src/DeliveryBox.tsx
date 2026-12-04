import { useState } from "react";
import { retryDelivery, type DeliveryView, type StepView } from "./delivery.ts";
import { VERDICT_LABEL } from "./reviews.ts";

const STEP_TEXT: Record<StepView["state"], string> = { done: "已完成", failed: "未成功", pending: "进行中", waiting: "等推送成功后进行" };

/** 一份验收意见的送达状态：两步各自的结果、未送达时的原因和重试按钮。 */
export function DeliveryBox({ delivery, onChange, title }: { delivery: DeliveryView; onChange: (d: DeliveryView) => void; title?: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const retry = async () => {
    setBusy(true);
    setError(null);
    try {
      onChange(await retryDelivery(delivery.reviewId));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className={`delivery ${delivery.delivered ? "ok" : "bad"}`} data-testid="delivery">
      {title && (
        <b>
          验收票 #{delivery.ticket} · {VERDICT_LABEL[delivery.verdict]}（{delivery.annotationCount} 条）
        </b>
      )}
      <p data-testid="delivery-state" className={delivery.delivered ? "" : "error-text"}>
        {delivery.delivered ? "已送达" : "未送达"}
      </p>
      <ul>
        <li data-testid="delivery-git" data-state={delivery.git.state}>
          ① Git 提交并推送{delivery.git.branch ? `（${delivery.git.remote}/${delivery.git.branch}）` : ""}：{STEP_TEXT[delivery.git.state]}
          {delivery.git.error && <div className="reason" data-testid="delivery-git-error">{delivery.git.error}</div>}
        </li>
        <li data-testid="delivery-comment" data-state={delivery.comment.state}>
          ② 验收票 #{delivery.ticket} 评论：{STEP_TEXT[delivery.comment.state]}
          {delivery.comment.error && <div className="reason" data-testid="delivery-comment-error">{delivery.comment.error}</div>}
        </li>
      </ul>
      {!delivery.delivered && (
        <button className="primary" data-testid="delivery-retry" disabled={busy} onClick={() => void retry()}>
          {busy ? "重试中…" : "重试（只补做没成功的步骤）"}
        </button>
      )}
      {error && (
        <div role="alert" className="error" data-testid="delivery-retry-error">
          {error}
        </div>
      )}
    </div>
  );
}

/** 首页入口：服务重启或换了页面之后，仍未送达的验收意见都在这里，可以重试。 */
export function UndeliveredList({ items, onChange }: { items: DeliveryView[]; onChange: (d: DeliveryView) => void }) {
  if (items.length === 0) return null;
  return (
    <section className="undelivered" data-testid="undelivered-list">
      <h2>未送达的验收意见（{items.length}）</h2>
      <p className="hint">记录都已保存；这里列出还没推送或没发评论的，点重试补做。</p>
      {items.map((d) => (
        <DeliveryBox key={d.reviewId} delivery={d} onChange={onChange} title />
      ))}
    </section>
  );
}
