import { useState } from "react";
import { FOLLOWUP_LABEL, retryDelivery, retryFollowup, type DeliveryView, type FollowUpStep, type FollowUpView, type StepView } from "./delivery.ts";
import { VERDICT_LABEL } from "./reviews.ts";

const STEP_TEXT: Record<StepView["state"], string> = { done: "已完成", failed: "未成功", pending: "进行中", waiting: "等推送成功后进行", unknown: "结果不明（评论可能已经发出）" };

const HOOK_TEXT: Record<DeliveryView["hook"]["state"], string> = { done: "已完成", failed: "未成功", skipped: "已跳过（没有配置）", waiting: "等送达后进行" };

/** 一份验收意见的送达状态：两步和任务钩子各自的结果、没成功时的原因和重试按钮。 */
export function DeliveryBox({ delivery, onChange, title }: { delivery: DeliveryView; onChange: (d: DeliveryView) => void; title?: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const retry = async (confirmResend = false) => {
    setBusy(true);
    setError(null);
    try {
      onChange(await retryDelivery(delivery.reviewId, confirmResend));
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
        <li data-testid="delivery-hook" data-state={delivery.hook.state}>
          ③ 任务钩子：{delivery.delivered && delivery.hook.state === "waiting" ? "还没完成" : HOOK_TEXT[delivery.hook.state]}
          {delivery.hook.error && <div className="reason" data-testid="delivery-hook-error">{delivery.hook.error}</div>}
        </li>
      </ul>
      {(!delivery.delivered || delivery.hook.state === "failed" || delivery.hook.state === "waiting") && (
        <button className="primary" data-testid="delivery-retry" disabled={busy} onClick={() => void retry()}>
          {busy ? "重试中…" : "重试（只补做没成功的步骤）"}
        </button>
      )}
      {!delivery.delivered && delivery.comment.needsConfirm && (
        <button data-testid="delivery-confirm-resend" disabled={busy} onClick={() => void retry(true)} title="上次发评论超时或中断，结果不明；先查票下有没有，查不到才会再发。确认它没发出再点">
          确认再发一次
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

/** 落盘后没做完的后续步骤：列出哪些没做完和原因，点重试补做。记录本身已经保存。 */
export function FollowUpBox({ followUp, onChange }: { followUp: FollowUpView; onChange: (f: FollowUpView) => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const undone = (Object.keys(FOLLOWUP_LABEL) as FollowUpStep[]).filter((s) => !followUp.steps[s]);
  const retry = async () => {
    setBusy(true);
    setError(null);
    try {
      onChange(await retryFollowup(followUp.reviewId));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="delivery bad" data-testid="followup">
      <b>{followUp.ticket !== null ? `验收票 #${followUp.ticket} 的验收意见` : "手动选片的验收意见"}：记录已保存，但后续步骤没做完</b>
      <ul>
        {undone.map((s) => (
          <li key={s} data-testid="followup-step" data-step={s}>
            {FOLLOWUP_LABEL[s]}：未完成
            {followUp.errors[s] && <div className="reason">{followUp.errors[s]}</div>}
          </li>
        ))}
        {undone.length === 0 && <li>全部做完了。</li>}
      </ul>
      <p className="hint">
        记录文件：<code>{followUp.recordPath}</code>
      </p>
      {!followUp.complete && (
        <button className="primary" data-testid="followup-retry" disabled={busy} onClick={() => void retry()}>
          {busy ? "重试中…" : "重试（补做没做完的步骤）"}
        </button>
      )}
      {error && (
        <div role="alert" className="error">
          {error}
        </div>
      )}
    </div>
  );
}

/** 首页入口：服务重启或换了页面之后，仍未送达的、或落盘后没做完的验收意见都在这里，可以重试。 */
export function UndeliveredList({ items, followUps = [], onChange }: { items: DeliveryView[]; followUps?: FollowUpView[]; onChange: (d?: DeliveryView) => void }) {
  if (items.length === 0 && followUps.length === 0) return null;
  return (
    <section className="undelivered" data-testid="undelivered-list">
      <h2>未送达 / 待补做的验收意见（{items.length + followUps.length}）</h2>
      <p className="hint">记录都已保存；这里列出还没推送、没发评论的、任务钩子没成功的，以及落盘后有步骤没做完的，点重试补做。</p>
      {followUps.map((f) => (
        <FollowUpBox key={f.reviewId} followUp={f} onChange={() => onChange()} />
      ))}
      {items.map((d) => (
        <DeliveryBox key={d.reviewId} delivery={d} onChange={onChange} title />
      ))}
    </section>
  );
}
