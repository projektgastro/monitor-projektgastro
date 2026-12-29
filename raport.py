#!/usr/bin/env python3
# Raport dnia z monitora. Użycie: python3 raport.py [RRRR-MM-DD]  (domyślnie dziś). Zapisuje też RAPORT-RRRR-MM-DD.md.
import csv, os, sys, datetime as dt, collections, json
TU = os.path.dirname(os.path.abspath(__file__))
dzien = sys.argv[1] if len(sys.argv) > 1 else dt.date.today().isoformat()
p = os.path.join(TU, "logi", dzien + ".csv")
if not os.path.exists(p): sys.exit(f"Brak danych z dnia {dzien} (monitor wtedy nie działał).")
wiersze = list(csv.DictReader(open(p, encoding="utf-8"), delimiter=";"))
po = collections.OrderedDict()
for r in wiersze: po.setdefault(r["strona"], []).append(r)
godziny = sorted({r["godzina"] for r in wiersze})
L = [f"# MONITOR: raport z dnia {dzien}", "",
     f"Sprawdzeń w ciągu dnia: {len(godziny)} (od {godziny[0]} do {godziny[-1]}), {len(po)} stron przy każdym sprawdzeniu.", ""]
awarie_dnia = []
L.append("| Strona | Działała | Średni czas | Najwolniej | Problemy |"); L.append("|---|---|---|---|---|")
for s, rs in po.items():
    ok = [r for r in rs if r["wynik"] == "OK"]; zle = [r for r in rs if r["wynik"] != "OK"]
    czasy = [int(r["czas_ms"]) for r in ok] or [0]
    proc = 100 * len(ok) / len(rs)
    probl = ", ".join(f'{r["godzina"]} {r["wynik"]}' for r in zle) or "brak"
    L.append(f"| {s} | {proc:.0f}% ({len(ok)}/{len(rs)}) | {sum(czasy)//len(czasy)} ms | {max(czasy)} ms | {probl} |")
    if zle: awarie_dnia.append(s)
L.append("")
aw = os.path.join(TU, "AWARIE.md")
d_pl = dt.date.fromisoformat(dzien).strftime("%d.%m.%Y")
wpisy = [l.strip() for l in open(aw, encoding="utf-8")] if os.path.exists(aw) else []
wpisy = [l for l in wpisy if d_pl in l]
L.append("## Awarie tego dnia"); L += (wpisy or ["Brak awarii. Wszystko działało przy każdym sprawdzeniu."]) ; L.append("")
stan = json.load(open(os.path.join(TU, "stan.json"))) if os.path.exists(os.path.join(TU, "stan.json")) else {}
teraz_zle = [k for k, v in stan.items() if not k.startswith("_") and v.get("wynik") != "OK"]
L.append("## Stan teraz"); L.append(f"Ostatnie sprawdzenie: {stan.get('_ostatnie_sprawdzenie', '?')}.")
L.append("Nie działa teraz: " + ", ".join(teraz_zle) if teraz_zle else "Wszystko działa.")
L.append(""); L.append("WNIOSEK: " + ("były problemy z: " + ", ".join(awarie_dnia) + ". Sprawdź, czy reklamy wydawały wtedy pieniądze." if awarie_dnia else ("były awarie (patrz wyżej). Sprawdź, czy reklamy wydawały wtedy pieniądze." if wpisy else "dzień bez problemów.")))
txt = "\n".join(L); open(os.path.join(TU, f"RAPORT-{dzien}.md"), "w", encoding="utf-8").write(txt + "\n"); print(txt)
