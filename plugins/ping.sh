#!/bin/sh

# Define default target if none is specified
TARGET=${1:-"google.com"}
PING_COUNT=4

# Run ping test with timeout
ping_result=$(ping -c $PING_COUNT -W 2 "$TARGET" 2>&1)
ping_status=$?

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║         📡 NETWORK PING TEST             ║"
echo "╠══════════════════════════════════════════╣"
echo "║  🎯 Target: $TARGET"
echo "╠══════════════════════════════════════════╣"

# Make sure we have output even if ping fails
if [ $ping_status -eq 0 ]; then
    # Extract ping statistics
    avg_ping=$(echo "$ping_result" | grep "min/avg/max" | awk -F'/' '{printf "%.0f", $5}')
    packet_loss=$(echo "$ping_result" | grep "packet loss" | awk -F',' '{print $3}' | awk '{print $1}')
    
    # Format quality rating
    if [ "$avg_ping" -lt 50 ]; then
        quality="Excellent ★★★★★"
    elif [ "$avg_ping" -lt 100 ]; then
        quality="Good ★★★★☆"
    elif [ "$avg_ping" -lt 150 ]; then
        quality="Fair ★★★☆☆"
    elif [ "$avg_ping" -lt 200 ]; then
        quality="Poor ★★☆☆☆"
    else
        quality="Very Poor ★☆☆☆☆"
    fi
    
    echo "║  📊 Avg Ping    : ${avg_ping} ms"
    echo "║  📉 Packet Loss : $packet_loss"
    echo "║  ⭐ Quality     : $quality"
    echo "╠══════════════════════════════════════════╣"
    echo "║  ✅ STATUS: ONLINE"
else
    echo "║  ❌ Connection failed"
    echo "╠══════════════════════════════════════════╣"
    echo "║  ⚠️  STATUS: OFFLINE"
    echo "║  💡 Check your internet connection"
fi

echo "╠══════════════════════════════════════════╣"
echo "║             REVD.CLOUD                   ║"
echo "╚══════════════════════════════════════════╝"
echo ""
