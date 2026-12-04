/** 帧号与秒的换算。时间以帧号为准，秒 = 帧号 / 帧率。 */
export const frameToSeconds = (frame: number, fps: number) => frame / fps;

/** 播放位置（秒）所在的帧号；加一点容差，避免 2/25*25 这类浮点误差少算一帧。 */
export const secondsToFrame = (seconds: number, fps: number) => Math.floor(seconds * fps + 1e-6);

/** 跳到某帧时设置的播放位置：落在这一帧的中间，避免落在帧边界上被浏览器取成前一帧。 */
export const frameSeekTime = (frame: number, fps: number) => (frame + 0.5) / fps;

export const clampFrame = (frame: number, frameCount: number) => Math.max(0, Math.min(frameCount - 1, frame));
