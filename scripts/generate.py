#!/usr/bin/env python3
"""Retro-TV GitHub profile README generator.

Builds animated SVG cards (TV, Now Showing, TV Guide, Channels, Ratings)
plus README.md.

  python scripts/generate.py                      # fetch live data (needs GITHUB_TOKEN)
  python scripts/generate.py --data data/snapshot.json   # build from a saved snapshot
"""
import argparse
import datetime as dt
import io
import json
import os
import sys
import urllib.request
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

# ---------------------------------------------------------------- palette / themes
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"

THEMES = {
    # glowing green CRT on dark walnut, for GitHub dark mode
    "dark": dict(
        BRIGHT="#9ef59e", GREEN="#7fd88a", MID="#5bb46b", DIM="#3f7d4c", SCREEN="#0e1712",
        BROWN="#6a4a31", BROWN_D="#4a3121", BODY_LINE="#573b25", BEZEL="#1c1c1b", FRAME_IN="#191a17",
        GRILLE="#4a3020", KNOB="#2a2b2a", KNOB_RIM="#1a1a1a", KNOB_MARK="#e8e8e8", LABEL="#eeeeee",
        GLASS0="#14251a", GLASS1="#070d09", VIG_OP=".75", SCAN_INK="#000", SCAN_OP=".28", BAND="#9ef59e",
        GLOW_SD="2.2", NOISE=(".62", ".96", ".62"),
        LINE="#1f3a28", CHIP_BG="#132a1c", CHIP_STROKE="#3f7d4c", TILE_BG="#122419", TILE_STROKE="#24452f",
        OFF_BLOCK="#1d3326",
        HEAT=["#16281d", "#2c5e3a", "#3f8a52", "#5fc274", "#9ef59e"],
        BARS=["#d6ffd6", "#9ef59e", "#7fd88a", "#5bb46b", "#3f8a52", "#2c5e3a", "#1b3a26"],
        AVATAR={"5": "#16301f", "h": "#eafeea", "H": "#c6f1c9", "G": "#a3dcaa",
                "s": "#a6eeb0", "S": "#8bd897", "e": "#6fbf7d", "m": "#2a5a38", "M": "#3f7d4c",
                "k": "#0b1f12", "i": "#1f4a2d", "w": "#f4fff4", "t": "#4f9a5f", "o": "#0e2216"},
    ),
}

AVATAR_PAL = {}

# Light-mode screens. The TV body and frames stay exactly like dark mode; only the screen changes.
# Pick one with "light_style" in data/profile.json.
LIGHT_SCREENS = {
    "cream": dict(  # vintage paper / sepia ink
        BRIGHT="#3b2414", GREEN="#5a3b22", MID="#8a5a32", DIM="#a8865f", SCREEN="#f4ecdb",
        GLASS0="#fbf5e8", GLASS1="#e6d9bf", VIG_OP=".18", SCAN_INK="#3b2414", SCAN_OP=".05", BAND="#3b2414",
        GLOW_SD=".3", NOISE=(".23", ".14", ".08"),
        LINE="#e0d2b6", CHIP_BG="#efe3cb", CHIP_STROKE="#b99b74", TILE_BG="#efe4cd", TILE_STROKE="#d6c3a0",
        OFF_BLOCK="#e4d6ba",
        HEAT=["#e8dcc3", "#d4b48a", "#b98a55", "#8a5a32", "#3b2414"],
        BARS=["#fffaf0", "#f0d9a8", "#e3b46b", "#c98a3d", "#9c5d2a", "#6b3a1c", "#3b2414"],
        AVATAR={"5": "#d9c4a0", "h": "#fffdf7", "H": "#efe6d4", "G": "#dccfb6", "s": "#f6e3cc", "S": "#e8cdae",
                "e": "#d2b08a", "m": "#4a2c18", "M": "#6b4426", "k": "#2a170b", "i": "#4a2c18", "w": "#ffffff",
                "t": "#b0705a", "o": "#3b2414"},
    ),
    "amber": dict(  # amber-phosphor CRT
        BRIGHT="#ffcf6b", GREEN="#f2b452", MID="#d18f2f", DIM="#8a5c1f", SCREEN="#140d05",
        GLASS0="#24170a", GLASS1="#0a0603", VIG_OP=".7", SCAN_INK="#000", SCAN_OP=".28", BAND="#ffcf6b",
        GLOW_SD="2.2", NOISE=("1", ".8", ".4"),
        LINE="#3a2810", CHIP_BG="#2a1b0a", CHIP_STROKE="#8a5c1f", TILE_BG="#22160a", TILE_STROKE="#4a3214",
        OFF_BLOCK="#33230f",
        HEAT=["#2a1c0c", "#5e3f14", "#8f5f1f", "#d18f2f", "#ffcf6b"],
        BARS=["#fff1cc", "#ffcf6b", "#f2b452", "#d18f2f", "#8f5f1f", "#5e3f14", "#2a1c0c"],
        AVATAR={"5": "#2e1f0c", "h": "#fff4dc", "H": "#ffe0a3", "G": "#f2c27a", "s": "#ffd98f", "S": "#f0bd66",
                "e": "#d39a45", "m": "#5e3f14", "M": "#8a5c1f", "k": "#1a1005", "i": "#3a2810", "w": "#fff8ea",
                "t": "#a8692a", "o": "#140d05"},
    ),
    "paper": dict(  # e-ink grey, black text
        BRIGHT="#1c1c1a", GREEN="#33332f", MID="#5c5c56", DIM="#8d8d86", SCREEN="#ecebe6",
        GLASS0="#f6f5f1", GLASS1="#d8d7d0", VIG_OP=".15", SCAN_INK="#000", SCAN_OP=".04", BAND="#000000",
        GLOW_SD=".3", NOISE=(".15", ".15", ".15"),
        LINE="#d6d5ce", CHIP_BG="#e2e1db", CHIP_STROKE="#9a9a92", TILE_BG="#e4e3dd", TILE_STROKE="#c6c5bd",
        OFF_BLOCK="#d9d8d1",
        HEAT=["#dcdbd4", "#b5b4ac", "#8a8982", "#55554f", "#1c1c1a"],
        BARS=["#ffffff", "#e0e0e0", "#bdbdbd", "#9e9e9e", "#757575", "#4a4a4a", "#1c1c1a"],
        AVATAR={"5": "#c9c8c1", "h": "#ffffff", "H": "#ecebe7", "G": "#d8d7d1", "s": "#f3eee8", "S": "#ddd6cd",
                "e": "#bdb5aa", "m": "#3a3a36", "M": "#5c5c56", "k": "#151513", "i": "#2c2c29", "w": "#ffffff",
                "t": "#8d8d86", "o": "#1c1c1a"},
    ),
    "blue": dict(  # pale blue LCD, navy text
        BRIGHT="#0b2a4a", GREEN="#1d4468", MID="#2f6690", DIM="#6a93b2", SCREEN="#dcecf3",
        GLASS0="#e9f4f9", GLASS1="#c3dbe6", VIG_OP=".15", SCAN_INK="#0b2a4a", SCAN_OP=".05", BAND="#0b2a4a",
        GLOW_SD=".3", NOISE=(".05", ".17", ".3"),
        LINE="#bdd6e2", CHIP_BG="#cfe3ec", CHIP_STROKE="#7fa6c2", TILE_BG="#d2e5ee", TILE_STROKE="#a9c7d6",
        OFF_BLOCK="#c5dbe6",
        HEAT=["#c9dde8", "#9cc0d6", "#5f93b8", "#2f6690", "#0b2a4a"],
        BARS=["#ffffff", "#d6ecf7", "#a8d2ec", "#6fb1db", "#3b86bf", "#1d5a8c", "#0b2a4a"],
        AVATAR={"5": "#a9c7d6", "h": "#ffffff", "H": "#e8f2f7", "G": "#cfe2ec", "s": "#eef6fa", "S": "#d4e6ef",
                "e": "#b3d0df", "m": "#1d4468", "M": "#2f6690", "k": "#0b2a4a", "i": "#1d4468", "w": "#ffffff",
                "t": "#6a93b2", "o": "#0b2a4a"},
    ),
}


