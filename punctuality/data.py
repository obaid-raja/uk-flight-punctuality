"""Download the CAA's monthly punctuality files and save them as clean UTF-8 CSVs.

The CAA publishes, for every month, a detailed file (airport x destination x airline x direction)
and a summary file (one total per airport). Most are UTF-8, but some older ones use the Windows
encoding, so every file is re-encoded to UTF-8 on the way in. All analysis is done in SQL (sql/).
"""
import html
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
YEARS = [2023, 2024, 2025, 2026]
PAGE = "https://www.caa.co.uk/data-and-analysis/uk-aviation-market/flight-punctuality/uk-flight-punctuality-statistics/{}/"
FILES = {
    "arr_dep": r"(\d{6}) Punctuality Statistics Full Analysis Arrival Departure \(CSV",
    "summary": r"(\d{6}) Punctuality Statistics Summary Analysis \(CSV",
}


def _get(url, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (uk-flight-punctuality portfolio project)"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                raise
            print(f"  retry {i + 1}: {e}")
            time.sleep(5 * (i + 1))


def to_utf8(b: bytes) -> bytes:
    """Decode as UTF-8 (dropping any byte-order mark), falling back to Windows-1252."""
    try:
        text = b.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = b.decode("cp1252", errors="replace")
    return text.encode("utf-8")


def download(years=YEARS, refresh=False):
    RAW.mkdir(parents=True, exist_ok=True)
    for y in years:
        page = _get(PAGE.format(y)).decode("utf-8", "replace")
        for href, txt in re.findall(r'<a[^>]+href="(/Documents/Download/[^"]+)"[^>]*>(.*?)</a>', page, flags=re.S):
            label = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", txt))).strip()
            for kind, pattern in FILES.items():
                m = re.match(pattern, label)
                if not m:
                    continue
                out = RAW / f"{m.group(1)}_{kind}.csv"
                if out.exists() and not refresh:
                    continue
                out.write_bytes(to_utf8(_get("https://www.caa.co.uk" + href)))
                print("downloaded", out.name)
                time.sleep(1)


def normalise_existing():
    for f in RAW.glob("*.csv"):
        f.write_bytes(to_utf8(f.read_bytes()))
