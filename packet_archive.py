"""Read the publicly linked Lillington board packet folder in a fresh browser profile."""
import re
import shutil
import subprocess
import tempfile

from pdflist import harnett_packets

FOLDER = "https://treefree.harnett.org/WebLink/Browse.aspx?id=6192150&repo=HarnettCounty"
DOCUMENT = re.compile(r"https://treefree\.harnett\.org/WebLink/DocView\.aspx\?dbid=0&id=[0-9]+&repo=HarnettCounty")


def rendered(url):
    if url != FOLDER and not DOCUMENT.fullmatch(url):
        raise ValueError("Unexpected archive URL")
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        raise RuntimeError("No browser available")
    with tempfile.TemporaryDirectory() as profile:
        result = subprocess.run([chrome, "--headless", "--disable-gpu", "--disable-extensions",
                                 "--user-data-dir="+profile, "--virtual-time-budget=12000",
                                 "--dump-dom", url], timeout=45, check=True,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return result.stdout


def discover(board):
    return harnett_packets(rendered(FOLDER).decode("utf8","replace"),board)


if __name__ == "__main__":
    from scrape import pdf_text
    packets = discover("Board of Commissioners")
    print("Public packet links",len(packets))
    if not packets:
        raise SystemExit("Archive returned no dated packet links")
    text = pdf_text(rendered(packets[0]["url"]))
    if "agenda" not in text.lower():
        print("::warning::Metadata only. No agenda text in latest packet")
        raise SystemExit(0)
    print("Latest agenda text retrieved",packets[0]["meeting_date"])
