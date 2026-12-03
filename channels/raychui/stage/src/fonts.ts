import {continueRender, delayRender, staticFile} from "remotion";
import {FONT_FACES, PUBLIC} from "./theme";

let started = false;

/** 加载频道字体；全部加载完（或失败）后才放行渲染。 */
export const loadFonts = () => {
  if (started || typeof document === "undefined") return;
  started = true;
  const handle = delayRender("Loading channel fonts");
  Promise.all(
    FONT_FACES.map((f) =>
      new FontFace(f.family, `url(${staticFile(`${PUBLIC.stage}/${f.file}`)})`, {weight: f.weight, style: "normal"})
        .load()
        .then((face) => {
          document.fonts.add(face);
        }),
    ),
  )
    .then(() => continueRender(handle))
    .catch((err) => {
      console.error("Font load failed", err);
      continueRender(handle);
    });
};