def use_light_style(name):
    THEMES["light"] = {**THEMES["dark"], **LIGHT_SCREENS.get(name, LIGHT_SCREENS["cream"])}


use_light_style("cream")


def set_theme(name):
    t = THEMES[name]
    g = globals()
    for k, v in t.items():
        if k != "AVATAR":
            g[k] = v
    AVATAR_PAL.clear()
    AVATAR_PAL.update({str(i): c for i, c in enumerate(t["HEAT"])})  # fallback shades 0-4
    AVATAR_PAL.update(t["AVATAR"])


set_theme("dark")

# ---------------------------------------------------------------- pixel font (5x7)
G = {
 "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
 "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
 "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
 "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
 "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
 "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
 "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
 "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
 "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
 "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
 "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
 "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
 "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
 "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
 "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
 "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
 "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
 "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
 "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
 "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
 "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
 "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
 "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
 "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
 "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
 "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
 "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
 "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
 "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
 "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
 "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
 "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
 "6": ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."],
 "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
 "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
 "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
 "%": ["##...", "##..#", "...#.", "..#..", ".#...", "#..##", "...##"],
 "_": [".....", ".....", ".....", ".....", ".....", ".....", "#####"],
 "-": [".....", ".....", ".....", ".###.", ".....", ".....", "....."],
 ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
 "·": [".....", ".....", ".....", "..#..", ".....", ".....", "....."],
 ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
 "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
 "'": ["..#..", "..#..", ".....", ".....", ".....", ".....", "....."],
 "*": ["..#..", ".###.", "#####", ".###.", ".#.#.", "#...#", "....."],
 "@": [".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."],
 "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
 "&": [".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"],
 "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
 ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
 ",": [".....", ".....", ".....", ".....", ".##..", "..#..", ".#..."],
 "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
 "#": [".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."],
 "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
 " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def pix_width(text, px):
    return max(0, len(text) * 6 - 1) * px


def pix(text, x, y, px, fill, anchor="start", cls=""):
    """Render text with the pixel font. y = top of glyphs."""
    text = text.upper()
    if anchor == "end":
        x -= pix_width(text, px)
    elif anchor == "middle":
        x -= pix_width(text, px) / 2
    h = px * 0.8  # scanline gap gives the CRT look
    out = []
    for i, ch in enumerate(text):
        g = G.get(ch, G["?"])
        ox = x + i * 6 * px
        for r, row in enumerate(g):
            c = 0
            while c < 5:
                if row[c] == "#":
                    s = c
                    while c < 5 and row[c] == "#":
                        c += 1
                    out.append(f'<rect x="{ox + s*px:.1f}" y="{y + r*px:.1f}" width="{(c-s)*px:.1f}" height="{h:.1f}"/>')
                else:
                    c += 1
    c = f' class="{cls}"' if cls else ""
    return f'<g fill="{fill}"{c}>' + "".join(out) + "</g>"


def trunc(s, n):
    s = s or ""
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def wrap(s, n, lines):
    words, out, cur = (s or "").split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= n:
            cur = (cur + " " + w).strip()
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][: n - 1].rstrip(" .,") + "…"
    return out


# ---------------------------------------------------------------- language icons
def icon(lang, x, y, s, color=GREEN):
    """Small green icon, top-left at x,y, size s."""
    k = (lang or "").lower()
    if k in ("html", "css", "scss"):
        num = "5" if k == "html" else "3"
        pts = f"{x+s*.08},{y} {x+s*.92},{y} {x+s*.84},{y+s*.86} {x+s*.5},{y+s} {x+s*.16},{y+s*.86}"
        return (f'<polygon points="{pts}" fill="{color}"/>'
                + pix(num, x + s * .5 - s * .16, y + s * .2, s * .066, SCREEN))
    if k in ("javascript", "typescript"):
        t = "JS" if k == "javascript" else "TS"
        return (f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{color}" opacity=".85"/>'
                f'<text x="{x+s*.94}" y="{y+s*.92}" text-anchor="end" font-family="{SANS}" font-weight="700" '
                f'font-size="{s*.5}" fill="{SCREEN}">{t}</text>')
    if k == "java":
        return (f'<g fill="none" stroke="{color}" stroke-width="{s*.08}" stroke-linejoin="round">'
                f'<path d="M{x+s*.5},{y+s*.04} L{x+s*.9},{y+s*.9} L{x+s*.1},{y+s*.9} Z"/>'
                f'<circle cx="{x+s*.5}" cy="{y+s*.55}" r="{s*.14}"/>'
                f'<path d="M{x+s*.05},{y+s*.97} L{x+s*.95},{y+s*.97}"/></g>')
    if k == "python":
        return (f'<rect x="{x+s*.18}" y="{y}" width="{s*.56}" height="{s*.56}" rx="{s*.14}" fill="{color}"/>'
                f'<rect x="{x+s*.26}" y="{y+s*.44}" width="{s*.56}" height="{s*.56}" rx="{s*.14}" fill="{color}" opacity=".7"/>'
                f'<rect x="{x+s*.32}" y="{y+s*.1}" width="{s*.1}" height="{s*.1}" fill="{SCREEN}"/>'
                f'<rect x="{x+s*.58}" y="{y+s*.8}" width="{s*.1}" height="{s*.1}" fill="{SCREEN}"/>')
    if not k:
        return ""
    t = (lang[:2] if len(lang) > 1 else lang).capitalize()
    return (f'<text x="{x+s*.5}" y="{y+s*.75}" text-anchor="middle" font-family="{SANS}" font-weight="700" '
            f'font-size="{s*.62}" fill="{color}">{escape(t)}</text>')


# ---------------------------------------------------------------- shared defs
def defs(w, h):
    return f'''<defs>
  <pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="2" fill="{SCAN_INK}" opacity="{SCAN_OP}"/></pattern>
  <pattern id="barscan" width="4" height="5" patternUnits="userSpaceOnUse"><rect width="4" height="3" fill="{BRIGHT}"/><rect y="3" width="4" height="2" fill="{MID}"/></pattern>
  <radialGradient id="vig" cx="50%" cy="45%" r="70%"><stop offset="55%" stop-color="#000" stop-opacity="0"/><stop offset="100%" stop-color="#000" stop-opacity="{VIG_OP}"/></radialGradient>
  <radialGradient id="glass" cx="45%" cy="40%" r="75%"><stop offset="0%" stop-color="{GLASS0}"/><stop offset="100%" stop-color="{GLASS1}"/></radialGradient>
  <linearGradient id="band" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BAND}" stop-opacity="0"/><stop offset=".5" stop-color="{BAND}" stop-opacity=".07"/><stop offset="1" stop-color="{BAND}" stop-opacity="0"/></linearGradient>
  <filter id="glow" x="-10%" y="-30%" width="120%" height="160%"><feGaussianBlur stdDeviation="{GLOW_SD}" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <filter id="noise" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="7" stitchTiles="stitch"/><feColorMatrix type="matrix" values="0 0 0 0 {NOISE[0]}  0 0 0 0 {NOISE[1]}  0 0 0 0 {NOISE[2]}  0 0 0 1.6 -.45"/></filter>
</defs>'''


