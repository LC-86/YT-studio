import { CHECK_LABEL, type CheckResult, type RecheckView } from "./recheck.ts";

interface Props {
  view: RecheckView;
  readOnly: boolean;
  onSeek: (frame: number) => void;
  onMark: (annotationId: string, result: CheckResult) => void;
}

/** 复审对照：上一份意见里的本期修改（旧文字 + Agent 的回应），点击跳到新版本的同一帧，逐条标已解决/仍有问题。 */
export function RecheckPanel({ view, readOnly, onSeek, onMark }: Props) {
  const left = view.items.filter((i) => i.result === null).length;
  return (
    <section className="recheck" data-testid="recheck-panel">
      <h2>复审：对照上一份意见（{view.items.length}）</h2>
      {view.items.length === 0 ? (
        <p className="hint" data-testid="recheck-empty">
          上一份意见没有本期修改标注，不需要核对。
        </p>
      ) : (
        <p className="hint" data-testid="recheck-left">
          {left === 0 ? "全部核对完了。" : `还有 ${left} 条没核对，全部标完才能提交。`}旧标注不会自动套到这个版本上，点击下面的帧号跳到新版本的同一位置查看。
        </p>
      )}
      {view.items.map((i) => (
        <div key={i.annotationId} className={`item recheck-item ${i.result ?? "todo"}`} data-testid="recheck-item">
          <button className="link" data-testid="recheck-jump" title="跳到新版本的同一帧" onClick={() => onSeek(i.jumpFrame)}>
            旧标注 帧 {i.startFrame}
            {i.jumpFrame !== i.startFrame ? `（新版本只有 ${i.jumpFrame + 1} 帧，跳到最后一帧 ${i.jumpFrame}）` : ""}
          </button>
          <p className="old-text" data-testid="recheck-old-text">
            {i.text}
          </p>
          <p className="response" data-testid="recheck-response">
            <span className="label">Agent 回应</span> {i.response}
          </p>
          <div className="row">
            {(["resolved", "unresolved"] as CheckResult[]).map((r) => (
              <button
                key={r}
                data-testid={`recheck-${r}`}
                className={i.result === r ? `chosen ${r}` : ""}
                aria-pressed={i.result === r}
                disabled={readOnly}
                onClick={() => onMark(i.annotationId, r)}
              >
                {CHECK_LABEL[r]}
              </button>
            ))}
          </div>
          {i.result === "unresolved" && <p className="hint">已带入这次的本期修改标注，可在下方标注里改写文字和位置。</p>}
        </div>
      ))}
    </section>
  );
}
