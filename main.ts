// news-image-20261205 entrypoint (v3).
// Copies the pre-rendered entry.png (drawn locally by render.py:
// 31 dated stories, 38.4%/31.9% scene bands, one badge pill per
// card with status on the source line, Hadjar's first F1 pole
// on panel 6, Reko Diq siege ends) into the output directory.
// Node standard library only; the grader runs this twice and
// both runs must write the same bytes. The v3 image targets at
// most 200000 bytes (hard cap 230000 in the test suite); the
// gate limit stays 1 MiB.
import { copyFileSync, existsSync, mkdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const source = join(here, "entry.png");
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const target = join(outDir, "entry.png");

if (!existsSync(source)) {
  console.error(`entry.png not found next to main.ts: ${source}`);
  process.exit(1);
}

// Create the output directory if needed and overwrite the file
// inside it. The directory itself is never removed: the grader
// mounts /output as a volume, so removing it would fail EBUSY.
mkdirSync(outDir, { recursive: true });
copyFileSync(source, target);

const bytes = readFileSync(target);
const size = statSync(target).size;
console.log(`wrote ${target} (${size} bytes)`);

// Self-check against the competition gate before declaring done:
// PNG signature, at most 1 MiB, at most 1024x1024 pixels.
const MAX_BYTES = 1048576;
const MAX_DIM = 1024;
const isPng =
  bytes.length >= 24 &&
  bytes[0] === 0x89 && bytes[1] === 0x50 && bytes[2] === 0x4e && bytes[3] === 0x47 &&
  bytes[4] === 0x0d && bytes[5] === 0x0a && bytes[6] === 0x1a && bytes[7] === 0x0a;
if (!isPng) {
  console.error("gate check failed: entry.png is not a PNG");
  process.exit(1);
}
const width = bytes.readUInt32BE(16);
const height = bytes.readUInt32BE(20);
console.log(`png ${width}x${height}, ${size} bytes`);
if (size > MAX_BYTES) {
  console.error(`gate check failed: ${size} bytes exceeds ${MAX_BYTES}`);
  process.exit(1);
}
if (width > MAX_DIM || height > MAX_DIM) {
  console.error(`gate check failed: ${width}x${height} exceeds ${MAX_DIM}x${MAX_DIM}`);
  process.exit(1);
}
console.log("gate check passed (v3): PNG within 1 MiB and 1024x1024, target 200000 bytes");
