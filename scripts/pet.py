#!/usr/bin/env python3
"""
tiny pixel hamster -> animated SVG card for a GitHub profile README.

Emits pet/pet-light.svg and pet/pet-dark.svg.

Stats can come from the CLI (see --help) or, in CI, from stats.json written
by scripts/stats.py. Everything is drawn as plain <rect>s so it stays crisp
at any zoom and needs no embedded fonts.
"""

import argparse, json, math, os, pathlib, html

# ---------------------------------------------------------------- palettes

DARK = dict(
    page="#0a1424", card="#0c1a2e", edge="#1b3356",
    panel="#1d4493", panel_edge="#2a5bb8", dot="#3568c4",
    label="#4b8fe3", value="#e9f1fb", muted="#5f7fa8",
    fur="#ffffff", fur_shade="#c9dcf4", fur_dot="#dcebfd",
    ink="#0b1b33", nose="#ff7a2f", blush="#ff9a5c",
    lens="#eaf3ff", cloud="#4a7fd4", pellet="#4ade80",
    bubble="#f3f8ff", bubble_ink="#12294a",
)

LIGHT = dict(
    page="#ffffff", card="#f7fafe", edge="#d6e3f5",
    panel="#dbe8fb", panel_edge="#bcd2f0", dot="#9dbdea",
    label="#2563b6", value="#0d1f38", muted="#6b86a8",
    fur="#ffffff", fur_shade="#aec8ea", fur_dot="#e3effd",
    ink="#15304f", nose="#f8701f", blush="#ff9a5c",
    lens="#ffffff", cloud="#ffffff", pellet="#16a34a",
    bubble="#12294a", bubble_ink="#f3f8ff",
)

# ---------------------------------------------------------------- geometry

W, H = 830, 330
CARD = (8, 8, W - 16, H - 16)
PANEL = (36, 58, 460, 236)          # x, y, w, h
PX = 8                              # one hamster pixel
COLS, ROWS = 36, 26
ART_X = PANEL[0] + (PANEL[2] - COLS * PX) // 2
ART_Y = PANEL[1] + PANEL[3] - ROWS * PX     # sits on the panel floor

CENTER = 17.5                        # centre column of the hamster

MONO = ("ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,"
        "'DejaVu Sans Mono',monospace")


def esc(s):
    return html.escape(str(s), quote=True)


def px(c, r, w=1, h=1, fill="#000", extra=""):
    """One or more hamster pixels, in art-grid coordinates."""
    return (f'<rect x="{ART_X + c * PX}" y="{ART_Y + r * PX}" '
            f'width="{w * PX}" height="{h * PX}" fill="{fill}"{extra}/>')


# ---------------------------------------------------------------- the body

def body_halfwidth(r):
    """Round head on top, skirt widening to the floor -> a mound."""
    head = 0.0
    dy = r - 7.5
    if abs(dy) <= 8.6:
        head = math.sqrt(73.96 - dy * dy)
    skirt = 0.0
    if r >= 9:
        skirt = 8.47 + (r - 9) * 0.62
    return max(head, skirt)


EARS = (11, 22)          # left/right ear start columns


def body_cells():
    """{(col,row): 'fill' | 'edge'} for the whole silhouette."""
    cells = {}
    for r in range(ROWS):
        hw = body_halfwidth(r)
        if hw <= 0:
            continue
        lo = max(int(round(CENTER - hw)), 0)
        hi = min(int(round(CENTER + hw)), COLS - 1)
        for c in range(lo, hi + 1):
            cells[(c, r)] = "edge" if (c == lo or c == hi) else "fill"
    for cc in EARS:                       # ears poke out above the head
        for r in range(0, 3):
            for c in range(cc, cc + 3):
                cells[(c, r)] = "edge" if (r == 0 or c in (cc, cc + 2)) else "fill"
    return cells


