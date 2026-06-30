import argparse
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

HOME_URL = "https://www.beatport.com"
CART_URL = "https://www.beatport.com/cart"
OUTPUT_FILE = Path(__file__).parent / "cart_tracks.txt"
SCREENSHOT_DIR = Path(__file__).parent
# Persistentes Browser-Profil: behält Cloudflare-Freigabe (cf_clearance) + Login
PROFILE_DIR = Path(__file__).parent / ".browser_profile"
# Max. Wartezeit (Sekunden) auf manuelle Lösung der Cloudflare-Checkbox
CLOUDFLARE_MAX_WAIT = 300

# Header-Link bzw. Popup-Link der zum Login auf account.beatport.com führt
LOGIN_LINK_SELECTORS = [
    "text=/^\\s*Anmelden\\s*$/i",
    "text=/^\\s*Log\\s?in\\s*$/i",
    "text=/^\\s*Sign\\s?in\\s*$/i",
]

# Felder auf der account.beatport.com Login-Seite
USERNAME_SELECTORS = [
    "input[name='username']",
    "input[placeholder='Username' i]",
    "input[type='text']:not([type='password'])",
]
PASSWORD_SELECTORS = [
    "input[name='password']",
    "input[type='password']",
]
SUBMIT_SELECTORS = [
    "button[type='submit']",
    "button:has-text('Continue')",
    "button:has-text('Weiter')",
]


def save_screenshot(page, name):
    path = SCREENSHOT_DIR / f"debug_{name}.png"
    try:
        page.screenshot(path=str(path))
        print(f"    Screenshot gespeichert: {path}")
    except Exception:
        pass


def wait_and_fill(page, selectors, value, label):
    for selector in selectors:
        try:
            page.wait_for_selector(selector, state="visible", timeout=4000)
            page.fill(selector, value)
            print(f"    {label}: Selektor '{selector}'")
            return
        except PlaywrightTimeout:
            continue
    save_screenshot(page, "login_form_not_found")
    print(f"Fehler: Kein Eingabefeld für '{label}' gefunden. URL: {page.url}")
    sys.exit(1)


def click_first(page, selectors, label, timeout=4000):
    for selector in selectors:
        try:
            page.wait_for_selector(selector, state="visible", timeout=timeout)
            page.click(selector)
            print(f"    {label}: '{selector}' geklickt")
            return True
        except PlaywrightTimeout:
            continue
    return False


def dismiss_cookie_banner(page):
    # Datenschutzfreundlich: nur essenzielle Cookies
    for selector in [
        "button:has-text('Essential Only')",
        "button:has-text('Nur essenzielle')",
        "button#onetrust-reject-all-handler",
        "button:has-text('I Accept')",
    ]:
        try:
            page.click(selector, timeout=3000)
            print(f"    Cookie-Banner: '{selector}'")
            return
        except PlaywrightTimeout:
            continue


def is_cloudflare_challenge(page):
    """Erkennt die Cloudflare-'Just a moment...'-Challenge.

    Marker stammen aus der echten Challenge-Seite:
    - window._cf_chl_opt (eindeutig, existiert auf normalen Seiten nie)
    - Titel 'Just a moment...'
    - dynamisch eingefügtes /cdn-cgi/challenge-platform/-Script
    """
    try:
        return bool(page.evaluate(
            """() => {
                if (window._cf_chl_opt) return true;
                if (/just a moment/i.test(document.title || '')) return true;
                if (document.querySelector('script[src*="/cdn-cgi/challenge-platform/"]')) return true;
                return false;
            }"""
        ))
    except Exception:
        return False


def wait_through_cloudflare(page):
    """Wartet, bis eine evtl. Cloudflare-Challenge gelöst ist.

    Die Challenge zeigt eine interaktive Checkbox ('Verify you are human'),
    die manuell im sichtbaren Browserfenster angeklickt werden muss.
    """
    if not is_cloudflare_challenge(page):
        return
    print("\n" + "=" * 64)
    print("  CLOUDFLARE-PRÜFUNG ERKANNT")
    print("  >> Bitte klicke die Checkbox im geöffneten Browserfenster an. <<")
    print(f"  Das Skript wartet bis zu {CLOUDFLARE_MAX_WAIT}s auf dich...")
    print("=" * 64 + "\n")
    save_screenshot(page, "cloudflare_challenge")
    waited = 0
    while waited < CLOUDFLARE_MAX_WAIT:
        page.wait_for_timeout(2000)
        waited += 2
        if not is_cloudflare_challenge(page):
            print(f"==> Cloudflare-Prüfung bestanden (nach {waited}s).")
            page.wait_for_timeout(2500)  # echte Seite laden lassen
            return
    save_screenshot(page, "cloudflare_timeout")
    print(f"Fehler: Cloudflare-Prüfung nach {CLOUDFLARE_MAX_WAIT}s nicht gelöst.")
    sys.exit(1)


def is_logged_in(page):
    """Eingeloggt = Header zeigt kein 'Anmelden' mehr."""
    try:
        page.wait_for_timeout(500)
        count = page.evaluate(
            "() => Array.from(document.querySelectorAll('a,button')).filter(e => /^\\s*(Anmelden|Log\\s?in|Sign\\s?in)\\s*$/i.test(e.textContent||'')).length"
        )
        return count == 0
    except Exception:
        return False


