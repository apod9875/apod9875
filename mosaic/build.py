"""Draws the panels on this profile. Standard library only.

  python3 mosaic/build.py render   redraw every panel
  python3 mosaic/build.py claims   place stars for open "star: colour" issues, then redraw
  python3 mosaic/build.py reply    answer and close the issues handled by the last claims run

languages.json is a snapshot, because the daily job cannot see private repositories.
Logos come from Simple Icons (CC0). Lettering is outlined from Unbounded, JetBrains Mono and Reem Kufi (OFL).
"""
import json, math, os, pathlib, random, re, subprocess, sys, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
ART = ROOT / "assets"
OWNER = "apod9875"
read = lambda f: json.loads((HERE / f).read_text())
F = read("glyphs.json")

BG, CARD, EDGE, TXT, MUT = "#05060b", "#0b0e17", "#20283a", "#eef3ff", "#8f9bb8"
CYAN, VIOLET, PINK, GREEN, AMBER = "#22e0ff", "#9b6bff", "#ff4fa3", "#3df5a0", "#ffc247"
COLOURS = {"cyan": CYAN, "violet": VIOLET, "pink": PINK, "green": GREEN, "amber": AMBER}
DASH = 'stroke-dasharray="4 6" class="d"'
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9_-]{0,38})")
CLAIM = re.compile(r"\s*star\s*:\s*([a-z]{1,12})\s*", re.I)


# ---------- drawing helpers ----------
def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")

def width(s, size, w="m"):
    f = F["sets"][w]
    return (sum(f["g"][c][0] for c in s) + sum(f["k"].get(s[i:i + 2], 0) for i in range(len(s) - 1))) * size / f["upm"]

def text(s, x, y, size, fill, w="m", anchor="start", extra=""):
    f, k, cx, out = F["sets"][w], size / F["sets"][w]["upm"], 0, []
    x -= {"start": 0, "middle": .5, "end": 1}[anchor] * width(s, size, w)
    for i, c in enumerate(s):
        adv, d = f["g"][c]
        if d:
            out.append(f'<path transform="translate({cx} 0)" d="{d}"/>')
        cx += adv + f["k"].get(s[i:i + 2], 0)
    return f'<g transform="translate({n(x)} {n(y)}) scale({k:.4f} {-k:.4f})" fill="{fill}" {extra}>{"".join(out)}</g>'

def poly(pts, fill, extra=""):
    return f'<path d="M{"L".join(f"{n(x)} {n(y)}" for x, y in pts)}Z" fill="{fill}" {extra}/>'

def mix(a, b, t):
    p = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(p(a), p(b)))

def ramp(t):
    stops = [PINK, VIOLET, CYAN]
    t = max(0, min(.9999, t)) * 2
    return mix(stops[int(t)], stops[int(t) + 1], t % 1)

def svg(w, h, label, css, defs, body, bg=BG):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
            f'<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<defs><clipPath id="c"><rect width="{w}" height="{h}" rx="16"/></clipPath>{defs}</defs>'
            f'<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{bg}"/>{body}</g>'
            f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="15.25" fill="none" stroke="{EDGE}" stroke-width="1.5"/></svg>')

def halo(i, colour, a=.55):
    return f'<radialGradient id="{i}"><stop offset="0" stop-color="{colour}" stop-opacity="{a}"/><stop offset="1" stop-color="{colour}" stop-opacity="0"/></radialGradient>'


# ---------- panels ----------
PHRASES = ["Software & AI Engineer", "Go and Rust backends", "TypeScript and React apps", "LLM features that ship"]

