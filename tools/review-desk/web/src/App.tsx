import { useCallback, useEffect, useRef, useState } from "react";
import { AnnotationPanel } from "./AnnotationPanel.tsx";
import { UndeliveredList } from "./DeliveryBox.tsx";
import { loadGithubStatus, loadUndelivered, type DeliveryView } from "./delivery.ts";
import { PendingList } from "./PendingList.tsx";
import { loadPending, openRegistration, type PendingItem } from "./registrations.ts";
import { RecheckPanel } from "./RecheckPanel.tsx";
import { loadRecheck, putCheck, type CheckResult, type RecheckView } from "./recheck.ts";
import { SubmitPanel } from "./SubmitPanel.tsx";
import { Timeline } from "./Timeline.tsx";
import { createAnnotation, deleteAnnotation, loadDraft, patchAnnotation, type Annotation, type Rect } from "./drafts.ts";
import type { ReviewResult } from "./reviews.ts";
import { currentSentence, loadTranscript, setTranscript, type TranscriptView } from "./transcript.ts";
import { clampFrame, frameSeekTime, frameToSeconds, secondsToFrame } from "./frames.ts";

interface VideoInfo {
  /** 这次打开的审片上下文标识：提交去哪里只由它决定。每次打开都是新的。 */
  contextId: string;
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
  const [ticket, setTicket] = useState<number | null>(null); // 从待审列表进入时的验收票号；手动选片为 null
  const [pending, setPending] = useState<PendingItem[] | null>(null);
  const [pendingError, setPendingError] = useState<string | null>(null);
  const [transcriptPath, setTranscriptPath] = useState("");

  const refreshPending = useCallback(() => {
    loadPending()
      .then((items) => {
        setPending(items);
        setPendingError(null);
      })
      .catch((e) => setPendingError((e as Error).message));
  }, []);
  useEffect(refreshPending, [refreshPending]);

  // ---- 送达：未送达的意见（重启后仍在）与 GitHub 登录提醒 ----
  const [undelivered, setUndelivered] = useState<DeliveryView[]>([]);
  const [ghWarning, setGhWarning] = useState<string | null>(null);
  const refreshDeliveries = useCallback(() => {
    loadUndelivered().then(setUndelivered).catch(() => {});
    loadGithubStatus()
      .then((s) => setGhWarning(s.loggedIn ? null : s.message))
      .catch(() => {});
  }, []);
  useEffect(refreshDeliveries, [refreshDeliveries]);

  const load = async (task: () => Promise<Response>, fromTicket: number | null = null) => {
    setBusy(true);
    setError(null);
    try {
      setInfo(await readResponse(await task()));
      setTicket(fromTicket);
      (document.activeElement as HTMLElement | null)?.blur(); // 让空格和方向键直接作用于播放器
    } catch (e) {
      setInfo(null);
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const openByPath = (p: string) =>
    load(() =>
      fetch("/api/videos/open", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ path: p, transcriptPath: transcriptPath.trim() || undefined }),
      }),
    );
  /** 由本机服务弹出文件选择对话框，拿到绝对路径后按路径打开（和粘贴路径是同一条路）。 */
  const pickAndOpen = async () => {
    setBusy(true);
    setError(null);
    let picked: string | null = null;
    try {
      const res = await fetch("/api/videos/pick", { method: "POST", headers: { "content-type": "application/json" } });
      const body = await res.json();
      if (!res.ok) throw new Error(body?.error?.message ?? `请求失败（${res.status}）`);
      picked = body.path;
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
    if (picked) await openByPath(picked);
  };

  return (
    <main>
      <h1>审片工作台</h1>
      {ghWarning && (
        <div role="alert" className="warning" data-testid="gh-login-warning">
          {ghWarning}
        </div>
      )}
      {!info && <UndeliveredList items={undelivered} onChange={refreshDeliveries} />}
      <PendingList
        items={pending}
        error={pendingError}
        busy={busy}
        onOpen={(item) =>
          load(async () => {
            const res = await openRegistration(item.id);
            const body = await res.json();
            // 把 {video, registration} 还原成和手动打开一样的响应：成功时只取视频信息
            return new Response(JSON.stringify(res.ok ? body.video : body), { status: res.status });
          }, item.ticket)
        }
      />
      <section className="open">
        <h2>手动选片</h2>
        <button
          className="file"
          data-testid="pick-file"
          disabled={busy}
          title="由本机服务弹出 macOS 文件选择对话框；选好后按路径打开，记录会存在视频旁边"
          onClick={() => void pickAndOpen()}
        >
          选择本机 MP4…
        </button>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (path.trim()) void openByPath(path.trim());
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
        <input
          type="text"
          placeholder="可选：逐词时间表的绝对路径"
          value={transcriptPath}
          onChange={(e) => setTranscriptPath(e.target.value)}
          data-testid="transcript-input"
          title="不填则这次打开没有时间表、不显示口播句子；选文件或按路径打开时都会用到"
        />
        {busy && <span>正在读取并计算校验值…</span>}
      </section>
      {error && (
        <div role="alert" className="error" data-testid="error">
          无法打开：{error}
        </div>
      )}
      {info && ticket !== null && (
        <p className="ticket" data-testid="current-ticket">
          正在审：验收票 #{ticket}（记录会写进登记指定的记录目录）
        </p>
      )}
      {info && <Player key={info.contextId} info={info} onSubmitted={() => { refreshPending(); refreshDeliveries(); }} onDeliveryChange={refreshDeliveries} />}
    </main>
  );
}

