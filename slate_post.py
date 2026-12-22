"""Twitter/IG graphics for the daily CFB + CBB slate (1080x1350).
  plays.png      today's plays with projected scores
  scores_1.png…  projected score for every game with a line (16 per image)
Written to public/slate/ (so they're on the site to save from your phone) and posts/slate/<date>/.
Run alone:  python slate_post.py [YYYY-MM-DD]"""
import shutil
import sys
from datetime import date, datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import slate

W, H = 1080, 1350
BG, CARD, LINE, TX, MU, GOLD = "#0b0e13", "#12161d", "#222a35", "#e6edf3", "#7d8590", "#f2b134"
TIER = {"HAMMER": GOLD, "STRONG": GOLD, "PLAY": "#3fb950", "EDGE": "#3fb950", "LEAN": "#58a6ff"}
RANK = {"HAMMER": 0, "STRONG": 0, "PLAY": 1, "EDGE": 1, "LEAN": 2}
HANDLE, SITE = "@TheAlgoHub", "thealgohub.com/slate"
FB = ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf",
      "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf"]
FC = ["C:/Windows/Fonts/impact.ttf", "C:/Windows/Fonts/arialnb.ttf",
      "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"] + FB
FR = ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf",
      "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans.ttf"]
_fc = {}


def F(paths, size):
    k = (paths[0], size)
    if k not in _fc:
        for p in paths:
            try:
                _fc[k] = ImageFont.truetype(p, size)
                break
            except OSError:
                continue
        else:
            _fc[k] = ImageFont.load_default(size)
    return _fc[k]


def fit(d, text, paths, size, maxw, min_size=16):
    while size > min_size and d.textlength(text, font=F(paths, size)) > maxw:
        size -= 1
    return F(paths, size)


def canvas(day, big, sub):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((64, 60), f"THE ALGOHUB  ·  {day:%a %b} {day.day}".upper(), font=F(FB, 26), fill=MU)
    d.text((60, 96), big, font=fit(d, big, FC, 104, W - 128), fill=TX)
    d.text((64, 226), sub, font=F(FR, 26), fill=GOLD)
    d.line((64, 276, W - 64, 276), fill=LINE, width=2)
    d.text((64, H - 70), HANDLE, font=F(FB, 28), fill=TX)
    f = F(FR, 22)
    d.text((W - 64 - d.textlength(SITE, font=f), H - 64), SITE, font=f, fill=MU)
    return im, d


def chip(d, x, y, text, color, size=18):
    f = F(FB, size)
    tw = d.textlength(text, font=f)
    d.rounded_rectangle((x, y, x + tw + 22, y + size + 14), radius=7, fill=color)
    d.text((x + 11, y + 6), text, font=f, fill="#0b0e13")
    return tw + 22


