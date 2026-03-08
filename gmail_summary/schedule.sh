#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
RUN_SCRIPT="$SCRIPT_DIR/run.sh"
LOG_FILE="$SCRIPT_DIR/gmail_summary.log"
CRON_JOB="0 8 * * * $RUN_SCRIPT >> $LOG_FILE 2>&1"

# Check if job already exists
if crontab -l 2>/dev/null | grep -qF "$RUN_SCRIPT"; then
    echo "A cron job for this script already exists:"
    crontab -l | grep "$RUN_SCRIPT"
    echo ""
    echo "No changes made."
    exit 0
fi

# Add the cron job
(crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -

echo "Cron job installed successfully!"
echo "  Schedule: every day at 8:00 AM"
echo "  Script:   $RUN_SCRIPT"
echo "  Log:      $LOG_FILE"
echo ""
echo "Verify with:  crontab -l"
echo ""
echo "IMPORTANT (macOS): For cron to access Gmail and write logs, grant"
echo "'Full Disk Access' to /usr/sbin/cron in:"
echo "  System Settings → Privacy & Security → Full Disk Access"
