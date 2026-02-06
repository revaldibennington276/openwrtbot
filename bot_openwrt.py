import os
import re
import logging
import configparser
import subprocess
import asyncio
from pathlib import Path
from telethon import TelegramClient, events, Button
from telethon.tl.custom import Button as TelethonButton
from typing import Dict, Any, Optional, Union

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def load_config() -> Dict[str, Any]:
    """Load configuration from config.ini."""
    config = {
        # Empty defaults - will be filled from config.ini
        'api_id': '',
        'api_hash': '',
        'bot_token': '',
        'admin_id': 0,
        'device_name': 'OpenWRT'
    }

    # Try to load from config file
    script_dir = Path(__file__).parent
    config_file = script_dir / 'config.ini'
    
    if not config_file.exists():
        logger.error("Config file not found: %s", config_file)
        raise ValueError(f"Config file not found: {config_file}")
    
    try:
        parser = configparser.ConfigParser()
        parser.read(config_file)
        
        if 'Telegram' in parser:
            if not parser['Telegram'].get('api_id'):
                raise ValueError("API ID is missing in config.ini")
            
            if not parser['Telegram'].get('api_hash'):
                raise ValueError("API Hash is missing in config.ini")
            
            if not parser['Telegram'].get('bot_token'):
                raise ValueError("Bot token is missing in config.ini")
            
            if not parser['Telegram'].get('admin_id'):
                raise ValueError("Admin ID is missing in config.ini")
            
            config['api_id'] = parser['Telegram'].get('api_id')
            config['api_hash'] = parser['Telegram'].get('api_hash')
            config['bot_token'] = parser['Telegram'].get('bot_token')
            config['admin_id'] = int(parser['Telegram'].get('admin_id'))
                
        if 'OpenWRT' in parser:
            config['device_name'] = parser['OpenWRT'].get('device_name', config['device_name'])
        
        logger.info(f"Configuration loaded successfully")
        logger.info(f"Admin ID: {config['admin_id']}")
        logger.info(f"Device name: {config['device_name']}")
        return config
        
    except Exception as e:
        logger.error(f"Error loading config: {str(e)}")
        raise

# Load configuration
CONFIG = load_config()

