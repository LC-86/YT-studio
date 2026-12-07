// 镜头迁移：camera.keys 切成段表，给每个运动段的开始挑基准（按顺序，命中即用）：
//   1. 和某段走路时间重叠过半 → 挂出发点（跟走）；
//   2. 开始前后 0.5 秒内有触发动作开始 → 挂动作（推近、拉远）；
//   3. 否则挂词，并列进报告。
import {type CameraKey, type Segment, motionSpans, toSegments} from "./camera-segments";
import {round6} from "./expr";
import {offsetText} from "./lift-layout";

const CAMERA_TRIGGERS = new Set(["point", "present", "push", "slap", "wave", "cheer"]);
const TRIGGER_NEAR = 0.5;
const EPS = 1e-6;

/** 能当基准的走路段（出发点的事件名和起止时间）和动作 */
export type CameraAnchors = {
  walks: Array<{id: string; start: number; end: number}>;
  actions: Array<{id: string; action: string; start: number}>;
  /** 不晚于第一个词的时间写死 */
  fixed: (t: number) => boolean;
  word: (t: number, path: string) => string;
};

export type UnfollowedMove = {id: string; start: number; expr: string};

export const liftCamera = (keys: CameraKey[], duration: number, frameHeight: number | undefined, anchors: CameraAnchors) => {
  const unfollowed: UnfollowedMove[] = [];
  const counts = {走路: 0, 动作: 0, 词: 0, 绝对秒: 0};
  const startOf = (id: string, start: number, end: number): string => {
    if (anchors.fixed(start)) {
      counts.绝对秒++;
      return `=${round6(start)}`;
    }
    const overlap = (w: {start: number; end: number}) => Math.min(end, w.end) - Math.max(start, w.start);
    const walk = anchors.walks
      .filter((w) => overlap(w) > (end - start) / 2 + EPS)
      .sort((a, b) => overlap(b) - overlap(a))[0];
    if (walk) {
      counts.走路++;
      return `@${walk.id}${offsetText(round6(start - walk.start))}`;
    }
    const action = anchors.actions
      .filter((a) => CAMERA_TRIGGERS.has(a.action) && Math.abs(a.start - start) <= TRIGGER_NEAR + EPS)
      .sort((a, b) => Math.abs(a.start - start) - Math.abs(b.start - start))[0];
    if (action) {
      counts.动作++;
      return `@${action.id}${offsetText(round6(start - action.start))}`;
    }
    counts.词++;
    const expr = anchors.word(start, `camera.segments（${id}）.start`);
    unfollowed.push({id, start, expr});
    return expr;
  };
  const segments: Segment[] = toSegments(keys, duration, motionSpans(keys, duration, frameHeight), startOf);
  return {segments, unfollowed, counts};
};