def typing(x, y, size):
    """Types each phrase in turn. The first one is complete on the first frame."""
    slot, on, off, cyc = 4.6, .055, .022, 4.6 * len(PHRASES)
    adv, css, out, cur = size * F["sets"]["m"]["g"]["a"][0] / F["sets"]["m"]["upm"], [], [], []
    pc = lambda t: f"{t / cyc * 100:.2f}%"
    for i, s in enumerate(PHRASES):
        L, t0 = len(s), i * slot
        for j, ch in enumerate(s):
            a, b = t0 + .25 + j * on, t0 + slot - .1 - j * off
            cur.append((a, j + 1)); cur.append((b, j))
            if ch == " ":
                continue
            css.append(f"@keyframes k{i}_{j}{{0%{{opacity:0}}{pc(a)}{{opacity:1}}{pc(b)}{{opacity:0}}100%{{opacity:0}}}}")
            out.append(text(ch, x + j * adv, y, size, CYAN, "m", extra=f'opacity="{1 if i == 0 else 0}" style="animation-name:k{i}_{j}" class="t"'))
    start = -(.25 + len(PHRASES[0]) * on + .3)
    css.append(f".t,.u{{animation:{cyc}s step-end {start:.2f}s infinite}}.u{{animation-name:u}}@keyframes u{{0%{{transform:none}}"
               + "".join(f"{pc(t)}{{transform:translateX({n(p * adv)}px)}}" for t, p in sorted(cur)) + "}"
               + ".v{animation:v 1s step-end infinite}@keyframes v{50%{opacity:0}}")
    out.append(f'<g class="u" transform="translate({n(len(PHRASES[0]) * adv)} 0)"><rect class="v" x="{n(x + 3)}" y="{n(y - size * .8)}" width="{n(size * .5)}" height="{n(size)}" fill="{PINK}"/></g>')
    return "".join(css), "".join(out)

def hero():
    W, H, rnd = 880, 420, random.Random(7)
    layers = [[(430 + l * 92, 210 + (i - (c - 1) / 2) * 356 / max(c - 1, 1) * (.72 + .07 * l)) for i in range(c)] for l, c in enumerate((4, 6, 7, 6, 4))]
    lines, pulses, nodes = [], [], []
    for l in range(4):
        for a in layers[l]:
            for b in layers[l + 1]:
                if abs(a[1] - b[1]) > 170:
                    continue
                d = f"M{n(a[0])} {n(a[1])}L{n(b[0])} {n(b[1])}"
                lines.append(d)
                if rnd.random() < .24:
                    pulses.append(f'<path class="p" pathLength="100" style="animation-delay:{-rnd.random() * 4:.2f}s;animation-duration:{2.6 + rnd.random() * 2:.2f}s" d="{d}" stroke="{rnd.choice([CYAN, CYAN, VIOLET, PINK])}"/>')
    for l, layer in enumerate(layers):
        col = [VIOLET, "#6f74ff", "#4aa3ff", CYAN, GREEN][l]
        for x, y in layer:
            nodes.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="13" fill="url(#h{l})"/><circle cx="{n(x)}" cy="{n(y)}" r="4.2" fill="{col}"/>')
    defs = ("".join(halo(f"h{i}", c, .6) for i, c in enumerate([VIOLET, "#6f74ff", "#4aa3ff", CYAN, GREEN])) + halo("ha", VIOLET, .42) + halo("hb", CYAN, .26) + halo("hc", PINK, .2)
            + f'<linearGradient id="fade" x1="0" x2="1"><stop offset=".44" stop-color="{BG}" stop-opacity=".94"/><stop offset=".72" stop-color="{BG}" stop-opacity=".34"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></linearGradient>'
            + f'<linearGradient id="nm" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#fff"/><stop offset=".45" stop-color="#cfe9ff"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>'
            + '<filter id="gl" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="11"/></filter>'
            + f'<mask id="m">{text("Abdelrahman", 40, 176, 70, "#fff", "d")}{text("Mabed", 40, 258, 70, "#fff", "d")}</mask>')
    ar = F["fixed"]["ar_name"]; k = 36 / ar["upm"]
    arabic = f'<g transform="translate(43 88) scale({k:.4f} {-k:.4f})" fill="{VIOLET}">' + "".join(f'<path transform="translate({a} {b})" d="{d}"/>' for a, b, d in ar["p"]) + "</g>"
    css, typed = typing(42, 330, 29)
    css += ".p{fill:none;stroke-width:2.8;stroke-linecap:round;stroke-dasharray:9 91;animation:p 3s linear infinite}@keyframes p{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}"
    body = (f''
            f'<path d="{"".join(lines)}" stroke="#7f9cff" stroke-opacity=".42" fill="none"/>{"".join(pulses)}{"".join(nodes)}<rect width="{W}" height="{H}" fill="url(#fade)"/><circle cx="150" cy="60" r="330" fill="url(#ha)"/><circle cx="760" cy="380" r="330" fill="url(#hb)"/><circle cx="430" cy="440" r="240" fill="url(#hc)"/>'
            f'<g filter="url(#gl)" opacity=".6">{text("Abdelrahman", 40, 176, 70, VIOLET, "d")}{text("Mabed", 40, 258, 70, CYAN, "d")}</g>'
            f'<rect width="{W}" height="{H}" fill="url(#nm)" mask="url(#m)"/>{arabic}{typed}')
    return svg(W, H, "Abdelrahman Mabed, Software and AI Engineer. A neural network glows behind the name.", css, defs, body)