type SaveState = "saved" | "saving" | "failed";
const TEXT_DELAY = 400;

function Player({ info, onSubmitted, onDeliveryChange }: { info: VideoInfo; onSubmitted: () => void; onDeliveryChange: () => void }) {
  const video = useRef<HTMLVideoElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const target = useRef(0); // 逐帧操作的目标帧，连续按键时以它为准
  const [frame, setFrame] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const { fps, frameCount, sha256, contextId } = info;

  // ---- 逐词时间表（没有或有问题时按没有处理，不阻止审片）----
  const [transcript, setTranscriptView] = useState<TranscriptView>({ status: "none", path: null, sentences: [] });
  useEffect(() => {
    void loadTranscript(sha256)
      .then(setTranscriptView)
      .catch((e) => setTranscriptView({ status: "error", path: "", sentences: [], message: (e as Error).message }));
  }, [sha256]);
  const spoken = currentSentence(transcript.sentences, (frame + 0.5) / fps);

  // ---- 复审对照（只有从待审列表进入的返修版本才有）----
  const [recheck, setRecheck] = useState<RecheckView | null>(null);
  const refreshRecheck = useCallback(() => loadRecheck(sha256, contextId).then(setRecheck), [sha256, contextId]);

  // ---- 标注草稿 ----
  const [annotations, setAnnotations] = useState<Annotation[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [focusRequest, setFocusRequest] = useState<{ id: string; n: number }>({ id: "", n: 0 });
  const [save, setSave] = useState<SaveState>("saved");
  const [saveError, setSaveError] = useState<string | null>(null);
  const pending = useRef(0);
  const timers = useRef(new Map<string, { timer: number; flush: () => void }>());
  const [submitted, setSubmitted] = useState<ReviewResult | null>(null); // 提交后这份意见只读
  const readOnlyRef = useRef(false);
  readOnlyRef.current = submitted !== null;
  const annotationsRef = useRef(annotations);
  annotationsRef.current = annotations;
  const selectedRef = useRef(selectedId);
  selectedRef.current = selectedId;

  const track = useCallback(async <T,>(task: () => Promise<T>): Promise<T | undefined> => {
    pending.current++;
    setSave("saving");
    try {
      const r = await task();
      setSaveError(null);
      return r;
    } catch (e) {
      setSaveError((e as Error).message);
      setSave("failed");
      return undefined;
    } finally {
      pending.current--;
      if (pending.current === 0) setSave((s) => (s === "failed" ? s : "saved"));
    }
  }, []);

  const reload = useCallback(() => loadDraft(sha256).then(setAnnotations), [sha256]);

  useEffect(() => {
    void refreshRecheck().catch((e) => {
      setSaveError((e as Error).message);
      setSave("failed");
    });
  }, [refreshRecheck]);

  /** 逐条核对：服务端记下结果，并按规则带入或移除对应的本期修改标注；之后重新读草稿和对照列表。 */
  const markCheck = useCallback(
    async (annotationId: string, result: CheckResult) => {
      if (readOnlyRef.current) return;
      await track(() => putCheck(sha256, contextId, annotationId, result));
      await Promise.all([reload(), refreshRecheck()]).catch(() => {});
    },
    [sha256, contextId, track, reload, refreshRecheck],
  );

  // 打开时读草稿。新建标注要等这次读取处理完再发：否则读取的回应晚于新建的回应到达时，
  // 会用“新建之前的草稿”盖掉刚建好的标注（#22 查出的随机失败的根因）。
  const draftLoaded = useRef<Promise<void>>(Promise.resolve());
  useEffect(() => {
    draftLoaded.current = loadDraft(sha256)
      .then(setAnnotations)
      .catch((e) => {
        setSaveError(`读取草稿失败：${(e as Error).message}`);
        setSave("failed");
      });
  }, [sha256]);

  const seek = useCallback(
    (f: number) => {
      const v = video.current;
      if (!v) return;
      v.pause();
      const next = clampFrame(f, frameCount);
      target.current = next;
      setFrame(next);
      v.currentTime = frameSeekTime(next, fps);
    },
    [fps, frameCount],
  );
  const step = useCallback((delta: number) => seek(target.current + delta), [seek]);

  const addAnnotation = useCallback(
    async (rect: Rect | null) => {
      if (readOnlyRef.current) return;
      const v = video.current;
      if (v && !v.paused) {
        // 播放中：以暂停那一刻真正停在的帧为准（按键到暂停之间画面可能又前进了一两帧）
        v.pause();
        target.current = clampFrame(secondsToFrame(v.currentTime, fps), frameCount);
        setFrame(target.current);
      }
      (document.activeElement as HTMLElement | null)?.blur();
      const startFrame = target.current; // 帧号以按键那一刻为准，之后再等草稿读完
      const a = await track(async () => {
        await draftLoaded.current;
        return createAnnotation(sha256, { startFrame, rect });
      });
      if (!a) return;
      setAnnotations((list) => [...list, a]);
      setSelectedId(a.id);
      setFocusRequest((r) => ({ id: a.id, n: r.n + 1 }));
    },
    [sha256, track, fps, frameCount],
  );

  const changeAnnotation = useCallback(
    (id: string, fields: Partial<Annotation>, immediate: boolean) => {
      if (readOnlyRef.current) return;
      setAnnotations((list) => list.map((a) => (a.id === id ? { ...a, ...fields } : a)));
      const isText = "text" in fields && Object.keys(fields).length === 1;
      const send = async () => {
        timers.current.delete(id);
        const updated = await track(() => patchAnnotation(sha256, contextId, id, fields));
        if (!updated) return void reload().catch(() => {});
        if (!isText) setAnnotations((list) => list.map((a) => (a.id === id ? { ...updated, text: a.text } : a)));
      };
      const old = timers.current.get(id);
      if (old && isText) window.clearTimeout(old.timer);
      if (isText && !immediate) {
        // 文字边打边存：停顿一会儿再发，失焦时立即发
        setSave("saving");
        const timer = window.setTimeout(send, TEXT_DELAY);
        timers.current.set(id, { timer, flush: send });
      } else {
        if (old) window.clearTimeout(old.timer);
        void send();
      }
    },
    [sha256, contextId, track, reload],
  );

  const removeAnnotation = useCallback(
    (id: string) => {
      if (readOnlyRef.current) return;
      const old = timers.current.get(id);
      if (old) window.clearTimeout(old.timer);
      timers.current.delete(id);
      setAnnotations((list) => list.filter((a) => a.id !== id));
      setSelectedId((s) => (s === id ? null : s));
      void track(() => deleteAnnotation(sha256, contextId, id)).then((ok) => ok === undefined && void reload().catch(() => {}));
    },
    [sha256, contextId, track, reload],
  );

  /** 提交前：发出还没发的文字，并等所有保存请求完成。 */
  const settle = useCallback(async () => {
    timers.current.forEach((t) => (window.clearTimeout(t.timer), t.flush()));
    for (let i = 0; i < 100 && pending.current > 0; i++) await new Promise((r) => setTimeout(r, 50));
    if (pending.current > 0) throw new Error("草稿还没保存完，请稍后再提交");
  }, []);

  const startAnother = useCallback(() => {
    setSubmitted(null);
    setAnnotations([]);
    setSelectedId(null);
    setSave("saved");
    void reload().catch(() => {});
    void refreshRecheck().catch(() => {});
  }, [reload, refreshRecheck]);

  const focusAnnotation = useCallback((id: string) => {
    setSelectedId(id);
    const a = annotationsRef.current.find((x) => x.id === id);
    if (a) seek(a.startFrame);
    setFocusRequest((r) => ({ id, n: r.n + 1 }));
  }, [seek]);

  // 关页面前把还没发出的文字发出去
  useEffect(() => {
    const flushAll = () => timers.current.forEach((t) => (window.clearTimeout(t.timer), t.flush()));
    window.addEventListener("beforeunload", flushAll);
    return () => {
      window.removeEventListener("beforeunload", flushAll);
      flushAll();
    };
  }, []);

  const toggle = useCallback(() => {
    const v = video.current;
    if (!v) return;
    if (v.paused) void v.play();
    else v.pause();
  }, []);

  const syncFromVideo = useCallback(() => {
    const v = video.current;
    if (!v) return;
    const f = clampFrame(secondsToFrame(v.currentTime, fps), frameCount);
    target.current = f;
    setFrame(f);
  }, [fps, frameCount]);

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
      if (e.metaKey || e.ctrlKey || e.altKey || e.repeat) return;
      if (e.code === "Space") {
        e.preventDefault();
        toggle();
      } else if (e.key === "ArrowRight" || e.key === ".") {
        e.preventDefault();
        step(1);
      } else if (e.key === "ArrowLeft" || e.key === ",") {
        e.preventDefault();
        step(-1);
      } else if (e.key === "n" || e.key === "N") {
        e.preventDefault();
        void addAnnotation(null);
      } else if (e.key === "e" || e.key === "E") {
        const sel = annotationsRef.current.find((a) => a.id === selectedRef.current);
        if (sel && sel.endFrame === null && target.current > sel.startFrame) {
          e.preventDefault();
          changeAnnotation(sel.id, { endFrame: target.current }, true);
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [toggle, step, addAnnotation, changeAnnotation]);

  // ---- 在画面上拉框 ----
  const [drag, setDrag] = useState<Rect | null>(null);
  const dragStart = useRef<{ x: number; y: number } | null>(null);
  const pointToRatio = (e: React.PointerEvent) => {
    const r = stage.current!.getBoundingClientRect();
    return {
      x: Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)),
      y: Math.min(1, Math.max(0, (e.clientY - r.top) / r.height)),
    };
  };
  const rectOf = (a: { x: number; y: number }, b: { x: number; y: number }): Rect => ({
    x: Math.min(a.x, b.x),
    y: Math.min(a.y, b.y),
    w: Math.abs(a.x - b.x),
    h: Math.abs(a.y - b.y),
  });

  const finishDrag = (e: React.PointerEvent) => {
    const start = dragStart.current;
    dragStart.current = null;
    setDrag(null);
    if (!start) return;
    const rect = rectOf(start, pointToRatio(e));
    const box = stage.current!.getBoundingClientRect();
    if (rect.w * box.width < 6 || rect.h * box.height < 6) return toggle(); // 没拖动：当作点击，播放/暂停
    video.current?.pause();
    const sel = annotationsRef.current.find((a) => a.id === selectedRef.current);
    const covers = sel && sel.startFrame <= target.current && target.current <= (sel.endFrame ?? sel.startFrame);
    if (sel && covers) changeAnnotation(sel.id, { rect }, true); // 当前选中的标注就在这一帧：给它画框
    else void addAnnotation(rect); // 否则在当前帧新建一条带框的标注
  };

  // 带入的标注只在有效的复审里锁定（服务端同一条规则）：复审有效且它对应的旧标注还在对照列表里
  const lockedIds = new Set(recheck?.active ? recheck.items.flatMap((i) => (i.carriedAnnotationId ? [i.carriedAnnotationId] : [])) : []);

  const shownRects = annotations.filter((a) => a.rect && a.startFrame <= frame && frame <= (a.endFrame ?? a.startFrame));

  return (
    <section className="player" onClick={(e) => (e.target as HTMLElement).closest("button")?.blur()}>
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
      <div className="workspace">
        <div className="main">
          <div className="stage" ref={stage} style={{ aspectRatio: `${info.width} / ${info.height}`, width: `min(100%, calc(68vh * ${info.width} / ${info.height}))` }}>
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
            />
            <div
              className="overlay"
              data-testid="overlay"
              onPointerDown={(e) => {
                if (readOnlyRef.current) return toggle();
                (document.activeElement as HTMLElement | null)?.blur();
                e.currentTarget.setPointerCapture(e.pointerId);
                dragStart.current = pointToRatio(e);
              }}
              onPointerMove={(e) => {
                if (dragStart.current) setDrag(rectOf(dragStart.current, pointToRatio(e)));
              }}
              onPointerUp={finishDrag}
              onPointerCancel={() => {
                dragStart.current = null;
                setDrag(null);
              }}
            >
              {shownRects.map((a) => (
                <div
                  key={a.id}
                  className={`rect ${a.destination === "channel-rule" ? "rule" : "fix"}${a.id === selectedId ? " selected" : ""}`}
                  data-testid="shown-rect"
                  style={{ left: `${a.rect!.x * 100}%`, top: `${a.rect!.y * 100}%`, width: `${a.rect!.w * 100}%`, height: `${a.rect!.h * 100}%` }}
                />
              ))}
              {drag && (
                <div
                  className="rect drawing"
                  style={{ left: `${drag.x * 100}%`, top: `${drag.y * 100}%`, width: `${drag.w * 100}%`, height: `${drag.h * 100}%` }}
                />
              )}
            </div>
          </div>
          {transcript.status === "ok" && (
            <div className="sentence" data-testid="sentence-box">
              <span className="label">口播</span>
              <span className="text" data-testid="sentence">
                {spoken?.text ?? ""}
              </span>
              <button title={transcript.path} onClick={() => void setTranscript(sha256, null).then(setTranscriptView)} data-testid="transcript-clear">
                不用时间表
              </button>
            </div>
          )}
          {transcript.status === "error" && (
            <div role="alert" className="error" data-testid="transcript-error">
              逐词时间表用不了，已按没有时间表处理（播放和标注不受影响）：{transcript.message}{" "}
              <button onClick={() => void setTranscript(sha256, null).then(setTranscriptView)}>不再提示</button>
            </div>
          )}
          <Timeline
            frameCount={frameCount}
            frame={frame}
            annotations={annotations}
            selectedId={selectedId}
            onSeek={seek}
            onSelect={setSelectedId}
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
              <select value={speed} onChange={(e) => {
                  setSpeed(Number(e.target.value));
                  e.target.blur(); // 选完立刻把键盘还给播放器
                }} data-testid="speed">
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
          <div className="controls">
            <button className="primary" disabled={submitted !== null} onClick={() => void addAnnotation(null)} data-testid="new-annotation">
              在当前帧新建标注（N）
            </button>
            <span className="hint">在画面上拖动画框；N 新建；E 把当前帧设为选中标注的终点；Esc 离开输入框</span>
            <span className={`save ${save}`} data-testid="save-state">
              {save === "saving" ? "保存中…" : save === "failed" ? `保存失败：${saveError ?? ""}` : "草稿已自动保存"}
            </span>
          </div>
        </div>
        <div className="side">
        <SubmitPanel
          sha256={sha256}
          contextId={contextId}
          annotations={annotations}
          unchecked={recheck?.active ? recheck.items.filter((i) => i.result === null).length : 0}
          settle={settle}
          submitted={submitted}
          onSubmitted={(r) => {
            setSubmitted(r);
            setSave("saved");
            onSubmitted();
          }}
          onStartAnother={startAnother}
          onDeliveryChange={(d) => {
            setSubmitted((r) => (r ? { ...r, delivery: d } : r));
            onDeliveryChange();
          }}
          onFocusAnnotation={focusAnnotation}
        />
        {recheck?.active && <RecheckPanel view={recheck} readOnly={submitted !== null} onSeek={seek} onMark={(id, r) => void markCheck(id, r)} />}
        <AnnotationPanel
          readOnly={submitted !== null}
          lockedIds={lockedIds}
          annotations={annotations}
          selectedId={selectedId}
          frame={frame}
          focusRequest={focusRequest}
          onSelect={setSelectedId}
          onSeek={seek}
          onChange={changeAnnotation}
          onDelete={removeAnnotation}
        />
        </div>
      </div>
    </section>
  );
}