def draw_body(p):
    cells = body_cells()
    out = []
    # flat fill first, then shading passes -> fewer rects
    for (c, r), kind in sorted(cells.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        col = p["fur_shade"] if kind == "edge" else p["fur"]
        out.append(px(c, r, fill=col))
    # belly speckle
    for r in range(15, ROWS):
        hw = body_halfwidth(r)
        lo, hi = int(round(CENTER - hw)) + 2, int(round(CENTER + hw)) - 2
        for c in range(lo, hi + 1):
            if (c + r) % 2 == 0 and (c + r) % 4 == 0:
                out.append(px(c, r, fill=p["fur_dot"]))
    return "".join(out)


def draw_face(p):
    """Closed, content eyes + nose + mouth + blush + inner ears."""
    o = []
    for cc in EARS:                           # inner ear
        o.append(px(cc + 1, 1, 1, 1, p["blush"]))
    for cc in (13, 21):                       # sleepy closed eyes
        o.append(px(cc, 7, 3, 1, p["ink"]))
        o.append(px(cc - 1, 6, 1, 1, p["ink"]))
        o.append(px(cc + 3, 6, 1, 1, p["ink"]))
    o.append(px(17, 10, 2, 2, p["nose"]))     # nose
    o.append(px(17, 10, 1, 1, "#ffd0b0"))     # nose glint
    o.append(px(16, 12, 1, 1, p["ink"]))      # small V smile
    o.append(px(19, 12, 1, 1, p["ink"]))
    o.append(px(17, 13, 2, 1, p["ink"]))
    for cc in (11, 23):                       # blush
        o.append(px(cc, 11, 2, 1, p["blush"]))
    return "".join(o)


def draw_glasses(p):
    """Thick pixel frames that slide down onto the face."""
    o = []
    for lx in (12, 20):
        o.append(px(lx, 5, 5, 1, p["ink"]))          # top rim
        o.append(px(lx, 9, 5, 1, p["ink"]))          # bottom rim
        o.append(px(lx, 6, 1, 3, p["ink"]))          # left rim
        o.append(px(lx + 4, 6, 1, 3, p["ink"]))      # right rim
        o.append(px(lx + 1, 6, 3, 3, p["lens"]))     # lens
        o.append(px(lx + 1, 6, 1, 1, "#ffffff"))     # glint
    o.append(px(17, 7, 3, 1, p["ink"]))              # bridge
    o.append(px(10, 6, 2, 1, p["ink"]))              # temples
    o.append(px(25, 6, 2, 1, p["ink"]))
    return "".join(o)


def draw_arm(p, side):
    """A raised paw making a V-sign, held clear of the body so it reads."""
    o = []
    if side < 0:
        limb = [(10, 12), (9, 11), (8, 10), (7, 9)]
        paw, fing = 5, (5, 7)
    else:
        limb = [(24, 12), (25, 11), (26, 10), (27, 9)]
        paw, fing = 28, (28, 30)
    for c, r in limb:                                  # forearm
        o.append(px(c, r, 2, 2, p["fur_shade"]))
        o.append(px(c, r, 2, 1, p["fur"]))
    o.append(px(paw, 6, 3, 4, p["fur_shade"]))         # paw outline
    o.append(px(paw, 6, 3, 3, p["fur"]))               # paw
    for fc in fing:                                    # two fingers up
        o.append(px(fc, 3, 1, 3, p["fur_shade"]))
        o.append(px(fc, 3, 1, 2, p["fur"]))
    return "".join(o)


# ---------------------------------------------------------------- chrome

def panel_bg(p):
    x, y, w, h = PANEL
    o = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" '
         f'fill="{p["panel"]}" stroke="{p["panel_edge"]}" stroke-width="2"/>']
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" '
             f'fill="url(#dots)"/>')
    # drifting pixel clouds
    for i, (cx, cy, s) in enumerate(((70, 34, 1), (330, 22, 1), (250, 58, 0))):
        if not s:
            continue
        g = (f'<g fill="{p["cloud"]}" opacity=".85">'
             f'<rect x="{x+cx}" y="{y+cy}" width="32" height="8"/>'
             f'<rect x="{x+cx+8}" y="{y+cy-8}" width="16" height="8"/></g>')
        o.append(f'<g>{g}<animateTransform attributeName="transform" '
                 f'type="translate" values="0 0;14 0;0 0" dur="{11+i*4}s" '
                 f'repeatCount="indefinite"/></g>')
    return "".join(o)


