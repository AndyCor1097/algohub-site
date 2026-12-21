"""Today's slate: every CFB + CBB game with our projected score, the line, the side the model likes,
and whether it clears the bar to be a real play. Built into public/slate/ by build_site.build().
Run alone to preview:  python slate.py   (writes slate_preview.html next to this file)"""
import html
import json
import math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ET = timezone(timedelta(hours=-5))
e = html.escape


def _num(x):
    try:
        x = float(x)
        return None if math.isnan(x) else x
    except (TypeError, ValueError):
        return None


def _ln(x):
    return "PK" if x is None or abs(x) < 0.25 else f"{x:+g}"


def _game(sport, t, away, home, sp, tot, pa, ph, ptot, tier, pick, note=""):
    """sp = home spread. Returns a row dict with the model's side even when it isn't a play."""
    margin = ph - pa
    side = edge = None
    if sp is not None:
        x = margin + sp                       # >0: home covers by x
        edge = abs(x)
        side = f"{home} {_ln(sp)}" if x > 0 else f"{away} {_ln(-sp)}"
    lean_tot = None
    if tot is not None and ptot is not None and abs(ptot - tot) >= 0.5:
        lean_tot = f"{'Over' if ptot > tot else 'Under'} {tot:g}"
    return dict(sport=sport, t=t, away=away, home=home, sp=sp, tot=tot, pa=pa, ph=ph, ptot=ptot,
                side=side, edge=edge, tier=(tier or "").strip(), pick=(pick or "").strip(), note=note,
                lean_tot=lean_tot)


def cbb_rows(data, day):
    f = Path(data) / "cbb" / f"cbb_{day.isoformat()}.csv"
    if not f.exists():
        return []
    d = pd.read_csv(f)
    out = []
    for r in d.itertuples():
        pa, ph = _num(r.proj_away), _num(r.proj_home)
        if pa is None or ph is None:
            continue
        tier = r.sp_tier if isinstance(r.sp_tier, str) else ""
        out.append(_game("CBB", str(r.start_et), r.away_name, r.home_name, _num(r.spread), _num(r.total),
                         pa, ph, _num(getattr(r, "pred_total", None)) or pa + ph, tier,
                         r.sp_pick if tier and isinstance(r.sp_pick, str) else "",
                         r.outs if isinstance(getattr(r, "outs", None), str) else ""))
        out[-1]["sort"] = _num(getattr(r, "sort_t", 0)) or 0
    return out


def cfb_rows(data, day):
    files = sorted((Path(data) / "cfb").glob("predictions_week*.json"),
                   key=lambda p: int("".join(c for c in p.stem if c.isdigit()) or 0), reverse=True)
    out, seen = [], set()
    for f in files[:2]:
        try:
            games = json.loads(f.read_text(encoding="utf-8"))
            games = games.get("games", games) if isinstance(games, dict) else games
        except Exception:
            continue
        for g in games:
            ts = g.get("commence_time") or g.get("start_date")
            try:
                k = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
                k = (k if k.tzinfo else k.replace(tzinfo=timezone.utc)).astimezone(ET)
            except Exception:
                continue
            key = (g.get("away_team"), g.get("home_team"))
            if k.date() != day or key in seen:
                continue
            seen.add(key)
            pa, ph = _num(g.get("pred_away")), _num(g.get("pred_home"))
            if pa is None or ph is None:
                continue
            # use the unrounded margin for the side; show rounded scores
            pm = _num(g.get("pred_margin"))
            if pm is not None:
                mid = (pa + ph) / 2
                pa, ph = mid - pm / 2, mid + pm / 2
            lab = (g.get("edge_label") or "")
            tier = next((t for t in ("STRONG", "EDGE", "LEAN") if t in lab), "")
            note = " · ".join(x for x in (("Out: " + g["optouts"]) if g.get("optouts") else "",) if x)
            row = _game("CFB", f"{k.hour % 12 or 12}:{k.minute:02d} {'AM' if k.hour < 12 else 'PM'}", g["away_team"],
                        g["home_team"], _num(g.get("book_spread")), _num(g.get("book_total")), pa, ph,
                        _num(g.get("pred_total")), tier, "", note)
            if tier and row["side"]:
                row["pick"] = row["side"]
            row["sort"] = k.hour * 100 + k.minute
            out.append(row)
    return out