def svg(w, h, body, extra_css=""):
    css = f"""
  .band{{animation:roll 7s linear infinite}}
  @keyframes roll{{0%{{transform:translateY(-120px)}}100%{{transform:translateY({h+120}px)}}}}
  .flick{{animation:flick 5s steps(1) infinite}}
  @keyframes flick{{0%,100%{{opacity:1}}48%{{opacity:.93}}50%{{opacity:1}}82%{{opacity:.96}}}}
  {extra_css}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
            f"<style>{css}</style>{defs(w, h)}{body}</svg>")


def card(w, h, inner, title, css=""):
    """Brown CRT frame card with a dark screen."""
    sx, sy, sw, sh = 30, 30, w - 60, h - 60
    return svg(w, h, f'''
<title>{escape(title)}</title>
<rect x="2" y="2" width="{w-4}" height="{h-4}" rx="42" fill="{BROWN_D}"/>
<rect x="18" y="18" width="{w-36}" height="{h-36}" rx="30" fill="{FRAME_IN}"/>
<clipPath id="sc"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="22"/></clipPath>
<g clip-path="url(#sc)">
  <rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{SCREEN}"/>
  <g class="flick">{inner}</g>
  <rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#scan)" opacity=".5"/>
  <rect class="band" x="{sx}" y="-60" width="{sw}" height="60" fill="url(#band)"/>
</g>''', css)


# ---------------------------------------------------------------- TV (animated channels)
def tv(d):
    W, H = 1240, 730
    sx, sy, sw, sh = 77, 65, 863, 585
    L = 137  # left text margin
    R = 880  # right text edge

    def header(title, ch):
        return (f'<g filter="url(#glow)">{pix(title, L, 125, 5.4, MID)}</g>'
                + pix(f"CH {ch:02d}", R, 127, 4.4, DIM, "end"))

    # CH 01 STATS
    s = d["stats"]
    rows = [("CONTRIB", s["contrib"]), ("COMMITS", s["commits"]), ("PULL REQ", s["prs"]), ("FOLLOWERS", s["followers"])]
    c1 = header("STATS", 1)
    for i, (k, v) in enumerate(rows):
        y = 215 + i * 92
        c1 += pix(k, L, y + 10, 4.4, DIM) + f'<g filter="url(#glow)">{pix(str(v), 470, y, 6.4, BRIGHT)}</g>'

    # CH 02 LANGUAGES
    c2 = header("LANGUAGES", 2)
    langs = d["languages"][:5]
    top = max([l["pct"] for l in langs] or [1])
    for i, l in enumerate(langs):
        yc = 241 + i * 80
        c2 += icon(l["name"], L + 3, yc - 18, 34, MID)
        name = trunc(l["name"].upper(), 13)
        c2 += f'<g filter="url(#glow)">{pix(name, 192, yc - 16, 4.6, GREEN)}</g>'
        bw = max(8, l["pct"] / top * 308)
        c2 += f'<rect x="509" y="{yc-16}" width="{bw:.1f}" height="32" fill="url(#barscan)" opacity=".9"/>'
        c2 += pix(f'{l["pct"]}%', 509 + bw + 14, yc - 18, 5.2, MID)

    # CH 03 NOW SHOWING (featured repo)
    f = d["featured"]
    c3 = header("NOW SHOWING", 3)
    nm = trunc(f["name"].upper(), 18)
    c3 += f'<g filter="url(#glow)">{pix(nm, L, 210, 8.6, GREEN)}</g>'
    for i, line in enumerate(wrap(f.get("description") or "No description yet.", 50, 3)):
        c3 += (f'<text x="{L}" y="{330 + i*40}" font-family="{MONO}" font-size="24" fill="{GREEN}" '
               f'filter="url(#glow)">{escape(line)}</text>')
    c3 += pix(f'* {f["stars"]}', L, 500, 5.2, MID)

    # CH 04 ACTIVITY
    c4 = header("ACTIVITY", 4)
    c4 += heatmap(d["weeks"], L, 205, 24, 28.2)
    c4 += pix(f'LAST 26 WEEKS · {d["last26_total"]} CONTRIBUTIONS', L, 440, 3.4, DIM)

    st = d.get("state") or {}
    chan = int(st.get("channel") or 0)
    css = """
  .ch{opacity:0;animation:chan 16s infinite}
  .c2{animation-delay:4s}.c3{animation-delay:8s}.c4{animation-delay:12s}
  @keyframes chan{0%{opacity:0}2%{opacity:1}24%{opacity:1}25.5%{opacity:0}100%{opacity:0}}
  .c1{animation-name:chan1}
  @keyframes chan1{0%{opacity:1}24%{opacity:1}25.5%{opacity:0}98%{opacity:0}100%{opacity:1}}
  .static{animation:stat 4s infinite}
  @keyframes stat{0%{opacity:.95}5%{opacity:.55}9%{opacity:0}97%{opacity:0}100%{opacity:.95}}
  .jit{animation:jit .18s steps(1) infinite}
  @keyframes jit{0%{transform:translate(0,0)}25%{transform:translate(-40px,13px)}50%{transform:translate(25px,-21px)}75%{transform:translate(-11px,33px)}}
  .knob{transform-origin:1063px 153px;animation:knob 16s infinite}
  @keyframes knob{0%,24%{transform:rotate(0)}25%,49%{transform:rotate(90deg)}50%,74%{transform:rotate(180deg)}75%,99%{transform:rotate(270deg)}100%{transform:rotate(360deg)}}
  .vol{transform-origin:1063px 307px;transform:rotate(-8deg)}
  .live{animation:live 1.6s steps(1) infinite}
  @keyframes live{0%{opacity:1}50%{opacity:.25}}
"""
    if 1 <= chan <= 4:  # a viewer picked a channel with the remote: hold it, glitch now and then
        css += f"""
  .ch{{animation:none!important;opacity:0}} .c{chan}{{opacity:1}}
  .knob{{animation:none;transform:rotate({(chan-1)*90}deg)}}
  .static{{animation:stat2 9s infinite}}
  @keyframes stat2{{0%{{opacity:.9}}3%{{opacity:.4}}5%{{opacity:0}}100%{{opacity:0}}}}
