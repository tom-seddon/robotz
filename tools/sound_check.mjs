// Check what reaches the sound chip in jsbeeb, frame by frame, against what tools/sounds.py fitted to the ST's samples.
//
//   node tools/sound_check.mjs
//
// Every sound's started in turn, on the high scores' page, where there's nothing else to hear; the bonus's goes round twice.
// Then the longest over the loading of a level, where the interrupt plays it: no frame of it may be missing or late.

import { execFile } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { boot, symbols } from "./jsbeeb.mjs";

const Disc = process.env.DISC || "build/robotz.ssd", Bonus = 1, Longest = 3;

async function part(model) {
    const s = await boot(model, Disc), at = symbols(process.env.SYMBOLS || "build/robotz.json"), cpu = s.processor;
    const peek = (name, i = 0) => cpu.peekmem(at[name] + i);
    const poke = (name, ...values) => s.writeMemory(at[name], values);
    const data = readFileSync("build/game/sounds.bin"), wrong = [];
    let frames = 0;

    // Listen: the chip's registers, from the bytes that reach it. Silent parts' pitches don't matter.
    const chip = { period: [0, 0, 0], level: [15, 15, 15, 15], noise: 0 }, hear = cpu.soundChip.poke.bind(cpu.soundChip);
    let latched = 0;
    cpu.soundChip.poke = (v) => {
        if (v & 0x80) latched = v >> 4 & 7;
        const channel = latched >> 1;
        if (latched & 1) chip.level[channel] = v & 15;
        else if (channel === 3) chip.noise = v & 7;
        else chip.period[channel] = v & 0x80 ? chip.period[channel] & 0x3f0 | v & 15 : chip.period[channel] & 15 | (v & 63) << 4;
        return hear(v);
    };
    const now = () => {
        const { period: p, level: l, noise } = chip, buzz = noise === 3;
        return [l[0] < 15 && p[0], l[0], l[1] < 15 && p[1], l[1], l[2], l[3] < 15 && noise, l[3], l[3] < 15 && buzz && p[2]].join();
    };
    const wanted = (sound, frame) => {
        const from = (peek("SoundLo", sound) + 256 * peek("SoundHi", sound) - at.Sounds) + frame * 5, [a, b, c, d, e] = data.subarray(from, from + 5);
        const kind = e >> 4, level = e & 15, buzz = kind === 3;
        return [a >> 4 < 15 && (a & 15 | b << 4), a >> 4, c >> 4 < 15 && (c & 15 | d << 4), c >> 4, 15, level < 15 && kind, level, level < 15 && buzz && (c & 15 | d << 4)].join();
    };
    const Silence = "false,15,false,15,15,false,15,false";
    const begin = (sound) => {
        poke("sound", sound), poke("chipat", peek("SoundLo", sound), peek("SoundHi", sound)), poke("chipleft", peek("SoundLength", sound) + 1);
    };
    const compare = (what, want) => {
        frames++;
        if (now() !== want) wrong.push({ model, what, want, have: now() });
    };

    // Compare a field after each, at vsync: the frame's been played by then
    for (let i = 0; !peek("front") || peek("chipleft") !== 1; i++) {           // the credits' sound's been
        if (i > 2000) throw new Error("the credits never came");
        await s.runFrames(1);
    }
    await s.runFrames(3);
    compare("silence after the credits' sound", Silence);
    for (let sound = 0; sound < 10; sound++) {
        const length = peek("SoundLength", sound);
        begin(sound);
        for (let frame = 0; frame < length * (sound === Bonus ? 2 : 1); frame++) {
            await s.runFrames(1);
            compare(`sound ${sound}, frame ${frame}`, wanted(sound, frame % length));
        }
        if (sound !== Bonus) await s.runFrames(1), compare(`after sound ${sound}`, Silence);
    }

    let loading = false, loaded = 0;
    cpu.debugInstruction.add((pc) => { if (pc === at.show_level) begin(Longest), loading = true; });
    s.keyDownRaw([9, 4]);
    while (!loading) await s.runFrames(1);
    s.keyUpRaw([9, 4]);
    for (let i = 0, first; i < 40; i++) {
        const left = peek("chipleft"), next = peek("SoundLength", Longest) - left;
        if (peek("sound") !== Longest) break;                                  // (a robot's fired: that's all we can hear)
        first ??= next, loaded += peek("loading");
        // One may come after vsync, where we look, when there's a lot to draw: a few ms late, and the next is on time
        if (Math.abs(next - first - i) > 1) wrong.push({ model, what: "out of step in loading", field: i, frame: next - first });
        if (next >= 0) compare(`loading, frame ${next}`, wanted(Longest, next));
        await s.runFrames(1);
    }
    if (loaded < 8) wrong.push({ model, what: "the level loaded too soon to tell", loaded });
    return { frames, wrong };
}

if (process.argv[2]) {
    console.log("RESULT " + JSON.stringify(await part(process.argv[2])));
    process.exit(0);
}
const Models = ["B-DFS1.2", "Master"];
const results = await Promise.all(Models.map((model) => new Promise((done) =>
    execFile(process.execPath, [fileURLToPath(import.meta.url), model], { maxBuffer: 1 << 26, timeout: 100000 }, (error, stdout, stderr) => {
        const line = stdout.split("\n").find((l) => l.startsWith("RESULT "));
        done(line ? JSON.parse(line.slice(7)) : { frames: 0, wrong: [{ model, failed: (stderr || String(error)).slice(-500) }] });
    }))));
const wrong = results.flatMap((r) => r.wrong);
console.log(`${wrong.length ? "WRONG" : "ok   "} the sounds: what reaches the chip is what was fitted, in ${results.reduce((n, r) => n + r.frames, 0) - wrong.length} frames, on a B and a Master; and a level's loading doesn't stop it`);
for (const w of wrong.slice(0, 10)) console.log("     ", JSON.stringify(w));
process.exitCode = wrong.length ? 1 : 0;
