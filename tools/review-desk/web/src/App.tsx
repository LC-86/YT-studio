import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { AnnotationPanel } from "./AnnotationPanel.tsx";
import { CaptionEditor, useCaptionEdits } from "./CaptionEditor.tsx";
import { UndeliveredList } from "./DeliveryBox.tsx";
import { loadFollowups, loadGithubStatus, loadUndelivered, type DeliveryView, type FollowUpView } from "./delivery.ts";
import { PendingList } from "./PendingList.tsx";
import { loadPending, openRegistration, type PendingItem } from "./registrations.ts";
import { RecheckPanel } from "./RecheckPanel.tsx";
import { loadRecheck, putCheck, type CheckResult, type RecheckView } from "./recheck.ts";
import { SubmitPanel } from "./SubmitPanel.tsx";
import { Timeline } from "./Timeline.tsx";
import { DraftSync, type SyncState } from "./draftSync.ts";
import { previewAvailability, startPreview, type Captions, type CaptionSentence } from "./edits.ts";
import { EditsPanel } from "./EditsPanel.tsx";
import { PreviewPane, type PreviewRef } from "./PreviewPane.tsx";
import type { Annotation, Rect } from "./drafts.ts";
import type { ReviewResult } from "./reviews.ts";
import { currentSentence, loadTranscript, type TranscriptView } from "./transcript.ts";
import { clampFrame, frameSeekTime, frameToSeconds, secondsToFrame } from "./frames.ts";