TIER_CLASS = {"HAMMER": "t3", "STRONG": "t3", "PLAY": "t2", "EDGE": "t2", "LEAN": "t1"}
BAR = {"CFB": "LEAN 2+ pts · EDGE 4+ · STRONG 7+", "CBB": "LEAN 5+ pts · PLAY 6+ · HAMMER 8+ (dogs get their own rule)"}

CSS = """<style>
.sl{max-width:860px;margin:0 auto;padding:8px 12px 40px;color:#e8ecf2;font-family:Inter,system-ui,sans-serif}
.sl h1{font-size:26px;margin:14px 0 2px}.sl .sub{color:#8a94a6;font-size:13px;margin-bottom:14px}
.sl h2{font-size:18px;margin:26px 0 8px;display:flex;justify-content:space-between;align-items:baseline}
.sl h2 small{font-size:12px;color:#8a94a6;font-weight:500}
.sl .plays{background:#141a23;border:1px solid #f2b13455;border-radius:12px;padding:12px 14px;margin:10px 0}
.sl .plays b{color:#f2b134}.sl .plays li{margin:4px 0;list-style:none}.sl .plays ul{padding:0;margin:6px 0 0}
.sl .g{display:grid;grid-template-columns:64px 1fr 92px 1fr;gap:8px;align-items:center;padding:10px 12px;
 border-bottom:1px solid #1e2632;font-size:14px}
.sl .g.hit{background:#141a23;border-left:3px solid #f2b134}
.sl .tm{color:#8a94a6;font-size:12px}.sl .mu div{line-height:1.35}.sl .sc{font-weight:700;text-align:right}
.sl .proj{text-align:center;font-variant-numeric:tabular-nums}.sl .proj b{font-size:16px}
.sl .proj small,.sl .why small{display:block;color:#8a94a6;font-size:11px}
.sl .why{text-align:right}.sl .why .dim{color:#8a94a6}
.sl .tag{display:inline-block;font-size:11px;font-weight:800;padding:2px 7px;border-radius:6px;margin-left:6px}
.sl .t1{background:#2a3242;color:#cfd6e2}.sl .t2{background:#1f4d36;color:#7ee2a8}.sl .t3{background:#5a3d0c;color:#f2b134}
.sl .note{color:#e0a060;font-size:11px}
.sl textarea{width:100%;min-height:150px;background:#0f141b;color:#e8ecf2;border:1px solid #2a3242;border-radius:8px;
 padding:10px;font:13px ui-monospace,monospace}
.sl button{background:#f2b134;color:#0b0e13;border:0;border-radius:8px;padding:8px 14px;font-weight:800;cursor:pointer;margin-top:6px}
@media(max-width:600px){.sl .g{grid-template-columns:1fr 84px;}.sl .tm{grid-column:1/3}.sl .why{grid-column:1/3;text-align:left}}
</style>"""


def _score(r):
    pa, ph = round(r["pa"]), round(r["ph"])
    if pa == ph:                                   # never show a tie: nudge the projected winner
        pa, ph = (pa + 1, ph) if r["pa"] > r["ph"] else (pa, ph + 1)
    return pa, ph


def _day(d, long=False):                           # Windows strftime has no %-d
    return f"{d:%A, %B} {d.day}" if long else f"{d:%a %b} {d.day}"


