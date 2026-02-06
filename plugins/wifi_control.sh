#!/bin/sh

# WiFi Control Script for OpenWRT
# REVD.CLOUD

ACTION=$1
PARAM=$2

# Get WiFi status
get_wifi_status() {
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║         📶 WIFI STATUS                   ║"
    echo "╠══════════════════════════════════════════╣"
    
    # Check each radio
    RADIO_COUNT=0
    for radio in $(uci show wireless 2>/dev/null | grep "wireless\.radio" | cut -d. -f2 | cut -d= -f1 | grep "^radio" | sort -u); do
        RADIO_COUNT=$((RADIO_COUNT + 1))
        
        disabled=$(uci get wireless.$radio.disabled 2>/dev/null || echo "0")
        channel=$(uci get wireless.$radio.channel 2>/dev/null || echo "auto")
        htmode=$(uci get wireless.$radio.htmode 2>/dev/null || echo "N/A")
        
        if [ "$disabled" = "1" ]; then
            STATUS="🔴 OFF"
        else
            STATUS="🟢 ON"
        fi
        
        echo "║  📡 $radio: $STATUS"
        echo "║     Channel: $channel | Mode: $htmode"
    done
    
    echo "╠══════════════════════════════════════════╣"
    echo "║         🌐 WIFI NETWORKS                 ║"
    echo "╠══════════════════════════════════════════╣"
    
    # Get WiFi interfaces
    IFACE_COUNT=0
    for idx in $(seq 0 10); do
        ssid=$(uci get wireless.@wifi-iface[$idx].ssid 2>/dev/null)
        [ -z "$ssid" ] && continue
        
        IFACE_COUNT=$((IFACE_COUNT + 1))
        device=$(uci get wireless.@wifi-iface[$idx].device 2>/dev/null)
        encryption=$(uci get wireless.@wifi-iface[$idx].encryption 2>/dev/null || echo "none")
        disabled=$(uci get wireless.@wifi-iface[$idx].disabled 2>/dev/null || echo "0")
        
        if [ "$disabled" = "1" ]; then
            NET_STATUS="🔴"
        else
            NET_STATUS="🟢"
        fi
        
        # Get connected clients
        IFACE_NAME=$(uci get wireless.@wifi-iface[$idx].ifname 2>/dev/null)
        [ -z "$IFACE_NAME" ] && IFACE_NAME="wlan${idx}"
        CLIENTS=$(iw dev $IFACE_NAME station dump 2>/dev/null | grep -c "Station" || echo "0")
        
        echo "║  $NET_STATUS $IFACE_COUNT. $ssid"
        echo "║     Device: $device"
        echo "║     Security: $encryption"
        echo "║     Clients: $CLIENTS connected"
        echo "║"
    done
    
    if [ "$IFACE_COUNT" -eq 0 ]; then
        echo "║  ❌ Tidak ada WiFi network ditemukan"
    fi
    
    echo "╠══════════════════════════════════════════╣"
    echo "║             REVD.CLOUD                   ║"
    echo "╚══════════════════════════════════════════╝"
}

# Turn WiFi On
wifi_on() {
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║         📶 TURNING WIFI ON               ║"
    echo "╠══════════════════════════════════════════╣"
    
    # Enable all radios
    for radio in $(uci show wireless 2>/dev/null | grep "wireless\.radio.*=" | cut -d. -f2 | cut -d= -f1 | grep "^radio" | sort -u); do
        uci set wireless.$radio.disabled='0'
        echo "║  ✅ $radio enabled"
    done
    
    # Enable all interfaces
    for idx in $(seq 0 10); do
        ssid=$(uci get wireless.@wifi-iface[$idx].ssid 2>/dev/null)
        [ -z "$ssid" ] && continue
        uci set wireless.@wifi-iface[$idx].disabled='0'
    done
    
    uci commit wireless
    wifi reload >/dev/null 2>&1
    
    echo "╠══════════════════════════════════════════╣"
    echo "║  ✅ WiFi berhasil diaktifkan!            ║"
    echo "║  📡 Semua radio dan network ON           ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║             REVD.CLOUD                   ║"
    echo "╚══════════════════════════════════════════╝"
}

