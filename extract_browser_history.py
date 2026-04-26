#!/usr/bin/env python3
"""
Browser History Extractor
Extracts browsing history from collected SQLite files into CSV format.

Usage:
    python3 extract_browser_history.py /path/to/hostname_timestamp/
"""

import os
import csv
import sys
import sqlite3
from datetime import datetime, timedelta
from collections import defaultdict


# Global list to collect all warnings/errors for final summary
ISSUES = []


# ---------------------------------------------------------------------------
# Timestamp Converters
# ---------------------------------------------------------------------------

def convert_chromium_ts(ts):
    """WebKit microseconds since Jan 1, 1601 → UTC string."""
    if not ts or ts == 0:
        return ""
    try:
        return (datetime(1601, 1, 1) + timedelta(microseconds=ts)).strftime("%Y-%m-%d %H:%M:%S UTC")
    except Exception:
        return ""


def convert_firefox_ts(ts):
    """Unix microseconds since Jan 1, 1970 → UTC string."""
    if not ts or ts == 0:
        return ""
    try:
        return datetime.utcfromtimestamp(ts / 1_000_000).strftime("%Y-%m-%d %H:%M:%S UTC")
    except Exception:
        return ""


def convert_safari_ts(ts):
    """Mac absolute seconds since Jan 1, 2001 → UTC string."""
    if not ts or ts == 0:
        return ""
    try:
        return (datetime(2001, 1, 1) + timedelta(seconds=ts)).strftime("%Y-%m-%d %H:%M:%S UTC")
    except Exception:
        return ""


# ---------------------------------------------------------------------------
# Database Queries
# ---------------------------------------------------------------------------

def query_chromium(db_path, browser, profile):
    """Query Chromium-based History file (Chrome, Edge, Brave, Vivaldi, etc.)."""
    rows = []
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT u.url, u.title, v.visit_time, u.visit_count
            FROM visits v
            JOIN urls u ON v.url = u.id
            ORDER BY v.visit_time DESC
        """)
        for url, title, visit_time, visit_count in cursor.fetchall():
            rows.append({
                "URL": url or "",
                "Title": title or "",
                "Visit Time": convert_chromium_ts(visit_time),
                "Visit Count": visit_count or 0
            })
        conn.close()
    except Exception as e:
        msg = (
            f"  [!] ERROR   : [{browser}] profile={profile}\n"
            f"      File    : {db_path}\n"
            f"      Reason  : {e}\n"
            f"      NOTE    : This file could not be parsed with the Chromium schema.\n"
            f"                Manually inspect the SQLite file to check its table structure.\n"
            f"                Command: sqlite3 \"{db_path}\" \".schema\""
        )
        print(msg)
        ISSUES.append({"browser": browser, "profile": profile, "file": db_path, "error": str(e)})
    return rows


def query_firefox(db_path, browser, profile):
    """Query Firefox-based places.sqlite (Firefox, MullvadBrowser, etc.)."""
    rows = []
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.url, p.title, h.visit_date, p.visit_count
            FROM moz_historyvisits h
            JOIN moz_places p ON h.place_id = p.id
            ORDER BY h.visit_date DESC
        """)
        for url, title, visit_date, visit_count in cursor.fetchall():
            rows.append({
                "URL": url or "",
                "Title": title or "",
                "Visit Time": convert_firefox_ts(visit_date),
                "Visit Count": visit_count or 0
            })
        conn.close()
    except Exception as e:
        msg = (
            f"  [!] ERROR   : [{browser}] profile={profile}\n"
            f"      File    : {db_path}\n"
            f"      Reason  : {e}\n"
            f"      NOTE    : This file could not be parsed with the Firefox schema.\n"
            f"                Manually inspect the SQLite file to check its table structure.\n"
            f"                Command: sqlite3 \"{db_path}\" \".schema\""
        )
        print(msg)
        ISSUES.append({"browser": browser, "profile": profile, "file": db_path, "error": str(e)})
    return rows


