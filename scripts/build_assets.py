"""Draws every picture on my GitHub profile. Standard library only.

    python scripts/build_assets.py                  # clones EpicStaff to count commits
    python scripts/build_assets.py --repo ../epic   # or uses a clone you already have
"""
import argparse
import json
import math
import re
import subprocess
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
SOURCE = "https://github.com/EpicStaff/EpicStaff.git"
BRANCH, AUTHOR = "developer", "OlgaMageriaHYS"

PAPER, SURFACE, INK, LINE = "#111111", "#1b1b1b", "#ece9e1", "#3a3833"
MUTED, ACCENT = "#a29d92", "#ffd23f"
KINDS = {  # commit prefix groups, in drawing order
    "fix": ("Fixes", "#3f83dc"),
    "feat": ("Features", ACCENT),
    "refactor": ("Refactoring", "#e0603c"),
    "other": ("Tests, docs, CI", "#8a857a"),
}

# Outlines of Archivo Black (d) and Space Grotesk (t, b), both SIL Open Font License.
# Text is drawn as shapes, so it looks the same in every browser.
LETTERS = json.loads((HERE / "letters.json").read_text(encoding="utf-8"))
FONTS = {"d": LETTERS["display"], "t": LETTERS["text"], "b": LETTERS["bold"]}


# ---------- data ----------

def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout


def read_commits(repo):
    for ref in (f"origin/{BRANCH}", BRANCH):
        if subprocess.run(["git", "-C", str(repo), "rev-parse", "-q", "--verify", ref],
                          capture_output=True).returncode == 0:
            break
    log = git(repo, "log", ref, f"--author={AUTHOR}", "--no-merges", "--reverse",
              "--date=short", "--format=%ad%x09%s")
    commits = []
    for row in log.splitlines():
        day, subject = row.split("\t", 1)
        prefix = re.match(r"[a-z]+", subject.lower())
        kind = prefix.group() if prefix and prefix.group() in KINDS else "other"
        commits.append((day, kind, subject))
    if not commits:
        raise SystemExit("No commits found: refusing to draw empty charts.")
    return commits


# ---------- svg helpers ----------

def svg(name, w, h, body, css="", label=""):
    (ASSETS / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{escape(label)}"><style>{css}'
        f"@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>\n",
        encoding="utf-8")


def width(s, size, cls="t", spacing=0):
    font = FONTS[cls]
    units = sum(font["adv"][c] for c in s) + sum(font["kern"].get(a + b, 0) for a, b in zip(s, s[1:]))
    return units * size / font["upm"] + spacing * (len(s) - 1)


def text(x, y, s, size, cls="t", fill=INK, anchor="start", spacing=0):
    s, font = str(s), FONTS[cls]
    scale = size / font["upm"]
    x = float(x) - width(s, size, cls, spacing) * {"start": 0, "middle": .5, "end": 1}[anchor]
    y, d = float(y), []
    for i, char in enumerate(s):
        for op, *points in font["glyphs"][char]:
            d.append(op + " ".join(f"{x + v*scale:.2f}" if n % 2 == 0 else f"{y - v*scale:.2f}"
                                   for n, v in enumerate(points)))
        x += (font["adv"][char] + font["kern"].get(s[i:i+2], 0)) * scale + spacing
    return f'<path class="x" fill="{fill}" d="{"".join(d)}"/>'


def panel(w, h):
    return f'<rect x="1.5" y="1.5" width="{w-3}" height="{h-3}" fill="{PAPER}" stroke="{LINE}" stroke-width="3"/>'


# ---------- pictures ----------

