// Check the loading in jsbeeb: the first title page is up while the rest loads, doesn't change, and the game carries on from it.
//
//   node tools/boot_check.mjs
//
// From memory full of rubbish, on each machine. Then what a fast disc does, and what's shown when it can't load: with no
// sideways RAM, with a file missing, and with ESCAPE (on a Master: a B's DFS takes no notice of it). And README, with *TYPE.

import { readFileSync, writeFileSync } from "node:fs";
import { MachineSession } from "jsbeeb/machine-session";
import { BBC } from "jsbeeb/src/keymap.js";
import { boot, picture, runPart, symbols } from "./jsbeeb.mjs";

const Disc = process.env.DISC || "build/robotz.ssd", Symbols = process.env.SYMBOLS || "build/robotz.json";
const Models = ["B-DFS1.2", "B1770", "Master"], ScreenBase = 0x4180, FirstPage = 51;

// *TYPE README: what's printed is docs/disk_readme.txt, and it fits MODE 7
async function readme(model) {
    const wrong = [], expect = (what, have, want) => { if (have !== want) wrong.push({ model, how: "readme", what, have, want }); };
    const s = new MachineSession(model), cpu = s.processor, text = readFileSync("docs/disk_readme.txt", "latin1");
    await s.initialise(), await s.boot(), s.loadDisc(Disc);
    let printed = "";
    s.processor.debugInstruction.add((pc) => { if (pc === cpu.peekmem(0x20e) + 256 * cpu.peekmem(0x20f)) printed += String.fromCharCode(cpu.a); });
    await s.type("*TYPE README"), await s.runFrames(1000);
    expect("the text", printed.includes(text.replaceAll("\n", "\n\r")), true);
    expect("lines too long for MODE 7", text.split("\n").filter((l) => l.length > 39).length, 0);
    expect("characters it hasn't got, or tabs, which a Master shows as |I", text.replace(/[\n -~]/g, ""), "");
    const files = [...Array(readFileSync(Disc)[0x105] / 8).keys()].map((i) => readFileSync(Disc).subarray(8 + i * 8, 16 + i * 8).toString("latin1", 0, 7).trim());
    expect("the files, from the last on the disc", files.join(), "README,MAIN,LOW,CODE,ART,!BOOT");
    if (process.env.SHOTS) writeFileSync(`build/shot-readme-${model}.png`, await s.screenshot());
    return { wrong, times: {} };
}

