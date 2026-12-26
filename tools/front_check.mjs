// Check the titles, the high scores and the controls in jsbeeb, against the ST's own (tools/st_front.py).
//
//   node tools/front_check.mjs
//
// Holds the keys that the ST's stick was given, frame for frame, and compares the table at every frame waited for, and when
// each game started. A name that the ST's stick picked is typed here instead: first at random, with DELETE and keys that
// shouldn't count, compared every frame with what should be there, and then the ST's name, so that the tables stay the same.
// Then the pages, the version, the cursor, the joystick, giving up, pausing, and the cheat, on a B and a Master.

import { readFileSync, writeFileSync } from "node:fs";
import { BBC } from "jsbeeb/src/keymap.js";
import { boot, onceLoaded, runPart, symbols } from "./jsbeeb.mjs";

const Disc = process.env.DISC || "build/robotz.ssd", Symbols = process.env.SYMBOLS || "build/robotz.json";
const { runs, pages } = JSON.parse(readFileSync("build/game/front.json"));
const Keys = { left: [1, 6], right: [2, 4], fire: [9, 4], up: [8, 4], down: [8, 6], escape: [0, 7], p: [7, 3], q: [0, 1], l: [6, 5] };
const Words = [[4, 6], [2, 2], [3, 3], [3, 2], [2, 6], [7, 3], [3, 3], [2, 2], [1, 5], [6, 5], [2, 2], [4, 4]];   // BERT PRESLEY
const ScreenBase = 0x4180, Version = process.env.VERSION || readFileSync("build/version.txt", "latin1").trim();
const Font = readFileSync(new URL("../node_modules/jsbeeb/public/roms/os.rom", import.meta.url));     // the OS's letters, from SPACE

async function machine(model) {
    const s = await boot(model, Disc), at = symbols(Symbols), cpu = s.processor;
    const peek = (name, i = 0) => cpu.peekmem(at[name] + i);
    return { s, at, cpu, peek, hold: (key, on) => (on ? s.keyDownRaw(key) : s.keyUpRaw(key)) };
}

const Typed = [..."ABCDEFGHIJKLMNOPQRSTUVWXYZ", "SPACE"], Space = 26;

// Somebody typing: what to press and let go, a frame at a time, and what should be there. RETURN's down to start with, as
// when a player's firing to the end.
function typist(random, next, name) {
    const pick = (list) => list[Math.floor(random() * list.length)];
    const presses = ["RETURN", "DELETE", ...Array.from({ length: 24 }, () => (random() < 0.3 ? "DELETE" : next())),
        "DELETE", "DELETE", "DELETE", "DELETE", "RETURN", ...name.map((n) => Typed[n]), "Q", "RETURN"];
    const down = new Map([["RETURN", 5]]);          // and for how many frames more
    let text = [], wait = 8;
    return {
        text: () => [...text, Space, Space, Space].slice(0, 3),
        done: () => !presses.length,
        down: () => [...down.keys()],
        frame(hold) {
            const before = [...down.keys()];        // (one let go now can't go down again till that's been seen)
            for (const [key, left] of down) {
                if (left) down.set(key, left - 1);
                else hold(BBC[key], false), down.delete(key);
            }
            if (wait-- > 0 || !presses.length || before.includes(presses[0]) || down.size > 1) return;
            const key = presses.shift();
            hold(BBC[key], true), down.set(key, pick([0, 1, 3, 6])), wait = pick([1, 1, 2, 5]);
            if (key === "DELETE") text.pop();
            else if (key !== "RETURN" && text.length < 3) text.push(Typed.indexOf(key));
        },
    };
}

