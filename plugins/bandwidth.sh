#!/bin/sh

# Bandwidth Monitor for OpenWRT
# REVD.CLOUD

# Get interface (default: br-lan)
INTERFACE=${1:-"br-lan"}

# Function to convert bytes to human readable
human_readable() {
    local bytes=$1
    if [ "$bytes" -ge 1073741824 ]; then
        echo "$(awk "BEGIN {printf \"%.2f GB\", $bytes/1073741824}")"
    elif [ "$bytes" -ge 1048576 ]; then
        echo "$(awk "BEGIN {printf \"%.2f MB\", $bytes/1048576}")"
    elif [ "$bytes" -ge 1024 ]; then
        echo "$(awk "BEGIN {printf \"%.2f KB\", $bytes/1024}")"
    else
        echo "${bytes} B"
    fi
}

# Function to get current bandwidth rate
get_bandwidth_rate() {
    local iface=$1
    
    # First reading
    RX1=$(cat /sys/class/net/$iface/statistics/rx_bytes 2>/dev/null || echo 0)
    TX1=$(cat /sys/class/net/$iface/statistics/tx_bytes 2>/dev/null || echo 0)
    
    sleep 1
    
    # Second reading
    RX2=$(cat /sys/class/net/$iface/statistics/rx_bytes 2>/dev/null || echo 0)
    TX2=$(cat /sys/class/net/$iface/statistics/tx_bytes 2>/dev/null || echo 0)
    
    # Calculate rate
    RX_RATE=$((RX2 - RX1))
    TX_RATE=$((TX2 - TX1))
    
    echo "$RX_RATE $TX_RATE"
}

# Function to get connected devices bandwidth
get_device_bandwidth() {
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      📊 BANDWIDTH MONITOR                ║"
    echo "╠══════════════════════════════════════════╣"
    
    # Get current time
    CURRENT_TIME=$(date "+%Y-%m-%d %H:%M:%S")
    echo "║  🕐 $CURRENT_TIME"
    echo "╠══════════════════════════════════════════╣"
    
    # Get interface stats
    if [ -d "/sys/class/net/$INTERFACE" ]; then
        RX_BYTES=$(cat /sys/class/net/$INTERFACE/statistics/rx_bytes 2>/dev/null || echo 0)
        TX_BYTES=$(cat /sys/class/net/$INTERFACE/statistics/tx_bytes 2>/dev/null || echo 0)
        
        RX_HUMAN=$(human_readable $RX_BYTES)
        TX_HUMAN=$(human_readable $TX_BYTES)
        
        echo "║  🌐 Interface: $INTERFACE"
        echo "║  ↓ Total Download: $RX_HUMAN"
        echo "║  ↑ Total Upload: $TX_HUMAN"
        echo "╠══════════════════════════════════════════╣"
        
        # Get realtime speed
        RATES=$(get_bandwidth_rate $INTERFACE)
        RX_RATE=$(echo $RATES | awk '{print $1}')
        TX_RATE=$(echo $RATES | awk '{print $2}')
        
        RX_SPEED=$(human_readable $RX_RATE)
        TX_SPEED=$(human_readable $TX_RATE)
        
        echo "║  ⚡ REALTIME SPEED"
        echo "║  ↓ Download: ${RX_SPEED}/s"
        echo "║  ↑ Upload: ${TX_SPEED}/s"
    else
        echo "║  ❌ Interface $INTERFACE not found"
    fi
    
    echo "╠══════════════════════════════════════════╣"
    echo "║      📱 CONNECTED DEVICES                ║"
    echo "╠══════════════════════════════════════════╣"
    
    # Get connected devices and their traffic (if available)
    if [ -f "/tmp/dhcp.leases" ]; then
        DEVICE_COUNT=0
        while IFS=' ' read -r lease_time mac ip hostname _; do
            [ -z "$mac" ] || [ "$mac" = "*" ] && continue
            DEVICE_COUNT=$((DEVICE_COUNT + 1))
            
            # Get hostname
            [ -z "$hostname" ] || [ "$hostname" = "*" ] && hostname="Unknown"
            
            # Truncate long hostname
            if [ ${#hostname} -gt 15 ]; then
                hostname="${hostname:0:12}..."
            fi
            
            # Try to get traffic from iptables (if accounting is enabled)
            # This requires iptables accounting rules to be set up
            
            echo "║  $DEVICE_COUNT. $hostname"
            echo "║     IP: $ip"
            echo "║     MAC: $mac"
            echo "║"
        done < /tmp/dhcp.leases
        
        if [ "$DEVICE_COUNT" -eq 0 ]; then
            echo "║  Tidak ada device yang terhubung"
        fi
    else
        echo "║  ❌ DHCP leases file tidak ditemukan"
    fi
    
    echo "╠══════════════════════════════════════════╣"
    echo "║             REVD.CLOUD                   ║"
    echo "╚══════════════════════════════════════════╝"
    echo ""
}

# Main execution
get_device_bandwidth
