// Shorts 的音轨：从主编验收过的成片里取 from–to 这一段（人声处理链、音效、母带都已做好），
// 有冷开场时先放成片里冷开场那一小段，再接正文，
// 接上片尾引导的静音和音效，整段母带到 −14 LUFS、真峰值不超过 −1 dBTP，再和渲出的竖版画面合成。
//
// 电平规定同频道档案「频道声音」：音效比人声低多少 dB 按 K 加权算，人声取说话时的平均电平
// （50 毫秒窗，比最响处低 30 dB 以内的窗做能量平均），音效取最响的 50 毫秒。算法同第一期 sound/mix.py。
// 母带同 mix.py：整段固定增益，4 倍采样率限幅，按实测补增益，最多 3 遍。
import {execFileSync, spawnSync} from "node:child_process";
import {mkdtempSync, rmSync, writeFileSync} from "node:fs";
import path from "node:path";

const SR = 48000;
const KW = "highshelf=f=1681:g=4:t=q:w=0.707,highpass=f=38:t=q:w=0.5";

const ff = (args: string[], input?: Buffer): Buffer =>
  execFileSync("ffmpeg", ["-v", "error", ...args], {input, maxBuffer: 1 << 30});

/** 解码成 48 kHz 立体声 float32（交错） */
const decode = (file: string, from?: number, to?: number): Float32Array => {
  const seek = from === undefined ? [] : ["-ss", String(from), "-to", String(to)];
  const buf = ff([...seek, "-i", file, "-vn", "-ac", "2", "-ar", String(SR), "-f", "f32le", "-"]);
  return new Float32Array(buf.buffer, buf.byteOffset, buf.byteLength / 4).slice();
};

/** K 加权后的单声道 */
const kweight = (stereo: Float32Array): Float32Array => {
  const n = stereo.length / 2;
  const mono = new Float32Array(n);
  for (let i = 0; i < n; i++) mono[i] = (stereo[2 * i] + stereo[2 * i + 1]) / 2;
  const out = ff(["-f", "f32le", "-ar", String(SR), "-ac", "1", "-i", "-", "-af", KW, "-f", "f32le", "-"], Buffer.from(mono.buffer));
  return new Float32Array(out.buffer, out.byteOffset, out.byteLength / 4).slice();
};

/** 说话时的人声电平（dBFS，K 加权） */
export const speechDb = (stereo: Float32Array): number => {
  const v = kweight(stereo);
  const w = Math.round(0.05 * SR);
  const n = Math.floor(v.length / w);
  const r: number[] = [];
  for (let i = 0; i < n; i++) {
    let s = 0;
    for (let j = i * w; j < (i + 1) * w; j++) s += v[j] * v[j];
    r.push(Math.sqrt(s / w + 1e-12));
  }
  const db = r.map((x) => 20 * Math.log10(x));
  const max = Math.max(...db);
  const keep = r.filter((_, i) => db[i] > max - 30);
  return 10 * Math.log10(keep.reduce((a, x) => a + x * x, 0) / keep.length);
};

/** 音效的电平：最响的 50 毫秒窗 RMS（dBFS，K 加权） */
export const peakDb = (stereo: Float32Array): number => {
  const m = kweight(stereo);
  const w = Math.round(0.05 * SR);
  let s = 0;
  let best = 0;
  for (let i = 0; i < Math.max(m.length, w); i++) {
    const x = i < m.length ? m[i] : 0;
    s += x * x;
    if (i >= w) {
      const y = i - w < m.length ? m[i - w] : 0;
      s -= y * y;
    }
    if (i >= w - 1) best = Math.max(best, s / w);
  }
  return 10 * Math.log10(best + 1e-12);
};

const measure = (file: string): {I: number; tp: number; lra: number} => {
  const r = spawnSync("ffmpeg", ["-hide_banner", "-i", file, "-af", "ebur128=peak=true", "-f", "null", "-"], {encoding: "utf8", maxBuffer: 1 << 28});
  const err = r.stderr ?? "";
  if (!err.includes("Summary:")) throw new Error(`测响度失败：${file}\n${err.slice(-500)}`);
  const tail = err.slice(err.lastIndexOf("Summary:"));
  const I = Number(tail.split("I:")[1].split("LUFS")[0]);
  const lra = Number(tail.split("LRA:")[1].split("LU")[0]);
  const tp = Number(tail.split("Peak:")[1].split("dBFS")[0]);
  return {I, tp, lra};
};

