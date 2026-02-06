#!/bin/sh

# MAC Address Blocker for OpenWRT
# REVD.CLOUD

ACTION=$1
MAC_ADDRESS=$2

# Validate MAC address format
validate_mac() {
    echo "$1" | grep -qE "^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$"
    return $?
}

# List blocked MAC addresses
list_blocked() {
    echo ""
    echo "╔══════════════════════════════════════╗"
    echo "║     🚫 BLOCKED DEVICES LIST          ║"
    echo "╠══════════════════════════════════════╣"
    
    # Get blocked MACs from firewall rules
    BLOCKED=$(uci show firewall | grep "macfilter" | grep -oE "([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}" | sort -u)
    
    if [ -z "$BLOCKED" ]; then
        echo "║  ✅ Tidak ada device yang diblokir   ║"
    else
        COUNT=0
        echo "$BLOCKED" | while read mac; do
            COUNT=$((COUNT + 1))
            # Try to get hostname
            HOSTNAME=$(grep -i "$mac" /tmp/dhcp.leases 2>/dev/null | awk '{print $4}')
            [ -z "$HOSTNAME" ] && HOSTNAME="Unknown"
            printf "║  %d. %-17s %-12s ║\n" "$COUNT" "$mac" "$HOSTNAME"
        done
    fi
    
    echo "╠══════════════════════════════════════╣"
    echo "║          REVD.CLOUD                  ║"
    echo "╚══════════════════════════════════════╝"
    echo ""
}

# Block a MAC address
block_mac() {
    local mac="$1"
    
    if ! validate_mac "$mac"; then
        echo ""
        echo "╔══════════════════════════════════════╗"
        echo "║     ❌ BLOCK DEVICE FAILED           ║"
        echo "╠══════════════════════════════════════╣"
        echo "║  Format MAC address tidak valid!     ║"
        echo "║  Contoh: AA:BB:CC:DD:EE:FF           ║"
        echo "╚══════════════════════════════════════╝"
        return 1
    fi
    
    # Convert to uppercase
    mac=$(echo "$mac" | tr 'a-z' 'A-Z')
    
    # Check if already blocked
    if uci show firewall | grep -qi "$mac"; then
        echo ""
        echo "╔══════════════════════════════════════╗"
        echo "║     ⚠️  DEVICE ALREADY BLOCKED       ║"
        echo "╠══════════════════════════════════════╣"
        echo "║  MAC: $mac      ║"
        echo "╚══════════════════════════════════════╝"
        return 0
    fi
    
    # Find existing macfilter rule or create new one
    RULE_EXISTS=$(uci show firewall | grep "@rule" | grep "Block_MAC" | head -1 | cut -d'.' -f2 | cut -d'=' -f1)
    
    if [ -z "$RULE_EXISTS" ]; then
        # Create new firewall rule for MAC blocking
        uci add firewall rule
        uci set firewall.@rule[-1].name="Block_MAC_$mac"
        uci set firewall.@rule[-1].src='lan'
        uci set firewall.@rule[-1].dest='wan'
        uci set firewall.@rule[-1].src_mac="$mac"
        uci set firewall.@rule[-1].proto='all'
        uci set firewall.@rule[-1].target='REJECT'
    else
        # Add to existing rule
        uci add firewall rule
        uci set firewall.@rule[-1].name="Block_MAC_$mac"
        uci set firewall.@rule[-1].src='lan'
        uci set firewall.@rule[-1].dest='wan'
        uci set firewall.@rule[-1].src_mac="$mac"
        uci set firewall.@rule[-1].proto='all'
        uci set firewall.@rule[-1].target='REJECT'
    fi
    
    # Commit and restart firewall
    uci commit firewall
    /etc/init.d/firewall restart >/dev/null 2>&1
    
    # Get device info
    HOSTNAME=$(grep -i "$mac" /tmp/dhcp.leases 2>/dev/null | awk '{print $4}')
    [ -z "$HOSTNAME" ] && HOSTNAME="Unknown Device"
    
    echo ""
    echo "╔══════════════════════════════════════╗"
    echo "║     ✅ DEVICE BLOCKED SUCCESS        ║"
    echo "╠══════════════════════════════════════╣"
    echo "║  📱 Device: $HOSTNAME"
    echo "║  🔗 MAC: $mac"
    echo "║  🚫 Status: BLOCKED"
    echo "╠══════════════════════════════════════╣"
    echo "║  Device tidak bisa akses internet    ║"
    echo "╚══════════════════════════════════════╝"
}