interface VideoInfo {
  /** 这次打开的审片上下文标识：提交去哪里只由它决定。每次打开都是新的。 */
  contextId: string;
  audioCompareId?: string;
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
  const [followUps, setFollowUps] = useState<FollowUpView[]>([]);
  const [ghWarning, setGhWarning] = useState<string | null>(null);
  const refreshDeliveries = useCallback(() => {
    loadUndelivered().then(setUndelivered).catch(() => {});
    loadFollowups().then(setFollowUps).catch(() => {});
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
      {!info && <UndeliveredList
          items={undelivered}
          followUps={followUps}
          onChange={() => {
            refreshDeliveries();
            refreshPending(); // 补做“移出待审”之后，待审列表也要刷新
          }}
        />}
      <PendingList
        items={pending}
        error={pendingError}
        busy={busy}
        onWithdraw={async (item) => {
          if (!window.confirm(`撤销验收票 #${item.ticket} 的这个待审版本？\n${item.videoPath}`)) return;
          setBusy(true);
          try {
            const res = await fetch(`/api/registrations/${item.id}/withdraw`, { method: "POST", headers: { "content-type": "application/json" } });
            if (!res.ok) throw new Error((await res.json()).error.message);
            refreshPending();
          } catch (e) {
            setPendingError((e as Error).message);
          } finally {
            setBusy(false);
          }
        }}
        onOpen={(item) =>
          load(async () => {
            const res = await openRegistration(item.id);
            const body = await res.json();
            // 只带本次登记的标识，不把磁盘路径用作 iframe URL。
            if (res.ok && body.registration?.audioCompareHtmlPath) body.video.audioCompareId = item.id;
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

const TEXT_DELAY = 400;

function Player({ info, onSubmitted, onDeliveryChange }: { info: VideoInfo; onSubmitted: () => void; onDeliveryChange: () => void }) {
  const video = useRef<HTMLVideoElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const target = useRef(0); // 逐帧操作的目标帧，连续按键时以它为准
  const [frame, setFrame] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [listening, setListening] = useState(false);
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

  // ---- 标注草稿：所有读写经 DraftSync 一个队列，按顺序、带修订号（见 draftSync.ts）----
  const [annotations, setAnnotations] = useState<Annotation[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [focusRequest, setFocusRequest] = useState<{ id: string; n: number }>({ id: "", n: 0 });
  const [videoError, setVideoError] = useState<string | null>(null);
  const [syncState, setSyncState] = useState<SyncState>({ status: "saved", error: null });
  const [notice, setNotice] = useState<string | null>(null); // 服务端按规则拒绝了一次改动、读草稿失败等的说明
  const [submitting, setSubmitting] = useState(false); // 点了提交、响应还没回来：界面冻结，不能再改
  const [submitted, setSubmitted] = useState<ReviewResult | null>(null); // 提交后这份意见只读
  // ---- 直接改字幕（只有登记带了本期数据目录的版本；否则 captions 为 null）----
  const [captions, setCaptions] = useState<Captions | null>(null);
  const [captionsError, setCaptionsError] = useState<string | null>(null);
  const [editingCaption, setEditingCaption] = useState(false);
  const editableRef = useRef(false);
  editableRef.current = captions !== null;
  const readOnlyRef = useRef(false);
  readOnlyRef.current = submitting || submitted !== null || syncState.status === "lost"; // 失去编辑权也是只读
  const annotationsRef = useRef(annotations);
  annotationsRef.current = annotations;
  const selectedRef = useRef(selectedId);
  selectedRef.current = selectedId;
  const sync = useMemo(
    () =>
      new DraftSync(sha256, contextId, {
        onState: setSyncState,
        onReload: setAnnotations,
        onSaved: (id, saved) => setAnnotations((list) => list.map((a) => (a.id === id ? saved : a))),
        onRejected: (message) => setNotice(`这次改动被服务端拒绝，已恢复成服务端的内容：${message}`),
        onCaptions: (next, why) => {
          setCaptions(next);
          setCaptionsError(why);
        },
        onAcquired: () => void refreshRecheck().catch(() => {}), // 取得编辑权时复审的带入标注可能被补回
      }),
    [sha256, contextId, refreshRecheck],
  );
  useEffect(() => () => sync.dispose(), [sync]);

  const reload = useCallback(() => sync.reload(), [sync]);

  useEffect(() => {
    void refreshRecheck().catch((e) => setNotice((e as Error).message));
  }, [refreshRecheck]);

  /** 逐条核对：服务端记下结果，并按规则带入或移除对应的本期修改标注；之后重新读草稿和对照列表。 */
  const markCheck = useCallback(
    async (annotationId: string, result: CheckResult) => {
      if (readOnlyRef.current) return;
      setNotice(null);
      try {
        await sync.check(annotationId, result);
      } catch (e) {
        setNotice(`保存核对结果失败：${(e as Error).message}`);
      }
      reload();
      await refreshRecheck().catch(() => {});
    },
    [sync, reload, refreshRecheck],
  );

  // 打开时读草稿。新建标注排在这次读取之后发（同一个队列）：否则读取的回应晚于新建的回应到达时，
  // 会用“新建之前的草稿”盖掉刚建好的标注（#22 查出的随机失败的根因）。
  useEffect(() => {
    sync.reload(); // 读失败会进入“未保存/读取失败”状态并给重试入口，不会显示已保存
  }, [sync]);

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
      const startFrame = target.current; // 帧号以按键那一刻为准，之后再等队列里前面的操作做完
      setNotice(null);
      let a: Annotation;
      try {
        a = await sync.create({ startFrame, rect });
      } catch (e) {
        setNotice(`新建标注失败：${(e as Error).message}`);
        return;
      }
      setAnnotations((list) => [...list, a]);
      setSelectedId(a.id);
      setFocusRequest((r) => ({ id: a.id, n: r.n + 1 }));
    },
    [sync, fps, frameCount],
  );

  const changeAnnotation = useCallback(
    (id: string, fields: Partial<Annotation>, immediate: boolean) => {
      if (readOnlyRef.current) return;
      setNotice(null);
      setAnnotations((list) => list.map((a) => (a.id === id ? { ...a, ...fields } : a)));
      const isText = "text" in fields && Object.keys(fields).length === 1;
      // 文字边打边存：停顿一会儿再发，失焦时立即发；其余改动马上发
      sync.patch(id, fields, isText && !immediate ? TEXT_DELAY : 0);
    },
    [sync],
  );

  const removeAnnotation = useCallback(
    (id: string) => {
      if (readOnlyRef.current) return;
      setNotice(null);
      setAnnotations((list) => list.filter((a) => a.id !== id));
      setSelectedId((s) => (s === id ? null : s));
      sync.remove(id);
    },
    [sync],
  );

  /** 提交前：冻结界面（提交开始起不能再新增、修改、删除），发出还没发的改动，等全部确认落盘，返回草稿修订号。 */
  const beginSubmit = useCallback(async () => {
    setSubmitting(true);
    readOnlyRef.current = true;
    try {
      return await sync.flush();
    } catch (e) {
      setSubmitting(false);
      throw e;
    }
  }, [sync]);
  const endSubmit = useCallback(() => setSubmitting(false), []);

  const startAnother = useCallback(() => {
    setSubmitted(null);
    setAnnotations([]);
    setSelectedId(null);
    reload();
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
    const flushAll = () => sync.releaseAll();
    window.addEventListener("beforeunload", flushAll);
    return () => {
      window.removeEventListener("beforeunload", flushAll);
      flushAll();
    };
  }, [sync]);

  const toggle = useCallback(() => {
    const v = video.current;
    if (!v) return;
    if (v.paused) void v.play();
    else v.pause();
  }, []);

  const pause = useCallback(() => video.current?.pause(), []);
  const toggleCaptionEditor = useCallback(() => {
    video.current?.pause();
    setEditingCaption((open) => !open);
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

  // 用布局副作用挂键盘监听：画面一出现、监听就已经在了（否则刚打开就按键，可能落在监听挂上之前）
  useLayoutEffect(() => {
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
      } else if ((e.key === "c" || e.key === "C") && editableRef.current && !readOnlyRef.current) {
        e.preventDefault();
        toggleCaptionEditor();
      } else if (e.key === "n" || e.key === "N") {
        e.preventDefault();
        void addAnnotation(null);
      } else if (e.key === "s" || e.key === "S") {
        const sel = annotationsRef.current.find((a) => a.id === selectedRef.current);
        if (sel && sel.startFrame !== target.current && !readOnlyRef.current) {
          e.preventDefault();
          changeAnnotation(sel.id, { startFrame: target.current }, true);
        }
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
  }, [toggle, step, addAnnotation, changeAnnotation, toggleCaptionEditor]);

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

  const frozen = submitting || submitted !== null || syncState.status === "lost";
  // 失去编辑权时，本页没确认的文字输入（只读提示里原样显示，不自动写回）
  const lostInputs =
    syncState.status === "lost"
      ? sync.unconfirmed().flatMap((u) => {
          const a = annotations.find((x) => x.id === u.annotationId);
          return typeof u.fields.text === "string" ? [{ annotationId: u.annotationId, text: `${a ? `帧 ${a.startFrame}：` : ""}${u.fields.text}` }] : [];
        }).concat(sync.unconfirmedEdits().map((text, i) => ({ annotationId: `caption-${i}`, text: `字幕改字：${text}` })))
      : []; // 提交开始起冻结：不能新增、修改、删除标注

  const captionEdits = useCaptionEdits(sync, sha256, contextId, captions, frozen);
  const captionNow = captions ? currentSentence(captions.sentences, (frame + 0.5) / fps) : null;
  const seekSentence = (s: CaptionSentence) => seek(Math.ceil(s.start * fps - 0.5)); // 落在画面中点已进入这一句的第一帧

  // ---- 改后预览 ----
  const [preview, setPreview] = useState<PreviewRef | null>(null);
  const [previewBlocked, setPreviewBlocked] = useState<string | null>("正在检查预览命令…");
  const [previewError, setPreviewError] = useState<string | null>(null);
  const editable = captions !== null;
  useEffect(() => {
    if (!editable) return;
    previewAvailability(sha256, contextId)
      .then((a) => setPreviewBlocked(a.available ? null : a.reason))
      .catch((e) => setPreviewBlocked((e as Error).message));
  }, [editable, sha256, contextId]);
  const requestPreview = async (sentenceIndex: number) => {
    setPreviewError(null);
    pause();
    try {
      await sync.flush(); // 预览要套上刚改的内容：先等它们落进草稿
      setPreview({ id: await startPreview(sha256, contextId, sentenceIndex), sentenceIndex });
    } catch (e) {
      setPreviewError(`没有开始预览：${(e as Error).message}`);
    }
  };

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
      {info.audioCompareId && (
        <section>
          <button aria-expanded={listening} onClick={() => { pause(); setListening(!listening); }}>
            {listening ? "收起声音对比页" : "声音对比页"}
          </button>
          {listening && <iframe title="声音对比页" sandbox="allow-scripts" width="100%" height="560"
            src={`/api/registrations/${info.audioCompareId}/audio-compare/compare.html`} />}
        </section>
      )}
      <div className="workspace">
        <div className="main">
          <div className="stage" ref={stage} style={{ aspectRatio: `${info.width} / ${info.height}`, width: `min(100%, calc(68vh * ${info.width} / ${info.height}))` }}>
            <video
              ref={video}
              data-testid="video"
              src={`/api/videos/${info.sha256}/stream`}
              preload="auto"
              onPlay={() => { setListening(false); setPlaying(true); }}
              onPause={() => {
                setPlaying(false);
                syncFromVideo();
              }}
              onSeeked={syncFromVideo}
              onTimeUpdate={() => {
                if (video.current?.paused) syncFromVideo();
              }}
              onError={() => {
                // 取流被服务端拒绝（如视频文件已变化，409）时把原因显示出来；否则是浏览器自己无法解码
                const code = video.current?.error?.code;
                void fetch(`/api/videos/${sha256}/stream`, { headers: { range: "bytes=0-0" } })
                  .then(async (res) => {
                    if (res.ok) return setVideoError(`浏览器无法播放这个视频（错误码 ${code}）`);
                    setVideoError((await res.json().catch(() => null))?.error?.message ?? `视频读取失败（${res.status}）`);
                  })
                  .catch(() => setVideoError("没有连上审片工作台服务，无法读取视频"));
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
          {videoError && (
            <div role="alert" className="error" data-testid="video-error">
              {videoError}
            </div>
          )}
          {(transcript.status === "ok" || captions) && (
            <div className="sentence" data-testid="sentence-box">
              <span className="label">口播</span>
              <span className="text" data-testid="sentence">
                {captionNow?.changed ? captionNow.lines.flat().map((w) => w.text).join(" ") : (spoken?.text ?? "")}
              </span>
              {captionNow?.changed && <span className="badge">已改</span>}
              {captions && (
                <button data-testid="edit-captions" disabled={frozen} aria-pressed={editingCaption} onClick={toggleCaptionEditor}>
                  {editingCaption ? "收起改字幕（C）" : "改字幕（C）"}
                </button>
              )}
            </div>
          )}
          {captions && editingCaption && !frozen && (
            <CaptionEditor sentence={captionNow} edits={captionEdits} onPause={pause} previewBlocked={previewBlocked} onPreview={(i) => void requestPreview(i)} />
          )}
          {captionsError && (
            <div role="alert" className="error" data-testid="captions-error">
              这个版本现在不能改字幕：{captionsError}
            </div>
          )}
          {transcript.status === "error" && (
            <div role="alert" className="error" data-testid="transcript-error">
              逐词时间表用不了，已按没有时间表处理（播放和标注不受影响）：{transcript.message}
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
            <button className="primary" disabled={frozen} onClick={() => void addAnnotation(null)} data-testid="new-annotation">
              在当前帧新建标注（N）
            </button>
            <span className="hint">在画面上拖动画框；N 新建；S 把当前帧设为选中标注的起点；E 设为终点；Esc 离开输入框</span>
            <span className={`save ${syncState.status}`} data-testid="save-state">
              {syncState.status === "saving"
                ? "保存中…"
                : syncState.status === "lost"
                  ? "未保存：这个版本已在另一个页面打开，本页已变成只读"
                  : syncState.status === "failed"
                    ? `未保存：${syncState.error ?? ""}（输入的内容还在页面上，继续编辑会自动重试）`
                    : "草稿已自动保存"}
            </span>
            {syncState.status === "failed" && (
              <button data-testid="save-retry" onClick={() => sync.retry()}>
                重试保存
              </button>
            )}
            {syncState.status === "lost" && (
              <div role="alert" className="error" data-testid="lost-editor">
                这个版本已在另一个页面打开，本页已变成只读，不能再改草稿或提交（{syncState.error}）。
                {lostInputs.length > 0 && (
                  <>
                    {" "}
                    本页还没保存的输入如下（不会自动写回）：
                    <ul data-testid="lost-unconfirmed">
                      {lostInputs.map((l) => (
                        <li key={l.annotationId}>{l.text}</li>
                      ))}
                    </ul>
                  </>
                )}
                <button data-testid="take-edit" onClick={() => sync.reacquire()}>
                  在这里继续编辑
                </button>
                <span className="hint">会丢掉本页没保存的输入，重新载入完整草稿后才能编辑和提交</span>
              </div>
            )}
            {notice && (
              <span role="alert" className="error" data-testid="save-notice">
                {notice}
              </span>
            )}
          </div>
        </div>
        <div className="side">
        <SubmitPanel
          sha256={sha256}
          contextId={contextId}
          annotations={annotations}
          unchecked={recheck?.active ? recheck.items.filter((i) => i.result === null).length : 0}
          blocked={syncState.status === "lost"}
          editCount={captions?.edits.length ?? 0}
          beginSubmit={beginSubmit}
          endSubmit={endSubmit}
          submitted={submitted}
          onSubmitFailed={(code) => {
            // 失去编辑权：本页整体只读；草稿修订对不上：重新读一次，让页面回到服务端的样子
            if (code === "not_editor") sync.markLost("提交时服务端告知这个版本已在另一个页面打开");
            else if (code === "draft_revision_mismatch" || code === "stale_draft_revision" || code === "edit_preimage_mismatch") reload();
          }}
          onSubmitted={(r) => {
            // 成功后只读展示以返回的记录为准（不是页面上的本地状态）
            setAnnotations(r.record.annotations);
            setSubmitted(r);
            setSubmitting(false);
            setEditingCaption(false);
            setPreview(null);
            // 直接改动已经写进 words.json：口播句子重新读一次
            void loadTranscript(sha256).then(setTranscriptView).catch(() => {});
            onSubmitted();
          }}
          onStartAnother={startAnother}
          onFollowUpChange={(f) => {
            setSubmitted((r) => (r ? { ...r, followUps: f } : r));
            onDeliveryChange();
          }}
          onDeliveryChange={(d) => {
            setSubmitted((r) => (r ? { ...r, delivery: d } : r));
            onDeliveryChange();
          }}
          onFocusAnnotation={focusAnnotation}
        />
        {captions && !submitted && <EditsPanel captions={captions} edits={captionEdits} readOnly={frozen} onSeekSentence={seekSentence} />}
        {previewError && (
          <div role="alert" className="error" data-testid="preview-error">
            {previewError}
          </div>
        )}
        {preview && !submitted && <PreviewPane sha256={sha256} preview={preview} onClose={() => setPreview(null)} />}
        {recheck?.active && <RecheckPanel view={recheck} readOnly={frozen} onSeek={seek} onMark={(id, r) => void markCheck(id, r)} />}
        <AnnotationPanel
          readOnly={frozen}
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
