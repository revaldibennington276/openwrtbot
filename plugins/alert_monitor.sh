#!/bin/sh

# Device Alert Monitor for OpenWRT
# REVD.CLOUD

# State file to track known devices
STATE_FILE="/tmp/known_devices.txt"
ALERT_LOG="/tmp/device_alerts.log"

# Initialize state file if not exists
init_state() {
    if [ ! -f "$STATE_FILE" ]; then
        touch "$STATE_FILE"
        # Add current devices as known
        if [ -f "/tmp/dhcp.leases" ]; then
            awk '{print $2}' /tmp/dhcp.leases | tr 'a-z' 'A-Z' > "$STATE_FILE"
        fi
    fi
}

# Check for new devices
check_new_devices() {
    init_state
    
    NEW_DEVICES=""
    CURRENT_TIME=$(date "+%Y-%m-%d %H:%M:%S")
    
    if [ -f "/tmp/dhcp.leases" ]; then
        while IFS=' ' read -r lease_time mac ip hostname _; do
            [ -z "$mac" ] || [ "$mac" = "*" ] && continue
            
            # Convert to uppercase for comparison
            MAC_UPPER=$(echo "$mac" | tr 'a-z' 'A-Z')
            
            # Check if this MAC is known
            if ! grep -qi "$MAC_UPPER" "$STATE_FILE" 2>/dev/null; then
                # New device detected!
                [ -z "$hostname" ] || [ "$hostname" = "*" ] && hostname="Unknown"
                
                NEW_DEVICES="${NEW_DEVICES}${mac}|${ip}|${hostname}\n"
                
                # Add to known devices
                echo "$MAC_UPPER" >> "$STATE_FILE"
                
                # Log the alert
                echo "[$CURRENT_TIME] NEW DEVICE: $mac ($ip) - $hostname" >> "$ALERT_LOG"
            fi
        done < /tmp/dhcp.leases
    fi
    
    if [ -n "$NEW_DEVICES" ]; then
        echo "NEW_DEVICE_ALERT"
        echo "$NEW_DEVICES"
    else
        echo "NO_NEW_DEVICES"
    fi
}

# Get all current devices
list_current_devices() {
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      📱 CURRENT CONNECTED DEVICES        ║"
    echo "╠══════════════════════════════════════════╣"
    
    if [ -f "/tmp/dhcp.leases" ]; then
        COUNT=0
        while IFS=' ' read -r lease_time mac ip hostname _; do
            [ -z "$mac" ] || [ "$mac" = "*" ] && continue
            COUNT=$((COUNT + 1))
            
            [ -z "$hostname" ] || [ "$hostname" = "*" ] && hostname="Unknown"
            
            echo "║  $COUNT. $hostname"
            echo "║     IP: $ip"
            echo "║     MAC: $mac"
            echo "║"
        done < /tmp/dhcp.leases
        
        echo "╠══════════════════════════════════════════╣"
        echo "║  📊 Total: $COUNT devices               "
    else
        echo "║  ❌ DHCP leases tidak ditemukan          ║"
    fi
    
    echo "╠══════════════════════════════════════════╣"
    echo "║             REVD.CLOUD                   ║"
    echo "╚══════════════════════════════════════════╝"
}

# Show alert history
show_alert_history() {
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      📋 DEVICE ALERT HISTORY             ║"
    echo "╠══════════════════════════════════════════╣"
    
    if [ -f "$ALERT_LOG" ] && [ -s "$ALERT_LOG" ]; then
        # Show last 10 alerts
        tail -10 "$ALERT_LOG" | while read line; do
            echo "║  $line"
        done
    else
        echo "║  ✅ Tidak ada alert tercatat            ║"
    fi
    
    echo "╠══════════════════════════════════════════╣"
    echo "║             REVD.CLOUD                   ║"
    echo "╚══════════════════════════════════════════╝"
}

# Reset known devices (mark all current as known)
reset_known_devices() {
    if [ -f "/tmp/dhcp.leases" ]; then
        awk '{print $2}' /tmp/dhcp.leases | tr 'a-z' 'A-Z' > "$STATE_FILE"
    else
        > "$STATE_FILE"
    fi
    
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      ✅ KNOWN DEVICES RESET              ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║  Semua device yang terhubung saat ini    ║"
    echo "║  ditandai sebagai 'known devices'.       ║"
    echo "║                                          ║"
    echo "║  Alert akan dipicu untuk device baru     ║"
    echo "║  yang connect setelah ini.               ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║             REVD.CLOUD                   ║"
    echo "╚══════════════════════════════════════════╝"
}

# Clear alert history
clear_history() {
    > "$ALERT_LOG"
    
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      ✅ ALERT HISTORY CLEARED            ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║  Semua riwayat alert telah dihapus.      ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║             REVD.CLOUD                   ║"
    echo "╚══════════════════════════════════════════╝"
}

# Format new device alert message
format_alert() {
    local mac=$1
    local ip=$2
    local hostname=$3
    
    # Get vendor from MAC (first 3 octets)
    VENDOR_PREFIX=$(echo "$mac" | cut -d: -f1-3 | tr 'a-z' 'A-Z')
    
    # Simple vendor detection
    case "$VENDOR_PREFIX" in
        "3C:22:FB"|"58:FB:84"|"AC:87:A3"|"28:CF:DA"|"04:D3:B0")
            VENDOR="Apple"
            ICON="🍎"
            ;;
        "00:50:56"|"00:0C:29"|"00:05:69")
            VENDOR="VMware"
            ICON="💻"
            ;;
        "DC:A6:32"|"B8:27:EB"|"E4:5F:01")
            VENDOR="Raspberry Pi"
            ICON="🍓"
            ;;
        *)
            VENDOR="Unknown"
            ICON="📱"
            ;;
    esac
    
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      🚨 NEW DEVICE CONNECTED!            ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║  $ICON Device: $hostname"
    echo "║  🔗 MAC: $mac"
    echo "║  🌐 IP: $ip"
    echo "║  🏭 Vendor: $VENDOR"
    echo "║  🕐 Time: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "╠══════════════════════════════════════════╣"
    echo "║  💡 Gunakan /block untuk memblokir       ║"
    echo "╚══════════════════════════════════════════╝"
}

# Main logic
case "$1" in
    "check")
        check_new_devices
        ;;
    "list")
        list_current_devices
        ;;
    "history")
        show_alert_history
        ;;
    "reset")
        reset_known_devices
        ;;
    "clear")
        clear_history
        ;;
    "format")
        format_alert "$2" "$3" "$4"
        ;;
    *)
        echo ""
        echo "╔══════════════════════════════════════════╗"
        echo "║      🔔 ALERT MONITOR HELP               ║"
        echo "╠══════════════════════════════════════════╣"
        echo "║  Commands:                               ║"
        echo "║  • $0 check    - Check new devices       ║"
        echo "║  • $0 list     - List current devices    ║"
        echo "║  • $0 history  - Show alert history      ║"
        echo "║  • $0 reset    - Reset known devices     ║"
        echo "║  • $0 clear    - Clear alert history     ║"
        echo "╠══════════════════════════════════════════╣"
        echo "║             REVD.CLOUD                   ║"
        echo "╚══════════════════════════════════════════╝"
        ;;
esac
