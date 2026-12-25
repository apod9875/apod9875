"""Draws the tilework on this profile. Standard library only.

  python3 mosaic/build.py render   redraw every panel
  python3 mosaic/build.py claims   place stars for open "star: colour" issues, then redraw
  python3 mosaic/build.py reply    answer and close the issues handled by the last claims run
"""
import json, math, os, pathlib, re, subprocess, sys, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
ART = ROOT / "assets"
OWNER = "apod9875"
F = json.loads((HERE / "glyphs.json").read_text())

GROUND, DEEP, DIM, LINE = "#0e2b6b", "#0a2153", "#173a84", "#3563b8"
PEARL, SAFFRON, TURQ, CORAL, SKY = "#fbf1dc", "#f2b33d", "#2fb8ac", "#e0694a", "#6aa6f0"
COLOURS = {"saffron": SAFFRON, "turquoise": TURQ, "coral": CORAL, "pearl": PEARL, "sky": SKY}
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9_-]{0,38})")
CLAIM = re.compile(r"\s*star\s*:\s*([a-z]{1,12})\s*", re.I)
EASE = "cubic-bezier(.16,1,.3,1)"


# ---------- drawing helpers ----------
def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")

def pol(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)

def path(pts):
    return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in pts) + "Z"

def star(cx, cy, r, inner=.7654, points=8, rot=0):
    s = 180 / points
    return path([pol(cx, cy, r if i % 2 == 0 else r * inner, rot + i * s) for i in range(points * 2)])

def cross(cx, cy, p):
    """The pointed cross left between four touching eight-point stars."""
    pts, r = [], p / 2
    for sx, sy, a0 in ((-1, -1, 0), (1, -1, 90), (1, 1, 180), (-1, 1, 270)):
        for i in range(4):
            pts.append(pol(cx + sx * r, cy + sy * r, r if i % 2 == 0 else r * .7654, a0 + 90 - i * 22.5))
    return path(pts)

def width(s, size, w="b"):
    f = F["sets"][w]
    return (sum(f["g"][c][0] for c in s) + sum(f["k"].get(s[i:i + 2], 0) for i in range(len(s) - 1))) * size / f["upm"]

def text(s, x, y, size, fill, w="b", anchor="start"):
    f, k, cx, out = F["sets"][w], size / F["sets"][w]["upm"], 0, []
    x -= {"start": 0, "middle": .5, "end": 1}[anchor] * width(s, size, w)
    for i, c in enumerate(s):
        adv, d = f["g"][c]
        if d:
            out.append(f'<path transform="translate({cx} 0)" d="{d}"/>')
        cx += adv + f["k"].get(s[i:i + 2], 0)
    return f'<g transform="translate({n(x)} {n(y)}) scale({k:.4f} {-k:.4f})" fill="{fill}">{"".join(out)}</g>'

def fixed(name, right, y, size, fill):
    f = F["fixed"][name]; k = size / f["upm"]
    body = "".join(f'<path transform="translate({a} {b})" d="{d}"/>' for a, b, d in f["p"])
    return f'<g transform="translate({n(right - f["w"] * k)} {n(y)}) scale({k:.4f} {-k:.4f})" fill="{fill}">{body}</g>'

def svg(w, h, label, css, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
            f'<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<clipPath id="c"><rect width="{w}" height="{h}" rx="18"/></clipPath>'
            f'<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{GROUND}"/>{body}</g></svg>')

# Tiles turn by a multiple of their own symmetry, so the first frame is already a finished picture.
BLOOM = (f".s{{transform-box:fill-box;transform-origin:center;animation:b .8s {EASE} both}}"
         "@keyframes b{from{transform:rotate(-90deg)}to{transform:none}}")


