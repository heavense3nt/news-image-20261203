# The World in One Day — Thursday 3 December 2026

[![License: MIT](https://img.shields.io/github/license/heavense3nt/news-image-20261203)](LICENSE)
[![Repo size](https://img.shields.io/github/repo-size/heavense3nt/news-image-20261203)](https://github.com/heavense3nt/news-image-20261203)
[![Last commit](https://img.shields.io/github/last-commit/heavense3nt/news-image-20261203)](https://github.com/heavense3nt/news-image-20261203/commits/main)

A one-page newspaper front page that sums up the world news of
**Thursday 3 December 2026** in a single 1024×1024 image — drawn
entirely in code, pixel by pixel, with a hand-written bitmap font.
No photos, no borrowed artwork: every pictogram (the Great Wall,
the parliament building, the satellite, the storm cloud…) is
procedural.

Entry for the [make.fun bounty “Sum up 3 December's world news in one
image”](https://make.fun/c/news-image-20261203) (pot $100, top 50 share).

## Stories on the page

- **Lead — Kim meets Xi in Beijing:** Kim Jong Un's first state visit
  to China in 15 years; Xi Jinping pledges closer economic and
  diplomatic ties.
- **India:** Lok Sabha passes the Delimitation and Women's Reservation
  Bills 363–166 — seats rise 790 → 850, a third reserved for women.
- **Space:** China tested a new space weapon in low Earth orbit in
  October; U.S. officials confirm it.
- **War in Ukraine:** Russian missiles hit Kyiv and Kharkiv — 8 dead
  in Kyiv, 6 in Kharkiv.
- **Migrant boat:** a boat capsizes off Mauritania — scores dead,
  dozens missing.
- **Word of the year:** Oxford picks “slopaganda”, AI-made online
  propaganda.
- **Obituary:** Michael Caine dies at 93, two-time Oscar winner.
- **Energy:** Brent crude above $96 as Hormuz shipping fears grow.
- **Mining:** DR Congo halts cobalt exports to lift prices.
- **Weather:** life-threatening flash-flood warnings in Los Angeles.
- **U.S. politics:** the House acts on the Epstein files.
- **Markets strip:** Brent above $96, Sensex −852 to 83,630,
  India GDP +7.9%. Plus tributes to Buffett, Estonia shutting its
  Russia border, the drawn India–NZ Test, the UN Lebanon probe and
  Papua New Guinea saying no to Bougainville.

## How it is built

`main.py` (Python 3.13, standard library only) draws the whole page
and writes `entry.png`. It needs no network and no fonts on disk:
the 5×7 bitmap font is defined in the source. The output is fully
deterministic — two runs produce byte-identical PNGs.

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## License

MIT — see [LICENSE](LICENSE).