class OpenWRTBot:
    """OpenWRT Telegram Bot class for managing and monitoring OpenWRT devices."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize the bot with configuration."""
        self.config = config
        self.client = None
        self.admin_id = self.config['admin_id']
        self.script_dir = Path(__file__).parent / "plugins"  # Use plugins directory
        self.me = None  # Store bot user info
        
        # Ensure plugins directory exists
        if not self.script_dir.exists():
            self.script_dir.mkdir(parents=True)
            logger.info(f"Created plugins directory at {self.script_dir}")
            
        # List of required scripts
        self.required_scripts = [
            "speedtest.sh", 
            "reboot.sh", 
            "ping.sh", 
            "clear_ram.sh", 
            "vnstat.sh", 
            "system.sh",
            "userlist.sh",
            "update.sh",
            "uninstall.sh",
            "wifi_control.sh",
            "bandwidth.sh",
            "block_mac.sh",
            "backup_config.sh",
            "alert_monitor.sh"
        ]
        
    async def init_client(self):
        """Initialize the Telegram client."""
        try:
            # Create the client with explicit loop parameter
            self.client = TelegramClient(
                'bot_session', 
                self.config['api_id'], 
                self.config['api_hash'],
                connection_retries=None  # Retry connection indefinitely
            )
            
            # Start the client with bot token from config
            await self.client.start(bot_token=self.config['bot_token'])
            
            # Get bot information
            self.me = await self.client.get_me()
            logger.info(f"Bot initialized as @{self.me.username} (ID: {self.me.id})")
            
            # Set up command handlers
            self.setup_handlers()
            
            logger.info("Telegram client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize client: {str(e)}")
            raise
    
    def get_main_keyboard(self):
        """Return the main keyboard for the bot."""
        return [
            [Button.text("📊 System Info", resize=True), Button.text("🔄 Reboot", resize=True)],
            [Button.text("🧹 Clear RAM", resize=True), Button.text("🌐 Network Stats", resize=True)],
            [Button.text("🚀 Speed Test", resize=True), Button.text("📡 Ping Test", resize=True)],
            [Button.text("� WiFi Control", resize=True), Button.text("📊 Bandwidth", resize=True)],
            [Button.text("🚫 Block Device", resize=True), Button.text("👥 User List", resize=True)],
            [Button.text("💾 Backup Config", resize=True), Button.text("🔔 Alert System", resize=True)],
            [Button.text("⬆️ Update Bot", resize=True), Button.text("🗑️ Uninstall Bot", resize=True)]
        ]
    
    def get_wifi_keyboard(self):
        """Return WiFi control keyboard."""
        return [
            [Button.text("📶 WiFi Status", resize=True)],
            [Button.text("✅ WiFi ON", resize=True), Button.text("❌ WiFi OFF", resize=True)],
            [Button.text("🔑 Ganti Password WiFi", resize=True)],
            [Button.text("🔙 Menu Utama", resize=True)]
        ]
    
    def get_alert_keyboard(self):
        """Return Alert System keyboard."""
        return [
            [Button.text("🔍 Cek Device Baru", resize=True)],
            [Button.text("📋 Riwayat Alert", resize=True)],
            [Button.text("🔄 Reset Known Devices", resize=True)],
            [Button.text("🗑️ Hapus Riwayat", resize=True)],
            [Button.text("🔙 Menu Utama", resize=True)]
        ]
    
    def get_block_keyboard(self):
        """Return Block Device keyboard."""
        return [
            [Button.text("📋 Daftar Blocked", resize=True)],
            [Button.text("🚫 Block MAC", resize=True)],
            [Button.text("✅ Unblock MAC", resize=True)],
            [Button.text("🔙 Menu Utama", resize=True)]
        ]
    
    async def send_message(self, event, text, buttons=None, add_keyboard=True):
        """
        Send a new message without deleting previous ones.
        If add_keyboard is True and no buttons provided, adds the main keyboard.
        """
        chat_id = event.chat_id
        
        # Add main keyboard if no buttons provided and add_keyboard is True
        if buttons is None and add_keyboard:
            buttons = self.get_main_keyboard()
        
        # Send new message with markdown formatting
        try:
            new_msg = await self.client.send_message(
                chat_id, 
                text, 
                buttons=buttons,
                parse_mode='md'  # Use markdown
            )
            return new_msg
        except Exception as e:
            logger.error(f"Error sending message: {str(e)}")
            # If markdown fails, try without formatting
            try:
                new_msg = await self.client.send_message(
                    chat_id, 
                    text, 
                    buttons=buttons
                )
                return new_msg
            except Exception as e:
                logger.error(f"Error sending plain message: {str(e)}")
                return None
        
    def is_admin(self, user_id: int) -> bool:
        """Check if a user is the admin of the bot."""
        return user_id == self.admin_id
    
    def run_command(self, command: str) -> str:
        """Execute a shell command and return the output."""
        try:
            # Execute command in a shell and capture output
            process = subprocess.run(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=60  # 60 second timeout
            )
            
            # Combine stdout and stderr, prioritizing stdout
            result = process.stdout.strip()
            error = process.stderr.strip()
            
            # If there was an error and no standard output, return the error
            if error and not result:
                logger.warning(f"Command error: {error}")
                return f"Error: {error}"
                
            return result
        except subprocess.TimeoutExpired:
            logger.error(f"Command timed out: {command}")
            return "Error: Command timed out"
        except Exception as e:
            logger.error(f"Command failed ({command}): {str(e)}")
            return f"Error executing command: {str(e)}"
    
    def run_script(self, script_name: str, *args) -> str:
        """Run a script on the OpenWRT device and return its output."""
        try:
            # Build the script path - using directly from the plugins directory
            script_path = self.script_dir / script_name
            
            # Check if script exists
            if not script_path.exists():
                logger.error(f"Script not found: {script_path}")
                return f"Error: Script {script_name} not found"
            
            # Make sure it's executable
            os.chmod(script_path, 0o755)
            
            # Build the command with arguments
            command = f"{script_path}"
            if args:
                command += " " + " ".join(str(arg) for arg in args)
            
            # Execute the script
            return self.run_command(command)
        except Exception as e:
            logger.error(f"Failed to run script {script_name}: {str(e)}")
            return f"Error running {script_name}: {str(e)}"

    def get_overview(self) -> str:
        """Get system overview from OpenWRT device."""
        try:
            return self.run_script("system.sh")
        except Exception as e:
            logger.error(f"Error getting overview: {str(e)}")
            return f"Failed to get device overview: {str(e)}"

    def reboot_device(self) -> str:
        """Reboot the OpenWRT device."""
        try:
            return self.run_script("reboot.sh")
        except Exception as e:
            logger.error(f"Reboot failed: {str(e)}")
            return f"❌ Reboot failed: {str(e)}"

    def clear_ram(self) -> str:
        """Clear RAM cache on the OpenWRT device."""
        try:
            return self.run_script("clear_ram.sh")
        except Exception as e:
            logger.error(f"Clear RAM failed: {str(e)}")
            return f"❌ Failed to clear RAM: {str(e)}"
    
    def run_speedtest(self) -> str:
        """Run internet speed test."""
        try:
            return self.run_script("speedtest.sh")
        except Exception as e:
            logger.error(f"Speed test failed: {str(e)}")
            return f"❌ Speed test failed: {str(e)}"
    
    def run_ping(self, target: str = None) -> str:
        """Run ping test to a specified target."""
        try:
            if target:
                return self.run_script("ping.sh", target)
            else:
                return self.run_script("ping.sh")
        except Exception as e:
            logger.error(f"Ping test failed: {str(e)}")
            return f"❌ Ping test failed: {str(e)}"
    
    def get_network_stats(self) -> str:
        """Get network statistics using vnstat."""
        try:
            return self.run_script("vnstat.sh")
        except Exception as e:
            logger.error(f"Network stats failed: {str(e)}")
            return f"❌ Failed to get network statistics: {str(e)}"
    
    def get_user_list(self) -> str:
        """Get list of connected users."""
        try:
            return self.run_script("userlist.sh")
        except Exception as e:
            logger.error(f"User list failed: {str(e)}")
            return f"❌ Failed to get user list: {str(e)}"
    
    def update_bot(self) -> str:
        """Update bot from GitHub repository."""
        try:
            return self.run_script("update.sh")
        except Exception as e:
            logger.error(f"Update failed: {str(e)}")
            return f"❌ Update failed: {str(e)}"
    
    def uninstall_bot(self, keep_config: bool = False) -> str:
        """Uninstall the bot."""
        try:
            # Pass keep_config parameter to uninstall script
            option = "y" if keep_config else "n"
            return self.run_script("uninstall.sh", option)
        except Exception as e:
            logger.error(f"Uninstall failed: {str(e)}")
            return f"❌ Uninstall failed: {str(e)}"
    
    # ==================== NEW FEATURES ====================
    
    def get_wifi_status(self) -> str:
        """Get WiFi status."""
        try:
            return self.run_script("wifi_control.sh", "status")
        except Exception as e:
            logger.error(f"WiFi status failed: {str(e)}")
            return f"❌ Failed to get WiFi status: {str(e)}"
    
    def wifi_on(self) -> str:
        """Turn WiFi on."""
        try:
            return self.run_script("wifi_control.sh", "on")
        except Exception as e:
            logger.error(f"WiFi on failed: {str(e)}")
            return f"❌ Failed to turn on WiFi: {str(e)}"
    
    def wifi_off(self) -> str:
        """Turn WiFi off."""
        try:
            return self.run_script("wifi_control.sh", "off")
        except Exception as e:
            logger.error(f"WiFi off failed: {str(e)}")
            return f"❌ Failed to turn off WiFi: {str(e)}"
    
    def change_wifi_password(self, new_password: str, iface_idx: int = 0) -> str:
        """Change WiFi password."""
        try:
            return self.run_script("wifi_control.sh", "password", new_password, str(iface_idx))
        except Exception as e:
            logger.error(f"Change WiFi password failed: {str(e)}")
            return f"❌ Failed to change WiFi password: {str(e)}"
    
    def get_bandwidth(self) -> str:
        """Get bandwidth monitor."""
        try:
            return self.run_script("bandwidth.sh")
        except Exception as e:
            logger.error(f"Bandwidth monitor failed: {str(e)}")
            return f"❌ Failed to get bandwidth: {str(e)}"
    
    def block_mac(self, mac_address: str) -> str:
        """Block a MAC address."""
        try:
            return self.run_script("block_mac.sh", "block", mac_address)
        except Exception as e:
            logger.error(f"Block MAC failed: {str(e)}")
            return f"❌ Failed to block MAC: {str(e)}"
    
    def unblock_mac(self, mac_address: str) -> str:
        """Unblock a MAC address."""
        try:
            return self.run_script("block_mac.sh", "unblock", mac_address)
        except Exception as e:
            logger.error(f"Unblock MAC failed: {str(e)}")
            return f"❌ Failed to unblock MAC: {str(e)}"
    
    def list_blocked_macs(self) -> str:
        """List blocked MAC addresses."""
        try:
            return self.run_script("block_mac.sh", "list")
        except Exception as e:
            logger.error(f"List blocked MACs failed: {str(e)}")
            return f"❌ Failed to list blocked MACs: {str(e)}"
    
    def create_backup(self, backup_type: str = "full") -> str:
        """Create system backup."""
        try:
            return self.run_script("backup_config.sh", backup_type)
        except Exception as e:
            logger.error(f"Backup failed: {str(e)}")
            return f"❌ Failed to create backup: {str(e)}"
    
    def check_new_devices(self) -> str:
        """Check for new connected devices."""
        try:
            return self.run_script("alert_monitor.sh", "check")
        except Exception as e:
            logger.error(f"Check devices failed: {str(e)}")
            return f"❌ Failed to check devices: {str(e)}"
    
    def get_alert_history(self) -> str:
        """Get device alert history."""
        try:
            return self.run_script("alert_monitor.sh", "history")
        except Exception as e:
            logger.error(f"Get alert history failed: {str(e)}")
            return f"❌ Failed to get alert history: {str(e)}"
    
    def reset_known_devices(self) -> str:
        """Reset known devices list."""
        try:
            return self.run_script("alert_monitor.sh", "reset")
        except Exception as e:
            logger.error(f"Reset known devices failed: {str(e)}")
            return f"❌ Failed to reset known devices: {str(e)}"
    
    def clear_alert_history(self) -> str:
        """Clear alert history."""
        try:
            return self.run_script("alert_monitor.sh", "clear")
        except Exception as e:
            logger.error(f"Clear alert history failed: {str(e)}")
            return f"❌ Failed to clear alert history: {str(e)}"
    
    # ==================== END NEW FEATURES ====================
    
    def verify_scripts(self) -> bool:
        """Verify that all required scripts are in the plugins directory."""
        missing_scripts = []
        for script in self.required_scripts:
            if not (self.script_dir / script).exists():
                missing_scripts.append(script)
        
        if missing_scripts:
            logger.error(f"Missing scripts: {', '.join(missing_scripts)}")
            return False
        return True
    
    def setup_handlers(self):
        """Set up message handlers for the bot."""
        @self.client.on(events.NewMessage(pattern='/start'))
        async def start_handler(event):
            """Handle /start command."""
            welcome_msg = f"""
╔══════════════════════════════════════╗
║  🤖 *{self.config['device_name']} Bot*
╠══════════════════════════════════════╣
║  Selamat datang! Pilih menu di bawah
║  atau gunakan perintah berikut:
╠══════════════════════════════════════╣
║  📊 `/system` - Info sistem
║  🔄 `/reboot` - Restart device
║  🧹 `/clearram` - Bersihkan RAM
║  🌐 `/network` - Statistik jaringan
║  🚀 `/speedtest` - Test kecepatan
║  📡 `/ping` - Test koneksi
║  📶 `/wifi` - Kontrol WiFi
║  📊 `/bandwidth` - Monitor bandwidth
║  🚫 `/block` - Blokir perangkat
║  💾 `/backup` - Backup konfigurasi
║  🔔 `/alert` - Sistem alert
║  👥 `/userlist` - Daftar pengguna
║  ⬆️ `/update` - Update bot
║  `/help` - Tampilkan bantuan
╠══════════════════════════════════════╣
║        🌐 *REVD.CLOUD*
╚══════════════════════════════════════╝
"""
            await self.send_message(event, welcome_msg)
        
        @self.client.on(events.NewMessage(pattern='/help'))
        async def help_handler(event):
            """Handle /help command."""
            help_msg = f"""
╔══════════════════════════════════════╗
║  📖 *{self.config['device_name']} Help*
╠══════════════════════════════════════╣
║  *SISTEM:*
║  📊 `/system` - Info sistem
║  🔄 `/reboot` - Restart device
║  🧹 `/clearram` - Bersihkan RAM
╠══════════════════════════════════════╣
║  *JARINGAN:*
║  🌐 `/network` - Statistik jaringan
║  🚀 `/speedtest` - Test kecepatan
║  📡 `/ping [target]` - Test koneksi
║  📊 `/bandwidth` - Monitor bandwidth
╠══════════════════════════════════════╣
║  *WiFi:*
║  📶 `/wifi` - Status WiFi
║  `/wifi on` - Nyalakan WiFi
║  `/wifi off` - Matikan WiFi
║  `/wifi pass <password>` - Ganti pass
╠══════════════════════════════════════╣
║  *KEAMANAN:*
║  🚫 `/block <MAC>` - Blokir device
║  `/unblock <MAC>` - Unblokir device
║  `/blocklist` - Daftar diblokir
║  🔔 `/alert` - Sistem alert
╠══════════════════════════════════════╣
║  *LAINNYA:*
║  💾 `/backup` - Backup config
║  👥 `/userlist` - Daftar pengguna
║  ⬆️ `/update` - Update bot
╠══════════════════════════════════════╣
║        🌐 *REVD.CLOUD*
╚══════════════════════════════════════╝
"""
            await self.send_message(event, help_msg)
        
        @self.client.on(events.NewMessage(pattern='/system'))
        async def system_handler(event):
            """Handle /system command."""
            await self.send_message(event, "🔍 *Mendapatkan informasi sistem...*", add_keyboard=False)
            result = self.get_overview()
            await self.send_message(event, f"```\n{result}\n```")
        
        @self.client.on(events.NewMessage(pattern='/reboot'))
        async def reboot_handler(event):
            """Handle /reboot command."""
            # Create confirmation buttons
            confirm_buttons = [
                [Button.inline("✅ Yes", b"reboot_yes"), 
                 Button.inline("❌ No", b"reboot_no")]
            ]
            
            await self.send_message(
                event, 
                "⚠️ Yakin mau di restart STB nya?\n\n"
                "Ini akan menyebabkan koneksi terputus selama beberapa saat",
                buttons=confirm_buttons,
                add_keyboard=False
            )
        
        @self.client.on(events.CallbackQuery(pattern=r"reboot_yes"))
        async def reboot_yes_handler(event):
            """Handle reboot confirmation."""
            user_id = event.sender_id
            # Log who initiated the reboot
            logger.info(f"User {user_id} confirmed reboot")
            await self.send_message(event, "🔄 *Rebooting the device...*", add_keyboard=False)
            result = self.reboot_device()
            await self.send_message(event, f"```\n{result}\n```")
        
        @self.client.on(events.CallbackQuery(pattern=r"reboot_no"))
        async def reboot_no_handler(event):
            """Handle reboot cancellation."""
            await self.send_message(event, "✅ *Reboot cancelled*")

        @self.client.on(events.NewMessage(pattern='/update'))
        async def update_handler(event):
            """Handle /update command."""
            # Only allow admin to update
            if not self.is_admin(event.sender_id):
                await self.send_message(event, "⛔ Hanya admin yang bisa melakukan update bot")
                return
                
            # Create confirmation buttons
            confirm_buttons = [
                [Button.inline("✅ Yes", b"update_yes"), 
                 Button.inline("❌ No", b"update_no")]
            ]
            
            await self.send_message(
                event, 
                "⚠️ *Are you sure you want to update the bot?*\n\n"
                "This will download the latest version from GitHub.",
                buttons=confirm_buttons,
                add_keyboard=False
            )

        @self.client.on(events.CallbackQuery(pattern=r"update_yes"))
        async def update_yes_handler(event):
            """Handle update confirmation."""
            user_id = event.sender_id
            # Only allow admin to update
            if not self.is_admin(user_id):
                await self.send_message(event, "⛔ Hanya admin yang bisa melakukan update bot")
                return
                
            # Log who initiated the update
            logger.info(f"User {user_id} confirmed update")
            await self.send_message(event, "🔄 Mengupdate BOT...", add_keyboard=False)
            result = self.update_bot()
            await self.send_message(event, f"```\n{result}\n```")

        @self.client.on(events.CallbackQuery(pattern=r"update_no"))
        async def update_no_handler(event):
            """Handle update cancellation."""
            await self.send_message(event, "✅ Update dibatalkan")
        
        @self.client.on(events.NewMessage(pattern='/uninstall'))
        async def uninstall_handler(event):
            """Handle /uninstall command."""
            # Only allow admin to uninstall
            if not self.is_admin(event.sender_id):
                await self.send_message(event, "⛔ Hanya admin yang bisa menghapus bot")
                return
                
            # Create confirmation buttons
            confirm_buttons = [
                [Button.inline("✅ Yes, keep config", b"uninstall_yes_keep"), 
                 Button.inline("✅ Yes, delete all", b"uninstall_yes_delete")],
                [Button.inline("❌ No, cancel", b"uninstall_no")]
            ]
            
            await self.send_message(
                event, 
                "⚠️ *Are you sure you want to uninstall the bot?*\n\n"
                "- Choose *'Yes, keep config'* to save your configuration files\n"
                "- Choose *'Yes, delete all'* to remove everything\n"
                "- Choose *'No, cancel'* to abort uninstallation",
                buttons=confirm_buttons,
                add_keyboard=False
            )

        @self.client.on(events.CallbackQuery(pattern=r"uninstall_yes_keep"))
        async def uninstall_yes_keep_handler(event):
            """Handle uninstall with config preservation."""
            user_id = event.sender_id
            # Only allow admin to uninstall
            if not self.is_admin(user_id):
                await self.send_message(event, "⛔ Hanya admin yang bisa menghapus bot")
                return
                
            # Log who initiated the uninstall
            logger.info(f"User {user_id} confirmed uninstall (keeping config)")
            await self.send_message(event, "🗑️ *Uninstalling the bot (keeping configuration)...*", add_keyboard=False)
            result = self.uninstall_bot(keep_config=True)
            await self.send_message(event, f"```\n{result}\n```")
            
            # Send a final message before the bot stops
            await self.client.send_message(
                event.chat_id,
                "👋 Bot telah di hapus.. BOT by: REVD.CLOUD\n\n"
                "Untuk menginstall kembali bot, jalankan perintah berikut di terminal:\n"
                "```\nopkg update && (cd /tmp && curl -sLko revd_installer.sh https://raw.githubusercontent.com/revaldieka/telebotaku/main/revd_installer.sh && chmod +x revd_installer.sh && sh revd_installer.sh)\n```"
            )
            
            # Exit the bot process
            logger.info("Bot uninstalled, exiting process")
            import sys
            sys.exit(0)

        @self.client.on(events.CallbackQuery(pattern=r"uninstall_yes_delete"))
        async def uninstall_yes_delete_handler(event):
            """Handle uninstall without config preservation."""
            user_id = event.sender_id
            # Only allow admin to uninstall
            if not self.is_admin(user_id):
                await self.send_message(event, "⛔ Hanya admin yang bisa menghapus bot")
                return
                
            # Log who initiated the uninstall
            logger.info(f"User {user_id} confirmed uninstall (deleting all)")
            await self.send_message(event, "🗑️ Menghapus bot (menghapus semua data)", add_keyboard=False)
            result = self.uninstall_bot(keep_config=False)
            await self.send_message(event, f"```\n{result}\n```")
            
            # Send a final message before the bot stops
            await self.client.send_message(
                event.chat_id,
                "👋 Bot telah di hapus.. BOT by: REVD.CLOUD\n\n"
                "Untuk menginstall kembali bot, jalankan perintah berikut di terminal:\n"
                "```\nopkg update && (cd /tmp && curl -sLko revd_installer.sh https://raw.githubusercontent.com/revaldieka/telebotaku/main/revd_installer.sh && chmod +x revd_installer.sh && sh revd_installer.sh)\n```"
            )
            
            # Exit the bot process
            logger.info("Bot uninstalled, exiting process")
            import sys
            sys.exit(0)

        @self.client.on(events.CallbackQuery(pattern=r"uninstall_no"))
        async def uninstall_no_handler(event):
            """Handle uninstall cancellation."""
            await self.send_message(event, "✅ Gajadi dihapus")
        
        @self.client.on(events.NewMessage(pattern='/clearram'))
        async def clearram_handler(event):
            """Handle /clearram command."""
            await self.send_message(event, "🧹 Membersihkan RAM cache...", add_keyboard=False)
            result = self.clear_ram()
            await self.send_message(event, f"```\n{result}\n```")
        
        @self.client.on(events.NewMessage(pattern='/network'))
        async def network_handler(event):
            """Handle /network command."""
            await self.send_message(event, "📊Tunggu sebentar cik...", add_keyboard=False)
            result = self.get_network_stats()
            await self.send_message(event, f"```\n{result}\n```")
        
        @self.client.on(events.NewMessage(pattern='/speedtest'))
        async def speedtest_handler(event):
            """Handle /speedtest command."""
            await self.send_message(event, "🚀 Tunggu sebentar cik lagi cek speed...", add_keyboard=False)
            result = self.run_speedtest()
            await self.send_message(event, f"```\n{result}\n```")
        
        @self.client.on(events.NewMessage(pattern='/ping'))
        async def ping_handler(event):
            """Handle /ping command."""
            # Extract target from command if provided
            command_parts = event.text.split()
            target = None
            if len(command_parts) > 1:
                target = command_parts[1]
                await self.send_message(event, f"📡 *Running ping test to {target}...*", add_keyboard=False)
            else:
                # Just show a generic message, not mentioning default target
                await self.send_message(event, f"📡 Tunggu sebentar cik...", add_keyboard=False)
            
            result = self.run_ping(target)
            await self.send_message(event, f"```\n{result}\n```")

        @self.client.on(events.NewMessage(pattern='/userlist'))
        async def userlist_handler(event):
            """Handle /userlist command."""
            await self.send_message(event, "👥 *Mengambil daftar pengguna...*", add_keyboard=False)
            result = self.get_user_list()
            await self.send_message(event, f"```\n{result}\n```")
        
        # ==================== NEW COMMAND HANDLERS ====================
        
        @self.client.on(events.NewMessage(pattern='/wifi'))
        async def wifi_handler(event):
            """Handle /wifi command."""
            command_parts = event.text.split()
            
            if len(command_parts) == 1:
                # Show WiFi status with WiFi keyboard
                await self.send_message(event, "📶 *Mengambil status WiFi...*", add_keyboard=False)
                result = self.get_wifi_status()
                await self.send_message(event, f"```\n{result}\n```", buttons=self.get_wifi_keyboard())
            elif len(command_parts) >= 2:
                action = command_parts[1].lower()
                if action == "on":
                    if not self.is_admin(event.sender_id):
                        await self.send_message(event, "⛔ *Hanya admin yang bisa mengubah WiFi*")
                        return
                    await self.send_message(event, "📶 *Menyalakan WiFi...*", add_keyboard=False)
                    result = self.wifi_on()
                    await self.send_message(event, f"```\n{result}\n```")
                elif action == "off":
                    if not self.is_admin(event.sender_id):
                        await self.send_message(event, "⛔ *Hanya admin yang bisa mengubah WiFi*")
                        return
                    await self.send_message(event, "📶 *Mematikan WiFi...*", add_keyboard=False)
                    result = self.wifi_off()
                    await self.send_message(event, f"```\n{result}\n```")
                elif action == "pass" and len(command_parts) >= 3:
                    if not self.is_admin(event.sender_id):
                        await self.send_message(event, "⛔ *Hanya admin yang bisa mengubah password WiFi*")
                        return
                    new_pass = command_parts[2]
                    await self.send_message(event, "🔑 *Mengubah password WiFi...*", add_keyboard=False)
                    result = self.change_wifi_password(new_pass)
                    await self.send_message(event, f"```\n{result}\n```")
                else:
                    await self.send_message(event, "❓ *Perintah tidak dikenal*\n\nGunakan:\n`/wifi` - Status\n`/wifi on` - Nyalakan\n`/wifi off` - Matikan\n`/wifi pass <password>` - Ganti password")
        
        @self.client.on(events.NewMessage(pattern='/bandwidth'))
        async def bandwidth_handler(event):
            """Handle /bandwidth command."""
            await self.send_message(event, "📊 *Mengambil data bandwidth...*", add_keyboard=False)
            result = self.get_bandwidth()
            await self.send_message(event, f"```\n{result}\n```")
        
        @self.client.on(events.NewMessage(pattern='/block'))
        async def block_handler(event):
            """Handle /block command."""
            if not self.is_admin(event.sender_id):
                await self.send_message(event, "⛔ *Hanya admin yang bisa memblokir perangkat*")
                return
            
            command_parts = event.text.split()
            if len(command_parts) < 2:
                await self.send_message(event, "❓ *Penggunaan:* `/block <MAC_ADDRESS>`\n\nContoh: `/block AA:BB:CC:DD:EE:FF`", buttons=self.get_block_keyboard())
                return
            
            mac = command_parts[1]
            await self.send_message(event, f"🚫 *Memblokir device {mac}...*", add_keyboard=False)
            result = self.block_mac(mac)
            await self.send_message(event, f"```\n{result}\n```")
        
        @self.client.on(events.NewMessage(pattern='/unblock'))
        async def unblock_handler(event):
            """Handle /unblock command."""
            if not self.is_admin(event.sender_id):
                await self.send_message(event, "⛔ *Hanya admin yang bisa unblock perangkat*")
                return
            
            command_parts = event.text.split()
            if len(command_parts) < 2:
                await self.send_message(event, "❓ *Penggunaan:* `/unblock <MAC_ADDRESS>`\n\nContoh: `/unblock AA:BB:CC:DD:EE:FF`")
                return
            
            mac = command_parts[1]
            await self.send_message(event, f"✅ *Unblocking device {mac}...*", add_keyboard=False)
            result = self.unblock_mac(mac)
            await self.send_message(event, f"```\n{result}\n```")
        
        @self.client.on(events.NewMessage(pattern='/blocklist'))
        async def blocklist_handler(event):
            """Handle /blocklist command."""
            await self.send_message(event, "📋 *Mengambil daftar blocked devices...*", add_keyboard=False)
            result = self.list_blocked_macs()
            await self.send_message(event, f"```\n{result}\n```", buttons=self.get_block_keyboard())
        
        @self.client.on(events.NewMessage(pattern='/backup'))
        async def backup_handler(event):
            """Handle /backup command."""
            if not self.is_admin(event.sender_id):
                await self.send_message(event, "⛔ *Hanya admin yang bisa membuat backup*")
                return
            
            await self.send_message(event, "💾 *Membuat backup konfigurasi...*", add_keyboard=False)
            result = self.create_backup("full")
            await self.send_message(event, f"```\n{result}\n```")
            
            # Try to send backup file
            if "BACKUP_FILE_PATH:" in result:
                file_path = result.split("BACKUP_FILE_PATH:")[-1].strip()
                try:
                    await self.client.send_file(event.chat_id, file_path, caption="💾 *Backup file Anda*")
                except Exception as e:
                    logger.error(f"Failed to send backup file: {str(e)}")
        
        @self.client.on(events.NewMessage(pattern='/alert'))
        async def alert_handler(event):
            """Handle /alert command."""
            await self.send_message(event, "🔔 *Alert System*\n\nPilih opsi di bawah:", buttons=self.get_alert_keyboard())
        
        # ==================== END NEW COMMAND HANDLERS ====================
        
        # Handle button clicks
        @self.client.on(events.NewMessage())
        async def button_handler(event):
            """Handle button clicks."""
            if not isinstance(event.message.message, str):
                return
            
            text = event.message.message
            
            # Process button presses based on text
            if text == "📊 System Info":
                await self.send_message(event, "🔍 *Mengambil informasi sistem...*", add_keyboard=False)
                result = self.get_overview()
                await self.send_message(event, f"```\n{result}\n```")
            elif text == "🔄 Reboot":
                await reboot_handler(event)
            elif text == "🧹 Clear RAM":
                await self.send_message(event, "🧹 *Membersihkan RAM cache...*", add_keyboard=False)
                result = self.clear_ram()
                await self.send_message(event, f"```\n{result}\n```")
            elif text == "🌐 Network Stats":
                await self.send_message(event, "📊 *Mengambil statistik jaringan...*", add_keyboard=False)
                result = self.get_network_stats()
                await self.send_message(event, f"```\n{result}\n```")
            elif text == "🚀 Speed Test":
                await self.send_message(event, "🚀 *Menjalankan speed test...*\n_Mohon tunggu, ini membutuhkan waktu..._", add_keyboard=False)
                result = self.run_speedtest()
                await self.send_message(event, f"```\n{result}\n```")
            elif text == "📡 Ping Test":
                await self.send_message(event, "📡 *Menjalankan ping test...*", add_keyboard=False)
                result = self.run_ping()
                await self.send_message(event, f"```\n{result}\n```")
            elif text == "👥 User List":
                await self.send_message(event, "👥 *Mengambil daftar pengguna...*", add_keyboard=False)
                result = self.get_user_list()
                await self.send_message(event, f"```\n{result}\n```")
            
            # ===== NEW BUTTON HANDLERS =====
            
            # WiFi Control
            elif text == "📶 WiFi Control":
                await self.send_message(event, "📶 *Mengambil status WiFi...*", add_keyboard=False)
                result = self.get_wifi_status()
                await self.send_message(event, f"```\n{result}\n```", buttons=self.get_wifi_keyboard())
            elif text == "📶 WiFi Status":
                await self.send_message(event, "📶 *Mengambil status WiFi...*", add_keyboard=False)
                result = self.get_wifi_status()
                await self.send_message(event, f"```\n{result}\n```", buttons=self.get_wifi_keyboard())
            elif text == "✅ WiFi ON":
                if not self.is_admin(event.sender_id):
                    await self.send_message(event, "⛔ *Hanya admin yang bisa mengubah WiFi*")
                    return
                await self.send_message(event, "📶 *Menyalakan WiFi...*", add_keyboard=False)
                result = self.wifi_on()
                await self.send_message(event, f"```\n{result}\n```", buttons=self.get_wifi_keyboard())
            elif text == "❌ WiFi OFF":
                if not self.is_admin(event.sender_id):
                    await self.send_message(event, "⛔ *Hanya admin yang bisa mengubah WiFi*")
                    return
                await self.send_message(event, "📶 *Mematikan WiFi...*", add_keyboard=False)
                result = self.wifi_off()
                await self.send_message(event, f"```\n{result}\n```", buttons=self.get_wifi_keyboard())
            elif text == "🔑 Ganti Password WiFi":
                if not self.is_admin(event.sender_id):
                    await self.send_message(event, "⛔ *Hanya admin yang bisa mengubah password WiFi*")
                    return
                await self.send_message(event, "🔑 *Untuk mengganti password WiFi, gunakan perintah:*\n\n`/wifi pass <password_baru>`\n\nContoh: `/wifi pass MyNewPassword123`", buttons=self.get_wifi_keyboard())
            
            # Bandwidth Monitor
            elif text == "📊 Bandwidth":
                await self.send_message(event, "📊 *Mengambil data bandwidth...*", add_keyboard=False)
                result = self.get_bandwidth()
                await self.send_message(event, f"```\n{result}\n```")
            
            # Block Device
            elif text == "🚫 Block Device":
                await self.send_message(event, "🚫 *Block Device Menu*\n\nPilih opsi di bawah:", buttons=self.get_block_keyboard())
            elif text == "📋 Daftar Blocked":
                await self.send_message(event, "📋 *Mengambil daftar blocked devices...*", add_keyboard=False)
                result = self.list_blocked_macs()
                await self.send_message(event, f"```\n{result}\n```", buttons=self.get_block_keyboard())
            elif text == "🚫 Block MAC":
                if not self.is_admin(event.sender_id):
                    await self.send_message(event, "⛔ *Hanya admin yang bisa memblokir perangkat*")
                    return
                await self.send_message(event, "🚫 *Untuk memblokir perangkat, gunakan perintah:*\n\n`/block <MAC_ADDRESS>`\n\nContoh: `/block AA:BB:CC:DD:EE:FF`", buttons=self.get_block_keyboard())
            elif text == "✅ Unblock MAC":
                if not self.is_admin(event.sender_id):
                    await self.send_message(event, "⛔ *Hanya admin yang bisa unblock perangkat*")
                    return
                await self.send_message(event, "✅ *Untuk unblock perangkat, gunakan perintah:*\n\n`/unblock <MAC_ADDRESS>`\n\nContoh: `/unblock AA:BB:CC:DD:EE:FF`", buttons=self.get_block_keyboard())
            
            # Backup Config
            elif text == "💾 Backup Config":
                if not self.is_admin(event.sender_id):
                    await self.send_message(event, "⛔ *Hanya admin yang bisa membuat backup*")
                    return
                await self.send_message(event, "💾 *Membuat backup konfigurasi...*", add_keyboard=False)
                result = self.create_backup("full")
                await self.send_message(event, f"```\n{result}\n```")
                
                # Try to send backup file
                if "BACKUP_FILE_PATH:" in result:
                    file_path = result.split("BACKUP_FILE_PATH:")[-1].strip()
                    try:
                        await self.client.send_file(event.chat_id, file_path, caption="💾 *Backup file Anda*")
                    except Exception as e:
                        logger.error(f"Failed to send backup file: {str(e)}")
            
            # Alert System
            elif text == "🔔 Alert System":
                await self.send_message(event, "🔔 *Alert System*\n\nSistem ini akan memberi notifikasi saat ada device baru yang terhubung ke jaringan.\n\nPilih opsi di bawah:", buttons=self.get_alert_keyboard())
            elif text == "🔍 Cek Device Baru":
                await self.send_message(event, "🔍 *Memeriksa device baru...*", add_keyboard=False)
                result = self.check_new_devices()
                if "NEW_DEVICE_ALERT" in result:
                    await self.send_message(event, "🚨 *DEVICE BARU TERDETEKSI!*\n\n" + result.replace("NEW_DEVICE_ALERT", "").strip(), buttons=self.get_alert_keyboard())
                else:
                    await self.send_message(event, "✅ *Tidak ada device baru yang terdeteksi*", buttons=self.get_alert_keyboard())
            elif text == "📋 Riwayat Alert":
                await self.send_message(event, "📋 *Mengambil riwayat alert...*", add_keyboard=False)
                result = self.get_alert_history()
                await self.send_message(event, f"```\n{result}\n```", buttons=self.get_alert_keyboard())
            elif text == "🔄 Reset Known Devices":
                if not self.is_admin(event.sender_id):
                    await self.send_message(event, "⛔ *Hanya admin yang bisa reset known devices*")
                    return
                result = self.reset_known_devices()
                await self.send_message(event, f"```\n{result}\n```", buttons=self.get_alert_keyboard())
            elif text == "🗑️ Hapus Riwayat":
                if not self.is_admin(event.sender_id):
                    await self.send_message(event, "⛔ *Hanya admin yang bisa hapus riwayat*")
                    return
                result = self.clear_alert_history()
                await self.send_message(event, f"```\n{result}\n```", buttons=self.get_alert_keyboard())
            
            # Back to Main Menu
            elif text == "🔙 Menu Utama":
                await self.send_message(event, "🏠 *Menu Utama*\n\nPilih opsi di bawah:")
            
            # ===== END NEW BUTTON HANDLERS =====
            
            elif text == "⬆️ Update Bot":
                # Only allow admin to update
                if not self.is_admin(event.sender_id):
                    await self.send_message(event, "⛔ *Hanya admin yang bisa melakukan update bot*")
                    return
                await update_handler(event)
            elif text == "🗑️ Uninstall Bot":
                # Only allow admin to uninstall
                if not self.is_admin(event.sender_id):
                    await self.send_message(event, "⛔ *Hanya admin yang bisa menghapus bot*")
                    return
                await uninstall_handler(event)
        
        # Admin verification
        @self.client.on(events.NewMessage())
        async def admin_check_handler(event):
            """Verify if the user is an admin."""
            # Skip messages from the bot itself
            if event.sender_id == self.me.id:  # Fixed: Use self.me.id instead of self.client.user_id
                return
                
            # If message is from non-admin, check if it's a command
            if not self.is_admin(event.sender_id):
                # Check if the message is a command that requires admin access
                if (event.message.message.startswith('/update') or 
                    event.message.message == "⬆️ Update Bot" or
                    event.message.message.startswith('/uninstall') or
                    event.message.message == "🗑️ Uninstall Bot"):
                    await self.send_message(event, "⛔ Hanya admin yang bisa melakukan")
                    return
                    
                # For all other commands, allow access for any user

async def main():
    """Main entry point for the bot."""
    try:
        # Create the bot instance
        bot = OpenWRTBot(CONFIG)
        
        # Verify all required scripts are present
        if not bot.verify_scripts():
            logger.warning("Some required scripts are missing. Bot functionality will be limited.")
        
        # Initialize the client
        await bot.init_client()
        
        logger.info(f"Bot started for {CONFIG['device_name']}")
        
        # Keep the bot running
        await bot.client.run_until_disconnected()
    except Exception as e:
        logger.error(f"Bot crashed: {str(e)}")
        raise

if __name__ == "__main__":
    # Run the bot
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