def stats_block(p, s):
    rows = [("MOOD", s["mood"]), ("FED THIS WEEK", s["fed"]),
            ("STREAK", s["streak"]), ("AGE", s["age"])]
    o = []
    y = 96
    for label, value in rows:
        o.append(f'<text x="536" y="{y}" font-family="{MONO}" font-size="12.5" '
                 f'letter-spacing="1.1" fill="{p["label"]}">{esc(label)}</text>')
        o.append(f'<text x="668" y="{y}" font-family="{MONO}" font-size="13.5" '
                 f'fill="{p["value"]}">{esc(value)}</text>')
        y += 28
    o.append(f'<text x="536" y="{y}" font-family="{MONO}" font-size="12.5" '
             f'letter-spacing="1.1" fill="{p["label"]}">LOVE</text>')
    filled = max(0, min(10, int(s["love"])))
    for i in range(10):
        bx = 668 + i * 16
        if i < filled:
            o.append(f'<rect x="{bx}" y="{y-10}" width="11" height="11" '
                     f'fill="{p["label"]}"><animate attributeName="opacity" '
                     f'values="1;.55;1" dur="2.4s" begin="{i*0.12:.2f}s" '
                     f'repeatCount="indefinite"/></rect>')
        else:
            o.append(f'<rect x="{bx}.5" y="{y-9.5}" width="10" height="10" '
                     f'fill="none" stroke="{p["label"]}" stroke-width="1.4" '
                     f'opacity=".45"/>')
    for i, line in enumerate(s["lines"]):
        o.append(f'<text x="536" y="{248 + i*22}" font-family="{MONO}" '
                 f'font-size="12.5" fill="{p["muted"]}">{esc(line)}</text>')
    return "".join(o)


# ---------------------------------------------------------------- bubbles

def bubble(p, text, start, end):
    """Speech bubble anchored to the panel's top-right, shown start..end
    as a fraction of the loop."""
    w = 14 + len(text) * 7.4
    x = PANEL[0] + PANEL[2] - w - 16
    y = PANEL[1] + 16
    k = f"0;{start:.3f};{start+0.025:.3f};{end:.3f};{end+0.025:.3f};1"
    return (f'<g opacity="0">'
            f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="30" rx="4" '
            f'fill="{p["bubble"]}"/>'
            f'<rect x="{x+16:.0f}" y="{y+28}" width="9" height="9" '
            f'fill="{p["bubble"]}"/>'
            f'<text x="{x+11:.0f}" y="{y+20}" font-family="{MONO}" '
            f'font-size="13" fill="{p["bubble_ink"]}">{esc(text)}</text>'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="{k}" dur="{LOOP}s" repeatCount="indefinite"/></g>')


# ---------------------------------------------------------------- assembly

LOOP = 9.0   # seconds of one full loop


def build(p, s, pose=None):
    """pose=None -> animated. pose='wave'|'glasses' -> a static frame."""
    anim = pose is None
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}" role="img" aria-label="{esc(s["alt"])}">',
         f'<title>{esc(s["alt"])}</title>',
         '<defs>',
         f'<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">'
         f'<rect x="6" y="6" width="2" height="2" fill="{p["dot"]}" opacity=".55"/>'
         f'</pattern>',
         f'<clipPath id="panelclip"><rect x="{PANEL[0]}" y="{PANEL[1]}" '
         f'width="{PANEL[2]}" height="{PANEL[3]}" rx="4"/></clipPath>',
         '</defs>']

    x, y, w, h = CARD
    o.append(f'<rect width="{W}" height="{H}" rx="18" fill="{p["page"]}"/>')
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" '
             f'fill="{p["card"]}" stroke="{p["edge"]}" stroke-width="1.5"/>')
    o.append(f'<text x="36" y="44" font-family="{MONO}" font-size="12" '
             f'letter-spacing="2.4" fill="{p["label"]}">TINY HAMSTER</text>')

    o.append('<g clip-path="url(#panelclip)">')
    o.append(panel_bg(p))

    # a commit pellet drops in and gets eaten
    if anim:
        o.append(f'<rect x="{ART_X + 17*PX}" y="{PANEL[1]-20}" width="8" '
                 f'height="8" fill="{p["pellet"]}" opacity="0">'
                 f'<animate attributeName="opacity" values="0;1;1;0;0" '
                 f'keyTimes="0;.02;.11;.14;1" dur="{LOOP}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="y" values="{PANEL[1]-20};'
                 f'{ART_Y + 9*PX};{ART_Y + 9*PX}" keyTimes="0;.12;1" '
                 f'dur="{LOOP}s" repeatCount="indefinite"/></rect>')

    # hamster: pops up, breathes, waves, then puts the glasses on
    pop = ''
    if anim:
        pop = (f'<animateTransform attributeName="transform" type="translate" '
               f'additive="sum" values="0 150;0 -14;0 4;0 0;0 0;0 150" '
               f'keyTimes="0;.10;.14;.18;.94;1" dur="{LOOP}s" '
               f'calcMode="spline" '
               f'keySplines=".2 .8 .3 1;.4 0 .6 1;.4 0 .6 1;0 0 1 1;.5 0 1 1" '
               f'repeatCount="indefinite"/>'
               f'<animateTransform attributeName="transform" type="scale" '
               f'additive="sum" values="1 1;1 1.025;1 1" dur="2.6s" '
               f'repeatCount="indefinite"/>')
    o.append(f'<g>{pop}')
    o.append(draw_body(p))
    o.append(draw_face(p))

    arms = draw_arm(p, -1) + draw_arm(p, +1)
    if anim:
        cx, cy = ART_X + 17 * PX, ART_Y + 13 * PX
        o.append(f'<g opacity="0">{arms}'
                 f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
                 f'keyTimes="0;.18;.21;.43;.46;1" dur="{LOOP}s" '
                 f'repeatCount="indefinite"/>'
                 f'<animateTransform attributeName="transform" type="rotate" '
                 f'values="0 {cx} {cy};-4 {cx} {cy};4 {cx} {cy};0 {cx} {cy}" '
                 f'dur="1.1s" repeatCount="indefinite"/></g>')
    elif pose == "wave":
        o.append(f'<g>{arms}</g>')

    # glasses slide on and stay
    gl = draw_glasses(p)
    if anim:
        o.append(f'<g opacity="0">{gl}'
                 f'<animate attributeName="opacity" values="0;0;1;1;0" '
                 f'keyTimes="0;.52;.58;.94;1" dur="{LOOP}s" repeatCount="indefinite"/>'
                 f'<animateTransform attributeName="transform" type="translate" '
                 f'values="0 -46;0 -46;0 0;0 0" keyTimes="0;.52;.60;1" '
                 f'dur="{LOOP}s" calcMode="spline" '
                 f'keySplines="0 0 1 1;.2 .9 .3 1;0 0 1 1" '
                 f'repeatCount="indefinite"/></g>')
    elif pose == "glasses":
        o.append(gl)

    o.append('</g>')   # hamster

    if anim:
        o.append(bubble(p, s["hello"], 0.22, 0.40))
        o.append(bubble(p, s["title"], 0.62, 0.84))
    o.append('</g>')   # panel clip

    o.append(stats_block(p, s))
    o.append('</svg>')
    return "".join(o)


