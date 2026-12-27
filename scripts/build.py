"""Tạo các thẻ SVG cho GitHub profile. Sửa config.json để đổi nội dung."""
import datetime as dt
import json
import os
import urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARDS = ROOT / "cards"
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "huynhlongho2005")

BG, BOX, LINE = "#0b1120", "#111c33", "#1e3a5f"
BLUE, LIGHT, TEXT, DIM = "#3b82f6", "#7dd3fc", "#e2e8f0", "#7c8ba5"
LEVELS = ["#17233d", "#1e3a8a", "#1d4ed8", "#3b82f6", "#7dd3fc"]
W = 840


def text(x, y, s, size=14, fill=TEXT, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{escape(str(s))}</text>'


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>'


def save(name, h, body, title=None):
    head = text(24, 34, "$ " + title, 16, LIGHT) if title else ""
    css = ("text{font-family:ui-monospace,SFMono-Regular,Consolas,Menlo,monospace}"
           ".p{opacity:0;animation:in .4s forwards}@keyframes in{to{opacity:1}}"
           ".c{animation:b 1s steps(1) infinite}@keyframes b{50%{opacity:0}}")
    (CARDS / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}">'
        f"<style>{css}</style>"
        f'{rect(0.5, 0.5, W - 1, h - 1, BG, f"rx=\'12\' stroke=\'{LINE}\'")}{head}{body}</svg>',
        encoding="utf-8")


