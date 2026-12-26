// Take pictures of the title, the credits, the high scores and the first level, in jsbeeb.
//
//   node tools/shots.mjs [MODEL [DISC]]      build/shot-*.png; "Master" and build/robotz.ssd if none's named

import { writeFileSync } from "node:fs";
import { BBC } from "jsbeeb/src/keymap.js";
import { boot, symbols, until } from "./jsbeeb.mjs";

const model = process.argv[2] ?? "Master", at = symbols("build/robotz.json");
const s = await boot(model, process.argv[3] ?? "build/robotz.ssd");
const shot = async (name) => writeFileSync(`build/shot-${name}.png`, await s.screenshot());
await until(s, at.front, 1, 800);
for (const [frames, name] of [[40, "title"], [120, "credits"], [480, "scores"]]) await s.runFrames(frames), await shot(name);
s.keyDownRaw(BBC.RETURN);
await until(s, at.front, 0, 100);
s.keyUpRaw(BBC.RETURN);
await s.runFrames(60), await shot("play");
console.log(`build/shot-title.png, -credits, -scores and -play, on a ${model}`);
process.exit(0);