"""
    who = st.get("by")
    osd = (f"TUNED BY @{who}" if who and chan else "AUTO · USE THE REMOTE").upper()
    grille = "".join(f'<rect x="1011" y="{480 + i*21.8:.1f}" width="105" height="7" rx="3.5" fill="{GRILLE}"/>' for i in range(7))
    body = f'''
<title>{escape(d["login"])} — retro TV stats</title>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="72" fill="{BROWN}"/>
<rect x="20" y="20" width="{W-40}" height="{H-40}" rx="56" fill="none" stroke="{BODY_LINE}" stroke-width="4"/>
<rect x="55" y="43" width="907" height="629" rx="62" fill="{BEZEL}"/>
<clipPath id="scr"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="46"/></clipPath>
<g clip-path="url(#scr)">
  <rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#glass)"/>
  <g class="flick">
    <g class="ch c1">{c1}</g><g class="ch c2">{c2}</g><g class="ch c3">{c3}</g><g class="ch c4">{c4}</g>
    <g class="live"><circle cx="799" cy="598" r="9" fill="#c0392b" opacity=".85"/></g>
    {pix("LIVE", 818, 588, 3.4, MID)}
    {pix(trunc(osd, 34), 137, 608, 2.6, DIM)}
  </g>
  <rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#scan)"/>
  <rect class="band" x="{sx}" y="-60" width="{sw}" height="70" fill="url(#band)"/>
  <g class="static"><rect class="jit" x="{sx-60}" y="{sy-60}" width="{sw+120}" height="{sh+120}" filter="url(#noise)"/></g>
  <rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#vig)"/>
</g>
<circle cx="1063" cy="153" r="46" fill="{KNOB}" stroke="{KNOB_RIM}" stroke-width="5"/>
<g class="knob"><rect x="1057" y="118" width="12" height="26" rx="2" fill="{KNOB_MARK}"/></g>
<text x="1063" y="228" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="17" fill="{LABEL}">CH</text>
<circle cx="1063" cy="307" r="46" fill="{KNOB}" stroke="{KNOB_RIM}" stroke-width="5"/>
<g class="vol"><rect x="1057" y="272" width="12" height="26" rx="2" fill="{KNOB_MARK}"/></g>
<text x="1063" y="382" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="17" fill="{LABEL}">VOL</text>
{grille}
<text x="1063" y="686" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="17" letter-spacing="1" fill="{LABEL}">@{escape(d["login"].upper())}</text>
'''
    return svg(W, H, body, css)


def heatmap(weeks, x0, y0, cell, step):
    flat = sorted(v for w in weeks for v in w if v > 0)

    def level(v):
        if v <= 0 or not flat:
            return 0
        q = [flat[int(len(flat) * p)] for p in (.25, .5, .75)]
        return 1 + sum(v > t for t in q)

    out = []
    for i, w in enumerate(weeks[-26:]):
        for j, v in enumerate(w):
            lv = level(v)
            out.append(f'<rect x="{x0 + i*step:.1f}" y="{y0 + j*step:.1f}" width="{cell}" height="{cell}" fill="{HEAT[lv]}"/>')
    return "".join(out)


# ---------------------------------------------------------------- cards
W_CARD = 1360


def tag(n):
    """Dim channel tag in the top-right corner of a card."""
    return pix(f"CH {n:02d}", 1300, 60, 2.8, DIM, "end")


def heading(text, n=None):
    out = f'<g filter="url(#glow)">{pix(text, 55, 58, 3.6, BRIGHT)}</g>'
    return out + (tag(n) if n else "")


def tw(text, size, mono=True):
    """Rough text width estimate."""
    return len(text) * size * (0.6 if mono else 0.52)


def chips(items, x0, y0, max_w, size=19, h=38, gap=12):
    """Wrapped row of outlined 'chips'. Returns (svg, bottom_y)."""
    out, x, y = [], x0, y0
    for it in items:
        w = tw(it, size) + 30
        if x + w > x0 + max_w and x > x0:
            x, y = x0, y + h + gap
        out.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="7" fill="{CHIP_BG}" stroke="{CHIP_STROKE}" stroke-width="1.5"/>'
                   f'<text x="{x+15:.1f}" y="{y+h/2+size*.36:.1f}" font-family="{MONO}" font-size="{size}" fill="{GREEN}">{escape(it)}</text>')
        x += w + gap
    return "".join(out), y + h


def now_showing(d):
    p = d.get("profile", {})
    W = W_CARD
    intro = (p.get("intro") or d.get("bio") or "").replace("**", "").strip()
    lines = wrap(intro, 62, 4)
    roles = p.get("roles") or []
    inner = heading("NOW SHOWING")
    inner += (f'<text x="55" y="160" font-family="{SANS}" font-weight="800" font-size="50" letter-spacing="-1" '
              f'fill="{BRIGHT}">{escape(d.get("name") or d["login"])}</text>')
    y = 160
    if roles:
        y += 46
        inner += (f'<text x="55" y="{y}" font-family="{MONO}" font-weight="700" font-size="19" fill="{MID}">'
                  f'{escape("  ·  ".join(r.upper() for r in roles))}</text>')
    y += 22
    for ln in lines:
        y += 36
        inner += f'<text x="55" y="{y}" font-family="{SANS}" font-size="24" fill="{GREEN}">{escape(ln)}</text>'
    y += 52
    n_rep, n_st, n_f = d["public_repos"], d["total_stars"], d["followers"]
    meta = [m for m in [
        d.get("location"),
        f"{n_f} follower" + ("" if n_f == 1 else "s"),
        f"{n_rep} repositor" + ("y" if n_rep == 1 else "ies"),
        f"★ {n_st} star" + ("" if n_st == 1 else "s"),
    ] if m]
    inner += f'<text x="55" y="{y}" font-family="{MONO}" font-size="20" fill="{GREEN}">{escape(" · ".join(meta))}</text>'
    H = y + 70
    asz = 210
    ax, ay = 1100, (H - asz) / 2
    inner += f'<rect x="{ax}" y="{ay}" width="{asz}" height="{asz}" fill="{BRIGHT}"/>'
    inner += f'<rect x="{ax+5}" y="{ay+5}" width="{asz-10}" height="{asz-10}" fill="{SCREEN}"/>'
    inner += avatar(d.get("avatar"), ax + 12, ay + 12, asz - 24)
    return card(W, H, inner, f'{d.get("name") or d["login"]} — now showing')


def avatar(grid, x, y, size):
    if not grid:
        return f'<rect x="{x}" y="{y}" width="{size}" height="{size}" fill="{BRIGHT}"/>'
    n = len(grid)
    p = size / n
    out = []
    for r, row in enumerate(grid):
        for c, v in enumerate(row):
            out.append(f'<rect x="{x + c*p:.2f}" y="{y + r*p:.2f}" width="{p+.4:.2f}" height="{p+.4:.2f}" fill="{AVATAR_PAL.get(v, BRIGHT)}"/>')
    return "".join(out)


def about(d, n):
    items = d["profile"].get("about", [])
    inner = heading("ABOUT ME", n)
    y = 135
    for i, it in enumerate(items):
        yc = y + i * 58
        inner += f'<text x="55" y="{yc+7}" font-family="{MONO}" font-size="18" fill="{DIM}">{i+1:02d}</text>'
        inner += f'<rect x="100" y="{yc-6}" width="12" height="12" fill="{BRIGHT}"/>'
        inner += f'<text x="132" y="{yc+9}" font-family="{SANS}" font-size="25" fill="{GREEN}">{escape(it)}</text>'
        if i < len(items) - 1:
            inner += f'<rect x="55" y="{yc+29}" width="1250" height="1.5" fill="{LINE}"/>'
    H = y + len(items) * 58 + 40
    return card(W_CARD, H, inner, "About me")


def experience(d, n):
    inner = heading("EXPERIENCE", n)
    y = 130
    for i, e in enumerate(d["profile"].get("experience", [])):
        inner += f'<text x="55" y="{y+22}" font-family="{MONO}" font-size="18" fill="{DIM}">EP {i+1:02d}</text>'
        inner += (f'<text x="150" y="{y+24}" font-family="{MONO}" font-weight="700" font-size="27" fill="{BRIGHT}">'
                  f'{escape(e["role"])}</text>')
        c, bottom = chips(e.get("tools", []), 150, y + 46, 1150)
        inner += c
        y = bottom + 36
    return card(W_CARD, y + 20, inner, "Experience")


def skills(d, n):
    inner = heading("SKILLS", n)
    cols = d["profile"].get("skills", [])[:2]
    bottom = 0
    for i, col in enumerate(cols):
        x = 55 + i * 640
        inner += pix(col["title"], x, 130, 2.6, MID)
        c, b = chips(col.get("items", []), x, 172, 590)
        inner += c
        bottom = max(bottom, b)
    if len(cols) == 2:
        inner += f'<rect x="672" y="125" width="1.5" height="{bottom-125}" fill="{LINE}"/>'
    return card(W_CARD, bottom + 70, inner, "Skills")


def interests(d, n):
    items = d["profile"].get("interests", [])
    inner = heading("INTERESTS", n)
    tw_, th = 612, 92
    for i, it in enumerate(items):
        x = 55 + (i % 2) * (tw_ + 26)
        y = 122 + (i // 2) * (th + 22)
        inner += f'<rect x="{x}" y="{y}" width="{tw_}" height="{th}" rx="10" fill="{TILE_BG}" stroke="{TILE_STROKE}" stroke-width="1.5"/>'
        inner += f'<g filter="url(#glow)">{pix(f"{i+1:02d}", x + 24, y + 31, 4.2, BRIGHT)}</g>'
        for k, ln in enumerate(wrap(it, 38, 2)):
            dy = y + (th / 2 + 9 if len(wrap(it, 38, 2)) == 1 else th / 2 - 6 + k * 30)
            inner += f'<text x="{x+105}" y="{dy}" font-family="{SANS}" font-size="24" fill="{GREEN}">{escape(ln)}</text>'
    rows = (len(items) + 1) // 2
    return card(W_CARD, 122 + rows * (th + 22) + 50, inner, "Interests")


def connect(d, n):
    W, H = W_CARD, 330
    inner = heading("SIGNING OFF", n)
    msg = d["profile"].get("connect", "")
    inner += f'<text x="55" y="168" font-family="{SANS}" font-weight="800" font-size="40" fill="{BRIGHT}">{escape(msg)}</text>'
    cx = 55 + len(msg) * 40 * 0.47 + 14
    inner += f'<rect class="cur" x="{cx:.0f}" y="136" width="20" height="36" fill="{BRIGHT}"/>'
    inner += (f'<text x="55" y="232" font-family="{MONO}" font-size="21" fill="{GREEN}">'
              f'github.com/{escape(d["login"])}  ·  @{escape(d["login"].upper())}</text>')
    # "please stand by" test bars
    shades = BARS
    bx, by, bw, bh = 992, 92, 44, 126
    for i, c in enumerate(shades):
        inner += f'<rect x="{bx + i*bw}" y="{by}" width="{bw}" height="{bh}" fill="{c}"/>'
    for i, c in enumerate(reversed(shades)):
        inner += f'<rect x="{bx + i*bw}" y="{by+bh}" width="{bw}" height="22" fill="{c}"/>'
    inner += pix("PLEASE STAND BY", bx + 7 * bw / 2, by + bh + 38, 2.6, MID, "middle")
    css = ".cur{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
    return card(W, H, inner, "Connect", css)


def tv_guide(d, n):
    repos = d["guide"]
    W = W_CARD
    H = 150 + len(repos) * 71 + 30
    inner = heading("TV GUIDE", n)
    for i, r in enumerate(repos):
        y = 165 + i * 71
        inner += f'<text x="55" y="{y+7}" font-family="{MONO}" font-size="20" fill="{GREEN}">CH {i+1:02d}</text>'
        nx = 150
        if r.get("language") and r["language"].lower() in ("java", "html", "css", "javascript", "typescript", "python"):
            inner += icon(r["language"], 151, y - 14, 26, BRIGHT)
            nx = 192
        inner += (f'<text x="{nx}" y="{y+8}" font-family="{MONO}" font-weight="700" font-size="26" fill="{BRIGHT}">'
                  f'{escape(trunc(r["name"], 20 if nx == 150 else 18))}</text>')
        if r.get("description"):
            inner += (f'<text x="510" y="{y+7}" font-family="{SANS}" font-size="21" fill="{GREEN}">'
                      f'{escape(trunc(r["description"], 46))}</text>')
        if r.get("stars") is not None:
            inner += (f'<text x="1300" y="{y+8}" text-anchor="end" font-family="{MONO}" font-weight="700" font-size="20" '
                      f'fill="{BRIGHT}">★ {r["stars"]}</text>')
        if i < len(repos) - 1:
            inner += f'<rect x="55" y="{y+35}" width="1250" height="1.5" fill="{LINE}"/>'
    return card(W, H, inner, "TV guide — repositories")


def watch_button(d, i):
    """Small TV-style button that links to one repository."""
    r = d["guide"][i]
    text = r["button"]
    label = f"CH {i+1:02d}  {text}"
    H = 64
    W = int(len(label) * 13.2 + 78)
    return svg(W, H, f'''<title>{escape(r["name"])}</title>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="{BROWN_D}"/>
<rect x="7" y="7" width="{W-14}" height="{H-14}" rx="11" fill="{FRAME_IN}"/>
<rect x="11" y="11" width="{W-22}" height="{H-22}" rx="8" fill="{SCREEN}"/>
<polygon points="27,24 27,40 40,32" fill="{BRIGHT}"/>
<text x="52" y="39" font-family="{MONO}" font-weight="700" font-size="22" fill="{BRIGHT}"><tspan fill="{DIM}">CH {i+1:02d}</tspan>  {escape(text)}</text>
<rect x="11" y="11" width="{W-22}" height="{H-22}" rx="8" fill="url(#scan)" opacity=".5"/>''')


def episode_strip(num, title):
    """Clickable header of a collapsible section."""
    W, H = W_CARD, 110
    inner = pix(f"EP {num:02d}", 55, 44, 3.0, DIM)
    inner += f'<g filter="url(#glow)">{pix(title, 175, 41, 3.8, BRIGHT)}</g>'
    inner += (f'<text x="1300" y="62" text-anchor="end" font-family="{MONO}" font-weight="700" font-size="18" '
              f'fill="{GREEN}">▶ CLICK TO PLAY / STOP</text>')
    return card(W, H, inner, f"Episode {num}: {title}")


REMOTE_KEYS = [(0, "AUTO"), (1, "STATS"), (2, "LANG"), (3, "SHOW"), (4, "ACTIVITY")]


def remote_key(d, ch, label):
    """One key of the remote control (each key is its own link)."""
    active = int((d.get("state") or {}).get("channel") or 0) == ch
    top = "⏻" if ch == 0 else str(ch)
    W, H = 150, 120
    led = "#e0483a" if active else "#3a2a22"
    face = "#3a3a3a" if active else "#2e2e2e"
    ring = "#f2c14e" if active else "#1a1a1a"
    return svg(W, H, f'''<title>{label}</title>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="22" fill="#232323" stroke="#0f0f0f" stroke-width="2"/>
<rect x="14" y="12" width="{W-28}" height="{H-40}" rx="16" fill="{face}" stroke="{ring}" stroke-width="{3 if active else 2}"/>
<rect x="20" y="16" width="{W-40}" height="10" rx="5" fill="#ffffff" opacity=".07"/>
<text x="{W/2}" y="63" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="30" fill="#f2f2f2">{top}</text>
<circle cx="{W-28}" cy="26" r="5" fill="{led}"/>
<text x="{W/2}" y="108" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="17" letter-spacing="1" fill="#cfcfcf">{label}</text>''')


def remote_body(d):
    """Left end of the remote with a caption (not a link)."""
    W, H = 250, 120
    return svg(W, H, f'''<title>Remote</title>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="22" fill="#232323" stroke="#0f0f0f" stroke-width="2"/>
<circle cx="40" cy="40" r="9" fill="#e0483a"/><circle cx="40" cy="40" r="15" fill="none" stroke="#e0483a" stroke-opacity=".35" stroke-width="2"/>
<text x="68" y="48" font-family="{MONO}" font-weight="700" font-size="24" fill="#f2f2f2">REMOTE</text>
<text x="26" y="84" font-family="{MONO}" font-size="15" fill="#a8a8a8">press a button to</text>
<text x="26" y="104" font-family="{MONO}" font-size="15" fill="#a8a8a8">change the channel ▸</text>''')


def guestbook(d, n):
    msgs = (d.get("guestbook") or [])[:5]
    W = W_CARD
    inner = heading("VIEWER MAIL", n)
    inner += (f'<text x="55" y="108" font-family="{MONO}" font-size="18" fill="{DIM}">'
              f'MESSAGES FROM PEOPLE WHO TUNED IN</text>')
    y = 165
    if not msgs:
        inner += f'<text x="55" y="{y+4}" font-family="{SANS}" font-size="24" fill="{GREEN}">No messages yet — be the first!</text>'
        y += 64
    for i, m in enumerate(msgs):
        inner += f'<rect x="55" y="{y-22}" width="6" height="34" fill="{BRIGHT if i == 0 else MID}"/>'
        inner += (f'<text x="80" y="{y+4}" font-family="{MONO}" font-weight="700" font-size="21" fill="{BRIGHT}">'
                  f'@{escape(trunc(m.get("user", ""), 20))}</text>')
        inner += (f'<text x="390" y="{y+4}" font-family="{SANS}" font-size="22" fill="{GREEN}">'
                  f'{escape(trunc(m.get("msg", ""), 60))}</text>')
        inner += (f'<text x="1300" y="{y+4}" text-anchor="end" font-family="{MONO}" font-size="17" fill="{DIM}">'
                  f'{escape(m.get("at", ""))}</text>')
        if i < len(msgs) - 1:
            inner += f'<rect x="55" y="{y+30}" width="1250" height="1.5" fill="{LINE}"/>'
        y += 64
    return card(W, y + 20, inner, "Viewer mail — guestbook")


def write_button(d):
    W, H = 520, 76
    return svg(W, H, f'''<title>Write a message</title>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18" fill="{BROWN_D}"/>
<rect x="8" y="8" width="{W-16}" height="{H-16}" rx="12" fill="{FRAME_IN}"/>
<rect x="12" y="12" width="{W-24}" height="{H-24}" rx="9" fill="{SCREEN}"/>
<text x="{W/2}" y="47" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="24" fill="{BRIGHT}">✉  WRITE A MESSAGE</text>
<rect x="12" y="12" width="{W-24}" height="{H-24}" rx="9" fill="url(#scan)" opacity=".5"/>''')


def channels(d, n):
    langs = d["languages"][:5]
    W = W_CARD
    H = 140 + len(langs) * 56 + 40
    top = max([l["pct"] for l in langs] or [1])
    inner = heading("CHANNELS", n)
    for i, l in enumerate(langs):
        y = 162 + i * 56
        inner += icon(l["name"], 57, y - 17, 32, BRIGHT)
        inner += (f'<text x="105" y="{y+9}" font-family="{MONO}" font-weight="700" font-size="24" fill="{BRIGHT}">'
                  f'{escape(trunc(l["name"], 14))}</text>')
        on = round(l["pct"] / top * 16)
        for b in range(16):
            inner += f'<rect x="{355 + b*37}" y="{y-13}" width="27" height="27" fill="{BRIGHT if b < on else OFF_BLOCK}"/>'
        inner += (f'<text x="1300" y="{y+8}" text-anchor="end" font-family="{MONO}" font-weight="700" font-size="20" '
                  f'fill="{GREEN}">{l["pct"]}%</text>')
    return card(W, H, inner, "Channels — top languages")


def snake_grid(weeks, x0, y0, cell, step, length=7, dt=0.085):
    """Contribution grid with a snake that crawls through it and eats every lit square (SMIL)."""
    weeks = weeks[-26:]
    flat = sorted(v for w in weeks for v in w if v > 0)

    def level(v):
        if v <= 0 or not flat:
            return 0
        q = [flat[int(len(flat) * p)] for p in (.25, .5, .75)]
        return 1 + sum(v > t for t in q)

    order = []  # boustrophedon: down the first week, up the next, ...
    for i in range(len(weeks)):
        rows = range(7) if i % 2 == 0 else range(6, -1, -1)
        order += [(i, j) for j in rows]
    N = len(order)
    T = N * dt + 1.5  # + a short pause before the grid refills
    f_end = N * dt / T
    out = []
    for k, (i, j) in enumerate(order):
        v = weeks[i][j] if j < len(weeks[i]) else 0
        lv = level(v)
        x, y = x0 + i * step, y0 + j * step
        r = f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" fill="{HEAT[lv]}"'
        if lv:
            t = max(0.0001, k * dt / T)
            r += (f'><animate attributeName="fill" values="{HEAT[lv]};{HEAT[0]};{HEAT[lv]}" '
                  f'keyTimes="0;{t:.4f};1" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/></rect>')
        else:
            r += "/>"
        out.append(r)
    pts = " L".join(f"{x0 + i*step + cell/2:.1f},{y0 + j*step + cell/2:.1f}" for i, j in order)
    path = f"M{pts}"
    for s_ in range(length - 1, -1, -1):
        size = cell - 2 if s_ else cell + 2
        col = BRIGHT if s_ == 0 else (MID if s_ % 2 else GREEN)
        # each segment runs the same path, s_ steps behind the head
        out.append(f'<rect opacity="0" x="{-size/2:.1f}" y="{-size/2:.1f}" width="{size}" height="{size}" rx="3" fill="{col}">'
                   f'<animateMotion path="{path}" dur="{T:.2f}s" begin="{s_*dt:.3f}s" repeatCount="indefinite" '
                   f'keyPoints="0;1;1" keyTimes="0;{f_end:.4f};1" calcMode="linear"/>'
                   f'<set attributeName="opacity" to="1" begin="{s_*dt:.3f}s"/></rect>')
    return "".join(out)


def ratings(d, n):
    W, H = W_CARD, 410
    inner = heading("RATINGS", n) + pix("26 WEEKS", 240, 58, 3.6, BRIGHT)
    inner += snake_grid(d["weeks"], 55, 130, 20.5, 24.6)
    inner += pix("SNAKE MODE · EATING YOUR COMMITS", 55, 318, 2.4, DIM)

    def stat(label, value, y):
        return (f'<text x="802" y="{y}" font-family="{MONO}" font-size="18" letter-spacing="3" fill="{GREEN}">{label}</text>'
                f'<text x="802" y="{y+44}" font-family="{SANS}" font-weight="800" font-size="36" fill="{BRIGHT}">{value}</text>')
    plural = lambda k: f"{k} day" + ("" if k == 1 else "s")
    inner += stat("ON AIR", plural(d["streak_current"]), 140)
    inner += stat("LONGEST RUN", plural(d["streak_longest"]), 226)
    inner += stat("BROADCASTS THIS YEAR", d["year_total"], 312)
    return card(W, H, inner, "Ratings — contribution activity")


# ---------------------------------------------------------------- README
ORDER = [  # (file, builder, alt, how)  how: None = always shown, "open"/"closed" = collapsible episode
    ("now-showing.svg", lambda d, n: now_showing(d), "Now showing", None),
    ("about.svg", about, "About me", "open"),
    ("experience.svg", experience, "Experience", "closed"),
    ("skills.svg", skills, "Skills", "closed"),
    ("interests.svg", interests, "Interests", "closed"),
    ("channels.svg", channels, "Channels: top languages", None),
    ("tv-guide.svg", tv_guide, "TV guide: repositories", None),
    ("ratings.svg", ratings, "Ratings: contribution activity", None),
    ("guestbook.svg", guestbook, "Viewer mail", None),
    ("connect.svg", connect, "Connect", None),
]
EPISODE_TITLES = {"about.svg": "ABOUT ME", "experience.svg": "EXPERIENCE",
                  "skills.svg": "SKILLS", "interests.svg": "INTERESTS"}


def build_cards(d):
    out = {"tv.svg": tv(d), "remote-body.svg": remote_body(d), "write.svg": write_button(d)}
    for ch, label in REMOTE_KEYS:
        out[f"key-{ch}.svg"] = remote_key(d, ch, label)
    ep = 0
    for i, (f, fn, _, how) in enumerate(ORDER):
        out[f] = fn(d, i + 4)  # the TV itself uses CH 01-04
        if how:
            ep += 1
            out["ep-" + f] = episode_strip(ep, EPISODE_TITLES[f])
    for i in range(len(d["guide"])):
        out[f"watch-{i+1}.svg"] = watch_button(d, i)
    return out


def build_guide(d, cfg):
    """Shows for the TV guide, from data/tv-guide.json (or your latest repos if that list is empty)."""
    by_name = {r["name"].lower(): r for r in d["repos"]}
    shows = [s for s in (cfg.get("shows") or []) if s.get("repo") or s.get("title")]
    if not shows:
        shows = [{"repo": r["name"]} for r in d["repos"][:6]]
    guide = []
    for s in shows[:8]:
        r = by_name.get((s.get("repo") or "").lower(), {})
        name = s.get("title") or s.get("repo") or r.get("name", "")
        link = s.get("link") or (f'https://github.com/{d["login"]}/{s["repo"]}' if s.get("repo") else f'https://github.com/{d["login"]}')
        guide.append({
            "name": name,
            "description": s.get("description") if s.get("description") is not None and s.get("description") != "" else r.get("description", ""),
            "language": s.get("language") or r.get("language"),
            "stars": r.get("stars", 0) if s.get("repo") else None,
            "button": s.get("button") or name,
            "link": link,
        })
    return guide


def issue_link(d, title, body):
    from urllib.parse import quote
    repo = os.environ.get("GITHUB_REPOSITORY") or f'{d["login"]}/{d["login"]}'
    return f"https://github.com/{repo}/issues/new?title={quote(title)}&body={quote(body)}"


def readme(d):
    login = d["login"]

    def img(f, alt, size='width="100%"'):
        # GitHub swaps the image to match the visitor's light / dark mode
        return (f'<picture>'
                f'<source media="(prefers-color-scheme: dark)" srcset="assets/dark/{f}"/>'
                f'<source media="(prefers-color-scheme: light)" srcset="assets/light/{f}"/>'
                f'<img src="assets/light/{f}" {size} alt="{escape(alt)}"/>'
                f'</picture>')

    h60, h44, h36, w95 = 'height="70"', 'height="44"', 'height="36"', 'width="92%"'
    keys = [img("remote-body.svg", "Remote", h60)]
    for ch, label in REMOTE_KEYS:
        url = issue_link(d, f"remote|{ch}",
                         f"📺 Click **Submit new issue** to switch the TV to channel {ch} ({label}).\n\n"
                         f"The TV updates in about a minute.")
        keys.append(f'<a href="{url}">{img(f"key-{ch}.svg", f"Channel {ch}: {label}", h60)}</a>')
    parts = ['<!-- Generated by scripts/generate.py. Edit data/profile.json, then run the workflow. -->',
             f'<div align="center">\n<a href="https://github.com/{login}">{img("tv.svg", login + " — retro TV")}</a>\n</div>',
             '<p align="center">\n' + "\n".join(keys) + "\n</p>"]
    for f, _, alt, how in ORDER:
        if how:
            block = (f'<details{" open" if how == "open" else ""}>\n'
                     f'<summary>{img("ep-" + f, "Episode: " + alt, w95)}</summary>\n\n'
                     f'<div align="center">{img(f, alt)}</div>\n</details>')
        else:
            block = f'<div align="center">\n{img(f, alt)}\n</div>'
        if f == "tv-guide.svg":  # small clickable TV buttons under the guide
            btns = [f'<a href="{escape(r["link"])}">{img(f"watch-{i+1}.svg", r["button"], h36)}</a>'
                    for i, r in enumerate(d["guide"])]
            block += '\n\n<p align="center">\n' + "\n".join(btns) + "\n</p>"
        if f == "guestbook.svg":
            url = issue_link(d, "guestbook",
                             "Write your message below this line (max 100 characters), then click Submit new issue:\n\n")
            block += f'\n\n<p align="center"><a href="{url}">{img("write.svg", "Write a message", h44)}</a></p>'
        parts.append(block)
    return "\n\n".join(parts) + "\n"


# ---------------------------------------------------------------- live data
QUERY = """
query($login:String!){
  user(login:$login){
    login name bio location avatarUrl(size:96)
    followers{totalCount}
    repositories(first:100, ownerAffiliations:OWNER, privacy:PUBLIC, orderBy:{field:PUSHED_AT, direction:DESC}){
      totalCount
      nodes{ name description stargazerCount isFork pushedAt primaryLanguage{name}
             languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{name} } } }
    }
    contributionsCollection{
      totalCommitContributions totalPullRequestContributions
      contributionCalendar{ totalContributions weeks{ contributionDays{ contributionCount date } } }
    }
  }
}"""


def gql(token, login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "retro-tv-readme"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if res.get("errors"):
        sys.exit(f"GraphQL error: {res['errors']}")
    return res["data"]["user"]


# reference colours of the memoji -> palette key (see AVATAR_PAL)
AVATAR_REF = [
    ((240, 240, 241), "h"), ((216, 216, 219), "H"), ((186, 186, 191), "G"),            # beanie
    ((251, 236, 221), "s"), ((241, 216, 199), "s"), ((226, 194, 176), "S"),
    ((201, 173, 153), "e"), ((172, 140, 124), "e"),                                     # skin
    ((88, 68, 55), "m"), ((78, 51, 31), "m"), ((122, 96, 80), "M"),                     # brows / moustache
    ((2, 2, 2), "k"), ((29, 13, 9), "k"),                                               # pupils / mouth
    ((247, 247, 247), "w"),                                                             # eye whites / teeth
    ((157, 85, 80), "t"), ((205, 135, 128), "t"),                                       # tongue
]
BOOST = {"m": 2.6, "k": 1.3, "w": 1.8, "M": 1.2, "t": 1.2}


def pixel_avatar_from_image(im, n=40, palette=None):
    """Turn a photo into an n x n green pixel portrait (digits 0-4 = shades, 5 = background)."""
    from PIL import Image, ImageFilter
    im = im.convert("RGBA")
    bgc = Image.new("RGBA", im.size, (255, 255, 255, 255))
    im = Image.alpha_composite(bgc, im).convert("RGB")
    w, h = im.size
    ref = im.getpixel((2, 2))
    # background = pixels close to the corner colour, flood-filled from the edges
    mask = Image.new("L", (w, h), 0)
    px, mk = im.load(), mask.load()
    close = lambda p: sum(abs(p[i] - ref[i]) for i in range(3)) < 24
    stack = [(x, y) for x in range(0, w, 4) for y in (0, h - 1)] + [(x, y) for y in range(0, h, 4) for x in (0, w - 1)]
    while stack:
        x, y = stack.pop()
        if 0 <= x < w and 0 <= y < h and not mk[x, y] and close(px[x, y]):
            mk[x, y] = 255
            stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    fg = Image.eval(mask, lambda v: 255 - v)
    box = fg.getbbox() or (0, 0, w, h)
    side = int(max(box[2] - box[0], box[3] - box[1]) * 1.12)
    cx, cy = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
    crop = (cx - side // 2, cy - side // 2, cx - side // 2 + side, cy - side // 2 + side)
    gray = im.convert("L").crop(crop).resize((n, n), Image.BOX)
    fgs = fg.crop(crop).resize((n, n), Image.BOX)
    vals = sorted(gray.getpixel((x, y)) for y in range(n) for x in range(n) if fgs.getpixel((x, y)) > 110)
    if not vals:
        return None
    cuts = [vals[int(len(vals) * p)] for p in (.10, .24, .45, .80)]
    if palette:
        k = 8  # classify every pixel at 8x resolution, then take a weighted vote per cell
        big = im.crop(crop).resize((n * k, n * k), Image.LANCZOS)
        bm = fg.crop(crop).resize((n * k, n * k), Image.BOX)
        cache = {}

        def cls(p):
            p = (p[0] // 4 * 4, p[1] // 4 * 4, p[2] // 4 * 4)
            if p not in cache:
                cache[p] = min(palette, key=lambda rc: sum((p[i] - rc[0][i]) ** 2 for i in range(3)))[1]
            return cache[p]
        boost = BOOST
        votes = [[{} for _ in range(n)] for _ in range(n)]
        bp, mp = big.load(), bm.load()
        for yy in range(n * k):
            for xx in range(n * k):
                if mp[xx, yy] > 110:
                    c = cls(bp[xx, yy])
                    v = votes[yy // k][xx // k]
                    v[c] = v.get(c, 0) + boost.get(c, 1)

    def shade(x, y):
        if not palette:
            return str(sum(gray.getpixel((x, y)) > c for c in cuts))
        v = votes[y][x]
        return max(v, key=v.get) if v else "5"

    grid = ["".join("5" if fgs.getpixel((x, y)) <= 110 else shade(x, y) for x in range(n)) for y in range(n)]
    if palette:  # dark outline around the silhouette, like hand-made pixel art
        bgc = lambda x, y: not (0 <= x < n and 0 <= y < n) or grid[y][x] == "5"
        grid = ["".join("o" if c != "5" and any(bgc(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) else c
                        for x, c in enumerate(row)) for y, row in enumerate(grid)]
    return grid


def pixel_avatar(url, n=40):
    local = os.path.join(ROOT, "data", "avatar.png")
    try:
        from PIL import Image
        if os.path.exists(local):
            return pixel_avatar_from_image(Image.open(local), n, AVATAR_REF)
        with urllib.request.urlopen(url, timeout=30) as r:
            return pixel_avatar_from_image(Image.open(io.BytesIO(r.read())), n)
    except Exception as e:  # pillow missing or download failed
        print("avatar skipped:", e)
        return None


def fetch(login, token):
    u = gql(token, login)
    here = os.environ.get("GITHUB_REPOSITORY", "").split("/")[-1].lower()
    nodes = [r for r in u["repositories"]["nodes"] if r["name"].lower() not in (login.lower(), here)]
    own = [r for r in nodes if not r["isFork"]]
    sizes = {}
    for r in own:
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    langs = sorted(sizes.items(), key=lambda kv: -kv[1])[:5]
    languages = [{"name": k, "pct": max(1, round(v * 100 / total))} for k, v in langs]

    repos = [{"name": r["name"], "description": r["description"] or "", "stars": r["stargazerCount"],
              "language": (r["primaryLanguage"] or {}).get("name")} for r in own]
    featured = max(repos, key=lambda r: (r["stars"], bool(r["description"])), default={"name": login, "description": "", "stars": 0})

    cc = u["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
    weeks = [w + [0] * (7 - len(w)) for w in weeks]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    today = dt.date.today().isoformat()
    counts = [d["contributionCount"] for d in days if d["date"] <= today]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    cur = 0
    tail = counts[:-1] if counts and counts[-1] == 0 else counts
    for c in reversed(tail):
        if not c:
            break
        cur += 1

    return {
        "login": u["login"], "name": u["name"] or u["login"], "bio": u["bio"] or "",
        "location": u["location"] or "", "followers": u["followers"]["totalCount"],
        "public_repos": u["repositories"]["totalCount"],
        "total_stars": sum(r["stargazerCount"] for r in own),
        "working_on": own[0]["name"] if own else "",
        "languages": languages, "repos": repos, "featured": featured,
        "stats": {"contrib": cal["totalContributions"], "commits": cc["totalCommitContributions"],
                  "prs": cc["totalPullRequestContributions"], "followers": u["followers"]["totalCount"]},
        "year_total": cal["totalContributions"],
        "last26_total": sum(sum(w) for w in weeks[-26:]),
        "streak_current": cur, "streak_longest": longest,
        "weeks": weeks[-26:],
        "avatar": pixel_avatar(u["avatarUrl"]),
    }


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", help="build from a JSON snapshot instead of the API")
    ap.add_argument("--user", default=os.environ.get("GH_USER", "SALbestMAN"))
    a = ap.parse_args()

    if a.data:
        with open(a.data, encoding="utf-8") as f:
            d = json.load(f)
        d.setdefault("featured", max(d["repos"], key=lambda r: (r["stars"], bool(r.get("description")))))
    else:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if not token:
            sys.exit("Set GITHUB_TOKEN or pass --data")
        d = fetch(a.user, token)
        os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
        with open(os.path.join(ROOT, "data", "snapshot.json"), "w", encoding="utf-8") as f:
            json.dump({k: v for k, v in d.items() if k != "featured"}, f, ensure_ascii=False, indent=1)

    with open(os.path.join(ROOT, "data", "profile.json"), encoding="utf-8") as f:
        d["profile"] = json.load(f)
    use_light_style(d["profile"].get("light_style", "cream"))
    guide_path = os.path.join(ROOT, "data", "tv-guide.json")
    d["guide"] = build_guide(d, json.load(open(guide_path, encoding="utf-8")) if os.path.exists(guide_path) else {})
    for key, fname, default in (("state", "state.json", {}), ("guestbook", "guestbook.json", [])):
        path = os.path.join(ROOT, "data", fname)
        d[key] = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default
    d["version"] = dt.date.today().isoformat()
    if os.path.exists(os.path.join(ROOT, "data", "avatar.png")):  # your own picture wins over the GitHub one
        d["avatar"] = pixel_avatar(None) or d.get("avatar")
    for theme in THEMES:
        set_theme(theme)
        folder = os.path.join(ASSETS, theme)
        os.makedirs(folder, exist_ok=True)
        out = build_cards(d)
        for name, content in out.items():
            with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                f.write(content)
        for stale in set(os.listdir(folder)) - set(out):
            os.remove(os.path.join(folder, stale))
    for old in os.listdir(ASSETS):  # remove files from the single-theme version
        if old.endswith(".svg"):
            os.remove(os.path.join(ASSETS, old))
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme(d))
    print("built", len(out), "cards x", len(THEMES), "themes + README.md")


if __name__ == "__main__":
    main()
