// Check the game's drawing in jsbeeb, on a Model B and a Master, and time it.
//
// - every level: the screen's bytes against tools/scenes.py's
// - every pass of its scenes: the screen's bytes once it's drawn, and then the display, every pixel of the field as the
//   beam showed it. So nothing flickers or tears, or these would differ
// - the cycles from the beam leaving the field to the pass being drawn
//
// sprite_check.mjs MODEL PART is one of the processes that do it.

import { execFile } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { boot, Version } from "./jsbeeb.mjs";

const Dir = process.env.SCENES || "build/game", Disc = process.env.DISC || "build/robotz.ssd";
const ScreenBase = 0x4180, FieldBytes = 24 * 640, Levels = 42, Frame = 312 * 128;
const Left = 200, Top = 112, FrameWidth = 1024;            // where the picture is on jsbeeb's (tools/viewer_check.mjs)
const Rgb = [0x000000, 0xff0000, 0x0000ff, 0xffff00];      // black, blue, red, cyan, as jsbeeb's bytes: B, G, R
const Models = ["B-DFS1.2", "Master"], Parts = 3;
const MaxWait = 40;                                        // passes that a new picture may be put off: 26 is the most seen

const scenes = JSON.parse(readFileSync(`${Dir}/scenes.json`)), screens = readFileSync(`${Dir}/screens.bin`);
const { kinds, pictures, explosion: Explosion } = JSON.parse(readFileSync(`${Dir}/pictures.json`));
const screen = (level) => screens.subarray(level * FieldBytes, (level + 1) * FieldBytes);

// The screen with these objects' pictures on it, as the ST draws them: in order, and here the shots on top.
function drawn(level, [objects, shots], pics) {
    const bytes = Uint8Array.from(screen(level));
    const plot = (x, y, colour) => {
        const at = (y >> 3) * 640 + (x >> 2) * 8 + (y & 7), bit = 0x88 >> (x & 3);
        bytes[at] = (bytes[at] & ~bit) | (((colour >> 1) * 0xf0 | (colour & 1) * 0x0f) & bit);
    };
    objects.forEach(([x, y], i) =>
        pics[i] && pictures[kinds[level]][pics[i]].forEach((row, down) =>
            row.forEach((colour, along) => colour >= 0 && plot((x >> 1) * 4 + along, y + down, colour))));
    for (const [on, x, y] of shots) if (on) for (const i of [0, 1, 2, 3]) plot(x * 2 + (i & 1), y + (i >> 1), 3);
    return bytes;
}

// The first pass, or one where a life's lost and the robots are all put somewhere else. The game draws its level afresh for
// these, so they needn't fit in a frame.
function restart({ passes }, i) {
    const moved = (o, was) => o[2] && was[2] && Math.abs(o[0] - was[0]) + Math.abs(o[1] - was[1]) > 8;
    return i <= 0 || passes[i][0].filter((o, n) => n && moved(o, passes[i - 1][0][n])).length >= 3;
}

function symbols() {
    const found = {};
    for (const assembly of JSON.parse(readFileSync(process.env.SYMBOLS || "build/robotz.json")).assemblies)
        for (const section of assembly.sections)
            for (const kind of ["labels", "za_autos"])
                for (const [name, { value }] of Object.entries(section[kind] ?? {})) found[name] = value;
    return found;
}

function displayWrong(fb32, want) {
    let wrong = 0;
    for (let y = 0; y < 192; y++)
        for (let x = 0; x < 320; x++) {
            const byte = want[(y >> 3) * 640 + (x >> 2) * 8 + (y & 7)] << (x & 3);
            const colour = Rgb[((byte >> 6) & 2) | ((byte >> 3) & 1)];
            wrong += (fb32[(Top + 2 * y) * FrameWidth + Left + 2 * x] & 0xffffff) !== colour;
        }
    return wrong;
}

