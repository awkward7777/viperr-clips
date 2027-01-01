"""Баннеры страниц артистов: header_image_url из Genius. Результат banners.json, обзорная картинка banners_preview.jpg."""
import io, json, os, re, urllib.request, urllib.parse
T = os.environ["GENIUS_TOKEN"]
def api(path):
    r = urllib.request.Request("https://api.genius.com/" + path, headers={"Authorization": "Bearer " + T})
    return json.load(urllib.request.urlopen(r, timeout=30))["response"]
norm = lambda s: re.sub(r"\W+", "", s.lower())
slugs = json.load(open("slugs.json"))
names = set(json.load(open("artists.json"))) | set(slugs)
for r in json.load(open("new.json")):
    for c in r.get("cr") or []:
        names.update(c.get("a") or [])
def artist_id(n):
    slug = slugs.get(n)
    for q in ([slug.replace("-", " "), n] if slug else [n, n + " 9mice"]):
        for h in api("search?q=" + urllib.parse.quote(q))["hits"]:
            r = h["result"]
            for a in [r["primary_artist"]] + (r.get("featured_artists") or []) + (r.get("primary_artists") or []):
                ok = norm(a["url"].split("/artists/")[-1]) == norm(slug) if slug else norm(a["name"]) == norm(n)
                if ok: return a["id"]
old = json.load(open("banners.json")) if os.path.exists("banners.json") else {}
out = dict(old)
for n in sorted(names):
    try:
        i = artist_id(n)
        if not i: print("no artist:", n); continue
        a = api(f"artists/{i}")["artist"]
        u = a.get("header_image_url") or ""
        if u and "default" not in u: out[n] = u; print("banner:", n, u)
        else: print("no banner:", n)
    except Exception as e:
        print("fail:", n, e)
# Только то, что годится для высокой шапки: без узких полос, крошечных картинок и вручную отклонённых
SKIP = {"Shyne", "Nikitsunami", "madk1d", "тёмный принц"}   # не тот человек, логотип, пустой фон, белый фон
def fits(u):
    m = re.search(r"\.(\d+)x(\d+)x\d+\.", u)
    return bool(m) and int(m.group(1)) >= 500 and int(m.group(1)) / int(m.group(2)) <= 2.4
out = {n: u for n, u in out.items() if n not in SKIP and fits(u)}
json.dump(out, open("banners.json", "w"), ensure_ascii=False, indent=1)
# обложка сингла KISS
for h in api("search?q=" + urllib.parse.quote("Kai Angel 9mice KISS"))["hits"][:8]:
    r = h["result"]
    print("song:", r.get("full_title"), r.get("song_art_image_url"), r.get("header_image_url"))
from PIL import Image, ImageDraw, ImageOps
items = sorted(out.items())
sheet = Image.new("RGB", (1200, 230 * ((len(items) + 2) // 3) or 230), "black")
d = ImageDraw.Draw(sheet)
for k, (n, u) in enumerate(items):
    x, y = (k % 3) * 400, (k // 3) * 230
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read()))
        d.text((x + 4, y + 2), "%s %dx%d" % (n.encode("ascii", "replace").decode(), *im.size), fill="white")
        im = ImageOps.contain(im.convert("RGB"), (396, 210))
        sheet.paste(im, (x, y + 16))
    except Exception as e:
        print("preview fail:", n, e)
sheet.save("banners_preview.jpg", quality=80)
