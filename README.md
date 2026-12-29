# Monitor sklepu Projekt Gastro

Co 15 minut (GitHub Actions) sprawdza, czy działa platforma WTL (koszyki) i landingi projektgastro.pl.
Logi: `logi/RRRR-MM-DD.csv`, awarie: `AWARIE.md`, raport dnia: `python3 raport.py [RRRR-MM-DD]`.
Przy awarii i po powrocie wysyła powiadomienie na telefon przez ntfy (sekret `NTFY_TOPIC`), opcjonalnie WhatsApp (`WA_PHONE`, `WA_APIKEY`). Repo zawiera tylko stan publicznych stron.
