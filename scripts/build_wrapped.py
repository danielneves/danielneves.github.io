#!/usr/bin/env python3
"""Gera media/lastfm/wrapped-2026.json a partir de scrobbles individuais.

Uso:
  python3 scripts/build_wrapped.py /caminho/backup.csv [--genres genres.json]

O CSV precisa das colunas uts, artist, album, track (formato do export
danielnbl). O arquivo media/lastfm/plays.json do repositorio e incorporado
com deduplicacao por minuto + artista + faixa. Agrupamento sempre no fuso
America/Fortaleza. Nenhuma estatistica e inventada: a cobertura real dos
dados vai registrada no JSON gerado.
"""
from __future__ import annotations
import argparse, collections, csv, datetime, json, math
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Fortaleza")
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "media" / "lastfm"
YEAR = 2026
COMPARE_YEARS = [2024, 2025, 2026]
MONTH_NAMES = ["janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro"]

def load_rows(csv_path: Path):
    rows = []
    with csv_path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            dt = datetime.datetime.fromtimestamp(int(r["uts"]), TZ)
            rows.append({"dt": dt, "artist": r["artist"].strip(), "album": (r.get("album") or "").strip(),
                         "track": r["track"].strip(), "src": "backup_csv"})
    seen = {(r["dt"].strftime("%Y-%m-%dT%H:%M"), r["artist"].lower(), r["track"].lower()) for r in rows}
    added = 0
    plays_file = DATA / "plays.json"
    if plays_file.exists():
        for p in json.loads(plays_file.read_text(encoding="utf-8")).get("plays", []):
            dt = datetime.datetime.fromisoformat(p["played_at"])
            key = (dt.strftime("%Y-%m-%dT%H:%M"), p["artist"].lower(), p["track"].lower())
            if key in seen:
                continue
            seen.add(key); added += 1
            rows.append({"dt": dt, "artist": p["artist"].strip(), "album": (p.get("album") or "").strip(),
                         "track": p["track"].strip(), "src": "repo_plays"})
    rows.sort(key=lambda r: r["dt"])
    return rows, added