# Turn WiFi Off
wifi_off() {
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║         📶 TURNING WIFI OFF              ║"
    echo "╠══════════════════════════════════════════╣"
    
    # Disable all radios
    for radio in $(uci show wireless 2>/dev/null | grep "wireless\.radio.*=" | cut -d. -f2 | cut -d= -f1 | grep "^radio" | sort -u); do
        uci set wireless.$radio.disabled='1'
        echo "║  🔴 $radio disabled"
    done
    
    uci commit wireless
    wifi reload >/dev/null 2>&1
    
    echo "╠══════════════════════════════════════════╣"
    echo "║  ✅ WiFi berhasil dimatikan!             ║"
    echo "║  📡 Semua radio OFF                      ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║             REVD.CLOUD                   ║"
    echo "╚══════════════════════════════════════════╝"
}

# Change WiFi Password
change_password() {
    local new_password="$1"
    local iface_idx="${2:-0}"
    
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      🔐 CHANGE WIFI PASSWORD             ║"
    echo "╠══════════════════════════════════════════╣"
    
    # Validate password length
    if [ ${#new_password} -lt 8 ]; then
        echo "║  ❌ ERROR: Password minimal 8 karakter! ║"
        echo "╚══════════════════════════════════════════╝"
        return 1
    fi
    
    # Get current SSID
    ssid=$(uci get wireless.@wifi-iface[$iface_idx].ssid 2>/dev/null)
    
    if [ -z "$ssid" ]; then
        echo "║  ❌ ERROR: WiFi interface tidak ditemukan║"
        echo "╚══════════════════════════════════════════╝"
        return 1
    fi
    
    # Set new password
    uci set wireless.@wifi-iface[$iface_idx].key="$new_password"
    
    # Ensure encryption is set
    curr_enc=$(uci get wireless.@wifi-iface[$iface_idx].encryption 2>/dev/null)
    if [ "$curr_enc" = "none" ] || [ -z "$curr_enc" ]; then
        uci set wireless.@wifi-iface[$iface_idx].encryption='psk2'
    fi
    
    uci commit wireless
    wifi reload >/dev/null 2>&1
    
    echo "║  ✅ Password berhasil diubah!            ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║  📶 SSID: $ssid"
    echo "║  🔑 New Password: $new_password"
    echo "╠══════════════════════════════════════════╣"
    echo "║  ⚠️  Device yang terhubung akan          ║"
    echo "║     terputus dan perlu reconnect         ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║             REVD.CLOUD                   ║"
    echo "╚══════════════════════════════════════════╝"
}

# List available SSIDs for password change
list_ssids() {
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      📋 AVAILABLE WIFI NETWORKS          ║"
    echo "╠══════════════════════════════════════════╣"
    
    for idx in $(seq 0 10); do
        ssid=$(uci get wireless.@wifi-iface[$idx].ssid 2>/dev/null)
        [ -z "$ssid" ] && continue
        
        encryption=$(uci get wireless.@wifi-iface[$idx].encryption 2>/dev/null || echo "none")
        echo "║  [$idx] $ssid ($encryption)"
    done
    
    echo "╠══════════════════════════════════════════╣"
    echo "║  Untuk ganti password:                   ║"
    echo "║  wifi_control.sh password <pass> [idx]   ║"
    echo "╚══════════════════════════════════════════╝"
}

# Main logic
case "$ACTION" in
    "status")
        get_wifi_status
        ;;
    "on")
        wifi_on
        ;;
    "off")
        wifi_off
        ;;
    "password")
        if [ -z "$PARAM" ]; then
            list_ssids
        else
            change_password "$PARAM" "${3:-0}"
        fi
        ;;
    "list")
        list_ssids
        ;;
    *)
        echo ""
        echo "╔══════════════════════════════════════════╗"
        echo "║      📶 WIFI CONTROL HELP                ║"
        echo "╠══════════════════════════════════════════╣"
        echo "║  Usage:                                  ║"
        echo "║  • $0 status    - Show WiFi status       ║"
        echo "║  • $0 on        - Turn WiFi ON           ║"
        echo "║  • $0 off       - Turn WiFi OFF          ║"
        echo "║  • $0 password <pass> [idx]              ║"
        echo "║  • $0 list      - List WiFi networks     ║"
        echo "╚══════════════════════════════════════════╝"
        ;;
esac