def _row_html(r):
    hit = bool(r["tier"])
    pa, ph = _score(r)
    line = f"{e(r['home'])} {_ln(r['sp'])}" if r["sp"] is not None else "no line"
    if r["tot"] is not None:
        line += f" · O/U {r['tot']:g}"
    if hit:
        why = f"<b>★ {e(r['pick'] or r['side'])}</b><span class='tag {TIER_CLASS.get(r['tier'], 't1')}'>{e(r['tier'])}</span>"
        why += f"<small>{r['edge']:.1f} pts of edge</small>" if r["edge"] is not None else ""
    elif r["side"]:
        why = f"<b>{e(r['side'])}</b><small>{r['edge']:.1f} pts off the line (not an official play)</small>"
    else:
        why = "<span class='dim'>no line yet</span>"
    if r.get("lean_tot"):
        why += f"<small>O/U: <b>{e(r['lean_tot'])}</b> (we have {r['ptot']:.0f})</small>" if r.get("ptot") else f"<small>O/U: {e(r['lean_tot'])}</small>"
    note = f"<div class='note'>{e(r['note'])}</div>" if r["note"] else ""
    return f"""<div class="g{' hit' if hit else ''}"><div class="tm">{e(r['t'])}</div>
<div class="mu"><div>{e(r['away'])}</div><div>@ {e(r['home'])}</div>{note}</div>
<div class="proj"><b>{pa}-{ph}</b><small>{line}</small></div>
<div class="why">{why}</div></div>"""


def body(data, day=None):
    day = day or datetime.now(ET).date()
    sections, post = [], []
    for sport, rows in (("CFB", cfb_rows(data, day)), ("CBB", cbb_rows(data, day))):
        if not rows:
            continue
        rows.sort(key=lambda r: (r.get("sort", 0), r["away"]))
        plays = [r for r in rows if r["tier"]]
        order = {"HAMMER": 0, "STRONG": 0, "PLAY": 1, "EDGE": 1, "LEAN": 2}
        plays.sort(key=lambda r: (order.get(r["tier"], 3), -(r["edge"] or 0)))
        lst = "".join(
            f"<li><b>{e(r['pick'] or r['side'])}</b> <span class='tag {TIER_CLASS.get(r['tier'], 't1')}'>{e(r['tier'])}</span>"
            f" <span class='tm'>proj {e(r['away'])} {_score(r)[0]}, {e(r['home'])} {_score(r)[1]}</span></li>"
            for r in plays) or "<li class='tm'>No games clear the bar today.</li>"
        sections.append(f"""<h2>{'College Football' if sport == 'CFB' else 'College Basketball'}
<small>{len(rows)} games · {len(plays)} plays</small></h2>
<div class="plays"><b>{sport} plays</b> <span class="tm">({BAR[sport]})</span><ul>{lst}</ul></div>
{''.join(_row_html(r) for r in rows)}""")
        picks = [r for r in rows if r["side"]]
        if picks:
            post.append(f"{sport}:")
            for r in picks:
                pa, ph = _score(r)
                star = f"⭐ {r['tier']} " if r["tier"] else ""
                ou = f" | {r['lean_tot']}" if r.get("lean_tot") else ""
                post.append(f"{star}{r['pick'] or r['side']}{ou}  ({r['away']} {pa}-{ph} {r['home']})")
            post.append("")
    if not sections:
        return CSS + f"<div class='sl'><h1>Today's slate</h1><div class='sub'>No CFB or CBB games on {_day(day)}.</div></div>"
    post_txt = "\n".join([f"🎯 The AlgoHub | {_day(day)} | every game, every pick", "⭐ = official play", ""] + post
                         + ["Full slate: thealgohub.com/slate/"])
    return CSS + f"""<div class="sl"><h1>Today's slate</h1>
<div class="sub">{_day(day, True)} · every game, every pick off our projected score · ⭐ gold rows are the official plays</div>
<div class="sub">Why isn't every game a play? The model misses the final margin by ~11 pts on average, so a 1-3 pt
gap between our number and the line is mostly noise (backtested: ~50% ATS). The edge only beats the vig once it's big.</div>
{''.join(sections)}
<h2>Post it <small>copy and paste</small></h2>
<textarea id="slpost" readonly>{e(post_txt)}</textarea>
<button onclick="navigator.clipboard.writeText(document.getElementById('slpost').value);this.textContent='Copied'">Copy</button>
</div>"""


if __name__ == "__main__":
    import sys
    here = Path(__file__).parent
    d = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else None
    (here / "slate_preview.html").write_text(
        "<!doctype html><meta charset=utf-8><body style='background:#0b0e13;margin:0'>" + body(here / "data", d),
        encoding="utf-8")
    print("wrote slate_preview.html")
