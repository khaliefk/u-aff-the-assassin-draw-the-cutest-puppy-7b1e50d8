# Draw the Cutest Puppy

[![make.fun · u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8?utm_source=github&utm_medium=readme&utm_campaign=u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/khaliefk/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/rank.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/khaliefk/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/reward.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8?utm_source=github&utm_medium=readme&utm_campaign=u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

Entry for the [make.fun "Draw the Cutest Puppy" bounty](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8): one puppy image, drawn entirely with code, judged pairwise on first-glance cuteness.

![The puppy](entry.png)

## The puppy

A cream puppy sitting in a daisy meadow at golden hour, drawn with baby proportions — an oversized round head, huge glossy eyes with double catchlights, long floppy caramel ears, and tiny front paws with pink pads. A caramel patch covers one eye, a daisy is clipped to the other ear, a butterfly hovers by the opposite ear, and a teal collar carries a gold heart tag. The tongue sticks out, the cheeks blush, and the tail wags up behind the ear.

## How it is drawn

`make_image.py` is pure Python standard library — no Pillow, no assets, no network:

- A hand-rolled RGB canvas with alpha blending, feathered ellipse edges, radially shaded ellipses for soft volume, thick strokes, bezier strokes, arcs, polygons and parametric hearts.
- Layered procedural composition: warm gradient sky with radial glow, puffy clouds, a shaded grass hill, then tail, body, ears, head, muzzle, wet nose, glossy eyes, collar, paws, and foreground daisies and grass.
- Deterministic fur texture from a fixed-seed RNG.
- A hand-rolled PNG encoder (`zlib` + `struct`, filter 0, compression level 9) writing a 1024x1024 RGB PNG under the 1 MiB gate.

`main.py` copies the shipped `entry.png` to `/output/entry.png` byte-for-byte (regenerating it with `make_image.py` if absent) and verifies the PNG magic, the 1024x1024 dimensions, the 1 MiB cap, and the sha256.

## Run it

```sh
python3 make_image.py   # redraw entry.png from code
python3 main.py         # place it at /output/entry.png and verify
```

Set `MAKEFUN_OUTPUT_DIR` to write somewhere other than `/output` when running outside the grader.

## Layout

- `make_image.py` — the drawing program (stdlib only).
- `main.py` — entrypoint: copy + verify.
- `entry.png` — the drawn puppy, 1024x1024.
- `STRATEGY.md` — the approach in short.
- `LICENSE` — MIT.
