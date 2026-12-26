// Check the titles, the high scores and the controls in jsbeeb, against the ST's own (tools/st_front.py).
//
//   node tools/front_check.mjs
//
// Holds the keys that the ST's stick was given, frame for frame, and compares the table and the letter being picked at every
// frame waited for, and when each game started. Then the pages, the joystick, giving up, and the cheat, on a B and a Master.

import { execFile } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { boot, symbols } from "./jsbeeb.mjs";

const Disc = process.env.DISC || "build/robotz.ssd", Symbols = process.env.SYMBOLS || "build/robotz.json";
const { runs, pages } = JSON.parse(readFileSync("build/game/front.json"));
const Keys = { left: [1, 6], right: [2, 4], fire: [9, 4], up: [8, 4], down: [8, 6], escape: [0, 7], q: [0, 1], l: [6, 5] };
const Words = [[4, 6], [2, 2], [3, 3], [3, 2], [2, 6], [7, 3], [3, 3], [2, 2], [1, 5], [6, 5], [2, 2], [4, 4]];   // BERT PRESLEY
const ScreenBase = 0x4180;

async function machine(model) {
    const s = await boot(model, Disc), at = symbols(Symbols), cpu = s.processor;
    const peek = (name, i = 0) => cpu.peekmem(at[name] + i);
    return { s, at, cpu, peek, hold: (key, on) => (on ? s.keyDownRaw(key) : s.keyUpRaw(key)) };
}

// One run's chain of games, by the keys
async function chain(run) {
    const { s, at, cpu, peek, hold } = await machine("B-DFS1.2");
    const table = () => [...[...Array(24).keys()].map((i) => peek("Names", i)),
        ...[...Array(8).keys()].map((i) => peek("ScoreLo", i) + 256 * peek("ScoreHi", i)), peek("letter")];
    const result = { frames: 0, ends: 0, wrong: [] };
    let n = -1, end = -1, want;
    cpu.debugInstruction.add((pc) => {
        if (pc === at.titles && ++end < run.ends.length) {
            n = -1;
            hold(Keys.escape, false);
            s.writeMemory(at.score, [run.ends[end].score & 255, run.ends[end].score >> 8]);
        } else if (pc === at.next_frame && peek("front") && run.ends[end]) {
            const { sticks, table: notes } = run.ends[end], stick = sticks[++n] ?? 0;
            want = notes.findLast(([from]) => from <= n)[1];
            const have = table();
            if (have.some((v, i) => v !== want[i])) result.wrong.push({ end, frame: n, want: want.join(), have: have.join() });
            hold(Keys.left, stick & 4), hold(Keys.right, stick & 8), hold(Keys.fire, stick & 128);
            result.frames++;
        } else if (pc === at.new_game && run.ends[end]) {
            if (n + 1 !== run.ends[end].sticks.length) result.wrong.push({ end, started: n + 1, want: run.ends[end].sticks.length });
            hold(Keys.fire, false), hold(Keys.left, false), hold(Keys.right, false), hold(Keys.escape, true);
            result.ends++;
        }
    });
    for (let i = 0; i < 900 && end < run.ends.length; i++) await s.runFrames(20);
    if (end < run.ends.length) result.wrong.push({ stuck: end, frame: n });
    return result;
}

