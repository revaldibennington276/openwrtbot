#!/bin/sh

# Check if running as root
if [ "$(id -u)" -ne 0 ]; then
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      ❌ SYSTEM REBOOT                    ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║  ⚠️  Permission Error"
    echo "║  Script harus dijalankan sebagai root"
    echo "╠══════════════════════════════════════════╣"
    echo "║             REVD.CLOUD                   ║"
    echo "╚══════════════════════════════════════════╝"
    exit 1
fi

# Get system information
HOSTNAME=$(uci get system.@system[0].hostname 2>/dev/null || echo "Device")
UPTIME=$(uptime | awk '{print $3,$4}' | sed 's/,//')

# Format report
echo ""
echo "╔══════════════════════════════════════════╗"
echo "║      🔄 SYSTEM REBOOT                    ║"
echo "╠══════════════════════════════════════════╣"
echo "║  📡 Device: $HOSTNAME"
echo "║  ⏱️  Uptime: $UPTIME"
echo "╠══════════════════════════════════════════╣"
echo "║  🔄 Rebooting in 3 seconds..."
echo "║"
echo "║  ⚠️  Device akan offline selama"
echo "║     1-2 menit. Harap reconnect"
echo "║     setelah restart selesai."
echo "╠══════════════════════════════════════════╣"
echo "║             REVD.CLOUD                   ║"
echo "╚══════════════════════════════════════════╝"

# Sync filesystem before reboot
sync

# Reboot with timeout to ensure the message is displayed
(sleep 3 && reboot) &