def query_safari(db_path, browser, profile):
    """Query Safari History.db."""
    rows = []
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT i.url, v.title, v.visit_time, i.visit_count
            FROM history_visits v
            JOIN history_items i ON v.history_item = i.id
            ORDER BY v.visit_time DESC
        """)
        for url, title, visit_time, visit_count in cursor.fetchall():
            rows.append({
                "URL": url or "",
                "Title": title or "",
                "Visit Time": convert_safari_ts(visit_time),
                "Visit Count": visit_count or 0
            })
        conn.close()
    except Exception as e:
        msg = (
            f"  [!] ERROR   : [{browser}] profile={profile}\n"
            f"      File    : {db_path}\n"
            f"      Reason  : {e}\n"
            f"      NOTE    : This file could not be parsed with the Safari schema.\n"
            f"                Manually inspect the SQLite file to check its table structure.\n"
            f"                Command: sqlite3 \"{db_path}\" \".schema\""
        )
        print(msg)
        ISSUES.append({"browser": browser, "profile": profile, "file": db_path, "error": str(e)})
    return rows


# ---------------------------------------------------------------------------
# Detection & Folder Walk
# ---------------------------------------------------------------------------

def detect_db_type(filename):
    """Detect browser DB type based on filename."""
    name = os.path.basename(filename)
    if name == "places.sqlite":
        return "firefox"
    elif name == "History.db":
        return "safari"
    elif name == "History":
        return "chromium"
    return None


def walk_folder(input_dir):
    """
    Walk input folder and yield (browser_name, profile_name, db_path, db_type).

    Folder structure examples:
      Chrome/Default/History                    → browser=Chrome,         profile=Default
      Zoho/Ulaa/Default/History                 → browser=Zoho,           profile=Default
      MullvadBrowser/Profiles/abc/places.sqlite → browser=MullvadBrowser, profile=abc
      Safari/Safari/History.db                  → browser=Safari,         profile=Safari
    """
    input_dir = os.path.abspath(input_dir)

    for root, dirs, files in os.walk(input_dir):
        # Skip the csv output folder
        dirs[:] = [d for d in dirs if d != "csv"]

        for filename in files:
            db_type = detect_db_type(filename)
            if not db_type:
                continue

            db_path = os.path.join(root, filename)
            rel_path = os.path.relpath(db_path, input_dir)
            parts = rel_path.split(os.sep)

            # Browser name = first folder component
            browser_name = parts[0] if len(parts) > 0 else "Unknown"

            # Profile name = parent folder of the file
            profile_name = parts[-2] if len(parts) >= 2 else browser_name

            yield browser_name, profile_name, db_path, db_type


# ---------------------------------------------------------------------------
# CSV Writers
# ---------------------------------------------------------------------------

PER_BROWSER_FIELDS = ["Profile", "Visit Time", "Title", "URL", "Visit Count"]
COMBINED_FIELDS    = ["Browser", "Profile", "Visit Time", "Title", "URL", "Visit Count"]


def write_csvs(input_dir, all_results):
    """
    Write per-browser CSVs and one combined CSV.
    all_results: list of (browser, profile, rows)
    """
    csv_dir = os.path.join(input_dir, "csv")
    os.makedirs(csv_dir, exist_ok=True)

    # Group by browser
    browser_data = defaultdict(list)
    for browser, profile, rows in all_results:
        for row in rows:
            browser_data[browser].append({"Profile": profile, **row})

    # Per-browser CSVs
    for browser, rows in browser_data.items():
        safe_name = browser.replace("/", "_").replace("\\", "_")
        csv_path = os.path.join(csv_dir, f"{safe_name}.csv")
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=PER_BROWSER_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        print(f"  [+] {safe_name}.csv — {len(rows)} records")

    # Combined CSV
    combined_path = os.path.join(csv_dir, "all_browsers.csv")
    with open(combined_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COMBINED_FIELDS)
        writer.writeheader()
        for browser, rows in browser_data.items():
            for row in rows:
                writer.writerow({"Browser": browser, **row})

    total = sum(len(r) for r in browser_data.values())
    print(f"  [+] all_browsers.csv — {total} total records")
    print(f"\nCSVs saved to: {csv_dir}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 extract_browser_history.py /path/to/unzipped/folder/")
        sys.exit(1)

    input_dir = sys.argv[1]

    if not os.path.isdir(input_dir):
        print(f"Error: '{input_dir}' is not a valid directory.")
        sys.exit(1)

    print(f"\n=== Browser History Extractor ===")
    print(f"Input : {input_dir}\n")

    all_results = []
    seen = set()

    for browser, profile, db_path, db_type in walk_folder(input_dir):
        # Avoid processing same file twice
        if db_path in seen:
            continue
        seen.add(db_path)

        print(f"  Scanning [{browser}] profile={profile} ({db_type})")

        if db_type == "chromium":
            rows = query_chromium(db_path, browser, profile)
        elif db_type == "firefox":
            rows = query_firefox(db_path, browser, profile)
        elif db_type == "safari":
            rows = query_safari(db_path, browser, profile)
        else:
            rows = []

        if rows:
            all_results.append((browser, profile, rows))

    if not all_results:
        print("No history data found.")
        sys.exit(0)

    print()
    write_csvs(input_dir, all_results)

    # --- Final Issues Summary ---
    if ISSUES:
        print(f"\n{'='*50}")
        print(f"  ATTENTION — {len(ISSUES)} file(s) could not be extracted:")
        print(f"{'='*50}")
        for i, issue in enumerate(ISSUES, 1):
            print(f"  {i}. Browser : {issue['browser']}  |  Profile : {issue['profile']}")
            print(f"     File    : {issue['file']}")
            print(f"     Error   : {issue['error']}")
            print(f"     Action  : Manually inspect schema with:")
            print(f"               sqlite3 \"{issue['file']}\" \".schema\"")
            print()
        print(f"  These files may contain forensic data. Do not ignore.")
        print(f"{'='*50}")
    else:
        print("\n  [✓] All files extracted successfully. No issues found.")

    print("\n=== Done ===")


if __name__ == "__main__":
    main()
