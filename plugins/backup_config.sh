#!/bin/sh

# OpenWRT Configuration Backup Script
# REVD.CLOUD

ACTION=$1
BACKUP_NAME=${2:-"openwrt_backup_$(date +%Y%m%d_%H%M%S)"}

# Check if running as root
if [ "$(id -u)" -ne 0 ]; then
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      ❌ BACKUP FAILED                    ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║  ⚠️  Script harus dijalankan sebagai root ║"
    echo "╚══════════════════════════════════════════╝"
    exit 1
fi

# Create full backup
create_backup() {
    local BACKUP_DIR="/tmp"
    local BACKUP_FILE="${BACKUP_DIR}/${BACKUP_NAME}.tar.gz"
    
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      💾 CREATING SYSTEM BACKUP           ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║  ⏳ Mohon tunggu...                      ║"
    echo "╠══════════════════════════════════════════╣"
    
    # Use sysupgrade to create backup
    if sysupgrade -b "$BACKUP_FILE" 2>/dev/null; then
        # Get file size
        FILE_SIZE=$(ls -lh "$BACKUP_FILE" 2>/dev/null | awk '{print $5}')
        
        echo "║  ✅ Backup berhasil dibuat!              ║"
        echo "╠══════════════════════════════════════════╣"
        echo "║  📁 File: $BACKUP_NAME.tar.gz"
        echo "║  📊 Size: $FILE_SIZE"
        echo "║  📍 Path: $BACKUP_FILE"
        echo "╠══════════════════════════════════════════╣"
        echo "║  📋 Backup includes:                     ║"
        echo "║  • /etc/config/* (System config)         ║"
        echo "║  • /etc/passwd, shadow, group            ║"
        echo "║  • /etc/hosts, ethers, shadow            ║"
        echo "║  • /etc/dropbear/* (SSH keys)            ║"
        echo "║  • Other customizations                  ║"
        echo "╠══════════════════════════════════════════╣"
        echo "║             REVD.CLOUD                   ║"
        echo "╚══════════════════════════════════════════╝"
        
        # Output file path for bot to pick up
        echo ""
        echo "BACKUP_FILE_PATH:$BACKUP_FILE"
    else
        echo "║  ❌ Backup gagal!                        ║"
        echo "║  Cek space disk dan permissions          ║"
        echo "╚══════════════════════════════════════════╝"
        return 1
    fi
}

# Create minimal config-only backup
create_config_backup() {
    local BACKUP_DIR="/tmp"
    local BACKUP_FILE="${BACKUP_DIR}/config_${BACKUP_NAME}.tar.gz"
    
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      💾 CREATING CONFIG BACKUP           ║"
    echo "╠══════════════════════════════════════════╣"
    
    # Create tar of config directory only
    if tar -czf "$BACKUP_FILE" -C /etc config 2>/dev/null; then
        FILE_SIZE=$(ls -lh "$BACKUP_FILE" 2>/dev/null | awk '{print $5}')
        
        echo "║  ✅ Config backup berhasil!              ║"
        echo "╠══════════════════════════════════════════╣"
        echo "║  📁 File: config_$BACKUP_NAME.tar.gz"
        echo "║  📊 Size: $FILE_SIZE"
        echo "║  📍 Path: $BACKUP_FILE"
        echo "╠══════════════════════════════════════════╣"
        echo "║             REVD.CLOUD                   ║"
        echo "╚══════════════════════════════════════════╝"
        
        echo ""
        echo "BACKUP_FILE_PATH:$BACKUP_FILE"
    else
        echo "║  ❌ Backup gagal!                        ║"
        echo "╚══════════════════════════════════════════╝"
        return 1
    fi
}

# List existing backups
list_backups() {
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      📋 EXISTING BACKUPS                 ║"
    echo "╠══════════════════════════════════════════╣"
    
    BACKUP_COUNT=0
    for backup in /tmp/*backup*.tar.gz /tmp/openwrt_*.tar.gz /etc/revd_backup/*.tar.gz 2>/dev/null; do
        [ -f "$backup" ] || continue
        BACKUP_COUNT=$((BACKUP_COUNT + 1))
        
        FILENAME=$(basename "$backup")
        FILESIZE=$(ls -lh "$backup" | awk '{print $5}')
        FILEDATE=$(ls -l "$backup" | awk '{print $6, $7, $8}')
        
        echo "║  $BACKUP_COUNT. $FILENAME"
        echo "║     Size: $FILESIZE | Date: $FILEDATE"
    done
    
    if [ "$BACKUP_COUNT" -eq 0 ]; then
        echo "║  ❌ Tidak ada backup ditemukan           ║"
    fi
    
    echo "╠══════════════════════════════════════════╣"
    echo "║             REVD.CLOUD                   ║"
    echo "╚══════════════════════════════════════════╝"
}

# Show backup info
show_info() {
    echo ""
    echo "╔══════════════════════════════════════════╗"
    echo "║      💾 BACKUP SYSTEM INFO               ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║  Backup Types:                           ║"
    echo "║  • full   - Complete system backup       ║"
    echo "║  • config - Config files only            ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║  Commands:                               ║"
    echo "║  • $0 full   - Create full backup        ║"
    echo "║  • $0 config - Create config backup      ║"
    echo "║  • $0 list   - List existing backups     ║"
    echo "╠══════════════════════════════════════════╣"
    echo "║             REVD.CLOUD                   ║"
    echo "╚══════════════════════════════════════════╝"
}

# Main logic
case "$ACTION" in
    "full")
        create_backup
        ;;
    "config")
        create_config_backup
        ;;
    "list")
        list_backups
        ;;
    *)
        show_info
        ;;
esac