# Unblock a MAC address
unblock_mac() {
    local mac="$1"
    
    if ! validate_mac "$mac"; then
        echo ""
        echo "╔══════════════════════════════════════╗"
        echo "║     ❌ UNBLOCK DEVICE FAILED         ║"
        echo "╠══════════════════════════════════════╣"
        echo "║  Format MAC address tidak valid!     ║"
        echo "║  Contoh: AA:BB:CC:DD:EE:FF           ║"
        echo "╚══════════════════════════════════════╝"
        return 1
    fi
    
    # Convert to uppercase
    mac=$(echo "$mac" | tr 'a-z' 'A-Z')
    
    # Find and remove the rule
    FOUND=0
    for i in $(seq 0 50); do
        RULE_MAC=$(uci get firewall.@rule[$i].src_mac 2>/dev/null)
        if [ "$RULE_MAC" = "$mac" ]; then
            uci delete firewall.@rule[$i]
            FOUND=1
            break
        fi
    done
    
    if [ "$FOUND" = "0" ]; then
        echo ""
        echo "╔══════════════════════════════════════╗"
        echo "║     ⚠️  DEVICE NOT FOUND             ║"
        echo "╠══════════════════════════════════════╣"
        echo "║  MAC $mac tidak ada dalam daftar     ║"
        echo "║  blocked devices.                    ║"
        echo "╚══════════════════════════════════════╝"
        return 1
    fi
    
    # Commit and restart firewall
    uci commit firewall
    /etc/init.d/firewall restart >/dev/null 2>&1
    
    # Get device info
    HOSTNAME=$(grep -i "$mac" /tmp/dhcp.leases 2>/dev/null | awk '{print $4}')
    [ -z "$HOSTNAME" ] && HOSTNAME="Unknown Device"
    
    echo ""
    echo "╔══════════════════════════════════════╗"
    echo "║     ✅ DEVICE UNBLOCKED SUCCESS      ║"
    echo "╠══════════════════════════════════════╣"
    echo "║  📱 Device: $HOSTNAME"
    echo "║  🔗 MAC: $mac"
    echo "║  ✅ Status: UNBLOCKED"
    echo "╠══════════════════════════════════════╣"
    echo "║  Device sekarang bisa akses internet ║"
    echo "╚══════════════════════════════════════╝"
}

# Main logic
case "$ACTION" in
    "list")
        list_blocked
        ;;
    "block")
        if [ -z "$MAC_ADDRESS" ]; then
            echo "Usage: $0 block <MAC_ADDRESS>"
            exit 1
        fi
        block_mac "$MAC_ADDRESS"
        ;;
    "unblock")
        if [ -z "$MAC_ADDRESS" ]; then
            echo "Usage: $0 unblock <MAC_ADDRESS>"
            exit 1
        fi
        unblock_mac "$MAC_ADDRESS"
        ;;
    *)
        echo ""
        echo "╔══════════════════════════════════════╗"
        echo "║     📋 MAC BLOCKER HELP              ║"
        echo "╠══════════════════════════════════════╣"
        echo "║  Usage:                              ║"
        echo "║  • $0 list                           ║"
        echo "║  • $0 block <MAC>                    ║"
        echo "║  • $0 unblock <MAC>                  ║"
        echo "╚══════════════════════════════════════╝"
        ;;
esac