def streaks(days):
    c = [d["contributionCount"] for d in days]; best = run = cur = 0
    for v in c:
        run = run + 1 if v else 0; best = max(best, run)
    for v in reversed(c if c[-1] else c[:-1]):       # today may simply not have started yet
        if not v:
            break
        cur += 1
    return cur, best, max(c), sum(v > 0 for v in c)

def stats(cal):
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    cur, best, top, active = streaks(days)
    W, H, body = 880, 372, []
    cards = [(f'{cal["totalContributions"]:,}', "contributions", CYAN), (str(best), "day best streak", VIOLET), (str(cur), "day streak now", PINK), (str(top), "in one day", GREEN)]
    cw = (W - 40 - 3 * 14) / 4
    for i, (big, small, col) in enumerate(cards):
        x = 20 + i * (cw + 14)
        size = min(46, 46 * (cw - 36) / width(big, 46, "d"))
        body.append(f'<rect x="{n(x)}" y="20" width="{n(cw)}" height="142" rx="12" fill="{CARD}" stroke="{EDGE}"/><circle cx="{n(x + 46)}" cy="66" r="78" fill="url(#s{i})"/>'
                    + text(big, x + 18, 92, size, col, "d") + text(small, x + 18, 134, 17.5, TXT))
    langs, x, bw = read("languages.json"), 38, W - 76
    cols = ["#4c9dff", CYAN, AMBER, VIOLET, PINK, "#5c6784"]
    bar, leg = [], []
    for i, (name, pct) in enumerate(langs):
        w = bw * pct / 100
        bar.append(f'<rect x="{n(x)}" y="236" width="{n(max(w - 3, 2))}" height="20" fill="{cols[i]}"/>'); x += w
        lx, ly = 38 + (i % 3) * 272, 298 + (i // 3) * 36
        leg.append(f'<rect x="{lx}" y="{ly - 13}" width="14" height="14" rx="3" fill="{cols[i]}"/>' + text(name, lx + 24, ly, 18.5, TXT) + text(f"{pct:g}%", lx + 24 + width(name + " ", 18.5), ly, 18.5, MUT))
    body.append(f'<rect x="20" y="176" width="{W - 40}" height="176" rx="12" fill="{CARD}" stroke="{EDGE}"/>' + text("Languages I write most", 38, 215, 20, TXT)
                + f'<clipPath id="b"><rect x="38" y="236" width="{bw}" height="20" rx="10"/></clipPath><g clip-path="url(#b)">{"".join(bar)}<rect class="g" x="-160" y="236" width="150" height="20" fill="url(#sh)"/></g>' + "".join(leg))
    defs = "".join(halo(f"s{i}", c[2], .22) for i, c in enumerate(cards)) + '<linearGradient id="sh"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".65"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    css = ".g{animation:g 5s ease-in-out infinite}@keyframes g{0%{transform:none}55%,100%{transform:translateX(1060px)}}"
    label = f'{cards[0][0]} contributions in the last year, best streak {best} days, current streak {cur} days, {top} contributions on the busiest day. Languages: ' + ", ".join(f"{a} {b:g}%" for a, b in langs)
    return svg(W, H, label, css, defs, "".join(body))

def city(cal):
    """The contribution year as a night skyline: weeks run left to right, weekdays run into the distance."""
    W, H, weeks = 880, 360, cal["weeks"][-36:]
    top = max(d["contributionCount"] for w in weeks for d in w["contributionDays"]) or 1
    sx, dx, dy, bw, x0, y0 = 21, 11, 11.5, 14.5, 26, 322
    out = []
    for wd in range(6, -1, -1):
        for i, w in enumerate(weeks):
            for d in (q for q in w["contributionDays"] if q["weekday"] == wd):
                v = d["contributionCount"]; x, y = x0 + i * sx + wd * dx, y0 - wd * dy
                ox, oy = dx * .62, dy * .62
                if not v:
                    out.append(poly([(x, y), (x + bw, y), (x + bw + ox, y - oy), (x + ox, y - oy)], "#121829")); continue
                t = (v / top) ** .36; h = 6 + t * 206; col = ramp(t * 1.35)
                out.append(poly([(x + bw, y), (x + bw + ox, y - oy), (x + bw + ox, y - oy - h), (x + bw, y - h)], mix(BG, col, .3))
                           + f'<rect x="{n(x)}" y="{n(y - h)}" width="{bw}" height="{n(h)}" fill="url(#t{min(9, int(t * 10))})"/>'
                           + poly([(x, y - h), (x + bw, y - h), (x + bw + ox, y - h - oy), (x + ox, y - h - oy)], mix(col, "#ffffff", .45)))
    beams = "".join(f'<path class="q" style="animation-delay:{i * .16:.2f}s" d="M{n(x0 + i * sx)} {y0 + 6}l{bw} 0l{n(7 * dx)} {n(-7 * dy)}l{-bw} 0Z" fill="{CYAN}" opacity="0"/>' for i in range(len(weeks)))
    defs = halo("g1", VIOLET, .4) + halo("g2", CYAN, .3) + "".join(
        f'<linearGradient id="t{i}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="{ramp((i + .5) / 10 * 1.35)}"/><stop offset="1" stop-color="{mix(BG, VIOLET, .28)}"/></linearGradient>' for i in range(10))
    css = ".q{animation:q 7s linear infinite}@keyframes q{0%{opacity:0}3%{opacity:.6}12%,100%{opacity:0}}"
    body = f'<ellipse cx="640" cy="250" rx="400" ry="210" fill="url(#g1)"/><ellipse cx="330" cy="330" rx="420" ry="130" fill="url(#g2)"/>{beams}{"".join(out)}'
    return svg(W, H, 'A glowing city skyline built from my last 36 weeks of contributions. Each building is one day, and taller means busier.', css, defs, body)

def tech():
    icons = read("icons.json"); cols, g = 6, 14
    cw, ch = (880 - 40 - (cols - 1) * g) / cols, 116
    out, defs = [], []
    for i, (name, col, d) in enumerate(icons):
        x, y = 20 + (i % cols) * (cw + g), 20 + (i // cols) * (ch + g)
        defs.append(halo(f"i{i}", col, .36))
        size = min(17, 17 * (cw - 12) / width(name, 17))
        out.append(f'<rect x="{n(x)}" y="{n(y)}" width="{n(cw)}" height="{ch}" rx="12" fill="{CARD}" stroke="{EDGE}"/><circle cx="{n(x + cw / 2)}" cy="{n(y + 46)}" r="54" fill="url(#i{i})"/>'
                   f'<rect class="o" style="animation-delay:{(i % cols + i // cols) * .3:.1f}s" x="{n(x)}" y="{n(y)}" width="{n(cw)}" height="{ch}" rx="12" fill="none" stroke="{col}" stroke-width="2" opacity="0"/>'
                   f'<path transform="translate({n(x + cw / 2 - 22)} {n(y + 21)}) scale(1.84)" d="{d}" fill="{col}"/>' + text(name, x + cw / 2, y + 98, size, TXT, "m", "middle"))
    rows = math.ceil(len(icons) / cols)
    css = ".o{animation:o 6s ease-in-out infinite}@keyframes o{0%{opacity:0}8%{opacity:1}26%,100%{opacity:0}}"
    return svg(880, 40 + rows * ch + (rows - 1) * g, "Technologies: " + ", ".join(i[0] for i in icons), css, "".join(defs), "".join(out))

def sky(count):
    """Star positions, nearest the centre first. Rows are added when the sky fills up; existing stars keep their order."""
    def cells(lo, hi):
        out = []
        for r in range(lo, hi + 1):
            for c in range(-5, 6 if r % 2 == 0 else 5):
                q = random.Random(r * 1000 + c)
                x, y = 440 + (c + (r % 2) / 2) * 76 + q.uniform(-11, 11), r * 61 + q.uniform(-4, 4)
                out.append((math.hypot(x - 440, y * 1.5) + q.uniform(-45, 45), x, y))
        return [(x, y) for _, x, y in sorted(out)]
    pts, half = cells(-2, 2), 2
    while len(pts) < count + 8:
        half += 1; pts += cells(half, half) + cells(-half, -half)
    return [(x, y + half * 61 + 48) for x, y in pts], half * 122 + 96

def wall(stars):
    (cells, H), W, rnd, R = sky(len(stars)), 880, random.Random(3), 24
    dust = "".join(f'<circle cx="{n(rnd.random() * W)}" cy="{n(rnd.random() * H)}" r="{rnd.choice([.7, .9, 1.3])}" opacity="{rnd.choice([.25, .4, .7])}"/>' for _ in range(170))
    pts = cells[:len(stars) + 1]
    links = []
    for i in range(1, len(pts)):
        for j in sorted(range(i), key=lambda j: math.dist(pts[i], pts[j]))[:2 if i > 3 else 1]:
            links.append((i, j))
    lines = "".join(f'<path d="M{n(pts[i][0])} {n(pts[i][1])}L{n(pts[j][0])} {n(pts[j][1])}" stroke="{COLOURS[stars[j]["colour"]]}" stroke-opacity="{.55 if i < len(stars) else .8}" stroke-width="1.6" {DASH if i == len(stars) else ""}/>' for i, j in links)
    out = []
    for i, s in enumerate(stars):
        (x, y), col = pts[i], COLOURS[s["colour"]]
        tag = re.sub(r"[^A-Za-z0-9]", "", s["login"])[:2].upper()
        out.append(f'<circle class="z" style="animation-delay:{-(i * 1.7 % 4):.1f}s" cx="{n(x)}" cy="{n(y)}" r="{R * 2}" fill="url(#{s["colour"]})"/><circle cx="{n(x)}" cy="{n(y)}" r="{R}" fill="{BG}" stroke="{col}" stroke-width="2.5"/>' + text(tag, x, y + R * .27, R * .74, col, "d", "middle"))
    x, y = pts[-1]
    out.append(f'<circle class="y" cx="{n(x)}" cy="{n(y)}" r="{R + 6}" fill="none" stroke="#fff" stroke-width="2"/><circle cx="{n(x)}" cy="{n(y)}" r="{R + 1}" fill="#fff"/>' + text("YOU", x, y + R * .22, R * .6, BG, "d", "middle"))
    css = ".z{animation:z 4s ease-in-out infinite}@keyframes z{50%{opacity:.5}}.y{transform-box:fill-box;transform-origin:center;animation:y 2s ease-out infinite}@keyframes y{to{transform:scale(1.7);opacity:0}}.d{animation:d 1.2s linear infinite}@keyframes d{to{stroke-dashoffset:-10}}"
    defs = "".join(halo(k, v, .6) for k, v in COLOURS.items()) + halo("w1", VIOLET, .28) + halo("w2", CYAN, .2)
    return svg(W, H, f"A constellation of visitors. {len(stars)} placed so far. The star marked YOU is next.", css, defs,
               f'<ellipse cx="250" cy="90" rx="420" ry="240" fill="url(#w1)"/><ellipse cx="700" cy="290" rx="380" ry="220" fill="url(#w2)"/><g fill="#cfdcff">{dust}</g>{lines}{"".join(out)}')

def swatch(name):
    c = COLOURS[name]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 156 60" role="img" aria-label="{name}"><rect x="1.5" y="1.5" width="153" height="57" rx="12" fill="{CARD}" stroke="{c}" stroke-width="2.5"/>'
            f'<circle cx="30" cy="30" r="9" fill="{c}"/>{text(name, 52, 37, 21, TXT)}</svg>')

def button():
    css = ".g{animation:g 4.5s ease-in-out infinite}@keyframes g{0%{transform:none}50%,100%{transform:translateX(620px)}}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 330 76" role="img" aria-label="Write to me"><style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<defs><linearGradient id="a"><stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="#8f7bff"/></linearGradient><linearGradient id="s"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".7"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><clipPath id="c"><rect width="330" height="76" rx="16"/></clipPath></defs>'
            f'<g clip-path="url(#c)"><rect width="330" height="76" fill="url(#a)"/><path class="g" d="M-150 0h70l-30 76h-70z" fill="url(#s)"/></g>{text("Write to me", 165, 48, 28, BG, "d", "middle")}</svg>')


