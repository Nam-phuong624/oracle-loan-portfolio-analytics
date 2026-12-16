"""Download the Freddie Mac SFLLD sample files (one zip per vintage year).

Usage:
    pip install playwright
    python download_freddiemac_sflld.py              # every year, 1999 to the current one
    python download_freddiemac_sflld.py 2019 2020    # only these years

An Edge window opens. Sign in (and accept the terms, if asked) yourself; the
script waits, then downloads. Files already downloaded and intact are skipped.
"""
import datetime
import json
import os
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

from playwright.sync_api import sync_playwright

PAGE_URL = "https://claritydownload.fmapps.freddiemac.com/CRT/#/sflld"
APP_PREFIX = "https://claritydownload.fmapps.freddiemac.com/CRT"
PORT = 9333
CDP = f"http://127.0.0.1:{PORT}"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
# Holds the sign-in session, so it is kept out of the project folder.
PROFILE = Path(os.environ["LOCALAPPDATA"]) / "freddiemac-edge-profile"
OUT = Path(__file__).resolve().parent.parent / "data" / "freddie_mac" / "sample"


def browser_up():
    try:
        with urllib.request.urlopen(f"{CDP}/json/version", timeout=3):
            return True
    except OSError:
        return False


def tab_urls():
    with urllib.request.urlopen(f"{CDP}/json/list", timeout=5) as r:
        return [t["url"] for t in json.load(r) if t.get("type") == "page"]


def start_edge():
    """Return the Edge process if this script started one, else None."""
    if browser_up():
        return None
    proc = subprocess.Popen([
        EDGE, f"--remote-debugging-port={PORT}", f"--user-data-dir={PROFILE}",
        "--no-first-run", "--no-default-browser-check", PAGE_URL,
    ])
    for _ in range(30):
        if browser_up():
            return proc
        time.sleep(1)
    raise SystemExit("Edge did not start")


def wait_for_login(minutes=60):
    print("Waiting for you to sign in in the Edge window...", flush=True)
    deadline = time.time() + minutes * 60
    while time.time() < deadline:
        if any(u.startswith(APP_PREFIX) for u in tab_urls()):
            time.sleep(8)  # the app may still bounce to the sign-on page
            if any(u.startswith(APP_PREFIX) for u in tab_urls()):
                return
        time.sleep(5)
    raise SystemExit("Timed out waiting for sign-in")


def is_good_zip(path):
    try:
        with zipfile.ZipFile(path) as z:
            return z.testzip() is None
    except (OSError, zipfile.BadZipFile):
        return False


def find_link(page, name):
    """The table only renders visible rows, so scroll it until the link exists."""
    link = page.get_by_text(name, exact=True)
    canvas = page.locator(".react-grid-Canvas").first
    canvas.wait_for(timeout=60_000)
    canvas.evaluate("e => e.scrollTop = 0")
    for _ in range(60):
        page.wait_for_timeout(300)
        if link.count():
            return link.first
        canvas.evaluate("e => e.scrollTop += 200")
    raise LookupError(f"{name} is not listed on the page")


def main():
    years = [int(a) for a in sys.argv[1:]] or range(1999, datetime.date.today().year + 1)
    OUT.mkdir(parents=True, exist_ok=True)
    edge = start_edge()
    wait_for_login()
    failed = []
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(CDP)
        context = browser.contexts[0]
        page = next((pg for pg in context.pages if pg.url.startswith(APP_PREFIX)), context.pages[0])
        page.goto(PAGE_URL)
        for year in years:
            name = f"sample_{year}.zip"
            target = OUT / name
            if is_good_zip(target):
                print(f"{name}: already downloaded", flush=True)
                continue
            try:
                link = find_link(page, name)
                with page.expect_download(timeout=600_000) as info:
                    link.click()
                info.value.save_as(target)
                if not is_good_zip(target):
                    raise ValueError("downloaded file is not a valid zip")
                print(f"{name}: {target.stat().st_size / 1e6:.1f} MB", flush=True)
            except Exception as exc:
                failed.append(name)
                print(f"{name}: FAILED - {str(exc).splitlines()[0]}", flush=True)
                page.goto(PAGE_URL)
    if edge:
        edge.terminate()
    print(f"Done. Folder: {OUT}. Failed: {failed or 'none'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