export type ShortAudioInput = {
  film: string;
  mediaRoot: string;
  /** Shorts 在全片时间轴上的起点、片长止点、正文止点 */
  from: number;
  to: number;
  duration: number;
  /** 成片音轨取到哪一刻（句尾余音，见 ShortPlan.audioTo） */
  audioTo: number;
  /** 片尾引导的音效：at 相对 to */
  sfx: Array<{src: string; at: number; rel_db: number}>;
  /** 冷开场：成片里这一小段放在最前面（全片时间轴） */
  coldOpen?: {from: number; to: number};
  video: string;
  out: string;
  tmpRoot: string;
};

export type ShortAudioReport = {
  duration: number;
  integrated_lufs: number;
  true_peak_dbtp: number;
  lra_lu: number;
  master_gain_db: number;
  voice_speech_dbfs: number;
  sfx: Array<{src: string; at: number; rel_db: number}>;
};

export const mixShort = (o: ShortAudioInput): ShortAudioReport => {
  const tmp = mkdtempSync(path.join(o.tmpRoot, "short-audio-"));
  try {
    const coldN = o.coldOpen ? Math.round((o.coldOpen.to - o.coldOpen.from) * SR) : 0;
    const n = coldN + Math.round((o.duration - o.from) * SR);
    const mix = new Float32Array(n * 2);
    const fin = Math.round(0.01 * SR);
    const fout = Math.round(0.08 * SR);
    /** 把一段音频放在 at（采样点）起，首尾各淡入淡出一点，避免咔声 */
    const place = (seg: Float32Array, at: number, len: number) => {
      const m = Math.min(seg.length / 2, len);
      for (let i = 0; i < m; i++) {
        const g = Math.min(1, i / fin, (m - 1 - i) / fout);
        mix[2 * (at + i)] = seg[2 * i] * g;
        mix[2 * (at + i) + 1] = seg[2 * i + 1] * g;
      }
    };
    if (o.coldOpen) place(decode(o.film, o.coldOpen.from, o.coldOpen.to), 0, coldN);
    const seg = decode(o.film, o.from, o.audioTo);
    const segN = Math.min(seg.length / 2, n - coldN);
    place(seg, coldN, segN);
    const ref = speechDb(seg.subarray(0, segN * 2));
    const placed: ShortAudioReport["sfx"] = [];
    for (const s of o.sfx) {
      const x = decode(path.join(o.mediaRoot, s.src));
      const g = 10 ** ((ref + s.rel_db - peakDb(x)) / 20);
      const at = coldN + Math.round((o.to + s.at - o.from) * SR);
      for (let i = 0; i < x.length / 2 && at + i < n; i++) {
        mix[2 * (at + i)] += x[2 * i] * g;
        mix[2 * (at + i) + 1] += x[2 * i + 1] * g;
      }
      const scaled = x.map((v) => v * g);
      placed.push({src: s.src, at: Math.round((o.to + s.at) * 1000) / 1000, rel_db: Math.round((peakDb(scaled) - ref) * 10) / 10});
    }
    const pre = path.join(tmp, "pre.wav");
    ff(["-y", "-f", "f32le", "-ar", String(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", pre], Buffer.from(mix.buffer));
    const master = path.join(tmp, "master.wav");
    let gain = -14 - measure(pre).I;
    let m = {I: 0, tp: 0, lra: 0};
    for (let k = 0; k < 3; k++) {
      const af = `volume=${gain.toFixed(3)}dB,aresample=192000,alimiter=limit=${(10 ** (-1.2 / 20)).toFixed(4)}:attack=1:release=50:level=false:latency=1,aresample=48000`;
      ff(["-y", "-i", pre, "-af", af, "-c:a", "pcm_s24le", master]);
      m = measure(master);
      if (Math.abs(m.I + 14) <= 0.05 && m.tp <= -1.0) break;
      gain += -14 - m.I;
    }
    ff(["-y", "-i", o.video, "-i", master, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-shortest", o.out]);
    const dur = Number(execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", o.out]).toString().trim());
    return {
      duration: dur,
      integrated_lufs: m.I,
      true_peak_dbtp: m.tp,
      lra_lu: m.lra,
      master_gain_db: Math.round(gain * 100) / 100,
      voice_speech_dbfs: Math.round(ref * 10) / 10,
      sfx: placed,
    };
  } finally {
    rmSync(tmp, {recursive: true, force: true});
  }
};

export const writeJson = (file: string, v: unknown) => writeFileSync(file, `${JSON.stringify(v, null, 1)}\n`);