async function part(model, share) {
    const s = await boot(model, Disc), at = symbols(), cpu = s.processor;
    const peek = (address) => cpu.peekmem(address), poke = (address, values) => s.writeMemory(address, values);
    const now = () => cpu.cycleSeconds * 2000000 + cpu.currentCycles;
    const result = { model, levels: 0, levelFaults: [], scenes: [] };

    let ready = false, scene, pass, last, shown, start, report, movers, where, shows, waited, seen = true;
    const memoryWrong = (want) => {
        let wrong = 0;
        where = [];
        for (let i = 0; i < FieldBytes; i++)
            if (peek(ScreenBase + i) !== want[i]) {
                wrong++;
                where.push([((i % 640) >> 3) * 4, Math.floor(i / 640) * 8 + (i & 7)]);  // pixels across, and down
            }
        return wrong;
    };
    const set = ([objects, shots]) => {
        for (const [i, name] of ["ObjX", "ObjY", "ObjPic"].entries()) poke(at[name], objects.map((o) => o[i]));
        for (const [i, name] of ["ShotOn", "ShotX", "ShotY"].entries()) poke(at[name], shots.map((o) => o[i]));
    };
    // What this pass drew. A new picture in the same place may wait, or the first there or the last, leaving what there was:
    // but nothing that moves may. What jumps to another place goes first, and comes there in a later pass.
    const look = () => {
        const now = scene.passes[pass];
        shows = now[0].map(([x, y, pic], i) => {
            const right = pic && pic < Explosion ? pic + (x & 1) : pic, got = peek(at.WasPic + i), [oldx, oldy, old] = shows[i];
            const there = !pic || (peek(at.WasCol + i) === x >> 1 && peek(at.WasY + i) === y);
            if (got === right && there) return (waited[i] = 0), [x, y, right];
            const jumps = pic >= Explosion && old >= Explosion && (Math.abs((x >> 1) - (oldx >> 1)) > 1 || Math.abs(y - oldy) > 2);
            const still = jumps || (!pic || pic >= Explosion) && (!old || old >= Explosion) && (!pic || !old || (oldx === x && oldy === y));
            if (jumps && !got) return report.waits++, waited[i]++, [0, 0, 0];
            if (!still || got !== old) report.pictures.push([pass, i, got, right]);
            else (report.waits++, (report.longest = Math.max(report.longest, ++waited[i])));
            return shows[i];
        });
        // an explosion that was over before it was drawn at all
        const [, , bang] = now[0][11], [, , before] = scene.passes[pass - 1]?.[0][11] ?? [0, 0, 0];
        if (bang && !before) seen = false;
        if (shows[11][2]) seen = true;
        if (!bang && before && !seen) report.unseen++;
        last = drawn(scene.level, [shows, now[1]], shows.map((o) => o[2]));
    };
    s.onExecute((pc) => {
        if (pc === at.draw_sprites) {
            start = now();
            shown = scene && pass > 0 ? { pass: pass - 1, bytes: last, promoted: peek(at.promoted) } : undefined; // what the field has just shown
        } else if (pc === at["draw_sprites.latesdone"]) movers = now() - start;
        else if (pc === at["main.passdrawn"]) {
            ready = true;
            if (!scene) return;
            if (pass >= 0) {
                look();
                const wrong = memoryWrong(last);
                if (wrong) report.memory.push([pass, wrong, where.slice(0, 3)]);
                report.cycles.push(now() - start);
                report.movers.push(movers);
            }
            pass++;
            if (pass < scene.passes.length) set(scene.passes[pass]);
            else scene = undefined;
        }
    });
    let checkDisplay;
    s.video.onFrame(() => checkDisplay?.());
    checkDisplay = () => {
        if (shown === undefined || !scene) return;
        const wrong = displayWrong(new Uint32Array(s._completeFb8.buffer), shown.bytes);
        // One that's waited so long that it's drawn whatever the time can make a field late: allowed in extra scenes alone.
        if (wrong && process.env.SCENES && shown.promoted) report.latefields++;
        else if (wrong && !restart(scene, shown.pass)) report.display.push([shown.pass, wrong]);
        report.frames++;
        shown = undefined;
    };

    const show = async (level) => {
        poke(at.driven, [1]);
        poke(at.wanted, [level]);
        for (let i = 0; i < 100; i++) {
            await s.runFrames(1);
            if (peek(at.wanted) === 0xff && i > 2) break;
        }
        ready = false;
        while (!ready) await s.runFrames(1);
    };
    for (let i = 0; !ready; i++) {
        if (i > 1000) throw new Error("the game never started");
        await s.runFrames(1);
    }

    for (let level = share; level < Levels; level += Parts) {
        await show(level);
        const wrong = memoryWrong(screen(level));
        if (wrong) result.levelFaults.push([level + 1, wrong]);
        result.levels++;
    }
    for (let i = share; i < scenes.length; i += Parts) {
        await show(scenes[i].level);
        report = { of: scenes[i], name: scenes[i].name, passes: scenes[i].passes.length, memory: [], display: [], cycles: [], movers: [], frames: 0, pictures: [], waits: 0, longest: 0, unseen: 0, latefields: 0 };
        shows = scenes[i].passes[0][0].map(() => [0, 0, 0]);
        waited = Array(12).fill(0);
        const from = now();
        pass = -1;
        scene = scenes[i];
        while (scene) await s.runFrames(1);
        report.fields = Math.round((now() - from) / Frame);
        report.late = report.cycles.filter((c, i) => c > Frame && !restart(report.of, i)).length;
        delete report.of;
        result.scenes.push(report);
    }
    s.destroy();
    console.log("RESULT " + JSON.stringify(result));
}