def avatar():
    """Ảnh pixel từ photo.jpg; chưa có ảnh thì vẽ chữ Y."""
    n, size, x0, y0 = 40, 4, 40, 30
    photo = ROOT / "photo.jpg"
    out = []
    if photo.exists():
        from PIL import Image, ImageOps
        img = ImageOps.exif_transpose(Image.open(photo)).convert("L")
        img = ImageOps.autocontrast(ImageOps.fit(img, (n, n)))
        for r in range(n):
            for c in range(n):
                i = min(4, img.getpixel((c, r)) * 5 // 256)
                out.append(rect(x0 + c * size, y0 + r * size, 3.4, 3.4, LEVELS[i]))
    else:
        glyph = ["X...X", "X...X", ".X.X.", "..X..", "..X..", "..X..", "..X.."]
        for r, row in enumerate(glyph):
            for c, ch in enumerate(row):
                out.append(rect(x0 + 20 + c * 24, y0 + r * 23, 21, 20, BLUE if ch == "X" else LEVELS[0]))
    return "".join(out)


def banner():
    body = avatar()
    name = CFG["name"]
    fs = min(68, int(560 / (len(name) * 0.62)))
    body += text(520, 100, name, fs, BLUE, 'text-anchor="middle" font-weight="bold"')
    # các ô vuông che tên rồi biến mất dần
    for c in range(40):
        for r in range(6):
            delay = ((c * 7 + r * 13) % 40) / 25
            body += rect(240 + c * 14, 40 + r * 14, 14, 14, BG,
                         f'style="animation:out .1s {delay}s forwards"')
    body += "<style>@keyframes out{to{opacity:0}}</style>"
    body += text(520, 142, CFG["bio"], 18, TEXT, 'text-anchor="middle"')
    body += text(520, 172, "> Việt Nam", 14, DIM, 'text-anchor="middle"')
    save("banner", 220, body)


def stack():
    body = ""
    for i, item in enumerate(CFG["stack"]):
        x, y = 24 + (i % 4) * 200, 54 + (i // 4) * 56
        body += (f'<g class="p" style="animation-delay:{i * .15}s">'
                 + rect(x, y, 188, 44, BOX, f'rx="8" stroke="{LINE}"')
                 + text(x + 94, y + 28, item, 16, TEXT, 'text-anchor="middle"') + "</g>")
    save("stack", 54 + ((len(CFG["stack"]) + 3) // 4) * 56 + 10, body, "ls stack/")


def fetch():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return None
    query = """query($u:String!){user(login:$u){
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


def stats(u):
    if u is None:
        msg = text(24, 76, "Đang chờ dữ liệu: hãy chạy workflow trong tab Actions.", 14, DIM)
        save("stats", 110, msg, "git stats")
        save("calendar", 110, msg, "git log --since=\"1 year ago\"")
        return
    repos = u["repositories"]
    cc = u["contributionsCollection"]
    items = [("commits (1 năm)", cc["totalCommitContributions"]),
             ("pull requests", u["pullRequests"]["totalCount"]),
             ("issues", u["issues"]["totalCount"]),
             ("stars", sum(r["stargazerCount"] for r in repos["nodes"])),
             ("repos", repos["totalCount"])]
    body = ""
    for i, (label, val) in enumerate(items):
        y = 70 + i * 28
        body += text(24, y, label, 14, DIM) + text(220, y, val, 16, TEXT, 'font-weight="bold"')
    langs = {}
    for r in repos["nodes"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    total = sum(langs.values())
    body += text(360, 34, "$ cloc --languages", 16, LIGHT)
    if not total:
        body += text(360, 70, "chưa có mã nguồn công khai", 14, DIM)
    for i, (lang, size) in enumerate(sorted(langs.items(), key=lambda kv: -kv[1])[:5]):
        y, pct = 70 + i * 28, size / total
        body += (text(360, y, lang, 13) + rect(500, y - 11, 240, 12, LEVELS[0])
                 + f'<g class="p" style="animation-delay:{i * .2}s">'
                 + rect(500, y - 11, max(3, round(240 * pct)), 12, BLUE) + "</g>"
                 + text(752, y, f"{pct:.0%}", 13, DIM))
    save("stats", 210, body, "git stats")

    cal = cc["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        best = max(best, run)
    peak = max([d["contributionCount"] for d in days] + [1])
    body = ""
    for x, week in enumerate(cal["weeks"]):
        for d in week["contributionDays"]:
            n = d["contributionCount"]
            lv = 0 if n == 0 else min(4, 1 + n * 4 // (peak + 1))
            body += (f'<g class="p" style="animation-delay:{x * .03:.2f}s">'
                     + rect(24 + x * 15, 54 + d["weekday"] * 15, 12, 12, LEVELS[lv], 'rx="2"') + "</g>")
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).strftime("%d/%m/%Y")
    body += text(24, 186, f'{cal["totalContributions"]} đóng góp · chuỗi dài nhất {best} ngày', 14)
    body += text(816, 186, "cập nhật " + today, 12, DIM, 'text-anchor="end"')
    save("calendar", 204, body, "git log --since=\"1 year ago\"")


def projects():
    for i, p in enumerate(CFG["projects"]):
        body = (rect(24, 50, 792, 72, BOX, f'rx="8" stroke="{LINE}"')
                + rect(40, 68, 10, 10, BLUE) + text(60, 79, p["name"], 17, TEXT, 'font-weight="bold"')
                + text(40, 106, p["desc"], 14, DIM))
        save(f"project-{i}", 138, body, "ls projects/")


def footer():
    body = text(24, 34, "$ git push origin main", 16, LIGHT)
    body += text(24, 62, "Everything up-to-date", 14, DIM) + rect(216, 50, 9, 15, BLUE, 'class="c"')
    save("footer", 82, body)


def readme():
    def img(n, alt):
        return f'<img src="./cards/{n}.svg" width="100%" alt="{escape(alt)}">'
    parts = [img("banner", f'{CFG["name"]} - {CFG["bio"]}'), img("stack", "Công nghệ"),
             img("stats", "Thống kê GitHub"), img("calendar", "Lịch đóng góp")]
    for i, p in enumerate(CFG["projects"]):
        card = img(f"project-{i}", p["name"])
        parts.append(f'<a href="{escape(p["link"])}">{card}</a>' if p["link"] else card)
    parts.append(img("footer", "git push"))
    (ROOT / "README.md").write_text("\n\n".join(parts) + "\n", encoding="utf-8")


if __name__ == "__main__":
    CARDS.mkdir(exist_ok=True)
    data = fetch()
    banner(); stack(); stats(data); projects(); footer(); readme()
    print("Đã tạo xong các thẻ trong cards/")