# ---------- panels ----------
def rosette(cx, cy):
    """A sixteen-fold rosette, ring by ring."""
    N, st, h, rings = 16, 22.5, 11.25, []
    def ring(fn, fill, delay, alt=None):
        tiles = "".join(f'<path d="{path(fn(i * st))}" fill="{alt if alt and i % 2 else fill}"/>' for i in range(N))
        rings.append(f'<g class="r" style="--a:{90 if len(rings) % 2 else -90}deg;animation-delay:{delay}s">{tiles}</g>')
    P = lambda r, a: pol(cx, cy, r, a)
    ring(lambda a: [P(330, a), P(292, a + h * .62), P(262, a), P(292, a - h * .62)], DIM, .75)
    ring(lambda a: [P(262, a), P(292, a + h * .62), P(330, a + h), P(292, a + h * 1.38), P(262, a + 2 * h), P(236, a + h)], LINE, .65)
    ring(lambda a: [P(236, a + h), P(262, a), P(236, a - h), P(200, a - h * .55), P(200, a + h * .55)], TURQ, .55, SKY)
    ring(lambda a: [P(200, a + h * .55), P(236, a + h), P(200, a + h * 1.45), P(158, a + h)], SAFFRON, .45)
    ring(lambda a: [P(200, a - h * .55), P(200, a + h * .55), P(158, a + h), P(104, a + h), P(82, a), P(104, a - h), P(158, a - h)], PEARL, .3)
    ring(lambda a: [P(82, a), P(104, a + h), P(82, a + 2 * h), P(54, a + h)], CORAL, .2)
    core = f'<path d="{star(cx, cy, 82, .66, 16)}" fill="{TURQ}"/><path d="{star(cx, cy, 44, .7654, 8)}" fill="{SAFFRON}"/><path d="{star(cx, cy, 20, .7654, 8)}" fill="{GROUND}"/>'
    return f'<g class="turn" style="transform-origin:{cx}px {cy}px" stroke="{GROUND}" stroke-width="3" stroke-linejoin="round">{"".join(rings)}{core}</g>'

def hero():
    W, H, p = 880, 440, 44
    css = (BLOOM + f".turn{{animation:t 240s linear infinite}}@keyframes t{{to{{transform:rotate(360deg)}}}}"
           f".r{{transform-origin:44px 186px;animation:f 2.6s {EASE} both}}@keyframes f{{from{{transform:rotate(var(--a))}}}}"
           ".s{animation:h 9s ease-in-out infinite}@keyframes h{0%{transform:none}14%,100%{transform:rotate(90deg)}}")
    band, pal = [], [SAFFRON, TURQ, PEARL, TURQ, SAFFRON, CORAL, SKY, CORAL]
    y0 = H - p / 2 - 6
    for i in range(20):
        band.append(f'<path class="s" style="animation-delay:{1 + i * .09:.2f}s" d="{star(p / 2 + i * p, y0, p / 2)}" fill="{pal[i % 8]}"/>')
    lower = "".join(f'<path d="{cross(i * p, y0 - p / 2, p)}" fill="{LINE}"/><path d="{cross(i * p, y0 + p / 2, p)}" fill="{LINE}"/>' for i in range(21))
    body = (rosette(44, 186)
            + f'<rect y="{n(y0 - p / 2 - 24)}" width="{W}" height="90" fill="{DEEP}"/>'
            + f'<g stroke="{DEEP}" stroke-width="2.5" stroke-linejoin="round">{lower}{"".join(band)}</g>'
            + f'<g>{fixed("ar_name", 836, 172, 76, PEARL)}'
            + text("Abdelrahman Mabed", 836, 256, 46, PEARL, "b", "end")
            + text("Software & AI Engineer", 836, 304, 29, SAFFRON, "m", "end") + "</g>")
    return svg(W, H, "Abdelrahman Mabed, Software and AI Engineer, in Arabic and English beside a turning sixteen-fold tile rosette", css, body)

def spiral(cols, rows):
    mx, my = (cols - 1) / 2, (rows - 1) / 2
    return sorted(((c, r) for r in range(rows) for c in range(cols)),
                  key=lambda q: (round(math.hypot(q[0] - mx, (q[1] - my) * 1.35), 3), math.atan2(q[1] - my, q[0] - mx)))

def wall(stars):
    cols, rows, p, m = 15, 3, 55, 27.5
    while cols * rows < len(stars) + 10:
        rows += 2
    H = rows * p + 40
    at = lambda c, r: (m + p / 2 + c * p, 20 + p / 2 + r * p)
    order = spiral(cols, rows); placed = dict(zip(order, stars)); nxt = order[len(stars)]
    css = BLOOM + ".y{transform-box:fill-box;transform-origin:center;animation:y 2.4s ease-in-out infinite}@keyframes y{50%{transform:scale(.86)}}"
    out = []
    for r in range(rows + 1):
        for c in range(cols + 1):
            lit = all(q in placed for q in ((c, r), (c - 1, r), (c, r - 1), (c - 1, r - 1)))
            x, y = at(c, r)
            out.append(f'<path d="{cross(x - p / 2, y - p / 2, p)}" fill="{LINE if lit else DEEP}"/>')
    for i, q in enumerate(order):
        x, y = at(*q)
        if q in placed:
            s = placed[q]
            tag = re.sub(r"[^A-Za-z0-9]", "", s["login"])[:2].upper()
            out.append(f'<path class="s" style="animation-delay:{min(i * .05, 1.5):.2f}s" d="{star(x, y, p / 2)}" fill="{COLOURS[s["colour"]]}"/>{text(tag, x, y + 6.5, 19, GROUND, "b", "middle")}')
        elif q == nxt:
            out.append(f'<g class="y"><path d="{star(x, y, p / 2 - 2)}" fill="{GROUND}" stroke="{SAFFRON}"/>{text("YOU", x, y + 5.5, 15, SAFFRON, "b", "middle")}</g>')
        else:
            out.append(f'<path d="{star(x, y, p / 2)}" fill="{DIM}"/>')
    return svg(880, H, f"A wall of eight-point star tiles. {len(stars)} placed so far. The star marked YOU is next.", css,
               f'<g stroke="{GROUND}" stroke-width="2.5" stroke-linejoin="round">{"".join(out)}</g>')