def plays_image(rows, day):
    plays = sorted([r for r in rows if r["tier"]],
                   key=lambda r: (RANK.get(r["tier"], 3), -(r["edge"] or 0)))
    n_cfb = sum(r["sport"] == "CFB" for r in plays)
    im, d = canvas(day, "TODAY'S PLAYS",
                   f"{len(plays)} plays  ·  {n_cfb} CFB  ·  {len(plays) - n_cfb} CBB  ·  projected final in each")
    top, max_rows = 300, 9
    if not plays:
        d.text((64, top + 30), "Nothing clears the bar today.", font=F(FR, 34), fill=MU)
        return im
    shown = plays[:max_rows]
    rh = min(104, (H - 110 - top) // len(shown))
    for i, r in enumerate(shown):
        y = top + i * rh
        d.rounded_rectangle((52, y, W - 52, y + rh - 12), radius=16, fill=CARD)
        d.rounded_rectangle((52, y, 60, y + rh - 12), radius=4, fill=TIER.get(r["tier"], MU))
        x = 84
        x += chip(d, x, y + 12, r["tier"], TIER.get(r["tier"], MU)) + 10
        x += chip(d, x, y + 12, r["sport"], "#8b949e") + 14
        pa, ph = slate._score(r)
        sub = f"{r['t']}  ·  edge {r['edge']:.1f}"
        d.text((x, y + 15), sub, font=F(FR, 22), fill=MU)
        pick = r["pick"] or r["side"]
        d.text((84, y + 50), pick, font=fit(d, pick, FC, 36, 520), fill=TX)
        proj = f"{short(r['away'])} {pa}  -  {ph} {short(r['home'])}"
        f = fit(d, proj, FB, 26, 400)
        d.text((W - 76 - d.textlength(proj, font=f), y + 58), proj, font=f, fill=MU)
    if len(plays) > max_rows:
        d.text((64, H - 118), f"+{len(plays) - max_rows} more at {SITE}", font=F(FR, 24), fill=MU)
    return im


NICK = {"Texas A&M-Corpus Christi": "TAMU-CC", "Prairie View A&M": "Prairie View", "UT Rio Grande Valley": "UTRGV",
        "SIU Edwardsville": "SIUE", "California Baptist": "Cal Baptist", "Stephen F. Austin": "SFA",
        "Arkansas-Pine Bluff": "UAPB", "Mississippi Valley State": "MVSU", "Florida International": "FIU",
        "Florida Atlantic": "FAU", "Louisiana-Monroe": "ULM", "Middle Tennessee": "Middle Tenn",
        "Central Connecticut": "CCSU", "Fairleigh Dickinson": "FDU", "Maryland-Eastern Shore": "UMES",
        "Bethune-Cookman": "Bethune-Cook.", "Nevada Las Vegas": "UNLV", "Southern Methodist": "SMU",
        "Brigham Young": "BYU", "South Carolina Upstate": "USC Upstate", "George Washington": "G. Washington",
        "Abilene Christian": "Abilene Chr.", "Florida Gulf Coast": "FGCU", "Central Florida": "UCF", "Louisiana State": "LSU"}


def short(name, n=16):
    import re
    name = NICK.get(str(name), str(name))
    name = re.sub(r"\bState\b", "St", name).replace(" University", " U").strip()
    for a, b in (("North ", "N. "), ("South ", "S. "), ("East ", "E. "), ("West ", "W. "), ("Central ", "C. "),
                 ("Northern ", "N. "), ("Southern ", "S. "), ("Eastern ", "E. "), ("Western ", "W. ")):
        if len(name) > n and name.startswith(a):          # only shorten when it doesn't fit
            name = b + name[len(a):]
    if len(name) > n:                                      # keep a trailing "St" so S. Carolina St != S. Carolina
        st = name.endswith(" St")
        core = name[:-3] if st else name
        room = n - (3 if st else 0) - 1
        name = core[:room].rstrip(" .(-") + "." + (" St" if st else "")
    return name


def scores_images(rows, day, per=18, pages=3):
    """Every game with a line: our projected score, our spread pick and our O/U pick. Plays get a star."""
    games = [r for r in rows if r["sp"] is not None]
    games.sort(key=lambda r: (r["sport"] != "CFB", r.get("sort", 0), r["away"]))
    out = []
    total_pages = min(pages, (len(games) + per - 1) // per)
    for p in range(total_pages):
        chunk = games[p * per:(p + 1) * per]
        sub = "pick off our projected score  ·  ★ = official play"
        if total_pages > 1:
            sub += f"  ·  {p + 1}/{total_pages}"
        im, d = canvas(day, "EVERY GAME, EVERY PICK", sub)
        top = 296
        rh = (H - 150 - top - 30) // per
        d.text((64, top), "OUR SCORE", font=F(FB, 18), fill=MU)
        d.text((590, top), "SPREAD PICK", font=F(FB, 18), fill=MU)
        d.text((850, top), "O/U PICK", font=F(FB, 18), fill=MU)
        for i, r in enumerate(chunk):
            y = top + 30 + i * rh
            hit = bool(r["tier"])
            if hit:
                d.rounded_rectangle((52, y - 6, W - 52, y + rh - 10), radius=10, fill=CARD)
                d.rounded_rectangle((52, y - 6, 58, y + rh - 10), radius=3, fill=TIER.get(r["tier"], GOLD))
            pa, ph = slate._score(r)
            a_win = pa > ph
            fa = F(FB if a_win else FR, 22)
            fh = F(FB if not a_win else FR, 22)
            x = 72
            d.text((x, y + 4), r["sport"], font=F(FB, 13), fill=MU)
            x += 40
            t1 = f"{short(r['away'], 15)} {pa}"
            d.text((x, y), t1, font=fa, fill=TX if a_win else MU)
            x += d.textlength(t1, font=fa)
            d.text((x, y), " @ ", font=F(FR, 20), fill=MU)
            x += d.textlength(" @ ", font=F(FR, 20))
            t2 = f"{short(r['home'], 15)} {ph}"
            fh2 = fh if x + d.textlength(t2, font=fh) < 575 else fit(d, t2, FB if not a_win else FR, 22, 575 - x, 13)
            d.text((x, y), t2, font=fh2, fill=TX if not a_win else MU)
            side = r["pick"] or r["side"] or ""
            team = side.rsplit(" ", 1)[0]
            ln = side.rsplit(" ", 1)[-1] if " " in side else ""
            label = f"{short(team, 12)} {ln}"
            if hit:
                label = "★ " + label
                d.text((590, y), label, font=fit(d, label, FB, 22, 250, 13), fill=GOLD)
            else:
                d.text((590, y), label, font=fit(d, label, FB, 21, 250, 13), fill=TX)
            ou = r.get("lean_tot") or "-"
            d.text((850, y), ou, font=fit(d, ou, FR, 21, 180, 13), fill=TX if ou != "-" else MU)
        if p == total_pages - 1 and len(games) > per * pages:
            d.text((64, H - 112), f"+{len(games) - per * pages} more games at {SITE}", font=F(FR, 22), fill=MU)
        out.append(im)
    return out


def full_slate_image(rows, day, sport="CBB", rh=56):
    """One tall image: every game of a sport in tip-time order, our score, spread pick, O/U pick."""
    games = sorted([r for r in rows if r["sport"] == sport],
                   key=lambda r: (r.get("sort", 0), r["away"]))
    if not games:
        return None
    top, foot = 300, 110
    h = top + 40 + rh * len(games) + foot
    im = Image.new("RGB", (W, h), BG)
    d = ImageDraw.Draw(im)
    label = "COLLEGE BASKETBALL" if sport == "CBB" else "COLLEGE FOOTBALL"
    n_play = sum(bool(r["tier"]) for r in games)
    d.text((64, 60), f"THE ALGOHUB  ·  {day:%a %b} {day.day}".upper(), font=F(FB, 26), fill=MU)
    d.text((60, 96), label, font=fit(d, label, FC, 104, W - 128), fill=TX)
    d.text((64, 226), f"every game, every pick  ·  {len(games)} games  ·  ★ = official play ({n_play})",
           font=F(FR, 26), fill=GOLD)
    d.line((64, 276, W - 64, 276), fill=LINE, width=2)
    y0 = top
    for x, t in ((64, "TIP"), (170, "OUR SCORE"), (640, "SPREAD PICK"), (880, "O/U")):
        d.text((x, y0), t, font=F(FB, 18), fill=MU)
    for i, r in enumerate(games):
        y = y0 + 40 + i * rh
        hit = bool(r["tier"])
        if hit:
            d.rounded_rectangle((52, y - 8, W - 52, y + rh - 12), radius=10, fill=CARD)
            d.rounded_rectangle((52, y - 8, 58, y + rh - 12), radius=3, fill=TIER.get(r["tier"], GOLD))
        elif i % 2:
            d.rectangle((52, y - 8, W - 52, y + rh - 12), fill="#0f131a")
        d.text((70, y + 3), str(r["t"]).replace(" PM", "p").replace(" AM", "a"), font=F(FR, 19), fill=MU)
        pa, ph = slate._score(r)
        a_win = pa > ph
        fa, fh = F(FB if a_win else FR, 22), F(FB if not a_win else FR, 22)
        x = 170
        t1 = f"{short(r['away'], 15)} {pa}"
        d.text((x, y), t1, font=fa, fill=TX if a_win else MU)
        x += d.textlength(t1, font=fa)
        d.text((x, y), " @ ", font=F(FR, 20), fill=MU)
        x += d.textlength(" @ ", font=F(FR, 20))
        t2 = f"{short(r['home'], 15)} {ph}"
        fh2 = fh if x + d.textlength(t2, font=fh) < 625 else fit(d, t2, FB if not a_win else FR, 22, 625 - x, 13)
        d.text((x, y), t2, font=fh2, fill=TX if not a_win else MU)
        side = r["pick"] or r["side"] or ""
        if side:
            team, ln = (side.rsplit(" ", 1) + [""])[:2] if " " in side else (side, "")
            label = f"{short(team, 15)} {ln}"
            if hit:
                label = "★ " + label
            d.text((640, y), label, font=fit(d, label, FB, 21, 230, 13), fill=GOLD if hit else TX)
        else:
            d.text((640, y + 2), "no line", font=F(FR, 19), fill=MU)
        ou = r.get("lean_tot") or "-"
        d.text((880, y), ou, font=fit(d, ou, FR, 20, 150, 13), fill=TX if ou != "-" else MU)
    d.text((64, h - 70), HANDLE, font=F(FB, 28), fill=TX)
    f = F(FR, 22)
    d.text((W - 64 - d.textlength(SITE, font=f), h - 64), SITE, font=f, fill=MU)
    return im


def make(data, out_dirs, day=None):
    day = day or datetime.now(slate.ET).date()
    rows = slate.cfb_rows(data, day) + slate.cbb_rows(data, day)
    if not rows:
        return []
    imgs = [("plays.png", plays_image(rows, day))]
    imgs += [(f"picks_{i + 1}.png", im) for i, im in enumerate(scores_images(rows, day))]
    for sp in ("CBB", "CFB"):
        tall = full_slate_image(rows, day, sp)
        if tall is not None:
            imgs.append((f"{sp.lower()}_all.png", tall))
    made = []
    for od in out_dirs:
        od = Path(od)
        od.mkdir(parents=True, exist_ok=True)
        for name, im in imgs:
            im.save(od / name)
            made.append(od / name)
    return made


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    d = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.now(slate.ET).date()
    for p in make(here / "data", [here / "posts" / "slate" / d.isoformat()], d):
        print(p)
