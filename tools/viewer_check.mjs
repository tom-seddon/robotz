// Check the palette viewer's disc in jsbeeb, on a Model B and a Master: each screen's bytes in memory, then the
// picture on the display, every pixel's colour, so the CRTC's set-up and both palettes are right too.

import { execFile } from "node:child_process";
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { boot, picture, sharp, until, Version } from "./jsbeeb.mjs";

const Shown = 0x73, ScreenBase = 0x4180, Width = 320, FieldLines = 192, Lines = 200;
const screens = JSON.parse(readFileSync("build/viewer/screens.json"));
const rgb = (colour) => [colour & 1, (colour >> 1) & 1, (colour >> 2) & 1].map((on) => on * 255);

// The picture the bytes should make, from the bytes alone: MODE 1, 8 lines a character
function expected({ name, field, status }) {
    const bytes = readFileSync(`build/viewer/${name}.bin`), pixels = [];
    for (let y = 0; y < Lines; y++)
        for (let x = 0; x < Width; x++) {
            const byte = bytes[(y >> 3) * 640 + (x >> 2) * 8 + (y & 7)] << (x & 3);
            pixels.push(rgb((y < FieldLines ? field : status)[((byte >> 6) & 2) | ((byte >> 3) & 1)]));
        }
    return pixels;
}

// How many of the screen's pixels are wrong with its top left at x0, y0 of the frame (a pixel is 2 x 2 there)
function wrongAt(frame, want, x0, y0, limit = Infinity) {
    let wrong = 0;
    for (let y = 0; y < Lines && wrong < limit; y++)
        for (let x = 0; x < Width; x++) {
            const at = ((y0 + 2 * y) * frame.width + x0 + 2 * x) * 3, p = want[y * Width + x];
            wrong += frame.data[at] !== p[0] || frame.data[at + 1] !== p[1] || frame.data[at + 2] !== p[2];
        }
    return wrong;
}

function locate(frame, want) {
    let best = { wrong: Infinity };
    for (let y0 = 0; y0 + 2 * Lines <= frame.height; y0++)
        for (let x0 = 0; x0 + 2 * Width <= frame.width; x0++) {
            const wrong = wrongAt(frame, want, x0, y0, best.wrong);
            if (wrong < best.wrong) best = { wrong, x0, y0 };
        }
    return best;
}

async function check(model) {
    const session = await boot(model, process.env.DISC || "build/viewer.ssd");
    let place, faults = 0;
    for (const [i, screen] of screens.entries()) {
        await until(session, Shown, i + 1, 500);
        await session.runFrames(3);
        const bytes = readFileSync(`build/viewer/${screen.name}.bin`);
        const bad = session.readMemory(ScreenBase, bytes.length).filter((b, at) => b !== bytes[at]).length;
        const frame = await picture(session), want = expected(screen);
        place ??= locate(frame, want);
        const wrong = wrongAt(frame, want, place.x0, place.y0);
        if (bad || wrong) {
            faults++;
            console.log(`WRONG ${model} ${screen.name}: ${bad} bytes in memory, ${wrong} pixels on the display`);
        }
        if (process.env.SHOTS) {
            mkdirSync("build/shots", { recursive: true });
            writeFileSync(`build/shots/${model}-${screen.name}.png`, await session.screenshot());
        }
        session.keyDown("Space");
        await session.runFrames(4);
        session.keyUp("Space");
    }
    if (!faults) console.log(`ok    ${model}: ${screens.length} screens, bytes and pixels (top left at ${place.x0}, ${place.y0})`);
    session.destroy();
    return faults;
}

// Each machine in a process of its own, at once: viewer_check.mjs MODEL is one of them
const [model] = process.argv.slice(2);
if (model) process.exitCode = (await check(model)) ? 1 : 0;
else {
    console.log(`jsbeeb ${Version}`);
    const run = (name) => new Promise((done) =>
        execFile(process.execPath, [fileURLToPath(import.meta.url), name], (error, stdout, stderr) => {
            const said = stdout.split("\n").filter((line) => /^(ok|WRONG)/.test(line)).join("\n");
            console.log(said || `WRONG ${name}: ${stderr || stdout}`);
            done(!error);
        }));
    const good = await Promise.all(["B-DFS1.2", "B1770", "Master"].map(run));
    process.exitCode = good.every(Boolean) ? 0 : 1;
}
