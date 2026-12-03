import {useEffect, useState} from "react";
import {continueRender, delayRender, staticFile} from "remotion";

const FACES: Array<{file: string; family: string; weight: string}> = [
  {file: "fonts/PermanentMarker-Regular.ttf", family: "Permanent Marker", weight: "400"},
  {file: "fonts/Kalam-Bold.ttf", family: "Kalam", weight: "700"},
  {file: "fonts/Caveat-SemiBold.ttf", family: "Caveat", weight: "600"},
  {file: "fonts/Caveat-Bold.ttf", family: "Caveat", weight: "700"},
  {file: "fonts/Inter-500.ttf", family: "Inter", weight: "500"},
  {file: "fonts/Inter-600.ttf", family: "Inter", weight: "600"},
  {file: "fonts/Inter-700.ttf", family: "Inter", weight: "700"},
  {file: "fonts/Inter-800.ttf", family: "Inter", weight: "800"},
];

let fontsPromise: Promise<void> | null = null;

export const loadFonts = (): Promise<void> => {
  if (typeof document === "undefined") return Promise.resolve();
  if (fontsPromise) return fontsPromise;
  const handle = delayRender("Loading channel fonts");
  fontsPromise = Promise.all(
    FACES.map((f) =>
      new FontFace(f.family, `url(${staticFile(f.file)})`, {weight: f.weight, style: "normal"})
        .load()
        .then((face) => {
          (document.fonts as unknown as {add: (f: FontFace) => void}).add(face);
        }),
    ),
  )
    .then(() => undefined)
    .finally(() => continueRender(handle));
  return fontsPromise;
};

/** True once fonts are in; holds the frame until text can be measured with real metrics. */
export const useFontsReady = (): boolean => {
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender("Measuring text with loaded fonts"));
  useEffect(() => {
    let alive = true;
    loadFonts().then(() => {
      if (alive) setReady(true);
    });
    return () => {
      alive = false;
    };
  }, []);
  useEffect(() => {
    if (ready) continueRender(handle);
  }, [ready, handle]);
  return ready;
};
