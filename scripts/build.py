"""Tạo các thẻ SVG (sáng + tối) cho GitHub profile. Sửa config.json để đổi nội dung."""
import colorsys
import datetime as dt
import hashlib
import json
import math
import os
import random
import urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARDS = ROOT / "cards"
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
ICONS = json.loads((ROOT / "scripts" / "icons.json").read_text(encoding="utf-8"))
USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "huynhlongho2005")
TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date()

THEMES = {
    "light": dict(card="#FBF3EC", border="#EAD3CC", text="#1E0B0C", dim="#7A5E5A",
                  sq=["#F1E2DD", "#F7C6BF", "#F08A80", "#E1141A", "#9A0B10"]),
    "dark": dict(card="#140A0B", border="#2E1A1C", text="#FBF3EC", dim="#A98F8B",
                 sq=["#24100F", "#5A0D12", "#9A1218", "#E1141A", "#FF5A5E"]),
}
HUES = {"red": None, "blue": 217, "green": 140, "purple": 268, "orange": 28}
T = {}  # bảng màu của theme đang vẽ


def recolor(hex_, hue):
    """Đổi tông màu, giữ nguyên độ sáng và độ đậm."""
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5))
    _, l, s = colorsys.rgb_to_hls(r, g, b)
    return "#%02X%02X%02X" % tuple(round(v * 255) for v in colorsys.hls_to_rgb(hue / 360, l, s))


def palette(mode):
    base, hue = THEMES[mode], HUES[CFG.get("accent", "red")]
    if hue is None:
        return base
    return {k: [recolor(c, hue) for c in v] if k == "sq" else recolor(v, hue) for k, v in base.items()}


def text(x, y, s, size=14, fill=None, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill or T["text"]}" {extra}>{escape(str(s))}</text>'


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}" {extra}/>'


def icon(slug, x, y, size, fill):
    if slug not in ICONS:
        return rect(x + 2, y + 2, size - 4, size - 4, fill, 'rx="4"')
    return f'<path transform="translate({x:g} {y:g}) scale({size / 24:g})" d="{ICONS[slug]}" fill="{fill}"/>'


def anim(kind, delay, dur=0.4):
    return f'class="{kind}" style="animation-delay:{delay:.2f}s;animation-duration:{dur}s"'


def card(name, w, h, body, title=None, sample=False):
    css = ("text{font-family:ui-monospace,SFMono-Regular,Consolas,Menlo,monospace}"
           ".a,.d,.f{animation-fill-mode:both;transform-box:fill-box;transform-origin:center}"
           ".a{animation-name:a}.d{animation-name:d}.f{animation-name:f}"
           "@keyframes a{from{opacity:0}}@keyframes d{from{opacity:0;transform:translateY(-40px)}}"
           "@keyframes f{from{transform:scaleX(0)}}"
           "@media(prefers-reduced-motion:reduce){*{animation:none!important}}")
    head = text(20, 32, "$ " + title, 15, T["sq"][3], 'font-weight="bold"') if title else ""
    if sample:
        head += (rect(w - 112, 14, 96, 22, "none", f'rx="11" stroke="{T["border"]}"')
                 + text(w - 64, 29, "Sample data", 11, T["dim"], 'text-anchor="middle"'))
    frame = rect(0.5, 0.5, w - 1, h - 1, T["card"], f'rx="12" stroke="{T["border"]}"')
    (CARDS / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
        f"<style>{css}</style>{frame}{head}{body}</svg>", encoding="utf-8")


