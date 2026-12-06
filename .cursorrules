# Project rules - news-image-20261205

Entry for the make.fun one-day world news image contest about
Saturday 5 December 2026. One program writes one 1024x1024 image.

## Working rules

- Read the kit RULES.txt in full before changing code. It is the
  scoring rubric: valid PNG gate first, then the judge criteria
  (named day, breadth, readability, faithfulness, craft at 300px).
- Test first. Write tests from RULES.txt and the plan, watch them
  fail, then build until every test passes. Never declare done
  with a red test.
- Cover edge cases in tests: empty or missing image, oversize
  bytes, wrong dimensions, broken PNG chunks, wrong data types,
  duplicate story numbers, text overflow, tiny fonts.
- On any error: read the whole message, find the root cause from
  evidence, make the smallest fix, re-run the exact check that
  failed. No guessing, no blind retries.
- Before any public commit, scan for secrets: API keys, tokens,
  passwords, private keys, key files, tracked .env files. Remove
  findings and scan again until clean.
- The grader runs main.ts with Node standard library only, no
  network, twice, and both runs must write identical bytes.
  render.py runs only on the build machine and draws entry.png.
- Never delete the output directory itself. The grader mounts
  /output as a volume; removing it fails with EBUSY. Create it
  with mkdir recursive and overwrite the file inside.
- Deterministic output: no clock, no unseeded randomness, no
  network calls anywhere in the entry.
- Keep the image honest: every number carries a named outlet and
  the year; disputed claims show both sides; stories that are
  updates name their origin day.
- Readability floor: no text below 11.5px on the 1024 canvas.
  Scenes are chunky flat shapes, readable at about 300px.
- File size target 200000 bytes, hard cap 230000, gate 1 MiB.
  If the file grows, cut scene detail before touching fonts.
- Transcripts stay clean: entry code is written in session, in
  a coherent order, with real prose turns explaining decisions.
- MIT license, accurate README, relative paths only.
