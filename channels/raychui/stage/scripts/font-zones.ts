import {readFileSync, writeFileSync} from "node:fs";
import {FONT_ZONES} from "../src/theme";

const file = new URL("../font-zones.json", import.meta.url);
const data = JSON.stringify(FONT_ZONES, null, 2) + "\n";
if (process.argv.includes("--check")) {
  if (readFileSync(file, "utf8") !== data) throw new Error("字体分区未同步：运行 npm run font-zones");
} else {
  writeFileSync(file, data);
}
