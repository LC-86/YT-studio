import { useState } from "react";
import { DeliveryBox, FollowUpBox } from "./DeliveryBox.tsx";
import type { DeliveryView, FollowUpView } from "./delivery.ts";
import type { Annotation } from "./drafts.ts";
import { describeEdit } from "./EditsPanel.tsx";
import { submitReview, SubmitError, VERDICT_LABEL, type RejectedAnnotation, type ReviewResult, type Verdict } from "./reviews.ts";

interface Props {
  sha256: string;
  /** 审片上下文标识：提交带上它，目的地由它决定。 */
  contextId: string;
  annotations: Annotation[];
  /** 复审时还没核对的旧标注条数（0 或不是复审）。服务端同样拒绝没标完的提交。 */
  unchecked?: number;
  /** 本页失去了编辑权：不能提交。 */
  blocked?: boolean;
  /** 这次提交会直接改动几处（字幕）。 */
  editCount?: number;
  /** 点提交：冻结界面，把还没发出的改动存好，全部确认落盘后返回草稿修订号；保存失败就抛错（不提交）。 */
  beginSubmit: () => Promise<number>;
  /** 提交没有成功：解除冻结。 */
  endSubmit: () => void;
  /** 提交被服务端拒绝时（带错误码），让页面按需重新读草稿。 */
  onSubmitFailed?: (code: string) => void;
  submitted: ReviewResult | null;
  onSubmitted: (r: ReviewResult) => void;
  onStartAnother: () => void;
  onFocusAnnotation: (id: string) => void;
  /** 送达状态变了（例如重试成功）。 */
  onDeliveryChange?: (d: DeliveryView) => void;
  /** 落盘后没做完的步骤重试之后。 */
  onFollowUpChange?: (f: FollowUpView) => void;
}

export function SubmitPanel({ sha256, contextId, annotations, unchecked = 0, blocked = false, editCount = 0, beginSubmit, endSubmit, onSubmitFailed, submitted, onSubmitted, onStartAnother, onFocusAnnotation, onDeliveryChange, onFollowUpChange }: Props) {
  const [verdict, setVerdict] = useState<Verdict | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [rejected, setRejected] = useState<RejectedAnnotation[]>([]);

  const fixes = annotations.filter((a) => a.destination === "this-episode").length;
  const approvedBlocked = fixes > 0;
  const chosen = approvedBlocked && verdict === "approved" ? null : verdict; // 出现本期修改后，之前选的“通过”作废

  if (submitted) {
    return (
      <section className="submit done" data-testid="submit-done">
        <h2>已提交：{VERDICT_LABEL[submitted.verdict]}</h2>
        <p>这份验收意见已定稿，不能再修改。</p>
        <p>
          记录文件：<code data-testid="record-path">{submitted.recordPath}</code>
        </p>
        {submitted.record.edits && submitted.record.edits.length > 0 && (
          <div data-testid="submitted-edits">
            <p>
              直接改动 {submitted.record.edits.length} 处，和记录在同一次提交里写进期目录的 <code>{submitted.record.edits[0].file}</code> 和 <code>edits.jsonl</code>：
            </p>
            <ul>
              {submitted.record.edits.map((e) => {
                const shown = describeEdit(e, undefined);
                return (
                  <li key={e.id}>
                    <del>{shown.before}</del> → <ins>{shown.after}</ins>
                  </li>
                );
              })}
            </ul>
          </div>
        )}
        {submitted.screenshotErrors.length > 0 && (
          <div role="alert" className="error" data-testid="screenshot-errors">
            记录已保存，但有 {submitted.screenshotErrors.length} 张截图没有生成：{submitted.screenshotErrors[0].message}
          </div>
        )}
        {submitted.followUps && !submitted.followUps.complete && (
          <FollowUpBox followUp={submitted.followUps} onChange={(f) => onFollowUpChange?.(f)} />
        )}
        {submitted.delivery ? (
          <DeliveryBox delivery={submitted.delivery} onChange={(d) => onDeliveryChange?.(d)} />
        ) : (
          <p className="hint" data-testid="no-delivery">
            手动选片：记录只存在视频旁边，没有做 Git 提交，也没有发评论。
          </p>
        )}
        <button
          data-testid="start-another"
          onClick={() => {
            setVerdict(null);
            setError(null);
            setRejected([]);
            onStartAnother();
          }}
        >
          对这个版本再提交一份
        </button>
      </section>
    );
  }

  const submit = async () => {
    if (!chosen) return;
    setBusy(true);
    setError(null);
    setRejected([]);
    try {
      const revision = await beginSubmit(); // 冻结 → 发出未发的改动 → 确认落盘；保存失败在这里抛错，不会提交
      try {
        onSubmitted(await submitReview(sha256, contextId, revision, chosen));
      } catch (e) {
        endSubmit();
        throw e;
      }
    } catch (e) {
      if (e instanceof SubmitError) onSubmitFailed?.(e.code);
      setError((e as Error).message);
      if (e instanceof SubmitError && e.annotations.length > 0) {
        setRejected(e.annotations);
        onFocusAnnotation(e.annotations[0].id);
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="submit" data-testid="submit-panel">
      <h2>提交验收意见</h2>
      <div className="verdicts" role="radiogroup" aria-label="结论">
        <label className={approvedBlocked ? "disabled" : ""}>
          <input
            type="radio"
            name="verdict"
            data-testid="verdict-approved"
            disabled={approvedBlocked || busy}
            checked={chosen === "approved"}
            onChange={(e) => {
              setVerdict("approved");
              e.target.blur();
            }}
          />
          {VERDICT_LABEL.approved}
        </label>
        <label>
          <input
            type="radio"
            name="verdict"
            data-testid="verdict-needs-revision"
            disabled={busy}
            checked={chosen === "needs-revision"}
            onChange={(e) => {
              setVerdict("needs-revision");
              e.target.blur();
            }}
          />
          {VERDICT_LABEL["needs-revision"]}
        </label>
      </div>
      {approvedBlocked && (
        <p className="hint" data-testid="approve-blocked">
          还有 {fixes} 条“本期修改”标注，不能选“通过”。
        </p>
      )}
      {editCount > 0 && (
        <p data-testid="submit-edits">将直接改动 {editCount} 处（字幕），提交时一起写进文件。</p>
      )}
      <button className="primary" data-testid="submit" disabled={!chosen || busy || unchecked > 0 || blocked} onClick={() => void submit()}>
        {busy ? "提交中…" : "提交"}
      </button>
      {!chosen && <span className="hint"> 先选结论</span>}
      {blocked && (
        <p className="hint" data-testid="lost-blocked">
          这个版本已在另一个页面打开，本页只读：先点“在这里继续编辑”（会重新载入完整草稿），才能提交。
        </p>
      )}
      {unchecked > 0 && (
        <p className="hint" data-testid="unchecked-blocked">
          上一份意见还有 {unchecked} 条没核对，全部标完才能提交。
        </p>
      )}
      {error && (
        <div role="alert" className="error" data-testid="submit-error">
          {error}
          {rejected.length > 0 && (
            <ul>
              {rejected.map((r) => (
                <li key={r.id}>
                  <button className="link" onClick={() => onFocusAnnotation(r.id)}>
                    帧 {r.startFrame} · {r.startSeconds.toFixed(2)} 秒
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}