# ---------- dữ liệu ----------
def fetch():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return None
    query = """query($u:String!){user(login:$u){createdAt
      pullRequests{totalCount} issues{totalCount}
      repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false){
        totalCount nodes{stargazerCount languages(first:10){edges{size node{name}}}}}
      contributionsCollection{totalCommitContributions
        contributionCalendar{totalContributions
          weeks{contributionDays{date contributionCount weekday}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"u": USER}}).encode(),
        {"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    if data.get("errors"):
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def sample():
    rnd = random.Random(7)
    start = TODAY - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)
    days = [{"date": str(start + dt.timedelta(i)), "weekday": i % 7,
             "contributionCount": rnd.choice([0, 0, 0, 1, 2, 4, 7])}
            for i in range((TODAY - start).days + 1)]
    nodes = [{"stargazerCount": 2, "languages": {"edges": [
        {"size": s, "node": {"name": n}}
        for n, s in (("JavaScript", 45), ("Python", 30), ("HTML", 15), ("CSS", 10))]}}]
    return {"createdAt": None, "pullRequests": {"totalCount": 4}, "issues": {"totalCount": 1},
            "repositories": {"totalCount": 6, "nodes": nodes},
            "contributionsCollection": {"totalCommitContributions": 180, "contributionCalendar": {
                "totalContributions": sum(d["contributionCount"] for d in days),
                "weeks": [{"contributionDays": days[i:i + 7]} for i in range(0, len(days), 7)]}}}


# ---------- 1. header ----------
def face():
    """40x40 ô, 7 sắc độ. Nền trơn thành ô trống. Trả về lưới mức 0..7."""
    photo = ROOT / "photo.jpg"
    if not photo.exists():  # hình người mẫu
        def level(c, r):
            head = (c - 19.5) ** 2 / 90 + (r - 15) ** 2 / 130 <= 1
            body = r >= 28 and (c - 19.5) ** 2 / 270 + (r - 41) ** 2 / 170 <= 1
            return 5 if head or body else 0
        return [[level(c, r) for c in range(40)] for r in range(40)], False
    from PIL import Image, ImageOps
    img = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
    fx, fy, z = CFG.get("face_crop", [0.5, 0.42, 0.8])  # tâm x, tâm y, độ rộng khung
    side = min(img.size) * z
    left = min(max(fx * img.width - side / 2, 0), img.width - side)
    top = min(max(fy * img.height - side / 2, 0), img.height - side)
    img = img.crop((left, top, left + side, top + side)).resize((40, 40), Image.LANCZOS)
    corners = [img.getpixel(p) for p in ((0, 0), (39, 0), (1, 1), (38, 1))]
    bg = [sorted(c[i] for c in corners)[1] for i in range(3)]
    gray = ImageOps.autocontrast(img.convert("L"), 2)
    grid = []
    for r in range(40):
        row = []
        for c in range(40):
            if math.dist(img.getpixel((c, r)), bg) < CFG.get("bg_tolerance", 38):
                row.append(0)
            else:
                lum = gray.getpixel((c, r))
                if T["mode"] == "light":
                    lum = 255 - lum
                row.append(1 + min(6, lum * 7 // 256))
        grid.append(row)
    return grid, True


FONT = {"A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
        "C": "01110 10001 10000 10000 10000 10001 01110", "D": "11110 10001 10001 10001 10001 10001 11110",
        "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
        "G": "01110 10001 10000 10111 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
        "I": "01110 00100 00100 00100 00100 00100 01110", "J": "00111 00010 00010 00010 00010 10010 01100",
        "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
        "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
        "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
        "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
        "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
        "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
        "W": "10001 10001 10001 10101 10101 10101 01010", "X": "10001 10001 01010 00100 01010 10001 10001",
        "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
        " ": "000 000 000 000 000 000 000"}


def header():
    grid, real = face()
    sq = T["sq"]
    shades = [sq[0], sq[1], mix(sq[1], sq[2]), sq[2], mix(sq[2], sq[3]), sq[3], mix(sq[3], sq[4]), sq[4]]
    body = "".join(rect(50 + c * 9, 30 + r * 9, 8, 8, shades[v], 'rx="2"')
                   for r, row in enumerate(grid) for c, v in enumerate(row))
    if not real:
        body += text(230, 408, "Chưa có ảnh: thêm photo.jpg", 12, T["dim"], 'text-anchor="middle"')
    on, x = set(), 0
    for ch in CFG["name"].upper():
        rows = FONT.get(ch, FONT[" "]).split()
        on |= {(x + c, r) for r, row in enumerate(rows) for c, v in enumerate(row) if v == "1"}
        x += len(rows[0]) + 1
    cols, rows = max(x - 1 + 4, 30), 11
    step = min(17, 770 / cols)
    gx, gy, offx = 450 + (770 - cols * step) / 2, 75, (cols - x + 1) // 2
    rnd = random.Random(CFG["name"])
    for c in range(cols):
        for r in range(rows):
            px, py, s = gx + c * step, gy + r * step, step - 3
            noise = sq[rnd.choice([0, 0, 0, 1, 1, 2, 3])]
            lit = (c - offx, r - 2) in on
            # nhiễu mờ dần, rồi chữ sáng lên từ trái sang phải
            body += rect(px, py, s, s, sq[0], 'rx="3"')
            body += rect(px, py, s, s, noise, f'rx="3" style="animation:out .5s {1 + c * .02:.2f}s both"')
            if lit:
                body += rect(px, py, s, s, sq[3], f'rx="3" {anim("a", 1.3 + c * .04)}')
                body += rect(px, py, s, s, sq[4], f'rx="3" opacity="0" style="animation:glow 4s {3.5 + c * .03:.2f}s infinite"')
    body += "<style>@keyframes out{to{opacity:0}}@keyframes glow{0%,20%,100%{opacity:0}10%{opacity:1}}</style>"
    body += text(835, 315, CFG["role"], 28, T["text"], 'text-anchor="middle" font-weight="bold"')
    body += text(835, 352, CFG["location"], 20, T["dim"], 'text-anchor="middle"')
    card("header", 1280, 420, body)


def mix(a, b):
    return "#" + "".join(f"{(int(a[i:i + 2], 16) + int(b[i:i + 2], 16)) // 2:02X}" for i in (1, 3, 5))


# ---------- 2 & 3 ----------
def about(created):
    log = list(CFG["log"])
    if created:
        log.append({"date": created[:10], "message": "init: tham gia GitHub"})
    log.sort(key=lambda e: e["date"], reverse=True)
    h = 60 + len(log) * 34
    bottom = 62 + (len(log) - 1) * 34
    body = (f'<line x1="30" y1="62" x2="30" y2="{bottom}" stroke="{T["sq"][2]}" stroke-width="3" '
            f'stroke-dasharray="{bottom}" style="animation:draw {len(log) * .5}s linear both"/>'
            f"<style>@keyframes draw{{from{{stroke-dashoffset:{bottom}}}}}</style>")
    for i, e in enumerate(log):
        y = 62 + i * 34
        sha = hashlib.sha1(e["message"].encode()).hexdigest()[:7]
        ref = '<tspan font-weight="bold">(HEAD -&gt; main) </tspan>' if i == 0 else ""
        body += (f'<g {anim("a", i * .5)}>' + rect(24, y - 6, 12, 12, T["sq"][3], 'rx="3"')
                 + text(50, y + 5, sha, 14, T["sq"][3])
                 + f'<text x="126" y="{y + 5}" font-size="14" fill="{T["text"]}">{ref}{escape(e["message"])}</text>'
                 + text(820, y + 5, e["date"], 13, T["dim"], 'text-anchor="end"') + "</g>")
    card("about", 840, h, body, "git log --graph")


SLUG = {"html": "html5", "c++": "cplusplus", "java": "openjdk", "node.js": "nodedotjs"}


def stack():
    body = ""
    for i, name in enumerate(CFG["stack"]):
        x, y = 20 + (i % 8) * 101, 50 + (i // 8) * 101
        body += (f'<g {anim("f", i * .15, .5)}>'
                 + rect(x, y, 93, 93, T["sq"][0], f'rx="10" stroke="{T["border"]}"')
                 + icon(SLUG.get(name.lower(), name.lower()), x + 30, y + 18, 33, T["sq"][3])
                 + text(x + 46.5, y + 76, name, 12, T["text"], 'text-anchor="middle"') + "</g>")
    card("stack", 840, 50 + math.ceil(len(CFG["stack"]) / 8) * 101 + 10, body, "ls stack/")


# ---------- 4 & 5 ----------
def stats(u, is_sample):
    items = [("commits", u["contributionsCollection"]["totalCommitContributions"]),
             ("PRs", u["pullRequests"]["totalCount"]), ("issues", u["issues"]["totalCount"]),
             ("stars", sum(r["stargazerCount"] for r in u["repositories"]["nodes"])),
             ("repos", u["repositories"]["totalCount"])]
    top = max(v for _, v in items) or 1
    body = ""
    for i, (label, v) in enumerate(items):
        x = 34 + i * 76
        blocks = 0 if v == 0 else max(1, round(12 * math.log1p(v) / math.log1p(top)))
        for b in range(blocks):
            body += rect(x, 250 - b * 14, 48, 11, T["sq"][3 if b < blocks - 1 else 4],
                         f'rx="3" {anim("d", i * .2 + b * .08)}')
        body += text(x + 24, 250 - blocks * 14 + 4, v, 16, T["text"], 'text-anchor="middle" font-weight="bold"')
        body += text(x + 24, 282, label, 12, T["dim"], 'text-anchor="middle"')
    body += text(20, 52, "commits: 1 năm · thang log", 11, T["dim"])
    card("stats", 420, 300, body, "git stats", is_sample)


def languages(u, is_sample):
    sizes = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    top = sorted(sizes.items(), key=lambda kv: -kv[1])
    if len(top) > 5:
        top = top[:4] + [("Khác", sum(v for _, v in top[4:]))]
    total = sum(v for _, v in top)
    colors = [T["sq"][3], T["sq"][4], T["sq"][2], T["sq"][1], T["dim"]]
    cells, pcts = [], []
    if total:  # chia 100 ô theo số dư lớn nhất
        exact = [v * 100 / total for _, v in top]
        pcts = [int(e) for e in exact]
        for i in sorted(range(len(top)), key=lambda i: pcts[i] - exact[i])[:100 - sum(pcts)]:
            pcts[i] += 1
        cells = [colors[i] for i, p in enumerate(pcts) for _ in range(p)]
    body = ""
    for n in range(100):
        x, y = 20 + (n % 10) * 22, 56 + (n // 10) * 22
        body += rect(x, y, 19, 19, T["sq"][0], 'rx="4"')
        if cells:
            body += rect(x, y, 19, 19, cells[n], f'rx="4" {anim("a", n * .025)}')
    for i, ((name, _), p) in enumerate(zip(top, pcts)):
        y = 76 + i * 30
        body += (rect(258, y - 11, 12, 12, colors[i], 'rx="3"') + text(276, y, name, 13)
                 + text(402, y, f"{p}%", 13, T["dim"], 'text-anchor="end"'))
    if not total:
        body += text(258, 76, "chưa có mã", 13, T["dim"])
    card("languages", 420, 300, body, "cloc .", is_sample)


# ---------- 6. streak ----------
def streak(u, is_sample):
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    best, run = [], []
    for d in days:
        run = run + [d] if d["contributionCount"] else []
        if len(run) > len(best):
            best = run
    tail = days[:-1] if days and not days[-1]["contributionCount"] else days
    current = []
    for d in reversed(tail):
        if not d["contributionCount"]:
            break
        current.insert(0, d)
    peak = max([d["contributionCount"] for d in days] + [1])
    best_dates = [d["date"] for d in best]
    body = ""
    for x, week in enumerate(cal["weeks"]):
        for d in week["contributionDays"]:
            n = d["contributionCount"]
            px, py = 20 + x * 11.2, 70 + d["weekday"] * 13
            body += rect(px, py, 9.5, 11, T["sq"][0 if not n else min(4, 1 + n * 4 // (peak + 1))], 'rx="2"')
            if d["date"] in best_dates:
                body += rect(px, py, 9.5, 11, T["sq"][4],
                             f'rx="2" stroke="{T["text"]}" {anim("a", 1 + best_dates.index(d["date"]) * .2, .3)}')

    def span(ds):
        return f'{ds[0]["date"]} → {ds[-1]["date"]}' if ds else "chưa có"

    info = [("tổng đóng góp", cal["totalContributions"], span(days)),
            ("chuỗi hiện tại (ngày)", len(current), span(current)),
            ("chuỗi dài nhất (ngày)", len(best), span(best))]
    for i, (label, value, when) in enumerate(info):
        y = 68 + i * 52
        body += (text(630, y, label, 11, T["dim"]) + text(630, y + 22, value, 22, T["sq"][3], 'font-weight="bold"')
                 + text(630, y + 36, when, 10, T["dim"]))
    card("streak", 840, 220, body, 'git log --since="1 year ago"', is_sample)


# ---------- 7, 8, 9 ----------
def projects():
    card("projects", 840, 52, "", "ls projects/")
    for i, p in enumerate(CFG["projects"][:4]):
        words, lines = p["desc"].split(), [""]
        for w in words:
            if len(lines[-1]) + len(w) > 46:
                lines.append("")
            lines[-1] = (lines[-1] + " " + w).strip()
        body = rect(20, 22, 11, 11, T["sq"][3], 'rx="3"')
        body += text(40, 33, p["name"], 15, T["text"], 'font-weight="bold"')
        body += "".join(text(20, 64 + j * 18, s, 12, T["dim"]) for j, s in enumerate(lines[:2]))
        x = 20
        if p.get("language"):
            body += f'<circle cx="26" cy="120" r="5" fill="{T["sq"][3]}"/>' + text(36, 124, p["language"], 11)
            x = 50 + len(p["language"]) * 7
        for tag in p.get("tags", []):
            w = len(tag) * 7 + 14
            body += rect(x, 109, w, 21, T["sq"][0], 'rx="10"') + text(x + 7, 124, tag, 11)
            x += w + 6
        card(f"project-{i}", 420, 150, body)


def links():
    for i, l in enumerate(CFG["links"][:4]):
        key = l["name"].lower()
        body = icon({"email": "gmail"}.get(key, key), 26, 12, 20, T["sq"][3])
        body += text(56, 28, l["name"], 14, T["text"], 'font-weight="bold"')
        card(f"link-{i}", 170, 44, body)


def footer():
    body = text(20, 32, "$ git push origin main", 15, T["sq"][3], 'font-weight="bold"')
    for i in range(40):
        body += rect(20 + i * 20, 46, 16, 16, T["sq"][0], 'rx="3"')
        body += rect(20 + i * 20, 46, 16, 16, T["sq"][3], f'rx="3" {anim("a", i * .06, .2)}')
    body += text(20, 88, "Everything up-to-date", 14, T["dim"], anim("a", 2.6))
    card("footer", 840, 104, body)


def picture(name, alt, width="100%"):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="./cards/{name}-dark.svg">'
            f'<img src="./cards/{name}-light.svg" width="{width}" alt="{escape(alt)}"></picture>')


def linked(html, url):
    return f'<a href="{escape(url)}">{html}</a>' if url else html


def readme():
    projs = [linked(picture(f"project-{i}", p["name"], "49%"), p.get("link"))
             for i, p in enumerate(CFG["projects"][:4])]
    btns = [linked(picture(f"link-{i}", l["name"], "20%"), l["url"]) for i, l in enumerate(CFG["links"][:4])]
    parts = [picture("header", f'{CFG["name"]} - {CFG["role"]}'), picture("about", "git log"),
             picture("stack", "Công nghệ: " + ", ".join(CFG["stack"])),
             '<p align="center">' + picture("stats", "Thống kê", "49%") + "\n"
             + picture("languages", "Ngôn ngữ", "49%") + "</p>",
             picture("streak", "Chuỗi đóng góp"), picture("projects", "Dự án"),
             "<p>" + "\n".join(projs) + "</p>", '<p align="center">' + "\n".join(btns) + "</p>",
             picture("footer", "git push origin main")]
    (ROOT / "README.md").write_text("\n\n".join(parts) + "\n", encoding="utf-8")


def main():
    CARDS.mkdir(exist_ok=True)
    for old in CARDS.glob("*.svg"):
        old.unlink()
    real = fetch()
    data = real or sample()
    for mode in THEMES:
        T.clear()
        T.update(palette(mode), mode=mode)
        header(); about(data["createdAt"]); stack()
        stats(data, not real); languages(data, not real); streak(data, not real)
        projects(); links(); footer()
        for f in CARDS.glob("*.svg"):
            if not f.stem.endswith(("-light", "-dark")):
                f.replace(f.with_name(f"{f.stem}-{mode}.svg"))
    readme()
    print("Đã tạo", len(list(CARDS.glob("*.svg"))), "thẻ trong cards/")


if __name__ == "__main__":
    main()
