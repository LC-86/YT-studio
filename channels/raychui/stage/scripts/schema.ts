import {parseArgs} from "node:util";
import {z} from "zod";
import {layoutSchema, routeSchema, wordsSchema} from "../src/contract/schema";
import {layoutSourceSchema, routeSourceSchema} from "./lib/anchors/source-schema";
import {shortSpecSchema} from "./lib/short";

const schemas = {
  layout: layoutSchema,
  route: routeSchema,
  words: wordsSchema,
  source: z.strictObject({"layout.src": layoutSourceSchema, "route.src": routeSourceSchema}),
  shortSpec: shortSpecSchema,
};
const {values: {only}} = parseArgs({options: {only: {type: "string"}}});
const output = Object.fromEntries(Object.entries(schemas)
  .filter(([name]) => only === undefined || name === only)
  .map(([name, schema]) => [name, z.toJSONSchema(schema, {io: "input", reused: "ref"})]));
if (only !== undefined && !Object.hasOwn(output, only)) {
  throw new Error("可选 " + Object.keys(schemas).join(", "));
}
console.log(JSON.stringify(only === undefined ? output : output[only]));