// One run's chain of games, by the keys
async function chain(run, which) {
    const { s, at, cpu, peek, hold } = await machine("B-DFS1.2");
    const table = () => [...[...Array(24).keys()].map((i) => peek("Names", i)),
        ...[...Array(8).keys()].map((i) => peek("ScoreLo", i) + 256 * peek("ScoreHi", i))];
    const result = { frames: 0, ends: 0, names: 0, typed: 0, wrong: [] };
    let seed = which + 1, letters = which * 5, n = -1, end = -1, want, typing;
    const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const next = () => Typed[letters++ % Typed.length];         // each in turn, so that all are tried
    onceLoaded(s, at, (pc) => {
        if (pc === at.titles && ++end < run.ends.length) {
            n = -1;
            if (!end) s.writeMemory(at.front, [0]);     // (not straight on from the loader's page: there's a score)
            hold(Keys.escape, false);
            s.writeMemory(at.score, [run.ends[end].score & 255, run.ends[end].score >> 8]);
        } else if (pc === at.enter_name && run.ends[end]) {
            const { entry, table: notes } = run.ends[end], start = peek("name");
            if (!entry) return result.wrong.push({ end, what: "asked for a name" });
            typing = typist(random, next, notes.findLast(([from]) => from <= entry)[1].slice(start, start + 3));
            hold(BBC.RETURN, true), result.names++;
        } else if (pc === at["titles.entered"] && typing) {
            if (!typing.done()) result.wrong.push({ end, what: "the name ended early", have: table().join() });
            for (const key of typing.down()) if (key !== "RETURN") hold(BBC[key], false);
            typing = undefined, n = run.ends[end].entry - 1;
        } else if (pc === at.next_frame && typing) {
            const start = peek("name"), have = table().slice(start, start + 3).join(), text = typing.text().join();
            if (have !== text) result.wrong.push({ end, typing: text, have });
            typing.frame(hold), result.typed++;
        } else if (pc === at.next_frame && peek("front") && run.ends[end]) {
            if (n < 0 && run.ends[end].entry) result.wrong.push({ end, what: "didn't ask for a name" });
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
    const off = (name) => {
        const lines = Buffer.from(pages[name], "base64");
        let wrong = 0;
        for (let y = 0; y < 200; y++)
            for (let x = 0; x < 80; x++) wrong += cpu.peekmem(ScreenBase + (y >> 3) * 640 + x * 8 + (y & 7)) !== lines[y * 80 + x];
        return wrong;
    };
    const page = (name) => expect(`${name}: bytes wrong`, off(name), 0);
    const axes = [0x8000, 0x8000];
    for (const axis of [0, 1]) cpu.adconverter.setChannelSource(axis, { getValue: () => axes[axis], dispose() {} });
    let waits = 0, ways;                        // (`ways` once they're read: they're half-read at times)
    cpu.debugInstruction.add((pc) => { waits += pc === at.next_frame && peek("front") === 1; if (pc === at["main.stickread"]) ways = peek("stick") & 15; });
    while (waits < 20) await s.runFrames(1);        // (tools/boot_check.mjs has the first page, as it loads)
    page("credits");
    // V: the version, at the bottom left, in the OS's letters, white on red, and nothing else changes
    const version = async (what) => {
        const before = [...Array(16000).keys()].map((i) => cpu.peekmem(ScreenBase + i));
        [...Version].forEach((c, i) => {
            for (let line = 0; line < 8; line++) {
                const bits = Font[(c.charCodeAt(0) - 32) * 8 + line], to = 24 * 640 + i * 16 + line;
                before[to] = 0xf0 | bits >> 4, before[to + 8] = 0xf0 | bits;
            }
        });
        hold(BBC.V, true), await s.runFrames(3), hold(BBC.V, false), await s.runFrames(2);
        expect(`V on ${what}: bytes wrong`, before.reduce((n, v, i) => n + (cpu.peekmem(ScreenBase + i) !== v), 0), 0);
        if (process.env.SHOTS) writeFileSync(`build/shot-version-${what.replaceAll(" ", "-")}.png`, await s.screenshot());
    };
    await version("the credits");
    // the cursor: 16 frames in 32, where the next letter goes, and not once the name's done
    let entry = 0, asked = 0, tables = 0;
    cpu.debugInstruction.add((pc) => {
        if (pc === at.titles && entry === 1) s.writeMemory(at.score, [0x91, 1]), entry = 2;     // 401: third
        if (pc === at["titles.entered"] && entry === 2) entry = 3;
        asked += pc === at.enter_name, tables += pc === at["titles.entered"];
    });
    const cell = (i) => [10, 11].map((line) => 25 + 15 * 2 + line).map((y) => ScreenBase + (y >> 3) * 640 + (16 + 4 * i) * 8 + (y & 7))
        .every((a) => cpu.peekmem(a) === 0x70 && cpu.peekmem(a + 8) === 0xf0);
    const cursor = async (what, where) => {
        const seen = [0, 0, 0, 0];
        for (let i = 0; i < 64; i++) { await s.runFrames(1); seen.forEach((_, j) => (seen[j] += cell(j))); }
        const want = seen.map((_, j) => (j === where ? 32 : 0));
        expect(`cursor ${what}`, seen.join(), want.join());
    };
    const tap = async (key) => { hold(BBC[key], true); await s.runFrames(3); hold(BBC[key], false); await s.runFrames(3); };
    const start = async (press) => {
        press(true);
        for (let i = 0; peek("front"); i++) { if (i > 100) return expect("a game started", false, true); await s.runFrames(1); }
        press(false);
        await s.runFrames(40);
    };
    // Pause with a sound going: silence, and nothing moves, on the screen or in memory; then all of it carries on from there
    const level = [15, 15, 15, 15], hear = cpu.soundChip.poke.bind(cpu.soundChip);
    let heard = 0, after = [];
    cpu.soundChip.poke = (v) => { heard++; if ((v & 0x90) === 0x90) level[v >> 5 & 3] = v & 15; return hear(v); };
    cpu.debugInstruction.add((pc) => { if (pc === at["main.stickread"]) after.push(peek("stick") & 15); });
    const Sounding = ["sound", "sounding", "chipleft", "chipat"], Moving = ["due", "vsyncs", "stick", "axes", "pwas"];
    const still = () => {                                   // all of it but the stack, and what a frame always changes
        const ram = Buffer.from([...Array(0x8000).keys()].map((a) => (a >= 0x100 && a < 0x200 || a === 0xfc ? 0 : cpu.peekmem(a))));
        for (const name of Moving) ram[at[name]] = 0;
        ram[at.axes + 1] = 0;
        return ram;
    };
    const pausing = async (what, before) => {
        const say = (part, have, want) => expect(`pause ${what}: ${part}`, have, want);
        const then = await before?.();
        s.writeMemory(at.sound, [3]), s.writeMemory(at.sounding, [peek("SoundLength", 3)]);
        s.writeMemory(at.chipat, [peek("SoundLo", 3), peek("SoundHi", 3)]), s.writeMemory(at.chipleft, [peek("SoundLength", 3) + 1]);
        s.writeMemory(at.dying, [0]);
        await s.runFrames(4);
        say("there's a sound to stop", level.some((v) => v < 15), true);
        hold(Keys.p, true), await s.runFrames(3);
        const was = still(), sound = Sounding.map((n) => peek(n)).join(), late = peek("late");
        say("silence", level.join(), "15,15,15,15");
        heard = 0, after = [];
        for (let i = 0; i < 60; i++) {
            if (i === 30) hold(Keys.p, false);              // (held down, it's one press)
            await s.runFrames(1);
            if (i % 10 === 9) say(`bytes changed by frame ${i}`, still().reduce((n, v, a) => n + (v !== was[a]), 0), 0);
        }
        say("writes to the chip", heard, 0);
        say("passes played", after.length, 0);
        const left = peek("chipleft"), passes = peek("passes");
        say("the sound's place", Sounding.map((n) => peek(n)).join(), sound);
        hold(Keys.p, true), await s.runFrames(12);
        const played = peek("passes") - passes & 255;
        say("passes in the 12 frames after, P still down", played >= 10 && played <= 12, true);
        say("the sound's carried on, a frame a pass", peek("sound") === 3 ? left - peek("chipleft") : played, played);
        say("passes late", peek("late"), late);
        hold(Keys.p, false), await s.runFrames(3);
        then?.();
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
    // A level's first pass has the stick's ways right too, however it was come to
    let first = [], loaded = false, then;                  // (`then` once the rules are done: they change these too)
    cpu.debugInstruction.add((pc) => {
        if (pc === at.start_level) loaded = true;
        else if (pc === at["main.stickread"] && loaded) first.push(peek("stick") & 15), loaded = false;
        else if (pc === at["main.rulesdone"] && then) then(), then = undefined;
    });
    for (const [across, down, want, way] of [[0xffff, 0x8000, 4, "left"], [0, 0x8000, 8, "right"], [0x8000, 0xffff, 1, "up"],
        [0x8000, 0, 2, "down"], [0x8000, 0x8000, 0, "middle"]]) {
        axes[0] = across, axes[1] = down;
        for (const [route, go] of [
            ["a life lost", () => (then = () => { s.writeMemory(at.finished, [0]), s.writeMemory(at.lives, [4]), s.writeMemory(at.dying, [5]); })],
            ["a level finished", () => (then = () => { s.writeMemory(at.dying, [0]), s.writeMemory(at.finished, [1]); })],
            ["a new game", async () => {
                hold(Keys.escape, true), await s.runFrames(5), hold(Keys.escape, false);
                await s.runFrames(80);
                await start((on) => cpu.sysvia.setJoystickButton(0, on));
            }],
        ]) {
            first = [];
            await go();
            for (let i = 0; !first.length && i < 200; i++) await s.runFrames(1);
            expect(`joystick ${way}, first after ${route}`, first[0], want);
            await s.runFrames(5);
        }
    }
    axes[0] = axes[1] = 0x8000;
    await s.runFrames(5);
    await pausing("with a joystick", async () => {
        axes[0] = 0xffff, axes[1] = 0x8000;                 // left, the whole time: never up, though they share an ADC
        return () => expect("the joystick's ways after a pause", [...new Set(after)].join(), "4");
    });
    axes[0] = axes[1] = 0x8000;
    hold(Keys.q, true), await s.runFrames(5), hold(Keys.q, false);
    expect("Q does nothing", peek("front"), 0);
    hold(Keys.escape, true), await s.runFrames(5), hold(Keys.escape, false);
    expect("ESCAPE gives up", peek("front"), 1);
    await s.runFrames(80);
    await start((on) => hold(Keys.fire, on));
    entry = 1;
    hold(Keys.escape, true), await s.runFrames(5), hold(Keys.escape, false);
    await s.runFrames(40);
    await cursor("at the start", 0);
    await tap("SPACE");
    await cursor("after a space", 1);
    await tap("SPACE"), await tap("SPACE");
    await cursor("after three", 3);
    await tap("DELETE");
    await cursor("after DELETE", 2);
    await tap("RETURN");
    expect("RETURN ends it", entry, 3);
    await cursor("once it's done", -1);
    // round the pages and back to the table, twice: it's only asked for once
    let titled = 0;
    cpu.debugInstruction.add((pc) => { if (pc === at["titles.second"] && titled++ < 2) page("title"); });
    const named = [...Array(24).keys()].map((i) => peek("Names", i)).join(), before = tables;
    for (let i = 0; tables < before + 2 && i < 2200; i++) await s.runFrames(1);
    await s.runFrames(20);
    expect("names asked for, with the table shown twice more", `${asked}, ${tables - before}`, "1, 2");
    expect("the first page, each time", titled, 2);
    await version("the scores");
    await cursor("when the table's come round again", -1);
    await tap("DELETE"), await tap("X");
    expect("names once the table's come round again", [...Array(24).keys()].map((i) => peek("Names", i)).join(), named);
    for (let i = 0; off("title") && i < 800; i++) await s.runFrames(1);
    await s.runFrames(3), await version("the title");
    await start((on) => hold(Keys.fire, on));
    expect("joystick, by the keys", peek("joystick"), 0);
    axes[0] = 0xffff;
    await s.runFrames(5);
    expect("an idle joystick's ways", ways, 0);
    await pausing("by the keys");
    hold(Keys.p, true), await s.runFrames(4), hold(Keys.p, false), await s.runFrames(4);
    hold(Keys.escape, true), await s.runFrames(5), hold(Keys.escape, false);
    expect("ESCAPE gives up from a pause", peek("front"), 1);
    await s.runFrames(80);
    await start((on) => hold(Keys.fire, on));
    for (const key of Words) hold(key, true), await s.runFrames(4), hold(key, false), await s.runFrames(2);
    expect("the cheat", peek("cheat"), 1);
    await pausing("with the cheat on");
    const was = peek("level");
    hold(Keys.l, true), await s.runFrames(5), hold(Keys.l, false), await s.runFrames(60);
    expect("L", peek("level"), was + 1);
    return result;
}

if (process.argv[2]) {
    const what = process.argv[2];
    const result = /^\d+$/.test(what) ? await chain(runs[what], +what) : await rest(what);
    console.log("RESULT " + JSON.stringify({ ...result, wrong: result.wrong.slice(0, 10) }));
    process.exit(0);
}
const jobs = [...runs.keys(), "B-DFS1.2", "Master"];
const results = await Promise.all(jobs.map(async (what) => {
    const { stdout, failed } = await runPart(import.meta.url, what);
    const line = stdout.split("\n").find((l) => l.startsWith("RESULT "));
    return line ? JSON.parse(line.slice(7)) : { frames: 0, ends: 0, wrong: [{ what, failed }] };
}));
const sum = (what) => results.reduce((n, r) => n + (r[what] ?? 0), 0), wrong = results.flatMap((r, i) => r.wrong.map((w) => ({ job: jobs[i], ...w })));
const names = sum("names"), typed = sum("typed");
const total = runs.reduce((n, r) => n + r.ends.length, 0), good = !wrong.length && sum("ends") === total;
console.log(`${good ? "ok   " : "WRONG"} the titles: ${sum("ends")} of ${total} ended games' high scores and names the same as the ST's, over ${sum("frames")} frames; ${names} names typed, right at each of ${typed} frames; pages, version, cursor, joystick, giving up, pausing and the cheat, on a B and a Master`);
for (const w of wrong.slice(0, 10)) console.log("     ", JSON.stringify(w));
process.exitCode = good ? 0 : 1;