def hero(commits):
    """A sunflower whose seeds are commits, oldest in the centre."""
    w, h, cx, cy = 840, 440, 648, 212
    step = 112 / math.sqrt(len(commits))
    seeds = []
    for i, (_, kind, _) in enumerate(commits):
        r, a = step * math.sqrt(i + .5), math.radians(i * 137.508)
        seeds.append(f'<circle cx="{cx + r*math.cos(a):.1f}" cy="{cy + r*math.sin(a):.1f}" '
                     f'r="{step*.47:.2f}" fill="{KINDS[kind][1]}" '
                     f'style="animation-delay:{i/len(commits)*2.6:.2f}s"/>')
    petal = "M0,-124 C24,-150 26,-190 0,-232 C-26,-190 -24,-150 0,-124 Z M0,-138 L0,-196"
    petals = "".join(
        f'<path d="{petal}" transform="rotate({a}) scale({s})" opacity="{o}"/>'
        for s, o, start in ((.98, .30, 10), (.88, .8, 0)) for a in range(start, 360, 20))
    css = (".s circle{animation:pop .5s ease-out backwards}@keyframes pop{from{opacity:0}}"
           f".p{{transform-origin:{cx}px {cy}px;animation:turn 240s linear infinite}}"
           "@keyframes turn{to{transform:rotate(360deg)}}")
    legend, x = "", 40
    for label, color in KINDS.values():
        legend += f'<circle cx="{x+6}" cy="{h-31}" r="6" fill="{color}"/>' + text(x + 19, h - 26, label, 15, fill=INK)
        x += 19 + width(label, 15) + 22
    body = (panel(w, h) + f'<svg x="3" y="3" width="{w-6}" height="{h-6}" viewBox="3 3 {w-6} {h-6}">'
            f'<g class="p"><g transform="translate({cx} {cy})" fill="{PAPER}" stroke="{ACCENT}" stroke-width="1.8">{petals}</g></g>'
            f'<g class="s">{"".join(seeds)}</g></svg>'
            + text(36, 122, "OLGA", 84, "d", spacing=-3)
            + f'<rect x="40" y="136" width="{width("MAGERIA", 76, "d", -2) + 16:.0f}" height="84" fill="{ACCENT}"/>'
            + text(48, 204, "MAGERIA", 76, "d", PAPER, spacing=-2)
            + text(40, 264, "PYTHON DEVELOPER", 26, "d", ACCENT)
            + text(40, 294, "Backend for AI agent platforms", 19, fill=MUTED)
            + text(40, h - 58, f"Each seed is one of my {len(commits)} commits to EpicStaff", 16, "b")
            + legend)
    svg("hero", w, h, body, css, label=f"Olga Mageria, Python developer. A sunflower with {len(commits)} seeds, one per commit to EpicStaff.")


def activity(commits):
    w, h = 840, 470
    days = [date.fromisoformat(c[0]) for c in commits]
    tickets = {t for c in commits for t in re.findall(r"EST-\d+", c[2])}
    body = panel(w, h)
    for x, n, label in ((40, len(commits), "commits merged"), (300, len(tickets), "tickets worked on"),
                        (560, len(set(days)), "days with a commit")):
        body += text(x, 88, n, 62, "d", ACCENT) + text(x + 2, 116, label, 17, fill=INK)
    body += f'<path d="M40 144H{w-40}" stroke="{LINE}" stroke-width="2"/>'

    months, d = [], days[0].replace(day=1)
    while d <= days[-1]:
        months.append(d)
        d = date(d.year + d.month // 12, d.month % 12 + 1, 1)
    months = months[-12:]
    count = Counter((c[0][:7], c[1]) for c in commits)
    totals = [sum(count[m.isoformat()[:7], k] for k in KINDS) for m in months]
    left, right, base, top = 40, 590, 424, 206
    slot = (right - left) / len(months)
    bar = min(40, slot * .6)
    body += text(40, 180, "Commits per month", 17, "b")
    body += f'<path d="M{left} {base+1}H{right}" stroke="{LINE}" stroke-width="2"/>'
    for i, (m, total) in enumerate(zip(months, totals)):
        x, y = left + slot * i + (slot - bar) / 2, base
        stack = ""
        for kind, (_, color) in KINDS.items():
            size = count[m.isoformat()[:7], kind] / max(totals) * (base - top)
            if size:
                y -= size
                stack += f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar:.1f}" height="{max(size-2, 1):.1f}" fill="{color}"/>'
        mid = x + bar / 2
        body += f'<g class="g" style="animation-delay:{i*.09:.2f}s">{stack}</g>'
        body += text(f"{mid:.1f}", f"{y-9:.1f}", total, 15, "b", anchor="middle")
        body += text(f"{mid:.1f}", base + 24, f"{m:%b}", 15, fill=MUTED, anchor="middle")

    by_kind = Counter(c[1] for c in commits)
    body += text(628, 180, "What they were", 17, "b")
    for i, (kind, (label, color)) in enumerate(KINDS.items()):
        y = 216 + i * 50
        body += (f'<rect x="628" y="{y-13}" width="14" height="14" fill="{color}"/>' + text(652, y, label, 16)
                 + text(800, y, by_kind[kind], 17, "b", anchor="end")
                 + f'<path d="M628 {y+18}H800" stroke="{LINE}"/>')
    body += text(628, 424, f"Latest: {days[-1].day} {days[-1]:%b %Y}", 14, fill=MUTED)
    css = f".g{{transform-origin:0 {base}px;animation:up .7s cubic-bezier(.2,.8,.2,1) backwards}}@keyframes up{{from{{transform:scaleY(0)}}}}"
    svg("epicstaff", w, h, body, css,
        label=f"{len(commits)} commits to EpicStaff across {len(tickets)} tickets. " +
              ", ".join(f"{KINDS[k][0]}: {by_kind[k]}" for k in KINDS) + ".")


