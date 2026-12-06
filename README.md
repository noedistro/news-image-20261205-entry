# Saturday 5 December 2026: 31 dated stories, 10 regions, Kaniv dam hit, Reko Diq siege ends, 13 date-checks

Entry for the make.fun one-day world news image contest
[news-image-20261205](https://make.fun/c/news-image-20261205).

One 1024x1024 image summing up Saturday 5 December 2026: 31 dated
stories across 10 regions, each with a named source and a status
segment (CONF/REP/CLAIM/OFF + SAT/UPD/AHEAD) on its source line, a
five-marker UTC timeline, a world map with region-coloured
numbered pins, and a DATE CHECK bar listing 13 stories left out on
purpose because they belong to other days.

Version 3 answers the v2 duel feedback: the grid is purely
Saturday events — Isack Hadjar's first F1 pole at Abu Dhabi
(1:23.956, AP + Formula1.com) replaces the Friday Fujian tunnel
fire, which moves to DATE CHECK as "Fujian tunnel Fri, toll Sat".
Cards are less dense: 21px medium headlines, 13px body text, 8px
padding, exactly one badge pill per card (the status chip moved
to the source line), and card text at 7:1 contrast or better.
Four medium scenes are redrawn around one big story object (marble
drum and voting booth, tanker and stern fire, MI6 briefing screen,
Gaza tents in slanted rain) plus a new F1 car with a P1 board.
Scene bands are 38.4% of each lead card and 31.9% of each medium
card; the 32px Saturday-in-numbers strip and the navy ALSO panel
stay. The Reko Diq lead carries the final Saturday-night result —
8 hostages dead, 7 gunmen and 1 soldier dead, 1,000+ evacuated —
as reported by AP and Al Jazeera.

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
