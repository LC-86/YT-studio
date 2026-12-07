import { useEffect, useRef } from "react";
import { DESTINATION_LABEL, type Annotation, type Destination, type FrameContext } from "./drafts.ts";

interface Props {
  annotations: Annotation[];
  /** 已提交：只读展示。 */
  readOnly?: boolean;
  /** 有效复审里带入的标注（不能改去向、不能单独删除）。 */
  lockedIds?: Set<string>;
  selectedId: string | null;
  frame: number;
  focusRequest: { id: string; n: number };
  onSelect: (id: string) => void;
  onSeek: (frame: number) => void;
  onChange: (id: string, fields: Partial<Annotation>, immediate: boolean) => void;
  onDelete: (id: string) => void;
}

/** “站点 c · 停留镜头 · 刚出现：…”；框选里有元素时改列框选里的。 */
function contextLine(c: FrameContext): string {
  const [label, ids] = c.inRect.length > 0 ? ["框选里", c.inRect] : ["刚出现", c.recent.map((r) => r.id)];
  return [
    c.station === null ? "不在站点里" : `站点 ${c.station}`,
    ...(c.camera ? [c.camera.kind === "hold" ? "停留镜头" : "运动镜头"] : []),
    ...(ids.length > 0 ? [`${label}：${ids.slice(0, 3).join("、")}`] : []),
  ].join(" · ");
}

const fmt = (frame: number, seconds: number) => `帧 ${frame} · ${seconds.toFixed(2)} 秒`;

export function AnnotationPanel({ annotations, readOnly = false, lockedIds, selectedId, frame, focusRequest, onSelect, onSeek, onChange, onDelete }: Props) {
  const sorted = [...annotations].sort((a, b) => a.startFrame - b.startFrame);
  return (
    <aside className="annotations" data-testid="annotations">
      <h2>标注（{annotations.length}）</h2>
      {sorted.length === 0 && <p className="hint">看到问题时按 N，视频暂停并在当前帧新建标注；也可以直接在画面上拖出一个框。</p>}
      {sorted.map((a) => (
        <Item
          key={a.id}
          a={a}
          readOnly={readOnly}
          locked={lockedIds?.has(a.id) ?? false}
          selected={a.id === selectedId}
          frame={frame}
          focusRequest={a.id === focusRequest.id ? focusRequest.n : 0}
          onSelect={() => onSelect(a.id)}
          onSeek={onSeek}
          onChange={onChange}
          onDelete={() => onDelete(a.id)}
        />
      ))}
    </aside>
  );
}

function Item({
  a,
  readOnly,
  locked,
  selected,
  frame,
  focusRequest,
  onSelect,
  onSeek,
  onChange,
  onDelete,
}: {
  a: Annotation;
  readOnly: boolean;
  locked: boolean;
  selected: boolean;
  frame: number;
  focusRequest: number;
  onSelect: () => void;
  onSeek: (frame: number) => void;
  onChange: Props["onChange"];
  onDelete: () => void;
}) {
  const ta = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    if (focusRequest) ta.current?.focus();
  }, [focusRequest]);
  const canEnd = frame > a.startFrame;
  return (
    <div className={`item${selected ? " selected" : ""}`} data-testid="annotation" onClick={onSelect}>
      <div className="row">
        <button
          className="link"
          data-testid="annotation-time"
          onClick={() => {
            onSeek(a.startFrame);
          }}
        >
          {fmt(a.startFrame, a.startSeconds)}
        </button>
        {a.endFrame !== null && a.endSeconds !== null && (
          <>
            <span>→</span>
            <button className="link" onClick={() => onSeek(a.endFrame!)}>
              {fmt(a.endFrame, a.endSeconds)}
            </button>
            {!readOnly && <button title="改回时间点" onClick={() => onChange(a.id, { endFrame: null }, true)}>
              ×
            </button>}
          </>
        )}
        {!readOnly && (
          <button
            disabled={frame === a.startFrame}
            title="把播放头所在的帧设为这条标注的起点（快捷键 S）；起点要早于终点，否则服务端拒绝"
            data-testid="set-start"
            onClick={() => onChange(a.id, { startFrame: frame }, true)}
          >
            把起点设为当前帧
          </button>
        )}
        {a.endFrame === null && !readOnly && (
          <button
            disabled={!canEnd}
            title="把播放头所在的帧设为终点，标注变成时间段（快捷键 E）"
            data-testid="set-end"
            onClick={() => onChange(a.id, { endFrame: frame }, true)}
          >
            设终点
          </button>
        )}
        {!readOnly && !locked && (
          <button className="danger" data-testid="delete" onClick={onDelete}>
            删除
          </button>
        )}
      </div>
      {locked && (
        <p className="hint" data-testid="carried-badge">
          带入：上一份意见里仍有问题的标注。可改写文字和位置；要去掉它，请在复审列表里改标为已解决。
        </p>
      )}
      {a.spokenSentence && (
        <p className="spoken" data-testid="annotation-sentence">
          口播：{a.spokenSentence}
        </p>
      )}
      <textarea
        ref={ta}
        data-testid="annotation-text"
        placeholder="写下意见…（Esc 回到播放器）"
        value={a.text}
        readOnly={readOnly}
        rows={2}
        onFocus={onSelect}
        onChange={(e) => onChange(a.id, { text: e.target.value }, false)}
        onBlur={(e) => onChange(a.id, { text: e.target.value }, true)}
        onKeyDown={(e) => {
          if (e.key === "Escape") e.currentTarget.blur();
        }}
      />
      <div className="row">
        <select
          value={a.destination}
          data-testid="destination"
          disabled={readOnly || locked}
          onChange={(e) => {
            onChange(a.id, { destination: e.target.value as Destination }, true);
            e.target.blur(); // 选完立刻把键盘还给播放器
          }}
        >
          {(Object.keys(DESTINATION_LABEL) as Destination[]).map((d) => (
            <option key={d} value={d}>
              {DESTINATION_LABEL[d]}
            </option>
          ))}
        </select>
        {readOnly ? (
          <span className="hint">{a.rect ? "有框选" : "无框选"}</span>
        ) : a.rect ? (
          <button onClick={() => onChange(a.id, { rect: null }, true)} data-testid="clear-rect">
            去掉框选
          </button>
        ) : (
          <span className="hint">无框选（在画面上拖动可添加）</span>
        )}
      </div>
      {a.context && (
        <p className="context" data-testid="annotation-context">
          {contextLine(a.context)}
        </p>
      )}
    </div>
  );
}
