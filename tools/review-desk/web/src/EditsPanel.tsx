import { ConflictPrompt, type CaptionEdits } from "./CaptionEditor.tsx";
import { sentenceOf, type Captions, type CaptionSentence, type EditInput, type EditValue } from "./edits.ts";

/** 一条改动给人看的样子：改字就是两个词；分行把这一句按改前、改后的词数摆出来，“/”是换行。 */
export function describeEdit(e: EditInput, sentence: CaptionSentence | undefined): { before: string; after: string } {
  if (e.kind === "caption-text") return { before: String(e.before), after: String(e.after) };
  const words = sentence?.lines.flat().map((w) => w.text);
  const show = (v: EditValue) => {
    const counts = v as number[];
    if (!words) return `${counts.join("+")} 个词`;
    let used = 0;
    return counts.map((n) => words.slice(used, (used += n)).join(" ")).join(" / ");
  };
  return { before: show(e.before), after: show(e.after) };
}

interface Props {
  captions: Captions;
  edits: CaptionEdits;
  readOnly: boolean;
  onSeekSentence: (s: CaptionSentence) => void;
}

export function EditsPanel({ captions, edits, readOnly, onSeekSentence }: Props) {
  // 新建时就被拒绝的改动不在草稿里，单独列出来，让主编决定
  const rejectedOnly = edits.conflicts.filter((c) => !c.editId && !captions.edits.some((e) => e.pointer === c.pointer));
  return (
    <section className="edits" data-testid="edits-panel">
      <h2>直接改动（{captions.edits.length}）</h2>
      {captions.edits.length === 0 && rejectedOnly.length === 0 && <p className="hint">按 C 或点“改字幕”，直接改当前这句的错字和分行。提交意见时一起生效。</p>}
      {captions.edits.map((e) => {
        const sentence = captions.sentences[sentenceOf(e.pointer)];
        const shown = describeEdit(e, sentence);
        const conflict = edits.conflicts.find((c) => c.pointer === e.pointer);
        return (
          <div key={e.id} className="item" data-testid="edit-item">
            <div className="row">
              <button className="link" disabled={!sentence} onClick={() => sentence && onSeekSentence(sentence)}>
                第 {sentenceOf(e.pointer) + 1} 句
              </button>
              <span className="hint">{e.kind === "caption-text" ? "改字" : "分行"}</span>
              <button className="danger" data-testid="edit-undo" disabled={readOnly || edits.busy} onClick={() => edits.remove(e.id)}>
                撤销
              </button>
            </div>
            <p className="change" data-testid="edit-change">
              <del>{shown.before}</del> → <ins>{shown.after}</ins>
            </p>
            {conflict && <ConflictPrompt conflict={conflict} edits={edits} readOnly={readOnly} testid="edit-conflict" />}
          </div>
        );
      })}
      {rejectedOnly.map((c) => (
        <div key={c.pointer} className="item">
          <span className="hint">第 {sentenceOf(c.pointer) + 1} 句（还没记下）</span>
          <ConflictPrompt conflict={c} edits={edits} readOnly={readOnly} testid="edit-conflict" />
        </div>
      ))}
      {captions.otherEdits > 0 && (
        <p className="hint" data-testid="other-edits">
          草稿里另有 {captions.otherEdits} 条对别的数据目录的改动。
        </p>
      )}
      {captions.edits.length + captions.otherEdits > 0 && (
        <button data-testid="discard-edits" disabled={readOnly || edits.busy} onClick={edits.discard}>
          放弃全部改动
        </button>
      )}
      {edits.notice && (
        <div role="alert" className="error" data-testid="edit-notice">
          {edits.notice}
        </div>
      )}
    </section>
  );
}
