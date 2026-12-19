# tiny hamster

`pet-light.svg` / `pet-dark.svg` are generated — don't hand-edit them.

```bash
python3 scripts/stats.py                      # -> pet/stats.json  (needs USER_LOGIN + TOKEN)
python3 scripts/pet.py --name "Naman" --title "full-stack engineer"
```

`.github/workflows/pet.yml` runs both daily and commits the result, so the
card's mood, weekly count, streak and age stay current on their own.

Tweak the look in `scripts/pet.py`: `DARK`/`LIGHT` hold the palettes, the
`draw_*` functions hold the pixel art, and `LOOP` is the length of one
animation cycle.