# ---------------------------------------------------------------- stats

def mood_for(fed, streak):
    if streak >= 30:
        return "unstoppable"
    if fed >= 300:
        return "well fed"
    if fed >= 80:
        return "content"
    if fed > 0:
        return "sleepy"
    return "hungry"


def main():
    here = pathlib.Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="Naman")
    ap.add_argument("--title", default="full-stack engineer")
    ap.add_argument("--fed", type=int, default=0)
    ap.add_argument("--streak", type=int, default=0)
    ap.add_argument("--age", type=int, default=0)
    ap.add_argument("--stats", default=str(here / "pet" / "stats.json"))
    ap.add_argument("--out", default=str(here / "pet"))
    ap.add_argument("--pose", default=None)
    a = ap.parse_args()

    fed, streak, age = a.fed, a.streak, a.age
    if os.path.exists(a.stats):
        with open(a.stats) as f:
            d = json.load(f)
        fed = d.get("fed", fed)
        streak = d.get("streak", streak)
        age = d.get("age", age)

    # gentle curve: a quiet week still shows some love, a busy one maxes out
    love = max(1, min(10, 1 + round(9 * (1 - math.exp(-fed / 60.0)))))
    s = dict(
        name=a.name, title=a.title,
        hello=f"hi, i'm {a.name}",
        mood=mood_for(fed, streak),
        fed=f"{fed} contributions",
        streak=f"{streak} day{'' if streak == 1 else 's'}",
        age=f"{age} days",
        love=love,
        lines=["it hoards my commits", "no commits, it naps"],
        alt=(f"a tiny pixel hamster pops up when a commit drops in, throws "
             f"V-signs and says hi, i'm {a.name}, then puts on its glasses "
             f"for {a.title}. it ate {fed} contributions this week and is on "
             f"a {streak} day streak"),
    )

    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "pet-dark.svg").write_text(build(DARK, s, a.pose), encoding="utf-8")
    (out / "pet-light.svg").write_text(build(LIGHT, s, a.pose), encoding="utf-8")
    print(f"wrote {out/'pet-dark.svg'} and {out/'pet-light.svg'}")


if __name__ == "__main__":
    main()