def login(page, email, password):
    print("==> Öffne Beatport...")
    page.goto(HOME_URL, wait_until="domcontentloaded")
    page.wait_for_timeout(2500)
    wait_through_cloudflare(page)

    dismiss_cookie_banner(page)
    page.wait_for_timeout(500)

    if is_logged_in(page):
        print("==> Bereits eingeloggt.")
        return

    print("==> Klicke 'Anmelden'...")
    if not click_first(page, LOGIN_LINK_SELECTORS, "Login-Link"):
        save_screenshot(page, "login_link_not_found")
        print(f"Fehler: 'Anmelden' nicht gefunden. URL: {page.url}")
        sys.exit(1)

    # Login-Formular liegt auf account.beatport.com
    print("==> Warte auf Login-Seite (account.beatport.com)...")
    try:
        page.wait_for_url("**account.beatport.com/**", timeout=15000)
    except PlaywrightTimeout:
        print(f"    Hinweis: URL nicht gewechselt, fahre fort. URL: {page.url}")
    wait_through_cloudflare(page)
    page.wait_for_selector("input[type='password']", timeout=15000)

    print("==> Fülle Login-Formular aus...")
    wait_and_fill(page, USERNAME_SELECTORS, email, "Benutzername")
    wait_and_fill(page, PASSWORD_SELECTORS, password, "Passwort")

    if not click_first(page, SUBMIT_SELECTORS, "Submit"):
        save_screenshot(page, "submit_not_found")
        print("Fehler: Submit-Button nicht gefunden.")
        sys.exit(1)

    print("==> Warte auf Rücksprung zu beatport.com...")
    try:
        page.wait_for_url(
            lambda url: "account.beatport.com" not in url, timeout=20000
        )
    except PlaywrightTimeout:
        save_screenshot(page, "login_failed")
        error = page.query_selector("[class*='error' i], [role='alert']")
        msg = error.inner_text().strip() if error else "kein Fehlertext"
        print(f"Login fehlgeschlagen: {msg}")
        print(f"    URL: {page.url}")
        sys.exit(1)

    page.wait_for_timeout(2500)
    if not is_logged_in(page):
        save_screenshot(page, "login_verify_failed")
        print(f"Fehler: Login nicht bestätigt. URL: {page.url}")
        sys.exit(1)

    print("==> Login erfolgreich.")


# JS: nur Warenkorb-Zeilen – diese haben jeweils ein Format-<select> (MP3/WAV).
# Empfehlungen unten haben kein Format-Dropdown und werden ignoriert.
EXTRACT_JS = """
() => {
    const seen = new Set();
    const result = [];
    document.querySelectorAll('select').forEach(sel => {
        let node = sel, link = null;
        for (let i = 0; i < 8 && node; i++) {
            link = node.querySelector && node.querySelector('a[href*="/track/"]');
            if (link) break;
            node = node.parentElement;
        }
        if (link) {
            let href = link.getAttribute('href').split('?')[0];
            href = href.replace(/^\\/[a-z]{2}\\//, '/');  // /de/track/.. -> /track/..
            const full = 'https://www.beatport.com' + href;
            if (!seen.has(full)) {
                seen.add(full);
                result.push(full);
            }
        }
    });
    return result;
}
"""


def extract_cart_links(page):
    print("==> Öffne Warenkorb...")
    page.goto(CART_URL, wait_until="domcontentloaded")
    page.wait_for_timeout(3000)
    wait_through_cloudflare(page)

    if not is_logged_in(page):
        save_screenshot(page, "cart_not_logged_in")
        print("Fehler: Warenkorb geöffnet aber nicht eingeloggt.")
        sys.exit(1)

    try:
        page.wait_for_selector("select", timeout=15000)
    except PlaywrightTimeout:
        save_screenshot(page, "cart_empty")
        print("Warnung: Keine Warenkorb-Zeilen gefunden (leerer Warenkorb?).")
        return []

    # Kurz scrollen damit alle Zeilen sicher gerendert sind
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    page.wait_for_timeout(1500)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(500)

    links = page.evaluate(EXTRACT_JS)
    return links


def save_links(links):
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for link in links:
            f.write(link + "\n")
    print(f"==> {len(links)} Track-Link(s) gespeichert in: {OUTPUT_FILE}")


def load_credentials():
    load_dotenv(Path(__file__).parent / ".env")
    email = os.getenv("BEATPORT_EMAIL", "").strip()
    password = os.getenv("BEATPORT_PASSWORD", "").strip()
    if not email or not password:
        print("Fehler: BEATPORT_EMAIL und BEATPORT_PASSWORD müssen in .env gesetzt sein.")
        sys.exit(1)
    return email, password


def main():
    argparse.ArgumentParser(description="Beatport Warenkorb-Extraktor").parse_args()

    email, password = load_credentials()
    print(f"==> Account: {email}")

    with sync_playwright() as p:
        # Persistentes Profil: Cloudflare-Freigabe (cf_clearance) und Login
        # bleiben erhalten -> Challenge erscheint nur noch selten.
        # channel="chrome" nutzt das echte installierte Chrome (weniger
        # Automatisierungs-Merkmale als das gebündelte Chromium).
        launch_kwargs = dict(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        try:
            context = p.chromium.launch_persistent_context(channel="chrome", **launch_kwargs)
        except Exception:
            print("    Hinweis: echtes Chrome nicht verfügbar, nutze gebündeltes Chromium.")
            context = p.chromium.launch_persistent_context(**launch_kwargs)

        # navigator.webdriver ausblenden
        context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
        )

        page = context.pages[0] if context.pages else context.new_page()

        try:
            login(page, email, password)
            links = extract_cart_links(page)

            if not links:
                print("Warenkorb ist leer oder Links konnten nicht gefunden werden.")
            else:
                save_links(links)
        except Exception:
            save_screenshot(page, "unexpected_error")
            raise
        finally:
            context.close()


if __name__ == "__main__":
    main()
