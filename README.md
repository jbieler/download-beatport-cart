# Beatport Cart Extractor

Loggt sich bei Beatport ein und schreibt die Direktlinks aller Tracks im
Warenkorb in eine Textdatei – eine URL pro Zeile.

## Voraussetzungen

- macOS (Apple Silicon oder Intel)
- Internetverbindung

## Installation (einmalig)

```bash
cd ~/download-beatport-cart
./install.sh
```

Das Skript:
- installiert Homebrew (falls nötig) und Python 3,
- erstellt ein virtuelles Python-Environment unter `venv/`,
- installiert die Abhängigkeiten (`playwright`, `python-dotenv`),
- lädt den Chromium-Browser für Playwright nach `.browsers/`,
- legt eine `.env`-Datei aus `.env.example` an.

## Konfiguration

Zugangsdaten in `.env` eintragen:

```ini
BEATPORT_EMAIL=dein_benutzername_oder_email
BEATPORT_PASSWORD=dein_passwort
```

> `BEATPORT_EMAIL` akzeptiert den Beatport-Benutzernamen **oder** die E-Mail.
> Die `.env` wird nicht eingecheckt (steht in `.gitignore`).

## Verwendung

```bash
./run.sh
```

Ergebnis: `cart_tracks.txt` im Projektverzeichnis, z. B.

```
https://www.beatport.com/track/next-to-me-feat-kelo/17195324
https://www.beatport.com/track/mesmerized/18640520
...
```

## Wie es funktioniert

1. **Login** – öffnet `beatport.com`, lehnt nicht-essenzielle Cookies ab und
   klickt „Anmelden". Der Login selbst läuft auf `account.beatport.com`
   (OAuth). Dort werden Benutzername und Passwort eingetragen und „Continue"
   geklickt; danach erfolgt der Rücksprung zu `beatport.com`.
2. **Extraktion** – öffnet den Warenkorb und liest die Track-Links **nur** aus
   den Warenkorb-Zeilen (erkennbar am Format-Dropdown MP3/WAV). Empfehlungen
   weiter unten auf der Seite werden ignoriert.
3. **Speichern** – schreibt jede eindeutige Track-URL in `cart_tracks.txt`.

Der Browser startet **sichtbar**, damit Captchas oder 2FA bei Bedarf manuell
gelöst werden können.

## Fehlersuche

Bei Problemen legt das Programm Screenshots im Projektverzeichnis ab, z. B.:

- `debug_login_link_not_found.png` – „Anmelden" wurde nicht gefunden
- `debug_login_form_not_found.png` – Login-Felder nicht gefunden
- `debug_login_failed.png` – Login wurde abgelehnt (falsche Zugangsdaten?)
- `debug_cart_empty.png` – keine Warenkorb-Zeilen gefunden
- `debug_unexpected_error.png` – sonstiger Fehler

## Dateien

| Datei              | Zweck                                            |
|--------------------|--------------------------------------------------|
| `install.sh`       | Einmalige Installation                           |
| `run.sh`           | Startet das Programm (reicht Switches durch)     |
| `main.py`          | Programmlogik                                    |
| `requirements.txt` | Python-Abhängigkeiten                            |
| `.env`             | Zugangsdaten (nicht eingecheckt)                 |
| `.env.example`     | Vorlage für `.env`                               |
| `cart_tracks.txt`  | Ergebnis (nicht eingecheckt)                     |
