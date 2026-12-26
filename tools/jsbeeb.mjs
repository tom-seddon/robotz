// Headless jsbeeb for the checks: the version package-lock.json pins, from node_modules (make npm).

import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { MachineSession } from "jsbeeb/machine-session";

const require = createRequire(import.meta.url);
export const Version = JSON.parse(readFileSync(new URL("../node_modules/jsbeeb/package.json", import.meta.url))).version;
export const sharp = require("sharp");

// A machine with `disc` booted by SHIFT+BREAK. Model names are jsbeeb's: "B-DFS1.2", "B1770", "Master".
export async function boot(model, disc) {
    const session = new MachineSession(model);
    await session.initialise();
    await session.boot();
    session.loadDisc(disc);          // (bootDisc looks for a name among jsbeeb's own discs, or at a URL)
    await session.autoboot();
    return session;
}

// Run until memory at `address` holds `value`, a field at a time, or throw after `fields`.
export async function until(session, address, value, fields) {
    for (let i = 0; i < fields; i++) {
        if (session.readMemory(address, 1)[0] === value) return i;
        await session.runFrames(1);
    }
    throw new Error(`&${address.toString(16)} never became ${value} in ${fields} fields`);
}

// The last whole frame, as { width, height, data }: 3 bytes a pixel.
export async function picture(session) {
    const { data, info } = await sharp(await session.screenshot()).removeAlpha().raw().toBuffer({ resolveWithObject: true });
    return { width: info.width, height: info.height, data };
}

// Go straight past the titles, whenever they come up, to a game.
export function skipTitles(session, at) {
    session.processor.debugInstruction.add((pc) => {
        if (pc === at.titles) session.writeMemory(at.driven, [1]);
        else if (pc === at.new_game) session.writeMemory(at.driven, [0]);
    });
}

// Every label and zero-page variable in Baron's --symbols file.
export function symbols(file) {
    const found = {};
    for (const assembly of JSON.parse(readFileSync(file)).assemblies)
        for (const section of assembly.sections)
            for (const kind of ["labels", "za_autos"])
                for (const [name, { value }] of Object.entries(section[kind] ?? {})) found[name] = value;
    return found;
}
