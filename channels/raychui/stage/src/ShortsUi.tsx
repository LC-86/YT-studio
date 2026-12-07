// 自查用的 Shorts 播放界面示意（只在 `npm run short -- stills --ui` 时叠在分区版式上，成品不画）：
// 顶上搜索和菜单、右侧点赞/不喜欢/评论/分享/混剪一列、相关视频链接、频道名和订阅、标题、音乐。
// 位置照手机上的 YouTube Shorts（1080×1920 画面像素），用来看要读的字和小炸有没有被按钮压住、平台白字在黑底栏上清不清楚。
import React from "react";

const FONT = '-apple-system, "Helvetica Neue", Arial, sans-serif';
const SHADOW = "0 2px 6px rgba(0,0,0,.65)";

const Button: React.FC<{top: number; icon: string; label: string}> = ({top, icon, label}) => (
  <div style={{position: "absolute", right: 24, top, width: 113, display: "flex", flexDirection: "column", alignItems: "center", gap: 6, color: "#fff", fontSize: 28, textShadow: SHADOW}}>
    <div style={{width: 113, height: 113, borderRadius: "50%", background: "rgba(40,40,40,.55)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 54}}>{icon}</div>
    {label}
  </div>
);

export const ShortsUi: React.FC = () => (
  <div style={{position: "absolute", inset: 0, fontFamily: FONT}}>
    <div style={{position: "absolute", left: 0, right: 0, top: 0, height: 173, background: "linear-gradient(rgba(0,0,0,.35), transparent)"}} />
    <div style={{position: "absolute", left: 0, right: 0, bottom: 0, height: 576, background: "linear-gradient(transparent, rgba(0,0,0,.55))"}} />
    <div style={{position: "absolute", right: 162, top: 61, color: "#fff", fontSize: 56, lineHeight: 1, textShadow: SHADOW}}>⌕</div>
    <div style={{position: "absolute", right: 49, top: 61, color: "#fff", fontSize: 56, lineHeight: 1, textShadow: SHADOW}}>⋮</div>
    <Button top={960} icon="👍" label="1.2K" />
    <Button top={1117} icon="👎" label="Dislike" />
    <Button top={1275} icon="💬" label="48" />
    <Button top={1432} icon="↗" label="Share" />
    <Button top={1590} icon="⟳" label="Remix" />
    <div
      style={{
        position: "absolute",
        left: 48,
        top: 1478,
        maxWidth: 821,
        background: "rgba(255,255,255,.92)",
        color: "#111",
        borderRadius: 27,
        padding: "9px 26px",
        fontSize: 31,
        whiteSpace: "nowrap",
        overflow: "hidden",
        textOverflow: "ellipsis",
      }}
    >
      ▶ Related video: the full episode title goes here
    </div>
    <div style={{position: "absolute", left: 48, top: 1567, display: "flex", alignItems: "center", gap: 22, color: "#fff", fontSize: 37, fontWeight: 600, textShadow: SHADOW}}>
      <span style={{width: 76, height: 76, borderRadius: "50%", background: "#D97757", display: "inline-block"}} />
      @RayChui
      <span style={{background: "#fff", color: "#111", borderRadius: 43, padding: "8px 28px", fontSize: 32, textShadow: "none"}}>Subscribe</span>
    </div>
    <div style={{position: "absolute", left: 48, right: 184, top: 1670, color: "#fff", fontSize: 37, lineHeight: 1.3, textShadow: SHADOW}}>
      The Shorts title sits here: about two lines of white text on the bottom bar
    </div>
    <div style={{position: "absolute", left: 48, top: 1814, color: "#fff", fontSize: 31, textShadow: SHADOW}}>♫ Original audio</div>
  </div>
);
