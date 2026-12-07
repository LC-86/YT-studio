import { useEffect, useState } from "react";
import { ApiError } from "./drafts.ts";
import { previewStatus, previewStream, type PreviewStatus } from "./edits.ts";

export interface PreviewRef {
  id: string;
  sentenceIndex: number;
}

/** 侧栏小播放器：渲的时候显示已等待秒数，渲好后循环播放改后的这一句。不替换主视频。 */
export function PreviewPane({ sha256, preview, onClose }: { sha256: string; preview: PreviewRef; onClose: () => void }) {
  const [status, setStatus] = useState<PreviewStatus>({ state: "running", elapsedSeconds: 0 });
  useEffect(() => {
    let stopped = false;
    let timer: ReturnType<typeof setTimeout>;
    setStatus({ state: "running", elapsedSeconds: 0 });
    const poll = async () => {
      try {
        const next = await previewStatus(sha256, preview.id);
        if (stopped) return;
        setStatus(next);
        if (next.state !== "running") return;
      } catch (e) {
        if (stopped) return;
        const err = e as ApiError;
        if (!err.retryable) return setStatus((s) => ({ ...s, state: "failed", message: err.message }));
      }
      timer = setTimeout(poll, 1000);
    };
    void poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [sha256, preview.id]);

  return (
    <section className="preview" data-testid="preview-pane">
      <div className="row">
        <h2>改后预览（未提交）</h2>
        <span className="hint">第 {preview.sentenceIndex + 1} 句</span>
        <button className="danger" data-testid="preview-close" onClick={onClose}>
          关闭
        </button>
      </div>
      {status.state === "running" && (
        <p data-testid="preview-running">
          正在渲染，已等待 {status.elapsedSeconds} 秒…
          <span className="hint">平时十几到几十秒；第一次预览要先取用动作库，可能要 4–5 分钟。</span>
          {status.message && <span className="hint log">{status.message}</span>}
        </p>
      )}
      {status.state === "failed" && (
        <div role="alert" className="error" data-testid="preview-failed">
          预览没有成功（改动和提交不受影响）：{status.message}
        </div>
      )}
      {status.state === "done" && <video key={preview.id} data-testid="preview-video" src={previewStream(sha256, preview.id)} autoPlay loop controls playsInline />}
    </section>
  );
}
