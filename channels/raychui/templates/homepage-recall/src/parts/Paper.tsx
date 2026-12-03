import React from "react";

/**
 * Paper grain as an SVG turbulence overlay (no bitmap asset needed).
 * `tone` is the speckle colour; `freq` / `alpha` shape it from fine speckle to mottling.
 */
export const Grain: React.FC<{
  id: string;
  seed: number;
  opacity: number;
  tone: [number, number, number];
  /** feTurbulence baseFrequency, e.g. "0.85" (fine speckle) or "0.035 0.5" (short fibres). */
  freq?: string;
  octaves?: number;
  /** Alpha row of the colour matrix applied to the noise's red channel. */
  alpha?: string;
}> = ({id, seed, opacity, tone, freq = "0.85", octaves = 2, alpha = "1.5 0 0 0 -0.55"}) => {
  const [r, g, b] = tone.map((v) => v / 255);
  return (
    <svg
      width="100%"
      height="100%"
      style={{position: "absolute", inset: 0, pointerEvents: "none", opacity, mixBlendMode: "multiply"}}
    >
      <filter id={id} x="0" y="0" width="100%" height="100%">
        <feTurbulence
          type="fractalNoise"
          baseFrequency={freq}
          numOctaves={octaves}
          seed={seed}
          result="n"
        />
        <feColorMatrix
          in="n"
          type="matrix"
          values={`0 0 0 0 ${r}  0 0 0 0 ${g}  0 0 0 0 ${b}  ${alpha}`}
        />
      </filter>
      <rect width="100%" height="100%" filter={`url(#${id})`} />
    </svg>
  );
};

/** Soft light falloff across a sheet so it reads as paper under a lamp, not a flat fill. */
export const SheetLight: React.FC<{strength?: number}> = ({strength = 1}) => (
  <div
    style={{
      position: "absolute",
      inset: 0,
      pointerEvents: "none",
      background: `linear-gradient(128deg, rgba(255,255,255,${0.22 * strength}) 0%, rgba(255,255,255,0) 38%, rgba(70,50,20,0) 62%, rgba(70,50,20,${0.07 * strength}) 100%)`,
    }}
  />
);
