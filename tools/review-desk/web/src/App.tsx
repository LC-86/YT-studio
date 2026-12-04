import { useCallback, useEffect, useRef, useState } from "react";
import { clampFrame, frameSeekTime, frameToSeconds, secondsToFrame } from "./frames.ts";

interface VideoInfo {
  sha256: string;
  fps: number;
  fpsRational: string;
  duration: number;
  frameCount: number;
  width: number;
  height: number;
  vcodec: string;
  acodec: string;
}

const SPEEDS = [0.5, 0.75, 1, 1.25, 1.5, 2];

async function readResponse(res: Response): Promise<VideoInfo> {
  const body = await res.json();
  if (!res.ok) throw new Error(body?.error?.message ?? `请求失败（${res.status}）`);
  return body;
}

export function App() {
  const [info, setInfo] = useState<VideoInfo | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [path, setPath] = useState("");

  const load = async (task: () => Promise<Response>) => {
    setBusy(true);
    setError(null);
    try {
      setInfo(await readResponse(await task()));
      (document.activeElement as HTMLElement | null)?.blur(); // 让空格和方向键直接作用于播放器
    } catch (e) {
      setInfo(null);
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <main>
      <h1>审片工作台</h1>
      <section className="open">
        <label className="file">
          选择本机 MP4
          <input
            type="file"
            accept="video/mp4,.mp4"
            data-testid="file-input"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file)
                load(() => fetch(`/api/videos/upload?name=${encodeURIComponent(file.name)}`, { method: "POST", body: file }));
              e.target.value = "";
            }}
          />
        </label>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (path.trim())
              load(() =>
                fetch("/api/videos/open", {
                  method: "POST",
                  headers: { "content-type": "application/json" },
                  body: JSON.stringify({ path: path.trim() }),
                }),
              );
          }}
        >
          <input
            type="text"
            placeholder="或粘贴 MP4 的绝对路径"
            value={path}
            onChange={(e) => setPath(e.target.value)}
            data-testid="path-input"
          />
          <button type="submit">打开</button>
        </form>
        {busy && <span>正在读取并计算校验值…</span>}
      </section>
      {error && (
        <div role="alert" className="error" data-testid="error">
          无法打开：{error}
        </div>
      )}
      {info && <Player key={info.sha256} info={info} />}
    </main>
  );
}

function Player({ info }: { info: VideoInfo }) {
  const video = useRef<HTMLVideoElement>(null);
  const target = useRef(0); // 逐帧操作的目标帧，连续按键时以它为准
  const [frame, setFrame] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const { fps, frameCount } = info;

  const syncFromVideo = useCallback(() => {
    const v = video.current;
    if (!v) return;
    const f = clampFrame(secondsToFrame(v.currentTime, fps), frameCount);
    target.current = f;
    setFrame(f);
  }, [fps, frameCount]);

  const toggle = useCallback(() => {
    const v = video.current;
    if (!v) return;
    if (v.paused) void v.play();
    else v.pause();
  }, []);

  const step = useCallback(
    (delta: number) => {
      const v = video.current;
      if (!v) return;
      v.pause();
      const next = clampFrame(target.current + delta, frameCount);
      target.current = next;
      setFrame(next);
      v.currentTime = frameSeekTime(next, fps);
    },
    [fps, frameCount],
  );

  useEffect(() => {
    const v = video.current;
    if (v) v.playbackRate = speed;
  }, [speed]);

  // 播放时按画面帧更新帧号
  useEffect(() => {
    const v = video.current;
    if (!v || !playing || !("requestVideoFrameCallback" in v)) return;
    let id = 0;
    const tick = () => {
      syncFromVideo();
      id = v.requestVideoFrameCallback(tick);
    };
    id = v.requestVideoFrameCallback(tick);
    return () => v.cancelVideoFrameCallback(id);
  }, [playing, syncFromVideo]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      if (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT") return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.code === "Space") {
        e.preventDefault();
        toggle();
      } else if (e.key === "ArrowRight" || e.key === ".") {
        e.preventDefault();
        step(1);
      } else if (e.key === "ArrowLeft" || e.key === ",") {
        e.preventDefault();
        step(-1);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [toggle, step]);

  return (
    <section className="player">
      <dl className="meta" data-testid="meta">
        <dt>校验值 SHA-256</dt>
        <dd data-testid="sha256">{info.sha256}</dd>
        <dt>帧率</dt>
        <dd data-testid="fps">
          {Number(info.fps.toFixed(3))} fps（{info.fpsRational}）
        </dd>
        <dt>时长</dt>
        <dd data-testid="duration">
          {info.duration.toFixed(3)} 秒 / {frameCount} 帧
        </dd>
        <dt>编码</dt>
        <dd>
          {info.vcodec} + {info.acodec}，{info.width}×{info.height}
        </dd>
      </dl>
      <video
        ref={video}
        data-testid="video"
        src={`/api/videos/${info.sha256}/stream`}
        preload="auto"
        onPlay={() => setPlaying(true)}
        onPause={() => {
          setPlaying(false);
          syncFromVideo();
        }}
        onSeeked={syncFromVideo}
        onTimeUpdate={() => {
          if (video.current?.paused) syncFromVideo();
        }}
        onError={() => {
          /* 服务端已按编码把关；这里只处理浏览器仍无法解码的情况 */
          const code = video.current?.error?.code;
          alert(`浏览器无法播放这个视频（错误码 ${code}）`);
        }}
        onClick={toggle}
      />
      <div className="controls">
        <button onClick={toggle} data-testid="play">
          {playing ? "暂停" : "播放"}（空格）
        </button>
        <button onClick={() => step(-1)} data-testid="step-back">
          ◀ 后退一帧（← 或 ,）
        </button>
        <button onClick={() => step(1)} data-testid="step-forward">
          前进一帧 ▶（→ 或 .）
        </button>
        <label>
          速度
          <select value={speed} onChange={(e) => setSpeed(Number(e.target.value))} data-testid="speed">
            {SPEEDS.map((s) => (
              <option key={s} value={s}>
                {s}×
              </option>
            ))}
          </select>
        </label>
        <span className="time" data-testid="time">
          帧 <b data-testid="frame">{frame}</b> / {frameCount - 1} · <b data-testid="seconds">{frameToSeconds(frame, fps).toFixed(3)}</b> 秒
        </span>
      </div>
    </section>
  );
}
