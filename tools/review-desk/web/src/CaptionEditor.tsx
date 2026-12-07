import { useCallback, useEffect, useState } from "react";
import { ApiError } from "./drafts.ts";
import type { DraftSync, EditChange } from "./draftSync.ts";
import {
  conflictsOf,
  countsOf,
  formatValue,
  heartbeat,
  sentenceOf,
  type Captions,
  type CaptionSentence,
  type CaptionWord,
  type Conflict,
  type EditInput,
} from "./edits.ts";

const HEARTBEAT_MS = 60_000;
const heldElsewhere = (message: string) => `这一期正在另一处被修改：${message}`;

/** 改字幕的操作和提示。所有写入走草稿同步的同一个队列。 */
export function useCaptionEdits(sync: DraftSync, sha: string, contextId: string, captions: Captions | null, readOnly: boolean) {
  const [rejected, setRejected] = useState<Conflict[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [writing, setWriting] = useState(0); // 有改动在路上时先不接下一次点击，免得拿旧的分行去算

  const run = useCallback(
    async (change: EditChange) => {
      setNotice(null);
      setWriting((n) => n + 1);
      try {
        await sync.edit(change);
      } catch (e) {
        const err = e as ApiError;
        const mismatch = (err.details as { edits?: { current: Conflict["current"] }[] } | undefined)?.edits?.[0];
        if (err.code === "edit_preimage_mismatch" && "put" in change && mismatch) {
          const { kind, pointer, after } = change.put;
          setRejected((list) => [...list.filter((c) => c.pointer !== pointer), { kind, pointer, after, current: mismatch.current, editId: null }]);
        } else setNotice(err.code === "lease_held" ? heldElsewhere(err.message) : `这次改动没有保存：${err.message}`);
      } finally {
        setWriting((n) => n - 1);
      }
    },
    [sync],
  );

  const forget = (pointer: string) => setRejected((list) => list.filter((c) => c.pointer !== pointer));
  const put = (edit: EditInput) => {
    forget(edit.pointer);
    void run({ put: edit });
  };
  const remove = (id: string) => {
    const pointer = captions?.edits.find((e) => e.id === id)?.pointer;
    if (pointer) forget(pointer);
    void run({ remove: id });
  };

  // 有待写改动时每 60 秒给审片场次租约续期
  const holding = !readOnly && (captions?.edits.length ?? 0) > 0;
  useEffect(() => {
    if (!holding) return;
    const timer = setInterval(() => {
      heartbeat(sha, contextId).catch((e: ApiError) => {
        if (e.code === "lease_held") setNotice(heldElsewhere(e.message));
        else if (e.code === "not_editor") sync.markLost(e.message);
      });
    }, HEARTBEAT_MS);
    return () => clearInterval(timer);
  }, [holding, sha, contextId, sync]);

  const conflicts = captions ? conflictsOf(captions, rejected) : [];
  return {
    conflicts,
    notice,
    busy: writing > 0,
    put,
    remove,
    revertSentence: (index: number) => {
      setRejected((list) => list.filter((c) => sentenceOf(c.pointer) !== index));
      for (const e of captions?.edits ?? []) if (sentenceOf(e.pointer) === index) void run({ remove: e.id });
    },
    discard: () => {
      setRejected([]);
      void run({ discard: true });
    },
    /** 冲突：确认则以文件里现在的值为改前值重发。 */
    confirm: (c: Conflict) => {
      if (c.current !== null) put({ kind: c.kind, pointer: c.pointer, before: c.current, after: c.after });
    },
    /** 冲突：取消则丢弃这条。 */
    cancel: (c: Conflict) => {
      forget(c.pointer);
      if (c.editId) void run({ remove: c.editId });
    },
  };
}

export type CaptionEdits = ReturnType<typeof useCaptionEdits>;

export function ConflictPrompt({ conflict, edits, readOnly, testid }: { conflict: Conflict; edits: CaptionEdits; readOnly: boolean; testid: string }) {
  return (
    <span role="alert" className="conflict" data-testid={testid}>
      这里已被改成 <b>{formatValue(conflict.current)}</b>，你要改成 <b>{formatValue(conflict.after)}</b> 吗
      <button data-testid="conflict-confirm" disabled={readOnly || edits.busy || conflict.current === null} onClick={() => edits.confirm(conflict)}>
        确认改
      </button>
      <button data-testid="conflict-cancel" disabled={readOnly || edits.busy} onClick={() => edits.cancel(conflict)}>
        取消这条
      </button>
    </span>
  );
}

interface Props {
  sentence: CaptionSentence | null;
  edits: CaptionEdits;
  onPause: () => void;
  /** null：可以预览；字符串：按钮置灰和提示。 */
  previewBlocked: string | null;
  onPreview: (sentenceIndex: number) => void;
}

export function CaptionEditor({ sentence, edits, onPause, previewBlocked, onPreview }: Props) {
  if (!sentence)
    return (
      <div className="caption-editor" data-testid="caption-editor">
        <p className="hint">这一刻没有字幕。拖时间轴或逐帧移到要改的那一句。</p>
      </div>
    );
  return <Sentence key={sentence.index} sentence={sentence} edits={edits} onPause={onPause} previewBlocked={previewBlocked} onPreview={onPreview} />;
}

function Sentence({ sentence, edits, onPause, previewBlocked, onPreview }: Props & { sentence: CaptionSentence }) {
  const [typing, setTyping] = useState<{ pointer: string; text: string } | null>(null);
  const counts = countsOf(sentence);
  const mine = edits.conflicts.filter((c) => sentenceOf(c.pointer) === sentence.index);
  const shownPointers = new Set(sentence.lines.flat().map((w) => w.pointer));

  const regroup = (after: number[]) => {
    onPause();
    edits.put({ kind: "caption-lines", pointer: sentence.pointer, before: counts, after });
  };
  const move = (line: number, delta: 1 | -1) => regroup(counts.map((n, i) => (i === line ? n + delta : i === line + 1 ? n - delta : n)));

  const commit = (word: CaptionWord) => {
    const text = typing?.text.trim();
    setTyping(null);
    if (text && text !== word.text) edits.put({ kind: "caption-text", pointer: word.pointer, before: word.text, after: text });
  };

  return (
    <div className={`caption-editor${sentence.changed ? " changed" : ""}`} data-testid="caption-editor">
      <div className="row head">
        <span className="hint">
          第 {sentence.index + 1} 句 · {sentence.start.toFixed(2)}–{sentence.end.toFixed(2)} 秒
        </span>
        {sentence.changed && (
          <span className="badge" data-testid="sentence-changed">
            已改（未提交）
          </span>
        )}
        {(sentence.changed || mine.some((c) => c.editId)) && (
          <button data-testid="revert-sentence" disabled={edits.busy} onClick={() => edits.revertSentence(sentence.index)}>
            还原这一句
          </button>
        )}
        <button className="primary" data-testid="preview-sentence" disabled={previewBlocked !== null || edits.busy} title={previewBlocked ?? "只渲这一句，看改后的画面"} onClick={() => onPreview(sentence.index)}>
          预览这一句
        </button>
        {previewBlocked && (
          <span className="hint" data-testid="preview-blocked">
            {previewBlocked}
          </span>
        )}
      </div>
      {mine
        .filter((c) => c.kind === "caption-lines" || !shownPointers.has(c.pointer))
        .map((c) => (
          <ConflictPrompt key={c.pointer} conflict={c} edits={edits} readOnly={false} testid="caption-conflict" />
        ))}
      {sentence.lines.map((words, l) => (
        <div key={l}>
          <div className="row caption-line" data-testid="caption-line">
            {l > 0 && (
              <button className="small" data-testid="merge-up" disabled={edits.busy} onClick={() => regroup(counts.flatMap((n, i) => (i === l - 1 ? [n + counts[l]] : i === l ? [] : [n])))}>
                并入上一行
              </button>
            )}
            {words.map((w) => {
              const conflict = mine.find((c) => c.kind === "caption-text" && c.pointer === w.pointer);
              return (
                <span key={w.pointer} className="word-slot">
                  {typing?.pointer === w.pointer ? (
                    <input
                      autoFocus
                      data-testid="word-input"
                      value={typing.text}
                      size={Math.max(4, typing.text.length + 1)}
                      onChange={(e) => setTyping({ pointer: w.pointer, text: e.target.value })}
                      onKeyDown={(e) => {
                        if (e.nativeEvent.isComposing) return; // 输入法选字的回车不算确认
                        if (e.key === "Enter") commit(w);
                        else if (e.key === "Escape") setTyping(null);
                      }}
                    />
                  ) : (
                    <button
                      className={`word${w.changed ? " changed" : ""}`}
                      data-testid="caption-word"
                      disabled={edits.busy}
                      title="点这个词改字：回车确认，Esc 取消"
                      onClick={() => {
                        onPause();
                        setTyping({ pointer: w.pointer, text: w.text });
                      }}
                    >
                      {w.text}
                    </button>
                  )}
                  {conflict && <ConflictPrompt conflict={conflict} edits={edits} readOnly={false} testid="caption-conflict" />}
                </span>
              );
            })}
            {words.length > 1 && sentence.lines.length < 3 && (
              <button className="small" data-testid="split-line" disabled={edits.busy} title="把这一行最后一个词拆成新的一行" onClick={() => regroup(counts.flatMap((n, i) => (i === l ? [n - 1, 1] : [n])))}>
                拆成新行
              </button>
            )}
          </div>
          {l < sentence.lines.length - 1 && (
            <div className="row between">
              <button className="small" data-testid="move-up" disabled={edits.busy || counts[l + 1] <= 1} title="下一行的第一个词挪到上一行末尾" onClick={() => move(l, 1)}>
                ↑ 上移一个词
              </button>
              <button className="small" data-testid="move-down" disabled={edits.busy || counts[l] <= 1} title="上一行的最后一个词挪到下一行开头" onClick={() => move(l, -1)}>
                ↓ 下移一个词
              </button>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
