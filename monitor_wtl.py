#!/usr/bin/env python3
# MONITOR sklepu (29.12.2026): co 15 min sprawdza platformę WTL (koszyki) i landingi.
# Zapis: logi/RRRR-MM-DD.csv (każde sprawdzenie), AWARIE.md (początek/koniec awarii), stan.json.
# Wersja chmurowa (GitHub Actions): powiadomienie na telefon (ntfy; WhatsApp gdy będzie klucz) przy awarii i po powrocie. Tylko czyta strony, niczego nie zmienia.
import csv, json, os, subprocess, time, urllib.request, urllib.parse, datetime as dt
from zoneinfo import ZoneInfo
TU = os.path.dirname(os.path.abspath(__file__))
STRONY = [
    ("WTL strona główna",          "https://platforma.projektgastro.pl/next/public/", 2000),
    ("WTL koszyk Planer (reklamy)",    "https://platforma.projektgastro.pl/s/planer-marketingowy-2027.html", 2000),
    ("WTL koszyk Kalendarz (reklamy)", "https://platforma.projektgastro.pl/s/kalendarz-menedzera-2027.html", 2000),
    ("WTL koszyk Planer (newsletter)", "https://platforma.projektgastro.pl/s/planer-marketingowy-202757.html", 2000),
    ("WTL koszyk Kalendarz (newsletter)", "https://platforma.projektgastro.pl/s/kalendarz-menedzera-202758.html", 2000),
    ("Landing Planer",             "https://projektgastro.pl/planer-marketingowy/", 2000),
    ("Landing Kalendarz",          "https://projektgastro.pl/kalendarz-menedzera/", 2000),
]
def sprawdz(url, min_b):
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh) monitor-projektgastro"})
        with urllib.request.urlopen(req, timeout=25) as r:
            b = r.read(); kod = r.status
    except urllib.error.HTTPError as e:
        b = b""; kod = e.code
    except Exception as e:
        return 0, 0, int((time.time()-t0)*1000), type(e).__name__
    ms = int((time.time()-t0)*1000)
    ok = kod == 200 and len(b) >= min_b
    return kod, len(b), ms, "OK" if ok else ("PUSTA STRONA" if kod == 200 else f"BŁĄD {kod}")
_h = dt.datetime.now(ZoneInfo("Europe/Warsaw")).hour
NOC = _h >= 23 or _h < 7   # decyzja Zuzy 29.12: w nocy bez wibracji i dźwięku
def powiadom(tytul, tekst):
    topic = os.environ.get("NTFY_TOPIC")
    if topic:                                   # powiadomienie na telefon (aplikacja ntfy)
        try:
            req = urllib.request.Request("https://ntfy.sh/" + topic, data=tekst.encode("utf-8"),
                  headers={"Title": tytul,  # nagłówek HTTP: tylko ASCII, stąd tytuły bez polskich znaków
                           "Priority": "low" if NOC else ("urgent" if "NIE" in tytul else "default"),  # 23:00-7:00 po cichu
                           "Tags": "rotating_light" if "NIE" in tytul else "white_check_mark"})
            print("ntfy:", urllib.request.urlopen(req, timeout=30).status)
        except Exception as e: print("ntfy błąd:", e)
    tel, key = os.environ.get("WA_PHONE"), os.environ.get("WA_APIKEY")
    if tel and key:                             # WhatsApp (CallMeBot), gdy będzie klucz
        q = urllib.parse.urlencode({"phone": tel, "text": f"*{tytul}*\n{tekst}", "apikey": key})
        try: print("WhatsApp:", urllib.request.urlopen("https://api.callmebot.com/whatsapp.php?" + q, timeout=30).status)
        except Exception as e: print("WhatsApp błąd:", e)
teraz = dt.datetime.now(ZoneInfo("Europe/Warsaw")).replace(tzinfo=None)
stan_p = os.path.join(TU, "stan.json")
stan = json.load(open(stan_p)) if os.path.exists(stan_p) else {}
log_p = os.path.join(TU, "logi", teraz.strftime("%Y-%m-%d") + ".csv")
nowy = not os.path.exists(log_p)
padly, wrocily = [], []
with open(log_p, "a", newline="", encoding="utf-8") as f:
    w = csv.writer(f, delimiter=";")
    if nowy: w.writerow(["godzina", "strona", "kod", "bajty", "czas_ms", "wynik"])
    for nazwa, url, min_b in STRONY:
        kod, n, ms, wynik = sprawdz(url, min_b)
        if wynik != "OK":                      # druga próba po 20 s, żeby nie alarmować przy chwilowym zrywie
            time.sleep(20); kod, n, ms, wynik = sprawdz(url, min_b)
        w.writerow([teraz.strftime("%H:%M"), nazwa, kod, n, ms, wynik])
        poprz = stan.get(nazwa, {}).get("wynik", "OK")
        if wynik != "OK" and poprz == "OK":
            stan[nazwa] = {"wynik": wynik, "od": teraz.isoformat(timespec="minutes")}
            padly.append(f"{nazwa}: {wynik}")
            open(os.path.join(TU, "AWARIE.md"), "a", encoding="utf-8").write(f"- {teraz:%d.%m.%Y %H:%M} START awarii: {nazwa} ({wynik}) {url}\n")
        elif wynik == "OK" and poprz != "OK":
            od = dt.datetime.fromisoformat(stan[nazwa]["od"]); minuty = int((teraz - od).total_seconds() // 60)
            stan[nazwa] = {"wynik": "OK"}
            wrocily.append(f"{nazwa} (awaria ok. {minuty} min)")
            open(os.path.join(TU, "AWARIE.md"), "a", encoding="utf-8").write(f"- {teraz:%d.%m.%Y %H:%M} KONIEC awarii: {nazwa}, trwała ok. {minuty} min\n")
        elif wynik == "OK":
            stan[nazwa] = {"wynik": "OK"}
if padly: powiadom("MONITOR: NIE DZIALA", "\n".join(padly) + "\nSprawdź i ewentualnie zatrzymaj reklamy.")
if wrocily: powiadom("MONITOR: znowu dziala", "\n".join(wrocily))
stan["_ostatnie_sprawdzenie"] = teraz.isoformat(timespec="minutes")
json.dump(stan, open(stan_p, "w"), ensure_ascii=False, indent=1)
print(teraz.strftime("%H:%M"), "sprawdzone", len(STRONY))