def year(cal):
    p, weeks = 16, cal["weeks"][-53:]
    fills = {"NONE": DIM, "FIRST_QUARTILE": SKY, "SECOND_QUARTILE": TURQ, "THIRD_QUARTILE": SAFFRON, "FOURTH_QUARTILE": PEARL}
    out, x0, y0 = [], 24, 78
    for i, wk in enumerate(weeks):
        days = "".join(f'<path d="{star(x0 + p / 2 + i * p - 8 + 0, y0 + p / 2 + d["weekday"] * p, p / 2)}" fill="{fills[d["contributionLevel"]]}"/>' for d in wk["contributionDays"])
        out.append(f'<g class="w" style="animation-delay:{i * .018:.2f}s">{days}</g>')
    css = f".w{{animation:w .7s {EASE} both}}@keyframes w{{from{{transform:translateY(8px)}}}}"
    total = f'{cal["totalContributions"]:,}'
    head = text(total, 24, 52, 40, SAFFRON) + text("contributions in the last year, one star for every day", 24 + width(total, 40) + 12, 52, 24, PEARL, "m")
    return svg(880, 212, f"{total} contributions in the last year, one star tile for every day", css, head + "".join(out))

def stack():
    lines = [["Go", "TypeScript", "Rust"], ["React", "Next.js", "Kotlin", "LLMs"], ["PostgreSQL", "Redis", "Node.js", "Fiber", "Docker"],
             ["Tailwind CSS", "Supabase", "Cloudflare Workers", "Gemini", "Playwright"]]
    tints, y, out, W = [PEARL, TURQ, SAFFRON, SKY], 26, [], 880
    for i, words in enumerate(lines):
        unit = sum(width(w, 1) for w in words) + (len(words) - 1) * 1.05
        size = (W - 64) / unit
        x, y = 32, y + size * .78
        for j, w in enumerate(words):
            out.append(text(w, x, y, size, tints[i])); x += width(w, size)
            if j < len(words) - 1:
                out.append(f'<path d="{star(x + size * .525, y - size * .27, size * .2)}" fill="{CORAL if i % 2 == 0 else PEARL}"/>'); x += size * 1.05
        y += size * .34 + 8
    return svg(W, round(y + 14), "Go, TypeScript, Rust, React, Next.js, Kotlin, LLMs, PostgreSQL, Redis, Node.js, Fiber, Docker, Tailwind CSS, Supabase, Cloudflare Workers, Gemini, Playwright", "", "".join(out))

def swatch(name):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" role="img" aria-label="{name}">'
            f'<path d="{star(50, 50, 46)}" fill="{COLOURS[name]}" stroke="{GROUND}" stroke-width="5" stroke-linejoin="round"/></svg>')


# ---------- data ----------
def calendar():
    q = "query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{weekday contributionLevel}}}}}}"
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"l": OWNER}}).encode(),
                                 {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-mosaic"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]

def load():
    f = HERE / "wall.json"
    return json.loads(f.read_text()) if f.exists() else []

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
    return (f"Your {colour} star is on the wall, @{login}. You are number {len(stars)}. "
            f"It can take a few minutes to show at https://github.com/{OWNER}.\n\nWant to build something together? "
            f"Tell me about it: https://github.com/{OWNER}/{OWNER}/discussions/new?category=general")

def draw(stars, cal=None):
    ART.mkdir(exist_ok=True)
    panels = {"hero": hero(), "wall": wall(stars), "stack": stack(), **{f"star-{c}": swatch(c) for c in COLOURS}}
    if cal:
        panels["year"] = year(cal)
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
    stars = load()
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