async function main() {
    console.log(`jsbeeb ${Version}`);
    const jobs = Models.flatMap((model) => [...Array(Parts).keys()].map((share) => [model, share]));
    const run = ([model, share]) => new Promise((done) =>
        execFile(process.execPath, [fileURLToPath(import.meta.url), model, share], { maxBuffer: 1 << 26 }, (error, stdout, stderr) => {
            const line = stdout.split("\n").find((l) => l.startsWith("RESULT "));
            if (!line) console.log(`WRONG ${model} part ${share}: ${(stderr || stdout).slice(-600)}`);
            done(line && JSON.parse(line.slice(7)));
        }));
    const results = await Promise.all(jobs.map(run));
    let good = results.every(Boolean);
    for (const model of Models) {
        const own = results.filter((r) => r?.model === model), faults = own.flatMap((r) => r.levelFaults);
        const levels = own.reduce((n, r) => n + r.levels, 0);
        good &&= !faults.length;
        console.log(`${faults.length ? "WRONG" : "ok   "} ${model}: ${levels - faults.length} of ${levels} levels, byte for byte`,
            faults.length ? JSON.stringify(faults.slice(0, 5)) : "");
        for (const r of own.flatMap((r) => r.scenes).sort((a, b) => a.name.localeCompare(b.name))) {
            const overload = /storm|jumble/.test(r.name);         // more than a frame's worth: only the bytes count
            const wrong = r.memory.length || r.pictures.length || (!overload && (r.longest > MaxWait || r.late || r.display.length || r.frames < r.passes - 3));
            good &&= !wrong;
            const scene = scenes.find((s) => s.name === r.name), play = (list) => list.filter((_, i) => !restart(scene, i));
            const sorted = play(r.cycles).sort((a, b) => a - b), mean = Math.round(sorted.reduce((a, b) => a + b, 0) / sorted.length);
            console.log(`${wrong ? "WRONG" : "ok   "} ${model} ${r.name}: ${r.passes} passes, ${r.frames} fields seen; cycles mean ${mean},` +
                ` most ${sorted.at(-1)} (${Math.round(sorted.at(-1) / Frame * 100)}% of a frame), movers done by ${Math.max(...play(r.movers))}; ${r.late} late; ${r.waits} waits, longest ${r.longest}; ${r.unseen} explosions unseen; ${r.latefields} late fields`);
            if (r.pictures.length) console.log("      pictures (pass, object, got, right):", JSON.stringify(r.pictures.slice(0, 6)), r.pictures.length);
            if (r.memory.length) console.log("      memory (pass, bytes):", JSON.stringify(r.memory.slice(0, 6)), r.memory.length);
            if (r.display.length && !overload) console.log("      display (pass, pixels):", JSON.stringify(r.display.slice(0, 6)), r.display.length);
        }
    }
    process.exitCode = good ? 0 : 1;
}

if (process.argv[2]) await part(process.argv[2], Number(process.argv[3]));
else await main();