async function part(model, how) {
    if (how === "readme") return readme(model);
    const wrong = [], expect = (what, have, want) => { if (have !== want) wrong.push({ model, how, what, have, want }); };
    let disc = Disc;
    if (how === "missing") {                        // LOW's called LOX
        const image = readFileSync(Disc), at = image.indexOf("LOW    ", 0, "latin1");
        if (at < 0 || at > 255) throw new Error("no LOW on the disc");
        image[at + 2] = 0x58;
        writeFileSync(disc = `build/missing-${model}.ssd`, image);
    }
    const s = await boot(model, disc), at = symbols(Symbols), cpu = s.processor, peek = (a) => cpu.peekmem(a);
    const drive = cpu.fdc.drives[0], tracks = [];           // where its head's been
    const now = () => cpu.cycleSeconds + cpu.currentCycles / 2000000, times = {};
    if (how === "none") cpu.model.swram.fill(false);
    let seed = 1;
    s.writeMemory(0x1900, Array.from({ length: 0x7c00 - 0x1900 }, () => (seed = (seed * 16807) % 2147483647) & 255));

    // when it gets to each of these, once the one before's been: some are where the machine's own ROMs run too
    const Stages = ["boot", "boot.shown", "load_game.run", "entry", "entry.timed", "main", "titles", "titles.second"];
    let stage = 0;
    cpu.debugInstruction.add((pc) => {
        if (stage && !("main" in times) && drive.track !== tracks.at(-1)) tracks.push(drive.track);
        if (pc !== at[Stages[stage]]) return;
        times[Stages[stage++]] = now();
        if (pc === at.entry && how === "fast") s.writeMemory(0x292, Array(10).fill(0));         // the OS's TIME, both of it
        if (pc === at["boot.shown"] && how === "escape") s.keyDownRaw(BBC.ESCAPE);
    });
    const text = () => [...Array(1000).keys()].map((i) => String.fromCharCode(peek(0x7c00 + i) & 127)).join("");
    if (["none", "missing", "escape"].includes(how)) {
        await s.runFrames(400);
        const says = { none: "Robotz needs 32K of sideways RAM", missing: "not found", escape: "Escape" }[how];
        expect("the page came up", "boot.shown" in times, how !== "none");
        expect("the game started", "main" in times, false);
        expect(`"${says}" on the screen`, text().toLowerCase().includes(says.toLowerCase()), true);
        expect("MODE 7", cpu.video.teletextMode, true);
        expect("display's on", cpu.video.regs[8] & 0x30, 0x10);
        return { wrong, times };
    }

    const { pages } = JSON.parse(readFileSync("build/game/front.json"));
    const page = (name) => {
        const lines = Buffer.from(pages[name], "base64");
        let n = 0;
        for (let y = 0; y < 200; y++) for (let x = 0; x < 80; x++) n += peek(ScreenBase + (y >> 3) * 640 + x * 8 + (y & 7)) !== lines[y * 80 + x];
        return n;
    };
    const same = (a, b) => a.width === b.width && a.height === b.height && a.data.equals(b.data);
    while (!("boot.shown" in times)) await s.runFrames(1);
    await s.runFrames(3);
    const first = await picture(s);
    let frames = 0, changed = 0, bytes = 0;
    for (; !("titles.second" in times) && frames < 900; frames++) {
        bytes += page("title");
        await s.runFrames(1);
        if (!("titles.second" in times) && !same(first, await picture(s))) changed++;
    }
    expect("tracks gone back over as it loads", tracks.filter((t, i) => i && t !== tracks[i - 1] + 1).length, 0);
    expect("tracks seen", tracks.length > 5, true);
    expect("bytes of the page wrong as it loads", bytes, 0);
    expect("frames that looked different as it loads", changed, 0);
    expect("frames with it up, enough", (times["titles.second"] - times["boot.shown"]) * 50 >= FirstPage - 1, true);
    if (how === "fast") {
        const wait = (times["entry.timed"] - times.entry) * 50;
        expect("a fast disc's wait", wait > FirstPage - 1.5 && wait < FirstPage + 1.5, true);
    } else expect("a real disc's wait", times["entry.timed"] - times.entry < 0.01, true);
    await s.runFrames(20);
    expect("bytes of the second page wrong", page("credits"), 0);
    // and it's just as the game shows it, when it comes round
    for (let i = 0; page("title") && i < 1500; i++) await s.runFrames(1);
    await s.runFrames(3);
    expect("it looks as the game's does", same(first, await picture(s)), true);
    if (how === "load") writeFileSync(`build/shot-loading-${model}.png`, await s.screenshot());
    return { wrong, times, frames };
}

if (process.argv[2]) {
    console.log("RESULT " + JSON.stringify(await part(process.argv[2], process.argv[3])));
    process.exit(0);
}
const jobs = Models.flatMap((m) => ["load", "missing", "readme", ...(m === "B1770" ? [] : ["none", "fast"]), ...(m === "Master" ? ["escape"] : [])].map((how) => [m, how]));
const results = await Promise.all(jobs.map(async ([model, how]) => {
    const { stdout, failed } = await runPart(import.meta.url, model, how);
    const line = stdout.split("\n").find((l) => l.startsWith("RESULT "));
    return line ? JSON.parse(line.slice(7)) : { wrong: [{ model, how, failed }], times: {} };
}));
const wrong = results.flatMap((r) => r.wrong);
const took = jobs.map(([m, how], i) => [m, how, results[i].times]).filter(([, how]) => how === "load")
    .map(([m, , t]) => `${m} ${(t["boot.shown"] - t.boot).toFixed(2)} and ${(t["titles.second"] - t.boot).toFixed(2)}`).join(", ");
console.log(`${wrong.length ? "WRONG" : "ok   "} the loading: the first page is up throughout, and the game carries on from it; its errors can be read, and so can README. Seconds from !BOOT to the page and to the logo: ${took}`);
for (const w of wrong.slice(0, 12)) console.log("     ", JSON.stringify(w));
process.exitCode = wrong.length ? 1 : 0;
