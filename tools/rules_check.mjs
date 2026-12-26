// Play the ST's games (tools/st_rules.py) on the BBC in jsbeeb, with the same controls and random numbers, and compare
// the whole state after every pass: places, pictures, shots, what's in each cell, score, time, lives, sounds.
//
// Every so often P's pressed, and again a few frames later: a pause mustn't change anything.
//
// It plays a third of them, from every kind; with ALL=1, all of them.
//
// rules_check.mjs MODEL PART is one of the processes that do it.

import { readFileSync } from "node:fs";
import { boot, runPart, skipTitles, symbols } from "./jsbeeb.mjs";

const Models = ["B-DFS1.2"], Parts = 12, Objects = 12, Shots = 8, Levels = 42, Disc = process.env.DISC || "build/robotz.ssd";
const { names, games: every } = JSON.parse(readFileSync("build/game/rules.json"));
const games = process.env.ALL ? every : every.filter((g, i) => i % 3 === Math.floor(i / Levels) % 3);    // one in three
const place = Object.fromEntries(names.map((n, i) => [n, i]));

async function part(model, share) {
    const s = await boot(model, Disc), at = symbols(process.env.SYMBOLS || "build/robotz.json"), cpu = s.processor;
    skipTitles(s, at);
    const peek = (name, i = 0) => cpu.peekmem(at[name] + i), word = (name) => peek(name) + 256 * peek(name, 1);
    const poke = (name, ...values) => s.writeMemory(at[name], values);
    const list = (name, n) => [...Array(n).keys()].map((i) => peek(name, i));
    let sounds = 0, bonus = 0, started = false;

    const state = () => {
        const out = [peek("level"), peek("lives"), word("score"), word("time"), peek("dying"), word("seed") & 0xfff,
            word("inflight"), bonus, sounds, ...list("Stun", 7), ...list("RobotHits", 7), ...list("GeneratorHits", 3)];
        for (let i = 0; i < Objects; i++) out.push(peek("ObjX", i) * 2 + (i ? 0 : peek("odd")), peek("ObjY", i), peek("ObjPic", i));
        for (let i = 0; i < Shots; i++) {
            const on = peek("ShotOn", i);
            out.push(...(on ? [1, peek("ShotX", i) * 2 + peek("ShotOdd", i), peek("ShotY", i), peek("ShotOwner", i), on & 15] : [0, 0, 0, 0, 0]));
        }
        return out.concat(list("Cells", 240));
    };

    // What's on the screen for the numbers in the bar, and for the exit once it's open and neither the player nor a shot's by it
    const digits = readFileSync("build/game/digits.bin"), ScreenBase = 0x4180, Bar = ScreenBase + 24 * 640;
    const shows = (column, font, value, count) => [...String(value).padStart(count, "0")].every((d, i) =>
        [...Array(32).keys()].every((b) => cpu.peekmem(Bar + (column + i) * 32 + b) === digits[(font * 10 + Number(d)) * 32 + b]));
    const barWrong = () => !(shows(15, 0, word("score"), 5) && shows(2, 0, peek("lives"), 1) && shows(5, 1, peek("level") + 1, 2) && shows(9, 2, word("time"), 4));
    const exitWrong = () => [peek("exit1"), peek("exit2")].some((cell) => {
        const x = cell % 20, y = Math.floor(cell / 20);
        if (Math.abs(peek("ObjX") / 8 - x) < 2.5 && Math.abs(peek("ObjY") / 16 - y) < 2.5) return false;
        if ([...Array(Shots).keys()].some((i) => peek("ShotOn", i) && Math.abs(peek("ShotX", i) / 8 - x - .5) < 1 && Math.abs(peek("ShotY", i) / 16 - y - .5) < 1)) return false;
        return [...Array(64).keys()].some((b) => cpu.peekmem(ScreenBase + (y * 2 + (b >> 5)) * 640 + x * 32 + (b & 31)));
    });
    let openFor = 0;

    const mine = games.map((g, i) => [g, i]).filter((_, i) => i % Parts === share);
    const result = { model, games: 0, passes: 0, wrong: [], most: 0, exits: 0, late: 0, pauses: 0, asked: 0 };
    let game, pass, want, entered, fault, begin = 0, paused = 0;
    const P = [7, 3], pauseAt = (n) => n % 100 === 50;
    const now = () => cpu.cycleSeconds * 2000000 + cpu.currentCycles;
    const next = () => {
        [game] = mine.shift() ?? [];
        pass = -1;
    };
    next();
    s.onExecute((pc) => {
        if (pc === at.play) sounds |= 1 << cpu.a;
        else if (pc === at["bonus.counted"]) bonus++;
        else if (pc === at.start_level) started = true;
        else if (pc === at["other_keys.pause"]) result.pauses++, paused = 0;
        else if (pc === at["other_keys.pauseloop"]) {
            if (++paused === 3) s.keyUpRaw(P);
            else if (paused === 8) s.keyDownRaw(P);
        }
        else if (pc === at["main.play_pass"]) {
            if (!game || pass < 0) return;
            if (!pass && game.eased === 1) poke("GeneratorHits", 2, 2, 2);  // as st_rules.py's
            if (!pass && game.eased === 2) poke("robotsleft", 0);
            const got = state(), changes = pass ? game.changes[pass - 1] : [];
            if (!pass) want = [...game.first];
            for (let i = 0; i < changes.length; i += 2) want[changes[i]] = changes[i + 1];
            const wrong = want.map((v, i) => [names[i], v, got[i]]).filter(([n, v, g]) =>
                v !== g && !(started && /^object (8|9|10) picture/.test(n) && g));   // (the ST's are out of date till they're drawn)
            openFor = peek("opened") ? openFor + 1 : 0;
            if (pass % 8 === 1 && barWrong()) wrong.push(["the bar", 0, 1]);
            if (openFor > 2 && pass % 8 === 1 && (result.exits++, exitWrong())) wrong.push(["the exit's picture", 0, 1]);
            if (wrong.length || pass === game.changes.length) {
                if (wrong.length) result.wrong.push({ level: game.level + 1, eased: game.eased, pass, wrong: wrong.slice(0, 8), of: wrong.length });
                result.games++;
                next();
                return;
            }
            started = false;
            sounds = 0;
        } else if (pc === at["main.stickread"]) {
            if (game && pass >= 0) {
                poke("stick", game.sticks[pass++]);
                result.passes++;
            }
            begin = now();
        } else if (pc === at["main.rulesdone"]) {
            if (paused >= 8 && ++paused === 12) s.keyUpRaw(P);          // (whatever game it is by then)
            if (game && pass > 0 && pauseAt(pass) && !started && !peek("finished") && peek("dying") < 5)     // (or the keys aren't looked at)
                s.keyDownRaw(P), result.asked++;
            if (pass > 0 && !started && bonus === want?.[place.bonus]) result.most = Math.max(result.most, now() - begin);
            if (game && pass < 0) {                     // on to the game's level, by finishing the one before
                poke("finished", 1), poke("dying", 0), poke("cheat", 0);
                poke("level", (game.level + Levels - 1) % Levels), poke("kind", 0), poke("lives", 4), poke("score", 0, 0);
                poke("seed", game.seed & 0xff, game.seed >> 8 & 0xff);
                poke("inflight", 0, 0), poke("shooter", 0), poke("bounce", 0), poke("walking", 0), poke("sounding", 0);
                poke("Stun", ...Array(7).fill(0)), poke("ObjPic", ...Array(Objects).fill(0));
                for (let i = 0; i < Objects; i++) {
                    s.writeMemory(at.ObjX + i, [game.first[place[`object ${i} x`]] >> 1]);
                    s.writeMemory(at.ObjY + i, [game.first[place[`object ${i} y`]]]);
                }
                bonus = 0, pass = 0, sounds = 0;
            }
        }
    });
    while (game) await s.runFrames(10);
    result.late = peek("late");
    console.log("RESULT " + JSON.stringify(result));
    process.exit(0);
}

