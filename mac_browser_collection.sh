#!/bin/bash

# Create output folder: /tmp/<hostname>_<timestamp>
HOSTNAME=$(hostname)
TIMESTAMP=$(date +"%s")
OUTPUT_DIR="/tmp/${HOSTNAME}_${TIMESTAMP}"
mkdir -p "$OUTPUT_DIR"

# Detect the actual logged-in user (handles RTR/root execution)
CURRENT_USER=$(stat -f "%Su" /dev/console)
USER_HOME="/Users/$CURRENT_USER"

# Only search known browser locations for History DBs
BROWSERS=(
    "Chrome:$USER_HOME/Library/Application Support/Google/Chrome"
    "Chromium:$USER_HOME/Library/Application Support/Chromium"
    "Edge:$USER_HOME/Library/Application Support/Microsoft Edge"
    "Brave:$USER_HOME/Library/Application Support/BraveSoftware/Brave-Browser"
    "Opera:$USER_HOME/Library/Application Support/com.operasoftware.Opera"
    "Vivaldi:$USER_HOME/Library/Application Support/Vivaldi"
    "Arc:$USER_HOME/Library/Application Support/Arc"
    "Firefox:$USER_HOME/Library/Application Support/Firefox/Profiles"
    "Safari:$USER_HOME/Library/Safari"
)

for entry in "${BROWSERS[@]}"; do
    name="${entry%%:*}"
    path="${entry#*:}"

    if [ ! -d "$path" ]; then
        continue
    fi

    files=$(find "$path" \( -name "History" -o -name "places.sqlite" -o -name "History.db" \) 2>/dev/null)

    if [ -n "$files" ]; then
        DEST="$OUTPUT_DIR/$name"
        mkdir -p "$DEST"
        echo "$files" | while read -r f; do
            PROFILE=$(basename "$(dirname "$f")")
            mkdir -p "$DEST/$PROFILE"
            cp "$f" "$DEST/$PROFILE/" 2>/dev/null
        done
    fi
done

# --- Part 2: Unknown/new browsers in Application Support ---
KNOWN_PATHS=(
    "Google/Chrome/"
    "Chromium/"
    "Microsoft Edge/"
    "BraveSoftware/"
    "com.operasoftware.Opera/"
    "Vivaldi/"
    "Arc/"
    "Firefox/"
)

EXCLUDE=$(IFS='|'; echo "${KNOWN_PATHS[*]}")

find "$USER_HOME/Library/Application Support" \
    -maxdepth 4 \
    \( -name "History" -o -name "places.sqlite" -o -name "History.db" \) \
    2>/dev/null \
    | grep -vE "($EXCLUDE)" \
    | while read -r f; do
        if file "$f" 2>/dev/null | grep -qi "sqlite"; then
            # Preserve full relative path from Application Support (excluding filename)
            REL_DIR=$(dirname "$f" | sed "s|$USER_HOME/Library/Application Support/||")
            mkdir -p "$OUTPUT_DIR/$REL_DIR"
            cp "$f" "$OUTPUT_DIR/$REL_DIR/" 2>/dev/null
        fi
    done

# Zip with password, delete original folder
ZIP_FILE="${OUTPUT_DIR}.zip"
FOLDER_NAME="${HOSTNAME}_${TIMESTAMP}"
(cd /tmp && zip -r -P "infected" "$ZIP_FILE" "$FOLDER_NAME") > /dev/null 2>&1
rm -rf "$OUTPUT_DIR"

echo ""
echo "=== Collection Complete ==="
echo "File : $ZIP_FILE"
echo ""
echo "Once zip is copied, delete it with:"
echo "  rm -f \"$ZIP_FILE\""
