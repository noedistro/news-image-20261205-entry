# Saturday 5 December 2026: 31 dated stories, 10 regions, Kaniv dam hit, Reko Diq siege ends, date-checked

Entry for the make.fun one-day world news image contest
[news-image-20261205](https://make.fun/c/news-image-20261205).

One 1024x1024 image summing up Saturday 5 December 2026: 31 dated
stories across 10 regions, each with a named source, a status chip
and a date peg, a UTC timeline, a world map with region-coloured
numbered pins, and a DATE CHECK bar listing 12 stories left out on
purpose because they belong to other days.

Version 2 rebuilds the front page around bigger drawn scenes
(38.2% of each lead card, 35.4% of each medium card), badge pills
with each card's key figure, region-coloured kickers and pins, a
32px Saturday-in-numbers strip with superscript story refs, and a
navy ALSO panel. The Reko Diq lead carries the final
Saturday-night result — 8 hostages dead, 7 gunmen and 1 soldier
dead, 1,000+ evacuated — as reported by AP and Al Jazeera.

## Run

The grader entrypoint copies the pre-rendered image into place:

    mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

To redraw the image on a build machine (Pillow required):

    python3 render.py

Tests:

    python3 -m unittest test_entry -v

## Layout

- `main.ts` - Node standard library entrypoint; copies entry.png
  to the output directory and self-checks the competition gate.
- `render.py` - deterministic local renderer (Pillow, palette PNG).
- `entry.png` - the rendered 1024x1024 image.
- `test_entry.py` - gate, determinism, geometry and honesty tests.

## License

MIT. See [LICENSE](LICENSE).
