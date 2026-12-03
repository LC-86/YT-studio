import React, {useMemo} from "react";
import {Img, staticFile} from "remotion";
import type {PageCopy} from "../input";
import {tornRectPath} from "../paper";
import {CLIP, COLORS, COVER_INSET} from "../theme";
import {flapShade} from "./KraftCover";
import {Grain, SheetLight} from "./Paper";
import {PrintedPage, Skeleton} from "./PrintedPage";

const CLIP_SHADOW =
  "drop-shadow(0px 1px 1.2px rgba(40,30,16,0.30)) drop-shadow(5px 9px 11px rgba(40,30,16,0.16))";
const TAPE_SHADOW = "drop-shadow(0px 1px 1px rgba(40,30,16,0.14))";

/**
 * The homepage clipping: a printed screenshot on white paper with a torn rim,
 * two tape strips pressing the top corners. The printed copy is only mounted
 * while `showPrint` is true; otherwise the page is a copy-independent grey
 * blank, so no frame outside the read window can leak any of the text.
 * `theta` is the flap angle; the standing flap's shadow falls on the page.
 * `children` sit above the tape (the kraft cover).
 */
export const Clipping: React.FC<{page: PageCopy; showPrint: boolean; theta: number; children?: React.ReactNode}> = ({
  page,
  showPrint,
  theta,
  children,
}) => {
  const torn = useMemo(() => tornRectPath(CLIP.w, CLIP.h, 11, {step: 6, fibre: 1.0, wander: 2.8}), []);
  const inset = CLIP.printInset;
  const shade = flapShade(theta);
  const shadeH = shade.bottom - shade.top;
  return (
    <div
      style={{
        position: "absolute",
        left: CLIP.cx - CLIP.w / 2,
        top: CLIP.cy - CLIP.h / 2,
        width: CLIP.w,
        height: CLIP.h,
        transform: `rotate(${CLIP.rot}deg)`,
        zIndex: 10,
      }}
    >
      <div style={{position: "absolute", inset: 0, filter: CLIP_SHADOW}}>
        <div style={{position: "absolute", inset: 0, clipPath: `path('${torn}')`, background: COLORS.clipPaper}}>
          <div
            style={{
              position: "absolute",
              left: inset,
              top: inset,
              width: CLIP.w - 2 * inset,
              height: CLIP.h - 2 * inset,
              background: COLORS.printBg,
              boxShadow: "inset 0 0 0 1px #E3DED3",
              borderRadius: 3,
              overflow: "hidden",
            }}
          >
            {showPrint ? <PrintedPage page={page} /> : <Skeleton heroArt={page.heroArt} />}
          </div>
          {shade.alpha > 0.004 && shadeH > 1 ? (
            <div
              style={{
                position: "absolute",
                left: 0,
                right: 0,
                top: COVER_INSET + shade.top,
                height: shadeH,
                background: `linear-gradient(180deg, rgba(45,28,10,${shade.alpha}) 0%, rgba(45,28,10,${shade.alpha * 0.45}) 45%, rgba(45,28,10,0) 100%)`,
              }}
            />
          ) : null}
          <SheetLight />
          <Grain id="clipGrain" seed={4} opacity={0.22} tone={[120, 108, 90]} />
        </div>
      </div>

      <Img
        src={staticFile("paper/tape-sage.png")}
        style={{position: "absolute", left: -58, top: -34, width: 128, rotate: "-36deg", filter: TAPE_SHADOW}}
      />
      <Img
        src={staticFile("paper/tape-cream.png")}
        style={{position: "absolute", left: CLIP.w - 70, top: -30, width: 124, rotate: "33deg", filter: TAPE_SHADOW}}
      />

      {children}
    </div>
  );
};
