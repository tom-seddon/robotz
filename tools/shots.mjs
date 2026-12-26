// Take pictures of the loading, the title, the credits, the high scores and the first level, in jsbeeb.
//
//   node tools/shots.mjs [MODEL [DISC]]      build/shot-*.png; "Master" and build/robotz.ssd if none's named

import { writeFileSync } from "node:fs";
import { BBC } from "jsbeeb/src/keymap.js";
import { boot, symbols, until } from "./jsbeeb.mjs";

const model = process.argv[2] ?? "Master", at = symbols("build/robotz.json");
const s = await boot(model, process.argv[3] ?? "build/robotz.ssd");
const shot = async (name) => writeFileSync(`build/shot-${name}.png`, await s.screenshot());
let loaded = 0;
s.processor.debugInstruction.add((pc) => { if (pc === [at["boot.shown"], at.main][loaded]) loaded++; });
const reach = async (n) => { for (let i = 0; loaded < n; i++) { if (i > 800) throw new Error("it never loaded"); await s.runFrames(1); } };
await reach(1), await s.runFrames(10), await shot("loading");
await reach(2);
for (const [frames, name] of [[60, "credits"], [480, "scores"], [450, "title"]]) await s.runFrames(frames), await shot(name);
s.keyDownRaw(BBC.RETURN);
await until(s, at.front, 0, 100);
s.keyUpRaw(BBC.RETURN);
await s.runFrames(60), await shot("play");
console.log(`build/shot-loading.png, -credits, -scores, -title and -play, on a ${model}`);
process.exit(0);