# ---------- data ----------
def calendar():
    q = "query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{weekday contributionCount}}}}}}"
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"l": OWNER}}).encode(),
                                 {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-engine"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]

def place(stars, login, title):
    """Return the reply for one request. Everything here comes from strangers, so only whitelisted values pass."""
    m = CLAIM.fullmatch(title or "")
    colour = m.group(1).lower() if m else None
    if not LOGIN.fullmatch(login or ""):
        return None
    if colour not in COLOURS:
        return "I couldn't read that colour. Please choose one of these: " + ", ".join(COLOURS) + "."
    mine = next((s for s in stars if s["login"].lower() == login.lower()), None)
    if mine:
        mine["colour"] = colour
        return f"Your star is now {colour}."
    stars.append({"login": login, "colour": colour})
    return (f"Your {colour} star is in the sky, @{login}. You are number {len(stars)}. "
            f"It can take a few minutes to show at https://github.com/{OWNER}.\n\nWant to build something together? "
            f"Tell me about it: https://github.com/{OWNER}/{OWNER}/discussions/new?category=general")

def draw(stars, cal=None):
    ART.mkdir(exist_ok=True)
    panels = {"hero": hero(), "wall": wall(stars), "tech": tech(), "write": button(), **{f"star-{c}": swatch(c) for c in COLOURS}}
    if cal:
        panels.update(stats=stats(cal), city=city(cal))
    for k, v in panels.items():
        (ART / f"{k}.svg").write_text(v)
    f = ROOT / "README.md"
    if f.exists():
        names = " · ".join(f"[{s['login']}](https://github.com/{s['login']})" for s in reversed(stars[-12:]))
        f.write_text(re.sub(r"(<!-- newest -->).*?(<!-- /newest -->)", lambda m: f"{m[1]}{names}{m[2]}", f.read_text(), flags=re.S))

def gh(*a):
    return subprocess.run(["gh", *a], check=True, capture_output=True, text=True).stdout

def main():
    if sys.argv[1:] == ["reply"]:
        for number, body in json.loads(pathlib.Path(os.environ["REPLIES"]).read_text()):
            gh("issue", "close", str(int(number)), "-R", f"{OWNER}/{OWNER}", "--comment", body)
        return
    stars = read("wall.json") if (HERE / "wall.json").exists() else []
    if sys.argv[1:] == ["claims"]:
        repo, replies = f"{OWNER}/{OWNER}", []
        for i in sorted(json.loads(gh("issue", "list", "-R", repo, "--state", "open", "--limit", "200", "--json", "number,title,author")), key=lambda i: i["number"]):
            if re.match(r"\s*star\s*:", i["title"], re.I):
                reply = place(stars, i["author"]["login"], i["title"])
                if reply:
                    replies.append([i["number"], reply])
        (HERE / "wall.json").write_text(json.dumps(stars, indent=1) + "\n")
        pathlib.Path(os.environ["REPLIES"]).write_text(json.dumps(replies))
    draw(stars, calendar() if os.environ.get("GITHUB_TOKEN") else None)

if __name__ == "__main__":
    main()