def stack():
    w, h = 840, 400
    nodes = [  # x, y, w, h, title, lines, highlighted
        (58, 150, 148, 100, "CLIENT", ["REST, Swagger", "Postman"], 0),
        (268, 132, 186, 136, "API", ["Python", "Django, DRF", "FastAPI, Flask"], 1),
        (544, 74, 232, 106, "AI LAYER", ["LiteLLM: many models", "MCP: tools and data"], 0),
        (544, 218, 232, 106, "DATA", ["PostgreSQL, Redis", "SQLAlchemy, Alembic"], 0),
    ]
    wires = ["M206 200H268", "M454 170H499V127H544", "M454 226H499V271H544"]
    body = panel(w, h)
    body += f'<rect x="36" y="46" width="768" height="306" fill="none" stroke="{LINE}" stroke-width="2" stroke-dasharray="7 7"/>'
    body += f'<rect x="56" y="338" width="{width("Docker, Linux, Git, CI/CD around it all", 16) + 20:.0f}" height="28" fill="{PAPER}"/>' + text(66, 358, "Docker, Linux, Git, CI/CD around it all", 16, fill=MUTED)
    for i, d in enumerate(wires):
        body += f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="3"/>'
        body += f'<path d="{d}" pathLength="100" class="w" fill="none" stroke="{ACCENT}" stroke-width="4" style="animation-delay:{(0, .9, 1.3)[i]}s"/>'
    for x, y, nw, nh, title, lines, hot in nodes:
        body += f'<rect x="{x+6}" y="{y+6}" width="{nw}" height="{nh}" fill="{ACCENT if hot else LINE}"/>'
        body += f'<rect x="{x}" y="{y}" width="{nw}" height="{nh}" fill="{SURFACE}" stroke="{INK}" stroke-width="3"/>'
        body += text(x + 16, y + 34, title, 20, "d", ACCENT)
        for i, line in enumerate(lines):
            body += text(x + 16, y + 62 + i * 25, line, 16)
    css = ".w{stroke-dasharray:14 186;stroke-dashoffset:14;animation:run 2.8s linear infinite}@keyframes run{60%,to{stroke-dashoffset:-100}}"
    svg("stack", w, h, body, css, label="How my stack fits together: client, API, AI layer and data, running in Docker on Linux.")


def cards():
    art = {
        "cat": '<path d="M24 78V26L44 42H76L96 26V78Q60 100 24 78Z"/><path d="M30 56H54V64Q42 72 30 64ZM66 56H90V64Q78 72 66 64ZM54 58H66"/><path d="M57 76H63L60 80Z" class="f"/>',
        "plate": '<rect x="2" y="32" width="116" height="40"/><path d="M2 32H18V72H2Z" class="f"/><path d="M28 60L34 44L40 60M30 55H38M48 44V60H54V44ZM62 44V60H68V44ZM76 60V44H84V51H76M92 60L98 44L104 60M94 55H102"/><path d="M-8 34V20H8M112 20H128V34M128 70V84H112M8 84H-8V70" class="y"/>',
        "photo": '<rect x="36" y="14" width="78" height="62" class="k"/><rect x="10" y="28" width="78" height="62" class="k"/><path d="M10 80L34 56L50 72L62 62L88 84"/><circle cx="68" cy="46" r="7" class="f"/>',
        "pot": '<path d="M22 48H98V74Q98 88 84 88H36Q22 88 22 74ZM10 58H22M98 58H110M16 48H104"/><path d="M42 38Q34 30 42 22T42 8M60 38Q52 30 60 22T60 8M78 38Q70 30 78 22T78 8" class="y"/>',
    }
    items = [
        ("cat-spy-api", "CAT SPY API", ["Spy agency backend that lets an AI", "assistant query its database over MCP."], "FastAPI, MCP, SQLAlchemy", "cat"),
        ("parking", "PARKING SYSTEM", ["Reads licence plates with computer vision", "and starts the parking session itself."], "FastAPI, TensorFlow, OpenCV", "plate"),
        ("photo-share", "PHOTO SHARE", ["Team project: upload, tag, search, comment", "on and rate each other's photos."], "FastAPI, PostgreSQL, Cloudinary", "photo"),
        ("culinary-hub", "CULINARY HUB", ["Recipe community with ratings, comments", "and moderation before publishing."], "Django, DRF, PostgreSQL", "pot"),
    ]
    w, h = 410, 246
    css = f".a path,.a rect,.a circle{{stroke:{INK};stroke-width:3;stroke-linejoin:round;fill:none}}.a .f{{fill:{ACCENT};stroke:{ACCENT}}}.a .y{{stroke:{ACCENT}}}.a .k{{fill:{PAPER}}}"
    for name, title, lines, tech, pic in items:
        body = (panel(w, h) + f'<g class="a" transform="translate(266 14)">{art[pic]}</g>'
                + text(24, 142, title, 23, "d")
                + "".join(text(24, 170 + i * 22, s, 16, fill=MUTED) for i, s in enumerate(lines))
                + text(24, 223, tech, 15, "b", ACCENT))
        svg(f"project-{name}", w, h, body, css, label=f"{title.title()}: {' '.join(lines)} {tech}")