def cover_map():
    covers = {}
    for f in sorted(DATA.glob("20*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        for a in d.get("albums", []):
            if a.get("image"):
                covers[(a["artist"].lower(), a["name"].lower())] = a["image"]
    plays_file = DATA / "plays.json"
    if plays_file.exists():
        for p in json.loads(plays_file.read_text(encoding="utf-8")).get("plays", []):
            if p.get("image") and p.get("album"):
                covers.setdefault((p["artist"].lower(), p["album"].lower()), p["image"])
    extra = DATA / "covers-wrapped.json"
    if extra.exists():
        for key, val in json.loads(extra.read_text(encoding="utf-8")).items():
            artist, _, album = key.partition("|")
            covers[(artist.lower(), album.lower())] = val["image"]
    return covers

def cnt(rs, key):
    return collections.Counter(key(r) for r in rs)

def pct(part, total):
    return round(part / total * 100, 1) if total else 0.0

def year_rows(rows, y, cutoff=None):
    rs = [r for r in rows if r["dt"].year == y]
    if cutoff:
        rs = [r for r in rs if (r["dt"].month, r["dt"].day) <= cutoff]
    return rs

def top_track(rs):
    c = cnt(rs, lambda r: (r["artist"], r["track"]))
    if not c:
        return None
    (artist, track), n = c.most_common(1)[0]
    albums = cnt([r for r in rs if r["artist"] == artist and r["track"] == track], lambda r: r["album"])
    return {"artist": artist, "track": track, "album": albums.most_common(1)[0][0] if albums else "", "plays": n}

def top_album(rs):
    c = cnt([r for r in rs if r["album"]], lambda r: (r["artist"], r["album"]))
    if not c:
        return None
    (artist, album), n = c.most_common(1)[0]
    return {"artist": artist, "album": album, "plays": n}

def year_summary(rows, y, cutoff, covers):
    rs = year_rows(rows, y, cutoff)
    start = datetime.date(y, 1, 1)
    end = datetime.date(y, cutoff[0], cutoff[1]) if cutoff else datetime.date(y, 12, 31)
    days = (end - start).days + 1
    months = cnt(rs, lambda r: r["dt"].month)
    peak_m, peak_n = months.most_common(1)[0]
    artists = cnt(rs, lambda r: r["artist"])
    total = len(rs)
    entropy = -sum(v/total * math.log2(v/total) for v in artists.values()) if total else 0
    ta = top_album(rs)
    return {
        "year": y, "total": total, "days_in_period": days,
        "per_day": round(total / days, 1) if days else 0,
        "unique_artists": len(artists),
        "unique_tracks": len({(r["artist"], r["track"]) for r in rs}),
        "unique_albums": len({(r["artist"], r["album"]) for r in rs if r["album"]}),
        "peak_month": {"month": peak_m, "name": MONTH_NAMES[peak_m-1], "plays": peak_n},
        "top_artist": {"name": artists.most_common(1)[0][0], "plays": artists.most_common(1)[0][1]},
        "top_track": top_track(rs),
        "top_album": {**ta, "image": covers.get((ta["artist"].lower(), ta["album"].lower()), "")} if ta else None,
        "top10_artist_share_pct": pct(sum(v for _, v in artists.most_common(10)), total),
        "effective_artists": round(2 ** entropy),
        "monthly_totals": [months.get(m, 0) for m in range(1, 13)],
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--genres", default="")
    args = ap.parse_args()
    rows, added = load_rows(Path(args.csv))
    covers = cover_map()
    rs = year_rows(rows, YEAR)
    total = len(rs)
    last = rs[-1]["dt"]
    cutoff = (last.month, last.day)
    first_seen = {}
    for r in rows:
        first_seen.setdefault(r["artist"], r["dt"])

    artists_c = cnt(rs, lambda r: r["artist"])
    artist_month = cnt(rs, lambda r: (r["artist"], r["dt"].month))
    album_c = cnt([r for r in rs if r["album"]], lambda r: (r["artist"], r["album"]))
    # meses em que cada album esteve no top 10 mensal de albuns
    album_top10_months = collections.Counter()
    for m in range(1, 13):
        mc = cnt([r for r in rs if r["dt"].month == m and r["album"]], lambda r: (r["artist"], r["album"]))
        for key, _ in mc.most_common(10):
            album_top10_months[key] += 1
    def artist_image(name):
        mine = [(n, alb) for (art, alb), n in album_c.items() if art == name]
        if not mine:
            return ""
        alb = max(mine)[1]
        return covers.get((name.lower(), alb.lower()), "")
    top_artists = []
    for name, n in artists_c.most_common(10):
        top_artists.append({"name": name, "plays": n, "share_pct": pct(n, total),
                            "monthly": [artist_month.get((name, m), 0) for m in range(1, 13)],
                            "image": artist_image(name),
                            "first_seen_in_dataset": first_seen[name].date().isoformat()})
    track_c = cnt(rs, lambda r: (r["artist"], r["track"]))
    top_tracks = []
    for (artist, track), n in track_c.most_common(10):
        albums = cnt([r for r in rs if r["artist"] == artist and r["track"] == track], lambda r: r["album"])
        album = albums.most_common(1)[0][0] if albums else ""
        top_tracks.append({"artist": artist, "track": track, "album": album, "plays": n,
                           "share_pct": pct(n, total),
                           "image": covers.get((artist.lower(), album.lower()), "")})
    top_albums = []
    for (artist, album), n in album_c.most_common(10):
        months_active = sorted({r["dt"].month for r in rs if r["artist"] == artist and r["album"] == album})
        top_albums.append({"artist": artist, "album": album, "plays": n, "share_pct": pct(n, total),
                           "months_active": months_active,
                           "months_in_monthly_top10": album_top10_months.get((artist, album), 0),
                           "image": covers.get((artist.lower(), album.lower()), "")})

    monthly = []
    for m in range(1, 13):
        mr = [r for r in rs if r["dt"].month == m]
        if not mr:
            continue
        ac = cnt(mr, lambda r: r["artist"])
        top_a, top_a_n = ac.most_common(1)[0]
        new_artists = [a for a in ac if first_seen[a].year == YEAR and first_seen[a].month == m]
        days_c = cnt(mr, lambda r: r["dt"].date())
        peak_day, peak_day_n = days_c.most_common(1)[0]
        monthly.append({
            "month": m, "name": MONTH_NAMES[m-1], "total": len(mr),
            "partial": m == last.month and last.day < 28,
            "top_artist": {"name": top_a, "plays": top_a_n, "share_pct": pct(top_a_n, len(mr))},
            "top_track": top_track(mr), "top_album": top_album(mr),
            "unique_artists": len(ac),
            "new_artists_in_dataset": len(new_artists),
            "peak_day": {"date": peak_day.isoformat(), "plays": peak_day_n},
        })

    # comparacao equivalente e evolucao de artistas
    comparison = [year_summary(rows, y, cutoff, covers) for y in COMPARE_YEARS]
    full_years = {str(y): year_summary(rows, y, None, covers) for y in (2024, 2025)}
    per_year_artist = {y: cnt(year_rows(rows, y, cutoff), lambda r: r["artist"]) for y in COMPARE_YEARS}
    focus = []
    seen_names = []
    for y in COMPARE_YEARS:
        for name, _ in per_year_artist[y].most_common(8):
            if name not in seen_names:
                seen_names.append(name)
    for name in seen_names:
        focus.append({"name": name, "plays_by_year": {str(y): per_year_artist[y].get(name, 0) for y in COMPARE_YEARS}})
    focus.sort(key=lambda x: -x["plays_by_year"][str(YEAR)])

    # fora da curva
    month_totals = {m["month"]: m["total"] for m in monthly}
    album_month = cnt([r for r in rs if r["album"]], lambda r: (r["artist"], r["album"], r["dt"].month))
    (ba, bal, bm), bn = album_month.most_common(1)[0]
    track_month = cnt(rs, lambda r: (r["artist"], r["track"], r["dt"].month))
    (ta2, tt2, tm2), tn2 = track_month.most_common(1)[0]
    artist_share = sorted(((n / month_totals[m] * 100, a, m, n) for (a, m), n in artist_month.items() if n >= 40), reverse=True)
    new26 = sorted(((artists_c[a], a, first_seen[a].date().isoformat()) for a in artists_c if first_seen[a].year == YEAR), reverse=True)
    c_prev = per_year_artist[2025]
    faded = sorted(((c_prev[a], artists_c.get(a, 0), a) for a in c_prev if c_prev[a] >= 150), key=lambda x: x[1] / x[0])[:6]
    by_track = collections.defaultdict(list)
    for r in rows:
        by_track[(r["artist"], r["track"])].append(r["dt"])
    returns = []
    for (artist, track), ds in by_track.items():
        for i in range(1, len(ds)):
            gap = (ds[i] - ds[i-1]).days
            if gap >= 180 and ds[i].year == YEAR:
                after = sum(1 for d in ds if d >= ds[i] and d.year == YEAR)
                returns.append({"artist": artist, "track": track, "gap_days": gap,
                                "returned_on": ds[i].date().isoformat(), "plays_after_return": after})
    returns.sort(key=lambda x: -x["plays_after_return"])
    # mes mais diferente (cosseno do vetor de artistas vs resto, meses cheios)
    full_months = [m["month"] for m in monthly if not m["partial"]]
    cosines = {}
    for m in full_months:
        v = cnt([r for r in rs if r["dt"].month == m], lambda r: r["artist"])
        rest = cnt([r for r in rs if r["dt"].month in full_months and r["dt"].month != m], lambda r: r["artist"])
        keys = set(v) | set(rest)
        dot = sum(v[k] * rest[k] for k in keys)
        cosines[m] = round(dot / (math.sqrt(sum(x*x for x in v.values())) * math.sqrt(sum(x*x for x in rest.values()))), 3)
    most_different = min(cosines, key=cosines.get)
    # consistencia: presente nos 12 meses com maior total
    consistent = []
    for name, n in artists_c.most_common(80):
        ms = [artist_month.get((name, m), 0) for m in range(1, 13)]
        consistent.append({"name": name, "plays": n, "months_present": sum(1 for x in ms if x > 0), "monthly": ms})
    consistent.sort(key=lambda x: (-x["months_present"], -x["plays"]))
    days_sorted = sorted({r["dt"].date() for r in rs})
    best = cur = 1; best_end = days_sorted[0]
    for i in range(1, len(days_sorted)):
        cur = cur + 1 if (days_sorted[i] - days_sorted[i-1]).days == 1 else 1
        if cur > best:
            best, best_end = cur, days_sorted[i]
    hours = cnt(rs, lambda r: r["dt"].hour)
    weekdays = cnt(rs, lambda r: r["dt"].weekday())
    peak_days = cnt(rs, lambda r: r["dt"].date()).most_common(5)

    genres = None
    if args.genres and Path(args.genres).exists():
        genres = build_genres(rows, Path(args.genres), cutoff)

    out = {
        "username": "danielnbl", "year": YEAR, "timezone": "America/Fortaleza",
        "generated_at": datetime.datetime.now(TZ).isoformat(timespec="seconds"),
        "coverage": {
            "dataset_first": rows[0]["dt"].isoformat(), "dataset_last": rows[-1]["dt"].isoformat(),
            "year_first": rs[0]["dt"].isoformat(), "year_last": last.isoformat(),
            "year_total": total, "added_from_repo_plays": added,
            "note": "2026 cobre 1 de janeiro até 21 de dezembro de 2026, às 17h22 (America/Fortaleza). Dezembro está parcial e os dias 22 a 31 de dezembro não estão nesta base. A comparação entre anos usa o mesmo período, 1 de janeiro a 21 de dezembro.",
            "history_note": "A base individual disponível começa em 31 de dezembro de 2023 à noite. Os anos de 2006 a 2023 do perfil não estão nesta análise.",
        },
        "comparison_equivalent_period": comparison,
        "full_years_reference": full_years,
        "artist_evolution": focus,
        "top_artists": top_artists, "top_tracks": top_tracks, "top_albums": top_albums,
        "monthly": monthly,
        "outliers": {
            "album_month_peak": {"artist": ba, "album": bal, "month": bm, "month_name": MONTH_NAMES[bm-1], "plays": bn,
                                 "share_of_month_pct": pct(bn, month_totals[bm])},
            "track_month_peak": {"artist": ta2, "track": tt2, "month": tm2, "month_name": MONTH_NAMES[tm2-1], "plays": tn2},
            "artist_dominated_month": {"artist": artist_share[0][1], "month": artist_share[0][2],
                                       "month_name": MONTH_NAMES[artist_share[0][2]-1],
                                       "plays": artist_share[0][3], "share_pct": round(artist_share[0][0], 1)},
            "biggest_discovery": {"artist": new26[0][1], "plays": new26[0][0], "first_seen_in_dataset": new26[0][2],
                                  "note": "Primeira aparição nesta base, que começa no fim de 2023. Não prova que foi a primeira escuta da vida."},
            "new_artists_top": [{"artist": a, "plays": n, "first_seen_in_dataset": d} for n, a, d in new26[:6]],
            "faded_from_2025": [{"artist": a, "plays_2025_equivalent": p, "plays_2026": c} for p, c, a in faded],
            "returns_after_gap": returns[:6],
            "most_different_month": {"month": most_different, "name": MONTH_NAMES[most_different-1],
                                     "cosine_vs_rest": cosines[most_different],
                                     "method": "Menor similaridade de cosseno entre o vetor de artistas do mês e o dos demais meses cheios."},
            "most_consistent": consistent[:5],
            "concentration": {f"top{n}_share_pct": pct(sum(v for _, v in artists_c.most_common(n)), total) for n in (1, 3, 5, 10, 20)},
            "streak": {"days": best, "ending": best_end.isoformat(), "active_days": len(days_sorted)},
            "peak_days": [{"date": d.isoformat(), "plays": n} for d, n in peak_days],
            "hours": [hours.get(h, 0) for h in range(24)],
            "weekdays_mon_first": [weekdays.get(d, 0) for d in range(7)],
        },
        "genres": genres,
    }
    dest = DATA / "wrapped-2026.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", dest, "year_total", total, "coverage_last", last.isoformat(), "added", added)

def build_genres(rows, genres_path, cutoff):
    g = json.loads(genres_path.read_text(encoding="utf-8"))
    cat = {}
    for a in g.get("artists", []):
        if a.get("grouped_category") and a["grouped_category"] != "sem classificação":
            cat[a["name"]] = a["grouped_category"]
    def dist(rs):
        c = collections.Counter()
        classified = 0
        reps = collections.defaultdict(collections.Counter)
        for r in rs:
            if r["artist"] in cat:
                c[cat[r["artist"]]] += 1; classified += 1
                reps[cat[r["artist"]]][r["artist"]] += 1
        return c, classified, reps
    rs = year_rows(rows, YEAR)
    c, classified, reps = dist(rs)
    top = [{"category": k, "plays": v, "share_of_classified_pct": pct(v, classified),
            "share_of_year_pct": pct(v, len(rs)),
            "representative_artists": [a for a, _ in reps[k].most_common(4)]}
           for k, v in c.most_common(10)]
    monthly = []
    cats = [t["category"] for t in top[:6]]
    for m in range(1, 13):
        mc, mclassified, _ = dist([r for r in rs if r["dt"].month == m])
        monthly.append({"month": m, "name": MONTH_NAMES[m-1], "classified": mclassified,
                        "by_category": {k: mc.get(k, 0) for k in cats}})
    by_year = {}
    for y in COMPARE_YEARS:
        yc, yclassified, _ = dist(year_rows(rows, y, cutoff))
        by_year[str(y)] = {"classified": yclassified,
                           "top": [{"category": k, "plays": v, "share_of_classified_pct": pct(v, yclassified)}
                                   for k, v in yc.most_common(8)]}
    return {
        "source": g.get("source"), "method": g.get("method"), "grouping_note": g.get("grouping_note"),
        "mapping": g.get("mapping"),
        "coverage": {"classified_plays": classified, "year_total": len(rs),
                     "classified_pct": pct(classified, len(rs)),
                     "artists_checked": (g.get("coverage") or {}).get("artists_checked")},
        "top_categories": top, "monthly_top6": monthly, "by_year_equivalent": by_year,
        "raw_genres_top_artists": [{"name": a["name"], "primary_genre": a.get("primary_genre"),
                                    "grouped_category": a.get("grouped_category"),
                                    "genres": a.get("genres", [])[:4], "source_url": a.get("source_url")}
                                   for a in g.get("artists", [])[:20]],
    }

if __name__ == "__main__":
    main()
