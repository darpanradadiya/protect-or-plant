"""Shared paths and helpers for download and inventory scripts."""

from __future__ import annotations

import csv
import time
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
INTERIM = DATA / "interim"
PROCESSED = DATA / "processed"
REPORTS = ROOT / "reports"
DATA_LOG = DATA / "DATA_LOG.csv"

# The five heat focus neighborhoods named in the city heat plan (comparison only).
FOCUS_NEIGHBORHOODS = ["Chinatown", "Dorchester", "East Boston", "Mattapan", "Roxbury"]

LOG_COLUMNS = [
    "dataset",
    "source_url",
    "local_file",
    "download_date",
    "license",
    "file_size_mb",
    "notes",
]

USER_AGENT = "protect-or-plant-capstone/0.1 (research data download)"


def pct_rank(s):
    """Percentile rank from 0 to 1 across non-missing values.

    Rank = share of valid values at or below this one (ties get the average rank).
    Missing stays missing. The highest value gets 1.0.
    """
    return s.rank(method="average", pct=True)


def session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    return s


def get_json(url: str, params: dict | None = None, sess: requests.Session | None = None, retries: int = 3) -> dict:
    sess = sess or session()
    last = None
    for attempt in range(retries):
        try:
            r = sess.get(url, params=params, timeout=120)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as e:
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"GET {url} failed after {retries} tries: {last}")


def download_file(
    url: str,
    dest: Path,
    params: dict | None = None,
    sess: requests.Session | None = None,
    expected_size: int | None = None,
    force: bool = False,
    retries: int = 3,
) -> Path:
    """Stream a URL to dest. Skip if dest exists (and matches expected_size when given)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not force:
        if expected_size is None or dest.stat().st_size == expected_size:
            print(f"  exists, skipping: {dest.relative_to(ROOT)}")
            return dest
        print(f"  size mismatch ({dest.stat().st_size} vs {expected_size}), re-downloading")
    sess = sess or session()
    tmp = dest.with_suffix(dest.suffix + ".part")
    last = None
    for attempt in range(retries):
        try:
            with sess.get(url, params=params, stream=True, timeout=600) as r:
                r.raise_for_status()
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(chunk_size=1 << 20):
                        f.write(chunk)
            if expected_size is not None and tmp.stat().st_size != expected_size:
                raise RuntimeError(f"size {tmp.stat().st_size} != expected {expected_size}")
            tmp.replace(dest)
            print(f"  downloaded: {dest.relative_to(ROOT)} ({dest.stat().st_size / 1e6:.2f} MB)")
            return dest
        except (requests.RequestException, RuntimeError) as e:
            last = e
            time.sleep(3 * (attempt + 1))
    if tmp.exists():
        tmp.unlink()
    raise RuntimeError(f"download failed for {url}: {last}")


def file_size_mb(path: Path) -> float:
    return round(path.stat().st_size / 1e6, 3)


def log_download(dataset: str, source_url: str, local_file: Path, license: str, notes: str = "") -> None:
    """Add or replace one row in data/DATA_LOG.csv, keyed on local_file."""
    DATA_LOG.parent.mkdir(parents=True, exist_ok=True)
    rel = str(Path(local_file).resolve().relative_to(ROOT))
    rows: list[dict] = []
    if DATA_LOG.exists():
        with open(DATA_LOG, newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["local_file"] != rel]
    rows.append(
        {
            "dataset": dataset,
            "source_url": source_url,
            "local_file": rel,
            "download_date": date.today().isoformat(),
            "license": license,
            "file_size_mb": file_size_mb(Path(local_file)),
            "notes": notes,
        }
    )
    rows.sort(key=lambda r: r["local_file"])
    with open(DATA_LOG, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LOG_COLUMNS)
        w.writeheader()
        w.writerows(rows)


def ensure_log() -> None:
    """Create an empty data log with the header if it does not exist."""
    if not DATA_LOG.exists():
        DATA_LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(DATA_LOG, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=LOG_COLUMNS).writeheader()