// The pages, the joystick and the cheat
async function rest(model) {
    const { s, at, cpu, peek, hold } = await machine(model), result = { frames: 0, ends: 0, wrong: [] };
    const expect = (what, have, want) => { if (have !== want) result.wrong.push({ model, what, have, want }); };
    const page = (name) => {
        const lines = Buffer.from(pages[name], "base64");
        let wrong = 0;
        for (let y = 0; y < 200; y++)
            for (let x = 0; x < 80; x++) wrong += cpu.peekmem(ScreenBase + (y >> 3) * 640 + x * 8 + (y & 7)) !== lines[y * 80 + x];
        expect(`${name}: bytes wrong`, wrong, 0);
    };
    const axes = [0x8000, 0x8000];
    for (const axis of [0, 1]) cpu.adconverter.setChannelSource(axis, { getValue: () => axes[axis], dispose() {} });
    let waits = 0, ways;                        // (`ways` once they're read: they're half-read at times)
    cpu.debugInstruction.add((pc) => { waits += pc === at.next_frame && peek("front") === 1; if (pc === at["main.stickread"]) ways = peek("stick") & 15; });
    while (waits < 20) await s.runFrames(1);
    page("title");
    while (waits < 100) await s.runFrames(1);
    page("credits");
    const start = async (press) => {
        press(true);
        for (let i = 0; peek("front"); i++) { if (i > 100) return expect("a game started", false, true); await s.runFrames(1); }
        press(false);
        await s.runFrames(40);
    };
    await start((on) => cpu.sysvia.setJoystickButton(0, on));
    expect("joystick", peek("joystick"), 1);
    for (const [across, down, want, what] of [[0xffff, 0x8000, 4, "left"], [0, 0x8000, 8, "right"], [0x8000, 0xffff, 1, "up"],
        [0x8000, 0, 2, "down"], [0x8000, 0x8000, 0, "middle"], [0xffff, 0, 6, "left and down"], [0x5000, 0xb000, 0, "nearly middle"]]) {
        axes[0] = across, axes[1] = down;
        await s.runFrames(5);
        expect(`joystick ${what}`, ways, want);
    }
    axes[0] = axes[1] = 0x8000;
    hold(Keys.q, true), await s.runFrames(5), hold(Keys.q, false);
    expect("Q does nothing", peek("front"), 0);
    hold(Keys.escape, true), await s.runFrames(5), hold(Keys.escape, false);
    expect("ESCAPE gives up", peek("front"), 1);
    await s.runFrames(80);
    await start((on) => hold(Keys.fire, on));
    expect("joystick, by the keys", peek("joystick"), 0);
    axes[0] = 0xffff;
    await s.runFrames(5);
    expect("an idle joystick's ways", ways, 0);
    for (const key of Words) hold(key, true), await s.runFrames(4), hold(key, false), await s.runFrames(2);
    expect("the cheat", peek("cheat"), 1);
    const level = peek("level");
    hold(Keys.l, true), await s.runFrames(5), hold(Keys.l, false), await s.runFrames(60);
    expect("L", peek("level"), level + 1);
    return result;
}

if (process.argv[2]) {
    const what = process.argv[2];
    console.log("RESULT " + JSON.stringify(/^\d+$/.test(what) ? await chain(runs[what]) : await rest(what)));
    process.exit(0);
}
const jobs = [...runs.keys(), "B-DFS1.2", "Master"];
const results = await Promise.all(jobs.map((what) => new Promise((done) =>
    execFile(process.execPath, [fileURLToPath(import.meta.url), what], { maxBuffer: 1 << 26, timeout: 100000 }, (error, stdout, stderr) => {
        const line = stdout.split("\n").find((l) => l.startsWith("RESULT "));
        done(line ? JSON.parse(line.slice(7)) : { frames: 0, ends: 0, wrong: [{ what, failed: (stderr || String(error)).slice(-500) }] });
    }))));
const sum = (what) => results.reduce((n, r) => n + r[what], 0), wrong = results.flatMap((r, i) => r.wrong.map((w) => ({ job: jobs[i], ...w })));
const total = runs.reduce((n, r) => n + r.ends.length, 0), good = !wrong.length && sum("ends") === total;
console.log(`${good ? "ok   " : "WRONG"} the titles: ${sum("ends")} of ${total} ended games' high scores and names the same as the ST's, over ${sum("frames")} frames; pages, joystick, giving up and the cheat, on a B and a Master`);
for (const w of wrong.slice(0, 10)) console.log("     ", JSON.stringify(w));
process.exitCode = good ? 0 : 1;
