# Browser Forensics Toolkit

A toolkit for collecting and extracting browser history forensic artifacts from macOS and Windows devices. Designed for use by forensic analysts and incident responders.

---

## Scripts Overview

| Script | Platform | Purpose |
|---|---|---|
| `mac_browser_collection.sh` | macOS | Collects browser history SQLite files |
| `win_browser_collection.ps1` | Windows | Collects browser history SQLite files |
| `extract_browser_history.py` | macOS / Windows | Extracts history from collected files into CSV |

---

## How It Works

### Step 1 — Collection (on target device)
Run the collection script on the target device. It:
- Collects history files from **known browsers** (Chrome, Edge, Brave, Firefox, Safari, etc.)
- Automatically detects and collects **unknown/new browsers** via broad scan
- Preserves all **browser profiles** (e.g. Chrome Default, Profile 1, Profile 2)
- Creates a **password-protected zip** (`hostname_timestamp.zip`) in the temp folder
- Deletes the plain folder — only the zip remains

### Step 2 — Extraction (on analyst machine)
Run the Python script against the unzipped folder. It:
- Parses each SQLite history file
- Converts all timestamps to **human-readable UTC**
- Outputs a **CSV per browser** + one **combined CSV**
- Reports any files that could not be parsed with actionable notes

---

## Supported Browsers

| Browser | Engine | macOS | Windows |
|---|---|---|---|
| Google Chrome | Chromium | ✅ | ✅ |
| Microsoft Edge | Chromium | ✅ | ✅ |
| Brave | Chromium | ✅ | ✅ |
| Chromium | Chromium | ✅ | ✅ |
| Opera | Chromium | ✅ | ✅ |
| Vivaldi | Chromium | ✅ | ✅ |
| Arc | Chromium | ✅ | — |
| Firefox | Firefox | ✅ | ✅ |
| Safari | Safari | ✅ | — |
| **Any unknown browser** | Auto-detected | ✅ | ✅ |

> Unknown or newly released browsers are automatically detected and collected via a broad SQLite scan.

---

## Usage

### macOS Collection

```bash
chmod +x mac_browser_collection.sh
./mac_browser_collection.sh
```

**Output:** `/tmp/<hostname>_<timestamp>.zip`  
**Password:** `infected`

---

### Windows Collection

```powershell
powershell.exe -ExecutionPolicy Bypass -File win_browser_collection.ps1
```

**Output:** `C:\Windows\Temp\<hostname>_<timestamp>.zip`  
**Password:** `infected` (requires 7-Zip for password protection, falls back to unencrypted if not found)

---

### Data Extraction (Python)

**Requirements:** Python 3.x — no external libraries needed.

```bash
# Unzip the collected file first
unzip -P infected hostname_timestamp.zip -d ./output

# Run the extractor
python3 extract_browser_history.py ./output/hostname_timestamp/
```

**CSV Output** is saved to `./output/hostname_timestamp/csv/`:

```
csv/
├── Chrome.csv
├── Edge.csv
├── Firefox.csv
├── Safari.csv
├── Brave.csv
└── all_browsers.csv
```

**Per-browser CSV columns:**
```
Profile | Visit Time | Title | URL | Visit Count
```

**Combined CSV columns:**
```
Browser | Profile | Visit Time | Title | URL | Visit Count
```

**Timestamps** are converted to UTC: `YYYY-MM-DD HH:MM:SS UTC`

---

## Notes

### macOS — Safari & Full Disk Access
Safari's `History.db` is protected by macOS privacy controls. The script must be run with **root privileges** or as a user with **Full Disk Access** granted to Terminal. Without this, Safari history will not be accessible.

To grant Full Disk Access to Terminal:
**System Settings → Privacy & Security → Full Disk Access → Enable Terminal**

> On managed/corporate Macs where Full Disk Access settings are restricted by IT policy, Safari collection will only work if the script is executed with elevated privileges through an authorized remote management tool.

### Remote Execution Compatibility
Both collection scripts are designed to run correctly under elevated/system context (root on macOS, SYSTEM on Windows). The logged-in user is detected automatically regardless of the execution context:
- **macOS:** `stat -f "%Su" /dev/console`
- **Windows:** `Win32_ComputerSystem.UserName` with fallback chain

### Embedded Browser WebViews
The Windows script also captures embedded browser histories from apps like Microsoft Office, Teams, and other Electron-based apps that use Chromium WebView. These are valid forensic artifacts and are included intentionally.

### Cleanup After Collection
Once the zip has been copied to your forensic workstation, delete both the **artifact zip** and the **collection script** from the device.

**macOS:**
```bash
# Delete artifact zip
rm -f "/tmp/hostname_timestamp.zip"

# Delete collection script
rm -f "/path/to/mac_browser_collection.sh"
```

**Windows:**
```powershell
# Delete artifact zip
Remove-Item -Path "C:\Windows\Temp\hostname_timestamp.zip" -Force

# Delete collection script
Remove-Item -Path "C:\path\to\win_browser_collection.ps1" -Force
```

> Leaving scripts or artifacts on the device after collection is a security risk. Always clean up once the task is complete.

---

## File Structure

```
browser-forensics-toolkit/
├── mac_browser_collection.sh        # macOS collection script
├── win_browser_collection.ps1       # Windows collection script
├── extract_browser_history.py       # Python history extractor
├── windows_browser_history_runbook.md  # Windows deployment runbook
└── README.md
```

---

## Disclaimer

This toolkit is intended for **authorized forensic investigations and incident response** only. Always ensure you have proper authorization before collecting data from any device.
