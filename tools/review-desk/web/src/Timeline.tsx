import { useRef } from "react";
import type { Annotation } from "./drafts.ts";

interface Props {
  frameCount: number;
  frame: number;
  annotations: Annotation[];
  selectedId: string | null;
  onSeek: (frame: number) => void;
  onSelect: (id: string) => void;
}

/** 时间轴：点空白处跳到该帧；点标记跳到标注的起点并选中它。时间段显示为一段色条。 */
export function Timeline({ frameCount, frame, annotations, selectedId, onSeek, onSelect }: Props) {
  const bar = useRef<HTMLDivElement>(null);
  const pct = (f: number) => `${((f + 0.5) / frameCount) * 100}%`;

  const frameAt = (clientX: number) => {
    const r = bar.current!.getBoundingClientRect();
    return Math.min(frameCount - 1, Math.max(0, Math.floor(((clientX - r.left) / r.width) * frameCount)));
  };

  return (
    <div
      className="timeline"
      ref={bar}
      data-testid="timeline"
      onPointerDown={(e) => {
        if (e.target !== e.currentTarget) return;
        const move = (ev: PointerEvent) => onSeek(frameAt(ev.clientX));
        onSeek(frameAt(e.clientX));
        const up = () => {
          window.removeEventListener("pointermove", move);
          window.removeEventListener("pointerup", up);
        };
        window.addEventListener("pointermove", move);
        window.addEventListener("pointerup", up);
      }}
    >
      {annotations.map((a) => {
        const cls = `${a.destination === "channel-rule" ? "rule" : "fix"}${a.id === selectedId ? " selected" : ""}`;
        return (
          <div key={a.id}>
            {a.endFrame !== null && (
              <div
                className={`range ${cls}`}
                style={{ left: pct(a.startFrame), width: `${((a.endFrame - a.startFrame) / frameCount) * 100}%` }}
              />
            )}
            <button
              className={`marker ${cls}`}
              style={{ left: pct(a.startFrame) }}
              title={`帧 ${a.startFrame}${a.endFrame !== null ? `–${a.endFrame}` : ""}　${a.text.slice(0, 30)}`}
              data-testid="marker"
              data-frame={a.startFrame}
              onClick={() => {
                onSelect(a.id);
                onSeek(a.startFrame);
              }}
            />
          </div>
        );
      })}
      <div className="playhead" style={{ left: pct(frame) }} />
    </div>
  );
}
