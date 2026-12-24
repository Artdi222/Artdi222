#!/usr/bin/env python3
"""Generator SVG untuk README profil. Semua gambar dibuat dalam versi day dan night.

    python theme/build.py                         banner, file, base, link -> assets/ (link satu versi)
    python theme/build.py city stats.json dist    kota kontribusi (dijalankan GitHub Actions)

Ganti foto: timpa theme/art/hero.webp atau theme/art/file.webp (latar transparan), lalu jalankan lagi.
Butuh: pip install fonttools brotli
"""
import base64
import datetime as dt
import io
import json
import random
import sys
from collections import Counter
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
OUT = HERE.parent / "assets"
BLUE, ORANGE = "#0c9ccc", "#fc6018"
THEMES = {
    "day": dict(bg="#e8ecee", bg2="#cfd9dd", panel="#f7f8f8", ink="#262829", sub="#5d6467",
                dark="#303234", line="#aab4b8", ghost="#c3ccd0", room="#dde3e5", top="#ffffff",
                left="#c2ccd0", right="#a9b5ba"),
    "night": dict(bg="#141618", bg2="#23282b", panel="#2d3032", ink="#f0f0f0", sub="#a4acb0",
                  dark="#0b0c0d", line="#474e52", ghost="#363c3f", room="#1f2325", top="#6d787d",
                  left="#454d51", right="#31373a"),
}
FONTS = {"o": "Oswald.ttf", "m": "ShareTechMono.ttf", "c": "Cinzel.ttf"}
_fonts = {k: TTFont(HERE / "fonts" / v) for k, v in FONTS.items()}


def width(text, size, font="o"):
    f = _fonts[font]
    cmap, hmtx = f.getBestCmap(), f["hmtx"]
    return sum(hmtx[cmap[ord(c)]][0] for c in text) * size / f["head"].unitsPerEm