def path():
    w, h = 840, 350
    columns = [
        (40, "ECONOMICS", MUTED, [("2005 – 2010", "Master's, Cybernetic Economy", "Zaporizhzhia State Engineering Academy"),
                                   ("2014 – 2019", "Economist, corporate clients", "Oschadbank"),
                                   ("2019 – 2022", "Head Accountant", "Private sector")]),
        (460, "PYTHON", ACCENT, [("2023 – 2024", "Python Developer course", "GoIT"),
                                 ("2024 – 2025", "Junior Python Developer", "Computools"),
                                 ("2026 – now", "Junior Python Developer", "HYS Enterprise, EpicStaff")]),
    ]
    body = panel(w, h)
    body += f'<path d="M48 84V324H428V54H468V298" fill="none" stroke="{LINE}" stroke-width="3"/>'
    body += f'<path d="M48 84V324H428V54H468V298" pathLength="100" class="w" fill="none" stroke="{ACCENT}" stroke-width="3"/>'
    for x, title, color, rows in columns:
        body += f'<rect x="{x}" y="36" width="{width(title, 24, "d") + 12:.0f}" height="34" fill="{PAPER}"/>' + text(x + (0 if x == 40 else 4), 62, title, 24, "d", color)
        for i, (years, role, place) in enumerate(rows):
            y = 100 + i * 80
            now = years.endswith("now")
            body += f'<circle cx="{x+8}" cy="{y+14}" r="8" fill="{color if now or x == 460 else PAPER}" stroke="{color}" stroke-width="3"/>'
            body += (text(x + 34, y + 2, years, 15, "b", color) + text(x + 34, y + 24, role, 18, "b")
                     + text(x + 34, y + 45, place, 15, fill=MUTED))
    css = ".w{stroke-dasharray:8 192;stroke-dashoffset:8;animation:run 7s linear infinite}@keyframes run{80%,to{stroke-dashoffset:-100}}"
    svg("path", w, h, body, css, label="Career path: economics and accounting from 2005 to 2022, Python development from 2023 to now.")


def buttons():
    for name, label, w, hot in (("portfolio", "Portfolio", 132, 0), ("linkedin", "LinkedIn", 126, 0),
                                ("email", "Email", 98, 0), ("cv", "Download CV", 154, 1)):
        fill, ink, shadow = (ACCENT, PAPER, INK) if hot else (SURFACE, INK, ACCENT)
        body = (f'<rect x="5" y="5" width="{w-5}" height="43" fill="{shadow}"/>'
                f'<rect x="1.5" y="1.5" width="{w-8}" height="41" fill="{fill}" stroke="{ACCENT if hot else INK}" stroke-width="3"/>'
                + text((w - 5) / 2, 28, label, 17, "b", ink, "middle"))
        svg(f"button-{name}", w, 54, body, label=label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", help="existing EpicStaff clone")
    args = parser.parse_args()
    ASSETS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        if not args.repo:
            subprocess.run(["git", "clone", "-q", "--bare", "--filter=tree:0", "--single-branch",
                            "-b", BRANCH, SOURCE, tmp], check=True)
        commits = read_commits(args.repo or tmp)
    hero(commits)
    activity(commits)
    stack()
    cards()
    path()
    buttons()
    print(f"Drew {len(list(ASSETS.glob('*.svg')))} pictures from {len(commits)} commits.")


if __name__ == "__main__":
    main()