async function main() {
    const jobs = Models.flatMap((model) => [...Array(Parts).keys()].map((share) => [model, share]));
    const results = await Promise.all(jobs.map(async ([model, share]) => {
        const { stdout, failed } = await runPart(import.meta.url, model, share);
        const line = stdout.split("\n").find((l) => l.startsWith("RESULT "));
        if (!line) console.log(`WRONG ${model} part ${share}: ${failed}`);
        return line && JSON.parse(line.slice(7));
    }));
    const sum = (what) => results.reduce((n, r) => n + (r?.[what] ?? 0), 0), wrong = results.flatMap((r) => r?.wrong ?? []);
    const good = results.every(Boolean) && !wrong.length && sum("games") === games.length * Models.length && sum("pauses") === sum("asked") && sum("pauses") > 0;
    console.log(`${good ? "ok   " : "WRONG"} the rules: ${sum("games") - wrong.length} of ${games.length} of the ST's games the same throughout, ${sum("passes")} passes, with ${sum("pauses")} pauses of ${sum("asked")} asked for, and the open exit's picture right ${sum("exits")} times; ${sum("late")} passes late; the most a pass's rules took, ${Math.max(...results.map((r) => r?.most ?? 0))} cycles`);
    for (const w of wrong.slice(0, 12)) console.log(`      level ${w.level}, kind ${w.eased}, pass ${w.pass}: ${w.of} wrong (what, ST's, ours)`, JSON.stringify(w.wrong));
    process.exitCode = good ? 0 : 1;
}

if (process.argv[2]) await part(process.argv[2], Number(process.argv[3]));
else await main();