class Svg:
    def __init__(self, w, h, theme, title):
        self.w, self.h, self.title = w, h, title
        self.t = THEMES[theme]
        self.body, self.defs, self.css, self.chars = [], [], [], {k: set() for k in FONTS}

    def add(self, *s):
        self.body.extend(s)

    def text(self, x, y, s, size, fill=None, font="o", extra=""):
        self.chars[font] |= set(s)
        self.add(f'<text x="{x:g}" y="{y:g}" class="{font}" font-size="{size:g}" fill="{fill or self.t["ink"]}" {extra}>{escape(s)}</text>')

    def rect(self, x, y, w, h, fill, extra=""):
        self.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}" {extra}/>')

    def poly(self, pts, fill, extra=""):
        self.add(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{fill}" {extra}/>')

    def tag(self, x, y, s, size=20, bg=BLUE, fg="#fff", font="o"):
        w = width(s, size, font) + size
        self.rect(x, y, w, size * 1.55, bg)
        self.text(x + size / 2, y + size * 1.13, s, size, fg, font)
        return w

    def halftone(self, name, color, step=10, r=2.2):
        self.defs.append(f'<pattern id="{name}" width="{step}" height="{step}" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><circle cx="{step/2}" cy="{step/2}" r="{r}" fill="{color}"/></pattern>')

    def fade(self, name, x1, y1, x2, y2):
        self.defs.append(f'<linearGradient id="{name}g" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"><stop stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
                         f'<mask id="{name}" maskContentUnits="objectBoundingBox"><rect width="1" height="1" fill="url(#{name}g)"/></mask>')

    def save(self, path):
        css = [f"text{{white-space:pre}}"]
        for k, chars in self.chars.items():
            if not chars:
                continue
            f = TTFont(HERE / "fonts" / FONTS[k])
            opt = subset.Options(flavor="woff2", layout_features=["kern"])
            s = subset.Subsetter(opt)
            s.populate(text="".join(chars))
            s.subset(f)
            f.flavor = "woff2"
            buf = io.BytesIO()
            f.save(buf)
            css.append(f"@font-face{{font-family:{k};src:url(data:font/woff2;base64,{base64.b64encode(buf.getvalue()).decode()})}}.{k}{{font-family:{k},sans-serif}}")
        css += self.css + ["@media(prefers-reduced-motion:reduce){*{animation:none!important}}"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img">'
            f"<title>{escape(self.title)}</title><defs>{''.join(self.defs)}</defs><style>{''.join(css)}</style>{''.join(self.body)}</svg>")
        print(path, f"{path.stat().st_size / 1024:.0f} KB")


def art(name):
    return "data:image/webp;base64," + base64.b64encode((HERE / "art" / name).read_bytes()).decode()


def emblem(s, x, y, size, fg, bg, words=True):
    """Segitiga dengan menara rook, digambar ulang."""
    s.add(f'<g transform="translate({x} {y}) scale({size / 200})">')
    s.poly([(100, 0), (200, 173), (0, 173)], bg)
    s.poly([(100, 13), (103, 19), (97, 19)], fg)
    s.add(f'<path fill="{fg}" d="M74 52h11v9h9v-9h12v9h9v-9h11l3 31h-7l9 45 16 13H53l16-13 9-45h-7z"/>'
          f'<path stroke="{bg}" stroke-width="2.4" fill="none" d="M72 82h56M70 118l28-7M85 141l8-28"/>')
    if words:
        s.text(100, 163, "RHODES ISLAND", 16, fg, "c", 'text-anchor="middle" textLength="132"')
        s.rect(14, 162, 14, 1.6, fg)
        s.rect(172, 162, 14, 1.6, fg)
    s.add("</g>")


def frame_marks(s, x, y, w, h, c, n=16):
    s.add(f'<path fill="none" stroke="{c}" stroke-width="2" d="M{x} {y+n}V{y}H{x+n}M{x+w-n} {y}H{x+w}V{y+n}M{x+w} {y+h-n}V{y+h}H{x+w-n}M{x+n} {y+h}H{x}V{y+h-n}"/>')


def banner(theme):
    W, H = 1400, 600
    s = Svg(W, H, theme, "Artdi, fullstack developer from Indonesia")
    t, night = s.t, theme == "night"
    s.defs.append(f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{t["bg2"]}"/><stop offset=".55" stop-color="{t["bg"]}"/><stop offset="1" stop-color="{t["bg2"]}"/></linearGradient>')
    s.halftone("dot", t["ghost"], 11, 2.4)
    s.halftone("dotp", t["ghost"], 7, 1.2)
    s.fade("fl", 0, 0, 1, 0)
    s.fade("fr", 1, 0, 0, 0)
    s.rect(0, 0, W, H, "url(#bg)")
    for x in range(100, W, 200):
        s.rect(x, 0, 1, H, t["line"], 'opacity=".3"')
    for y in range(100, H, 200):
        s.rect(0, y, W, 1, t["line"], 'opacity=".3"')
    s.rect(0, 0, 380, H, "url(#dot)", 'mask="url(#fl)" opacity=".8"')
    s.poly([(660, -60), (1050, 615), (270, 615)], "none", f'stroke="{t["line"]}" stroke-width="2"')
    s.poly([(660, 60), (975, 605), (345, 605)], BLUE, 'opacity=".92"')
    rnd = random.Random(7)
    for i in range(14):
        x, y, r = rnd.randint(40, 1360), rnd.randint(120, 560), rnd.uniform(4, 11)
        s.add(f'<g class="bit" style="animation-delay:-{rnd.uniform(0, 9):.1f}s;animation-duration:{rnd.uniform(8, 14):.1f}s">')
        s.poly([(x, y), (x + r, y + r * .5), (x + r * .3, y + r * 1.2)], ORANGE if i % 6 == 0 else t["ink"], 'opacity=".6"')
        s.add("</g>")
    s.defs.append('<linearGradient id="heg"><stop offset=".74" stop-color="#fff"/><stop offset=".9" stop-color="#000"/></linearGradient><mask id="he" maskContentUnits="objectBoundingBox"><rect width="1" height="1" fill="url(#heg)"/></mask>')
    s.add(f'<g class="hero"><image mask="url(#he)" href="{art("hero.webp")}" x="420" y="0" width="490" height="692"/></g>')

    # kiri: identitas
    emblem(s, 56, 52, 104, "#17191b", "#fff")
    s.add('<g class="name">')
    s.rect(56, 372, 8, 104, ORANGE)
    s.text(84, 470, "Artdi", 116)
    s.text(86, 516, "@Artdi222", 22, t["sub"], "m")
    s.add("</g>")

    # kanan: panel perspektif
    cy, k, x0 = 300, 0.00034, 940

    def P(x, y):
        return x, cy + (y - cy) * (1 + k * (x - x0))

    def panel(i, x, y, w, h, fill):
        s.add(f'<g class="p" style="animation-delay:{i * .09:.2f}s">')
        q = [P(x, y), P(x + w, y), P(x + w, y + h), P(x, y + h)]
        s.poly([(a + 4, b + 6) for a, b in q], "#000", 'opacity=".18"')
        s.poly(q, fill, 'fill-opacity=".96"')
        if fill != BLUE:
            s.poly(q, "url(#dotp)", 'mask="url(#fr)" opacity=".8"')

    def label(x, y, txt, size, fill=None, font="o"):
        sc = 1 + k * (x - x0)
        s.text(0, 0, txt, size, fill, font, f'transform="matrix({sc:.4f} {(y - cy) * k:.4f} 0 {sc:.4f} {x} {P(x, y)[1]:.1f})"')

    L, R, G = 940, 1340, 20
    half = (R - L - G) / 2
    panel(1, L, 84, R - L, 118, t["panel"])
    label(L + 24, 138, "Fullstack developer", 38)
    label(L + 24, 174, "Based in Indonesia", 22, t["sub"])
    s.poly([P(L + 200, 202), P(R, 202), P(R, 207), P(L + 200, 207)], ORANGE)
    s.add("</g>")
    for i, (x, a, b) in enumerate([(L, "Frontend", "React, Next.js"), (L + half + G, "Backend", "Bun, Elysia")]):
        panel(2 + i, x, 228, half, 88, t["panel"])
        label(x + 20, 266, a, 28)
        label(x + 20, 296, b, 20, t["sub"])
        s.add("</g>")
    panel(4, L, 336, R - L, 76, BLUE)
    label(L + 24, 384, "TypeScript", 32, "#fff")
    label(L + 238, 382, "Go", 25, "#fff")
    label(L + 304, 382, "Python", 25, "#fff")
    s.poly([P(L + 208, 354), P(L + 210, 354), P(L + 210, 394), P(L + 208, 394)], "#fff", 'opacity=".5"')
    s.add("</g>")
    for i, (x, a, b) in enumerate([(L, "Database", "PostgreSQL"), (L + half + G, "Off duty", "Arknights")]):
        panel(5 + i, x, 432, half, 88, t["panel"] if i == 0 else "#303234")
        label(x + 20, 470, a, 28, None if i == 0 else "#f0f0f0")
        label(x + 20, 500, b, 20, t["sub"] if i == 0 else "#c0c6c9")
        s.add("</g>")
    s.css.append("""
.p{animation:in .7s cubic-bezier(.16,1,.3,1) both}.name{animation:inl .8s cubic-bezier(.16,1,.3,1) both}
.hero{animation:float 7s ease-in-out infinite}.bit{animation:up 10s linear infinite}
@keyframes in{from{transform:translateX(60px);opacity:0}}@keyframes inl{from{transform:translateX(-60px);opacity:0}}
@keyframes float{50%{transform:translateY(-6px)}}
@keyframes up{from{transform:translate(0,60px);opacity:0}30%{opacity:1}to{transform:translate(26px,-150px);opacity:0}}""")
    s.save(OUT / f"banner-{theme}.svg")


def icon_path(name):
    f = HERE / "icons" / f"{name}.svg"
    return f.read_text().split(' d="')[1].split('"')[0] if f.exists() else None


def file(theme):
    """Layar operator dalam tiga zona yang tidak saling tumpang tindih: data, ilustrasi, panel."""
    W, H = 1400, 640
    s = Svg(W, H, theme, "Operator profile: Artdi")
    t, night = s.t, theme == "night"
    c1, c2 = ("#16181a", "#24292c") if night else ("#dde3e6", "#f3f5f6")
    chip, chipt = ("#2f3436", "#eef0f1") if night else ("#ffffff", "#2b2e30")
    s.defs.append(f'<linearGradient id="bg"><stop stop-color="{c1}"/><stop offset=".5" stop-color="{c2}"/><stop offset="1" stop-color="{c1}"/></linearGradient>'
                  '<filter id="ink" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".018 .05" numOctaves="3" seed="4"/><feDisplacementMap in="SourceGraphic" scale="46"/></filter>')
    s.halftone("dot", "#ffffff", 11, 2.4)
    s.halftone("dk", "#000000", 7, 1.5)
    s.fade("fr", 1, 0, 0, 0)
    s.rect(0, 0, W, H, "url(#bg)")
    # zona tengah: 470 sampai 930
    splash = [(486, -40), (950, -40), (926, 680), (450, 680)]
    pts = " ".join(f"{a},{b}" for a, b in splash)
    # gambar dipotong mengikuti tepi sapuan tinta, bukan garis lurus
    s.defs.append(f'<mask id="im" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><polygon points="{pts}" fill="#fff" filter="url(#ink)"/></mask>')
    s.add('<g filter="url(#ink)">')
    s.poly(splash, BLUE)
    s.add("</g>")
    s.rect(420, 0, 540, H, "url(#dot)", 'opacity=".16" mask="url(#im)"')
    s.add(f'<g mask="url(#im)"><g class="hero"><image href="{art("file.webp")}" x="446" y="0" width="490" height="692"/></g></g>')

    # zona kiri: 56 sampai 416
    X, CW = 56, 360
    s.text(X, 78, "Attributes", 24, t["ink"])
    s.add(f'<path class="blink" fill="{t["sub"]}" d="M{X+108} 63l9 6-9 6zM{X+119} 63l9 6-9 6z"/>')
    cells = [("typescript", "TypeScript"), ("react", "React"), ("nextdotjs", "Next.js"),
             ("bun", "Bun"), ("elysia", "Elysia"), ("postgresql", "PostgreSQL")]
    cw = (CW - 16) / 2
    for i, (ic, label) in enumerate(cells):
        cx, cy = X + (i % 2) * (cw + 16), 96 + (i // 2) * 46
        s.rect(cx, cy, cw, 34, chip)
        s.rect(cx, cy, 34, 34, "#141617" if not night else "#0a0b0c")
        d = icon_path(ic)
        if d:
            s.add(f'<path transform="translate({cx+8} {cy+8}) scale(.75)" fill="#fff" d="{d}"/>')
        else:
            s.text(cx + 17, cy + 25, label[0], 21, "#fff", "o", 'text-anchor="middle"')
        s.text(cx + 45, cy + 25, label, 20, chipt)
    s.text(X, 274, "Trust", 20, t["ink"])
    s.text(X + CW, 274, "200%", 20, t["ink"], "o", 'text-anchor="end"')
    s.rect(X, 284, CW, 6, t["line"])
    s.rect(X, 284, CW, 6, "#ff9a4d", 'class="bar"')
    star = "M0-15 4.4-5 15-4.6 6.8 2.6 9.6 13 0 7-9.6 13-6.8 2.6-15-4.6-4.4-5z"
    for i in range(6):
        s.add(f'<path transform="translate({X+10+i*25} 334) scale(.72)" fill="{t["ink"]}" d="{star}"/>')
    s.text(X - 4, 456, "Artdi", 112, t["ink"])
    y, bh = 494, 90
    s.rect(X, y, bh, bh, "#141617", f'stroke="{t["ink"]}" stroke-width="1.5"')
    s.add(f'<path transform="translate({X} {y}) scale(.726)" fill="none" stroke="#fff" stroke-width="7" d="M44 36L20 62L44 88M80 36L104 62L80 88M71 26L53 98"/>')
    s.rect(X + 106, y, 104, bh, "#24282a")
    for gx in range(3):
        for gy in range(2):
            here = (gx, gy) == (0, 0)
            s.rect(X + 129 + gx * 21, y + 13 + gy * 21, 16, 16, "#fff" if here else "none", 'stroke="#fff" stroke-width="2"' + ("" if here else ' opacity=".55"'))
    s.text(X + 158, y + 78, "Range", 18, "#d5dadc", "o", 'text-anchor="middle"')
    s.rect(X + 226, y, CW - 226, 38, "#24282a")
    s.rect(X + 226, y + 52, CW - 226, 38, "#24282a")
    s.text(X + 293, y + 26, "Frontend", 20, "#fff", "o", 'text-anchor="middle"')
    s.text(X + 293, y + 78, "Backend", 20, "#fff", "o", 'text-anchor="middle"')

    # zona kanan: 984 sampai 1344
    R, RW = 984, 360
    s.text(R, 78, "Operator profile", 24, t["ink"])
    emblem(s, R + RW - 56, 44, 56, "#fff" if not night else "#17191b", "#26292b" if not night else "#fff", False)
    s.rect(R, 100, RW, 1.5, t["line"])
    s.text(R, 156, "Apps that feel fast,", 34, t["ink"])
    s.text(R, 202, "look clean, and", 34, t["ink"])
    s.rect(R, 220, width("are fun to use.", 34) + 28, 50, BLUE)
    s.text(R + 14, 257, "are fun to use.", 34, "#fff")

    def panel(yy, h, head):
        s.rect(R, yy, RW, h, "#2b2f31")
        s.rect(R, yy, RW, h, "url(#dk)", 'mask="url(#fr)" opacity=".6"')
        s.text(R + 20, yy + 30, head, 18, "#aeb5b8")
    panel(302, 82, "Scope")
    s.text(R + 20, 366, "Database to the last pixel", 24, "#fff")
    s.rect(R, 384, RW, 3, ORANGE)
    panel(400, 90, "Talent")
    xx = R + 20
    for tag in ("Go", "Python", "Realtime video", "ML"):
        xx += s.tag(xx, 442, tag, 18, "#eef0f1", "#26292b") + 8
    panel(502, 82, "Off duty")
    s.text(R + 20, 566, "Playing Arknights", 24, "#fff")
    s.add(f'<path transform="translate({R+RW-62} 524) scale(.72)" fill="{BLUE}" d="M6 0h11v9h9V0h12v9h9V0h11l3 24h-7l5 30H5l5-30H3z"/>')
    s.css.append(""".hero{animation:float 7s ease-in-out infinite}.blink{animation:bl 1.6s steps(2,jump-none) infinite}.bar{transform-box:fill-box;transform-origin:0 0;animation:g 6s cubic-bezier(.16,1,.3,1) infinite}
@keyframes float{50%{transform:translateY(-5px)}}@keyframes bl{to{opacity:.2}}@keyframes g{from{transform:scaleX(0)}35%,to{transform:none}}""")
    s.save(OUT / f"file-{theme}.svg")


STACK = {
    "Languages": [("TypeScript", "typescript"), ("JavaScript", "javascript"), ("Python", "python"), ("Go", "go"), ("PHP", "php"), ("HTML", "html5"), ("CSS", "css3"), ("Bash", "gnubash")],
    "Frontend": [("Next.js", "nextdotjs"), ("React", "react"), ("Vue", "vuedotjs"), ("Nuxt", "nuxtdotjs"), ("Vite", "vite"), ("Tailwind", "tailwindcss"), ("Three.js", "threedotjs"), ("GSAP", "greensock"), ("Framer Motion", "framer"), ("PixiJS", "pixijs"), ("Zustand", "zustand")],
    "Mobile": [("React Native", "react"), ("Expo", "expo")],
    "Backend": [("Bun", "bun"), ("Node.js", "nodedotjs"), ("Elysia", "elysia"), ("Laravel", "laravel"), ("FastAPI", "fastapi"), ("Hono", "hono"), ("Go WebSocket", "go")],
    "Database": [("PostgreSQL", "postgresql"), ("Supabase", "supabase"), ("SQLite", "sqlite"), ("Drizzle ORM", "drizzle"), ("pgvector", "postgresql"), ("MinIO", "minio")],
    "AI and media": [("PyTorch", "pytorch"), ("OpenCV", "opencv"), ("MediaPipe", "mediapipe"), ("Whisper", "openai"), ("Live2D", "live2d")],
    "Testing": [("Vitest", "vitest"), ("Playwright", "playwright"), ("pytest", "pytest")],
    "Tools": [("Docker", "docker"), ("Git", "git"), ("GitHub Actions", "githubactions"), ("Vercel", "vercel"), ("Linux", "linux"), ("Arch", "archlinux"), ("VS Code", "visualstudiocode"), ("Figma", "figma"), ("Postman", "postman"), ("Obsidian", "obsidian")],
}
FLOORS = [  # kiri: 3 lantai x 3 ruangan
    ("Frontend", "#2db4ee", [("Frameworks", "Next.js React Vue Nuxt"), ("Build and state", "Vite Tailwind Zustand"), ("Motion and 3D", "Three.js GSAP Framer_Motion PixiJS")]),
    ("Backend", "#ffc414", [("Runtimes", "Bun Node.js"), ("API servers", "Elysia Hono Laravel FastAPI"), ("Realtime", "Go_WebSocket")]),
    ("Database", "#b4f04a", [("SQL", "PostgreSQL SQLite"), ("Data layer", "Drizzle_ORM pgvector"), ("Storage", "Supabase MinIO")]),
]
CENTER = [("Web languages", "TypeScript JavaScript HTML CSS"), ("Languages", "Python Go PHP Bash"), ("Mobile", "React_Native Expo"), ("Testing", "Vitest Playwright pytest")]
RIGHT = [("AI and media", "PyTorch OpenCV MediaPipe Whisper Live2D"), ("Workspace", "Git Docker VS_Code Postman"), ("Deploy", "GitHub_Actions Vercel Linux Arch"), ("Design, notes", "Figma Obsidian")]


def base(theme):
    """Denah base: 9 ruangan kerja di kiri, control center dan 4 ruangan di tengah, 4 ruangan di kanan."""
    icons = {n: i for v in STACK.values() for n, i in v}
    placed = [n.replace("_", " ") for g in [r for f in FLOORS for r in f[2]] + CENTER + RIGHT for n in g[1].split()]
    assert sorted(placed) == sorted(icons), set(placed) ^ set(icons)
    W, H = 1400, 740
    s = Svg(W, H, theme, "Tech stack. " + ". ".join(f"{k}: {', '.join(n for n, _ in v)}" for k, v in STACK.items()))
    t, night = s.t, theme == "night"
    wall, ink, card = ("#191c1e", "#3d4448", "#2f3335") if night else ("#eff0f0", "#cdd2d4", "#303234")
    s.defs.append(f'<pattern id="bp" width="236" height="216" patternUnits="userSpaceOnUse"><path d="M0 .5H236M.5 0V216" stroke="{ink}" opacity=".6"/>'
                  f'<path d="M92 98l18 18M110 98L92 116M126 96v22M134 96h14v22h-14" stroke="{ink}" stroke-width="1.5" fill="none" opacity=".7"/></pattern>'
                  '<pattern id="gd" width="14" height="14" patternUnits="userSpaceOnUse"><path d="M0 .5H14M.5 0V14" stroke="#fff" opacity=".05"/></pattern>'
                  '<filter id="gl" x="-20%" y="-30%" width="140%" height="160%"><feGaussianBlur stdDeviation="6"/></filter>')
    s.rect(0, 0, W, H, wall)
    s.rect(0, 0, W, H, "url(#bp)")
    w, h, pw, ph, cor = 165, 94, 177, 108, 76
    x0, top = 35, 46
    row = lambda r: top + (r + 2) * ph          # lantai 0 sejajar baris pertama ruangan kerja
    sh1, xc = x0 + 619, x0 + 671
    dorm = 254
    sh2, xr = xc + dorm + 12 + cor + 12, xc + dorm + 12 + cor + 64

    def room(x, y, rw, name, sub, items, c=None):
        s.rect(x - 4, y - 4, rw + 8, h + 8, "none", f'stroke="{ink}"')
        if c:
            s.rect(x + 6, y + 2, rw - 6, h - 4, c, 'filter="url(#gl)" opacity=".45" class="glow"')
        L = x + (14 if c else 0)
        iw = x + rw - L
        s.add(f'<path fill="{card}" d="M{L} {y+4}h{iw*.4:.0f}l4-4h{iw*.3:.0f}l4 4H{x+rw}V{y+h}H{L}z"/>')
        s.rect(L, y + 4, iw, h - 4, "url(#gd)")
        if c:
            s.rect(L + 1, y + 5, iw - 2, h - 6, "none", f'stroke="{c}" stroke-width="1.4" opacity=".7"')
            s.rect(x, y, 14, h, c)
        s.text(L + 13, y + 32, name, 19, "#fff")
        if sub:
            s.text(L + 13, y + 51, sub, 15, c)
        for i, it in enumerate(items.split()):
            it = it.replace("_", " ")
            ix, iy = L + 13 + i * 34, y + (61 if sub else 55)
            d = icon_path(icons[it]) if icons[it] else None
            if d:
                s.add(f'<path transform="translate({ix} {iy}) scale(.875)" fill="#e4e8ea" d="{d}"/>')
            else:
                s.rect(ix, iy, 21, 21, "none", 'stroke="#e4e8ea" stroke-width="1.6" rx="3"')
                s.text(ix + 10.5, iy + 16.5, it[0], 16, "#e4e8ea", "o", 'text-anchor="middle"')

    def corridor(x, y):
        yy = y + 20
        s.add(f'<path fill="#070909" d="M{x} {yy}h22l4 6h{cor-52}l4-6h22v54h-22l-4-6h-{cor-52}l-4 6h-22z"/>')
        cx, cy = x + cor / 2, yy + 27
        s.add(f'<g stroke="#4bb596" stroke-width="2.6" fill="none" stroke-linecap="round"><circle cx="{cx+3}" cy="{cy-12}" r="1.6" fill="#4bb596"/><path d="M{cx+1} {cy-6}l-3 8 5 4-2 7M{cx-2} {cy+2}l-3 5-5 1M{cx+1} {cy-5}l5 4 4-2M{cx} {cy-5}l-5 1-2 4"/></g>'
              f'<path class="blink" fill="#4bb596" d="M{x+18} {cy-4}l-6 4 6 4zM{x+11} {cy-4}l-6 4 6 4zM{x+cor-18} {cy-4}l6 4-6 4zM{x+cor-11} {cy-4}l6 4-6 4z"/>')

    def shaft(x, r0, r1, delay):
        for r in range(r0, r1):
            y = row(r)
            s.rect(x, y - 4, 40, h + 8, wall, f'stroke="{ink}"')
            s.add(f'<path stroke="{t["ink"]}" stroke-width="1.8" opacity=".55" d="M{x+20} {y+20}v54M{x+10} {y+47}h20"/>')
        s.rect(x + 11, row(r0) + 22, 18, 50, BLUE, f'class="lift" style="animation-delay:-{delay}s"')

    shaft(sh1, -2, 4, 0)
    shaft(sh2, -2, 4, 7)
    for r, (cat, c, rooms) in enumerate(FLOORS):
        shift = 0 if r == 1 else 88
        for i, (name, items) in enumerate(rooms):
            room(x0 + shift + i * pw, row(r), w, name, cat, items, c)
        if r == 1:
            corridor(x0 + 3 * pw, row(r))
    for r, (name, items) in enumerate(CENTER):
        left = r % 2
        room(xc + (cor + 12 if left else 0), row(r), dorm, name, None, items)
        corridor(xc if left else xc + dorm + 12, row(r))
    room(xr, row(-1), 253, *(RIGHT[0][0], None, RIGHT[0][1]))
    for r, (name, items) in enumerate(RIGHT[1:]):
        corridor(xr, row(r))
        room(xr + cor + 12, row(r), w, name, None, items)

    # control center
    cw, ch, y = dorm + 12 + cor, 2 * ph - 14, row(-2)
    cx, cy = xc + cw / 2, y + ch / 2
    s.rect(xc - 4, y - 4, cw + 8, ch + 8, "none", f'stroke="{ink}"')
    s.add(f'<path fill="{card}" d="M{xc} {y+4}h{cw*.38:.0f}l4-4h{cw*.2:.0f}l4 4H{xc+cw}V{y+ch}H{xc}z"/>')
    s.rect(xc, y + 4, cw, ch - 4, "url(#gd)")
    s.add(f'<path fill="none" stroke="#fff" stroke-width="2" d="M{cx-78} {cy-58}l-20 30v56l20 30M{cx+78} {cy-58}l20 30v56l-20 30"/>')
    s.text(cx, cy - 26, "Tech stack", 26, "#fff", "o", 'text-anchor="middle"')
    s.defs.append('<pattern id="st" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><rect width="4" height="7" fill="#f0a35c"/></pattern>')
    s.rect(cx - 62, cy - 6, 40, 42, "url(#st)")
    s.text(cx - 12, cy + 36, str(len(placed)), 58, "none", "m", 'stroke="#f0a35c" stroke-width="2.2"')
    s.text(cx, cy + 62, "tools in use", 16, "#c9ced0", "m", 'text-anchor="middle"')

    # tombol kiri atas
    s.rect(x0, 42, 178, 50, "#3a3e40")
    s.text(x0 + 18, 75, "Overview", 22, "#fff")
    s.add(f'<g transform="translate({x0+122} 50) scale(.86)"><path fill="#fff" d="M16 2h12v12H16zM0 24h11v11H0zM16.500 24h11v11h-11zM33 24h11v11H33z"/><path stroke="#fff" stroke-width="2" fill="none" d="M22 14v11M5.500 25v-6h33v6"/></g>')
    s.rect(x0, 104, 232, 50, "#7e8588" if not night else "#454c4f")
    s.text(x0 + 18, 137, "Building mode", 20, "#fff")
    s.rect(x0 + 150, 116, 68, 26, "#2c2f31", 'rx="13"')
    s.text(x0 + 162, 135, "ON", 16, "#fff")
    s.add(f'<circle cx="{x0+205}" cy="129" r="14" fill="{BLUE}" stroke="#fff" stroke-width="2.5"/>')
    s.css.append(f""".glow{{animation:gl 3.6s ease-in-out infinite}}.blink{{animation:bl 1.8s ease-in-out infinite}}.lift{{animation:l 16s cubic-bezier(.65,0,.35,1) infinite}}
@keyframes gl{{50%{{opacity:.15}}}}@keyframes bl{{50%{{opacity:.3}}}}
@keyframes l{{0%,10%{{transform:none}}24%,38%{{transform:translateY({ph*2}px)}}54%,68%{{transform:translateY({ph*5}px)}}82%,90%{{transform:translateY({ph*3}px)}}}}""")
    s.save(OUT / f"base-{theme}.svg")


def city(theme, data, out):
    u = data["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["contributionCount"], d["date"]) for d in w["contributionDays"]] for w in cal["weeks"]]
    days = [d for w in weeks for d in w]
    best = run = 0
    for c, _ in days:
        run = run + 1 if c else 0
        best = max(best, run)
    peak = max(days)
    langs = Counter()
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] += e["size"]
    total = sum(langs.values()) or 1

    s = Svg(1200, 660, theme, f"{cal['totalContributions']} contributions in the last year")
    t, night = s.t, theme == "night"
    s.defs.append(f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{t["bg2"]}"/><stop offset="1" stop-color="{t["bg"]}"/></linearGradient>')
    s.rect(0, 0, 1200, 660, "url(#bg)")
    hw, hh, ox, oy = 17.3, 7.4, 160, 128

    def iso(a, b, z=0):
        return ox + (a - b) * hw, oy + (a + b) * hh - z
    n = len(weeks)
    s.poly([iso(-.6, -.6), iso(n + .6, -.6), iso(n + .6, 7.6), iso(-.6, 7.6)], t["ghost"], 'opacity=".6"')
    top = max(peak[0], 1)
    for i, w in enumerate(weeks):
        s.add(f'<g class="w" style="animation-delay:{i * .018:.2f}s">')
        off = 7 - len(w) if i == 0 else 0
        for j, (c, date) in enumerate(w):
            j += off
            z = 2 if not c else 8 + 112 * (c / top) ** .6
            g = .1
            a, b, cc, d = (i + g, j + g), (i + 1 - g, j + g), (i + 1 - g, j + 1 - g), (i + g, j + 1 - g)
            if (c, date) == peak and c:
                col = (ORANGE, "#c8470d", "#9c360a")
            elif c / top > .3:
                col = ("#2fb9e6", BLUE, "#08779c")
            else:
                col = (t["top"], t["left"], t["right"])
            s.poly([iso(*d, z), iso(*cc, z), iso(*cc), iso(*d)], col[1])
            s.poly([iso(*cc, z), iso(*b, z), iso(*b), iso(*cc)], col[2])
            s.poly([iso(*a, z), iso(*b, z), iso(*cc, z), iso(*d, z)], col[0])
        s.add("</g>")
    # kiri bawah: angka
    num = f"{cal['totalContributions']:,}"
    s.text(42, 536, num, 96)
    s.text(44, 572, "contributions in the last year", 23, t["sub"])
    x = 44
    for v, l in ((sum(1 for c, _ in days if c), "active days"), (best, "day best streak"), (u["repositories"]["totalCount"], "public repos")):
        v = str(v)
        s.text(x, 622, v, 30, BLUE if not night else "#2fb9e6")
        x += width(v, 30) + 8
        s.text(x, 622, l, 20, t["sub"])
        x += width(l, 20) + 28
    # kanan atas: bahasa
    x, y = 740, 52
    s.text(x, y, "Most used languages", 27)
    pal = [BLUE, ORANGE, t["ink"], t["sub"], t["line"]]
    bx, tops = x, langs.most_common(4)
    for (name, v), c in zip(tops, pal):
        w = 420 * v / total
        s.rect(bx, y + 16, max(w - 3, 2), 16, c)
        bx += w
    for i, ((name, v), c) in enumerate(zip(tops, pal)):
        yy = y + 66 + (i // 2) * 34
        xx = x + (i % 2) * 220
        s.rect(xx, yy - 15, 14, 14, c)
        s.text(xx + 24, yy, name, 23)
        s.text(xx + 30 + width(name, 23), yy, f"{100 * v / total:.1f}%", 21, t["sub"])
    pd = dt.date.fromisoformat(peak[1])
    s.rect(900, 610, 14, 14, ORANGE)
    s.text(924, 625, f"Busiest day: {peak[0]} on {pd:%b} {pd.day}", 23)
    s.css.append(".w{animation:rise .7s cubic-bezier(.16,1,.3,1) both}@keyframes rise{from{transform:translateY(26px);opacity:0}}")
    s.save(Path(out) / f"city-{theme}.svg")


def link(name, label, handle):
    # satu versi saja: GitHub merusak tautan kalau <picture> ada di dalam <a>
    s = Svg(290, 84, "night", f"{label}: {handle}")
    t = s.t
    d = (HERE / "icons" / f"{name}.svg").read_text().split(' d="')[1].split('"')[0]
    s.poly([(18, 2), (288, 2), (272, 82), (2, 82)], t["panel"], f'stroke="{t["line"]}" stroke-width="1.5"')
    s.poly([(18, 2), (90, 2), (74, 82), (2, 82)], BLUE)
    s.add(f'<path transform="translate(29 25) scale(1.42)" fill="#fff" d="{d}"/>')
    s.text(102, 40, label, 27)
    s.text(98, 66, handle, 18, t["sub"])
    s.save(OUT / f"link-{name}.svg")


LINKS = [("instagram", "Instagram", "artdi1804"), ("tiktok", "TikTok", "artdi12345"), ("x", "X", "Artdi279223"),
         ("facebook", "Facebook", "Samam Deyta"), ("gmail", "Email", "Send a message")]

if __name__ == "__main__":
    for th in THEMES:
        if sys.argv[1:2] == ["city"]:
            city(th, json.loads(Path(sys.argv[2]).read_text()), sys.argv[3])
        else:
            banner(th), file(th), base(th)
    if len(sys.argv) == 1:
        for l in LINKS:
            link(*l)
