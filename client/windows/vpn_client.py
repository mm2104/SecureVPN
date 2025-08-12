#!/usr/bin/env python3
"""
SecureVPN Windows Client
Cross-platform VPN client with GUI for WireGuard connections.
"""

import os
import sys
import json
import subprocess
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import psutil
import requests
from datetime import datetime

class VPNClient:
    """WireGuard VPN Client for Windows"""
    
    def __init__(self):
        self.config_dir = Path.home() / ".securevpn"
        self.config_dir.mkdir(exist_ok=True)
        
        self.profiles_file = self.config_dir / "profiles.json"
        self.settings_file = self.config_dir / "settings.json"
        
        # Default settings
        self.settings = {
            "auto_connect": False,
            "kill_switch": True,
            "dns_leak_protection": True,
            "ipv6_leak_protection": True,
            "auto_start": False,
            "selected_profile": None
        }
        
        self.profiles = {}
        self.connected_profile = None
        self.connection_thread = None
        self.monitoring_thread = None
        self.is_connected = False
        
        self._load_settings()
        self._load_profiles()
        
        # Initialize GUI
        self.root = tk.Tk()
        self.root.title("SecureVPN Client")
        self.root.geometry("600x500")
        self.root.resizable(True, True)
        
        # Set icon (if available)
        try:
            self.root.iconbitmap("icon.ico")
        except:
            pass
        
        self._create_gui()
        self._start_monitoring()
    
    def _load_settings(self):
        """Load client settings"""
        try:
            if self.settings_file.exists():
                with open(self.settings_file, 'r') as f:
                    loaded_settings = json.load(f)
                    self.settings.update(loaded_settings)
        except Exception as e:
            print(f"Failed to load settings: {e}")
    
    def _save_settings(self):
        """Save client settings"""
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(self.settings, f, indent=2)
        except Exception as e:
            print(f"Failed to save settings: {e}")
    
    def _load_profiles(self):
        """Load VPN profiles"""
        try:
            if self.profiles_file.exists():
                with open(self.profiles_file, 'r') as f:
                    self.profiles = json.load(f)
        except Exception as e:
            print(f"Failed to load profiles: {e}")
    
    def _save_profiles(self):
        """Save VPN profiles"""
        try:
            with open(self.profiles_file, 'w') as f:
                json.dump(self.profiles, f, indent=2)
        except Exception as e:
            print(f"Failed to save profiles: {e}")
    
    def _create_gui(self):
        """Create the main GUI"""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="SecureVPN Client", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Connection status
        self.status_frame = ttk.LabelFrame(main_frame, text="Connection Status", padding="10")
        self.status_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.status_label = ttk.Label(self.status_frame, text="Disconnected", 
                                     font=("Arial", 12, "bold"), foreground="red")
        self.status_label.grid(row=0, column=0, sticky=tk.W)
        
        self.ip_label = ttk.Label(self.status_frame, text="Public IP: Unknown")
        self.ip_label.grid(row=1, column=0, sticky=tk.W)
        
        # Profile selection
        profile_frame = ttk.LabelFrame(main_frame, text="VPN Profiles", padding="10")
        profile_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        profile_frame.columnconfigure(1, weight=1)
        
        ttk.Label(profile_frame, text="Select Profile:").grid(row=0, column=0, sticky=tk.W)
        
        self.profile_var = tk.StringVar()
        self.profile_combo = ttk.Combobox(profile_frame, textvariable=self.profile_var, 
                                         state="readonly", width=30)
        self.profile_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0))
        self.profile_combo.bind('<<ComboboxSelected>>', self._on_profile_selected)
        
        # Profile management buttons
        profile_btn_frame = ttk.Frame(profile_frame)
        profile_btn_frame.grid(row=1, column=0, columnspan=2, pady=(10, 0))
        
        ttk.Button(profile_btn_frame, text="Import Config", 
                  command=self._import_config).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(profile_btn_frame, text="Add Profile", 
                  command=self._add_profile).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(profile_btn_frame, text="Delete Profile", 
                  command=self._delete_profile).pack(side=tk.LEFT)
        
        # Connection controls
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=3, column=0, columnspan=3, pady=(0, 10))
        
        self.connect_btn = ttk.Button(control_frame, text="Connect", 
                                     command=self._toggle_connection, width=15)
        self.connect_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Settings
        settings_frame = ttk.LabelFrame(main_frame, text="Settings", padding="10")
        settings_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.auto_connect_var = tk.BooleanVar(value=self.settings["auto_connect"])
        ttk.Checkbutton(settings_frame, text="Auto-connect on startup", 
                       variable=self.auto_connect_var,
                       command=self._update_settings).grid(row=0, column=0, sticky=tk.W)
        
        self.kill_switch_var = tk.BooleanVar(value=self.settings["kill_switch"])
        ttk.Checkbutton(settings_frame, text="Kill switch (block internet if VPN fails)", 
                       variable=self.kill_switch_var,
                       command=self._update_settings).grid(row=1, column=0, sticky=tk.W)
        
        self.dns_protection_var = tk.BooleanVar(value=self.settings["dns_leak_protection"])
        ttk.Checkbutton(settings_frame, text="DNS leak protection", 
                       variable=self.dns_protection_var,
                       command=self._update_settings).grid(row=2, column=0, sticky=tk.W)
        
        self.ipv6_protection_var = tk.BooleanVar(value=self.settings["ipv6_leak_protection"])
        ttk.Checkbutton(settings_frame, text="IPv6 leak protection", 
                       variable=self.ipv6_protection_var,
                       command=self._update_settings).grid(row=3, column=0, sticky=tk.W)
        
        # Log area
        log_frame = ttk.LabelFrame(main_frame, text="Connection Log", padding="10")
        log_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(5, weight=1)
        
        self.log_text = tk.Text(log_frame, height=8, wrap=tk.WORD)
        log_scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Update GUI
        self._update_profile_list()
        self._update_gui_state()
        
        # Log initial message
        self._log("SecureVPN Client started")
    
    def _log(self, message: str):
        """Add message to log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {message}\n"
        
        self.log_text.insert(tk.END, log_message)
        self.log_text.see(tk.END)
        
        # Limit log size
        lines = self.log_text.get("1.0", tk.END).split('\n')
        if len(lines) > 100:
            self.log_text.delete("1.0", f"{len(lines)-100}.0")
    
    def _update_profile_list(self):
        """Update the profile dropdown list"""
        profile_names = list(self.profiles.keys())
        self.profile_combo['values'] = profile_names
        
        if self.settings["selected_profile"] in profile_names:
            self.profile_var.set(self.settings["selected_profile"])
        elif profile_names:
            self.profile_var.set(profile_names[0])
    
    def _on_profile_selected(self, event=None):
        """Handle profile selection"""
        selected = self.profile_var.get()
        if selected:
            self.settings["selected_profile"] = selected
            self._save_settings()
    
    def _update_settings(self):
        """Update settings from GUI"""
        self.settings["auto_connect"] = self.auto_connect_var.get()
        self.settings["kill_switch"] = self.kill_switch_var.get()
        self.settings["dns_leak_protection"] = self.dns_protection_var.get()
        self.settings["ipv6_leak_protection"] = self.ipv6_protection_var.get()
        self._save_settings()
    
    def _import_config(self):
        """Import WireGuard configuration file"""
        file_path = filedialog.askopenfilename(
            title="Select WireGuard Configuration",
            filetypes=[("WireGuard Config", "*.conf"), ("All Files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'r') as f:
                    config_content = f.read()
                
                # Parse profile name from filename
                profile_name = Path(file_path).stem
                
                # Simple dialog for profile name
                profile_name = tk.simpledialog.askstring("Profile Name", 
                                                        f"Enter name for this profile:", 
                                                        initialvalue=profile_name)
                
                if profile_name:
                    self.profiles[profile_name] = {
                        "config": config_content,
                        "created_at": datetime.now().isoformat(),
                        "type": "imported"
                    }
                    self._save_profiles()
                    self._update_profile_list()
                    self._log(f"Imported profile: {profile_name}")
                    
            except Exception as e:
                messagebox.showerror("Error", f"Failed to import configuration: {e}")
    
    def _add_profile(self):
        """Add new profile manually"""
        dialog = ProfileDialog(self.root)
        if dialog.result:
            name, server, public_key, private_key, preshared_key = dialog.result
            
            # Create WireGuard config
            config = f"""[Interface]
PrivateKey = {private_key}
Address = 10.8.0.0/24
DNS = 1.1.1.1, 1.0.0.1

[Peer]
PublicKey = {public_key}
PresharedKey = {preshared_key}
Endpoint = {server}
AllowedIPs = 0.0.0.0/0, ::/0
PersistentKeepalive = 25
"""
            
            self.profiles[name] = {
                "config": config,
                "created_at": datetime.now().isoformat(),
                "type": "manual"
            }
            self._save_profiles()
            self._update_profile_list()
            self._log(f"Added profile: {name}")
    
    def _delete_profile(self):
        """Delete selected profile"""
        selected = self.profile_var.get()
        if not selected:
            messagebox.showwarning("Warning", "Please select a profile to delete")
            return
        
        if messagebox.askyesno("Confirm", f"Delete profile '{selected}'?"):
            if selected in self.profiles:
                del self.profiles[selected]
                self._save_profiles()
                self._update_profile_list()
                self._log(f"Deleted profile: {selected}")
    
    def _toggle_connection(self):
        """Toggle VPN connection"""
        if self.is_connected:
            self._disconnect()
        else:
            self._connect()
    
    def _connect(self):
        """Connect to VPN"""
        selected_profile = self.profile_var.get()
        if not selected_profile or selected_profile not in self.profiles:
            messagebox.showwarning("Warning", "Please select a valid profile")
            return
        
        if self.is_connected:
            return
        
        self._log(f"Connecting to {selected_profile}...")
        
        # Start connection in separate thread
        self.connection_thread = threading.Thread(
            target=self._connect_worker, 
            args=(selected_profile,),
            daemon=True
        )
        self.connection_thread.start()
    
    def _connect_worker(self, profile_name: str):
        """Worker thread for VPN connection"""
        try:
            profile = self.profiles[profile_name]
            config_content = profile["config"]
            
            # Apply security settings
            if self.settings["ipv6_leak_protection"]:
                config_content = self._apply_ipv6_protection(config_content)
            
            # Write temporary config file
            temp_config = self.config_dir / f"{profile_name}.conf"
            with open(temp_config, 'w') as f:
                f.write(config_content)
            
            # Connect using WireGuard
            if sys.platform == "win32":
                # Windows WireGuard connection
                cmd = f'wireguard /installtunnelservice "{temp_config}"'
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            else:
                # Linux WireGuard connection
                cmd = ["wg-quick", "up", str(temp_config)]
                result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                self.is_connected = True
                self.connected_profile = profile_name
                self._log(f"Connected to {profile_name}")
                
                # Apply kill switch if enabled
                if self.settings["kill_switch"]:
                    self._enable_kill_switch()
                
                # Update GUI in main thread
                self.root.after(0, self._update_gui_state)
                
            else:
                self._log(f"Connection failed: {result.stderr}")
                messagebox.showerror("Connection Error", f"Failed to connect: {result.stderr}")
                
        except Exception as e:
            self._log(f"Connection error: {e}")
            messagebox.showerror("Error", f"Connection failed: {e}")
    
    def _disconnect(self):
        """Disconnect from VPN"""
        if not self.is_connected:
            return
        
        self._log("Disconnecting...")
        
        try:
            if sys.platform == "win32":
                # Windows WireGuard disconnection
                cmd = f'wireguard /uninstalltunnelservice "{self.connected_profile}"'
                subprocess.run(cmd, shell=True)
            else:
                # Linux WireGuard disconnection
                temp_config = self.config_dir / f"{self.connected_profile}.conf"
                cmd = ["wg-quick", "down", str(temp_config)]
                subprocess.run(cmd)
            
            # Disable kill switch
            if self.settings["kill_switch"]:
                self._disable_kill_switch()
            
            self.is_connected = False
            self.connected_profile = None
            self._log("Disconnected")
            self._update_gui_state()
            
        except Exception as e:
            self._log(f"Disconnection error: {e}")
    
    def _apply_ipv6_protection(self, config: str) -> str:
        """Apply IPv6 leak protection to config"""
        # Add IPv6 blocking rules
        lines = config.split('\n')
        interface_section = False
        
        for i, line in enumerate(lines):
            if line.strip() == "[Interface]":
                interface_section = True
            elif line.strip().startswith("["):
                interface_section = False
            elif interface_section and line.strip().startswith("PostUp"):
                # Add IPv6 blocking
                lines[i] += "; ip6tables -I OUTPUT -j DROP"
                break
        
        return '\n'.join(lines)
    
    def _enable_kill_switch(self):
        """Enable kill switch (block internet if VPN fails)"""
        try:
            if sys.platform == "win32":
                # Windows firewall rules (simplified)
                subprocess.run([
                    "netsh", "advfirewall", "firewall", "add", "rule",
                    "name=SecureVPN_KillSwitch", "dir=out", "action=block",
                    "profile=any"
                ])
            else:
                # Linux iptables rules
                subprocess.run(["iptables", "-I", "OUTPUT", "-j", "DROP"])
                subprocess.run(["iptables", "-I", "OUTPUT", "-o", "wg0", "-j", "ACCEPT"])
                subprocess.run(["iptables", "-I", "OUTPUT", "-o", "lo", "-j", "ACCEPT"])
            
            self._log("Kill switch enabled")
            
        except Exception as e:
            self._log(f"Failed to enable kill switch: {e}")
    
    def _disable_kill_switch(self):
        """Disable kill switch"""
        try:
            if sys.platform == "win32":
                # Remove Windows firewall rules
                subprocess.run([
                    "netsh", "advfirewall", "firewall", "delete", "rule",
                    "name=SecureVPN_KillSwitch"
                ])
            else:
                # Remove Linux iptables rules
                subprocess.run(["iptables", "-D", "OUTPUT", "-j", "DROP"])
                subprocess.run(["iptables", "-D", "OUTPUT", "-o", "wg0", "-j", "ACCEPT"])
                subprocess.run(["iptables", "-D", "OUTPUT", "-o", "lo", "-j", "ACCEPT"])
            
            self._log("Kill switch disabled")
            
        except Exception as e:
            self._log(f"Failed to disable kill switch: {e}")
    
    def _start_monitoring(self):
        """Start connection monitoring thread"""
        self.monitoring_thread = threading.Thread(target=self._monitor_connection, daemon=True)
        self.monitoring_thread.start()
    
    def _monitor_connection(self):
        """Monitor VPN connection status"""
        while True:
            try:
                if self.is_connected:
                    # Check if WireGuard interface is still up
                    if sys.platform == "win32":
                        # Windows check (simplified)
                        result = subprocess.run(["wg", "show"], capture_output=True, text=True)
                        if result.returncode != 0:
                            self.is_connected = False
                            self.root.after(0, self._update_gui_state)
                            self._log("Connection lost")
                    else:
                        # Linux check
                        result = subprocess.run(["wg", "show"], capture_output=True, text=True)
                        if "wg0" not in result.stdout:
                            self.is_connected = False
                            self.root.after(0, self._update_gui_state)
                            self._log("Connection lost")
                
                # Update public IP
                self._update_public_ip()
                
                time.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                print(f"Monitoring error: {e}")
                time.sleep(30)
    
    def _update_public_ip(self):
        """Update public IP address display"""
        try:
            response = requests.get("https://api.ipify.org", timeout=5)
            if response.status_code == 200:
                ip = response.text.strip()
                self.root.after(0, lambda: self.ip_label.config(text=f"Public IP: {ip}"))
        except:
            pass  # Ignore errors
    
    def _update_gui_state(self):
        """Update GUI based on connection state"""
        if self.is_connected:
            self.status_label.config(text=f"Connected to {self.connected_profile}", 
                                   foreground="green")
            self.connect_btn.config(text="Disconnect")
        else:
            self.status_label.config(text="Disconnected", foreground="red")
            self.connect_btn.config(text="Connect")
    
    def run(self):
        """Start the GUI application"""
        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        # Auto-connect if enabled
        if self.settings["auto_connect"] and self.settings["selected_profile"]:
            self.root.after(1000, self._connect)  # Connect after 1 second
        
        self.root.mainloop()
    
    def _on_closing(self):
        """Handle application closing"""
        if self.is_connected:
            self._disconnect()
        self.root.destroy()


class ProfileDialog:
    """Dialog for adding new VPN profile"""
    
    def __init__(self, parent):
        self.result = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Add VPN Profile")
        self.dialog.geometry("400x300")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center the dialog
        self.dialog.geometry("+%d+%d" % (parent.winfo_rootx() + 50, parent.winfo_rooty() + 50))
        
        self._create_dialog()
    
    def _create_dialog(self):
        """Create dialog UI"""
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Profile name
        ttk.Label(main_frame, text="Profile Name:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        self.name_entry = ttk.Entry(main_frame, width=40)
        self.name_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # Server endpoint
        ttk.Label(main_frame, text="Server Endpoint:").grid(row=1, column=0, sticky=tk.W, pady=(0, 5))
        self.server_entry = ttk.Entry(main_frame, width=40)
        self.server_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # Server public key
        ttk.Label(main_frame, text="Server Public Key:").grid(row=2, column=0, sticky=tk.W, pady=(0, 5))
        self.public_key_entry = ttk.Entry(main_frame, width=40)
        self.public_key_entry.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # Client private key
        ttk.Label(main_frame, text="Client Private Key:").grid(row=3, column=0, sticky=tk.W, pady=(0, 5))
        self.private_key_entry = ttk.Entry(main_frame, width=40)
        self.private_key_entry.grid(row=3, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # Pre-shared key
        ttk.Label(main_frame, text="Pre-shared Key:").grid(row=4, column=0, sticky=tk.W, pady=(0, 5))
        self.preshared_key_entry = ttk.Entry(main_frame, width=40)
        self.preshared_key_entry.grid(row=4, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=5, column=0, columnspan=2, pady=(20, 0))
        
        ttk.Button(button_frame, text="OK", command=self._ok_clicked).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Cancel", command=self._cancel_clicked).pack(side=tk.LEFT)
        
        # Configure grid weights
        main_frame.columnconfigure(1, weight=1)
        
        # Focus on name entry
        self.name_entry.focus()
    
    def _ok_clicked(self):
        """Handle OK button"""
        name = self.name_entry.get().strip()
        server = self.server_entry.get().strip()
        public_key = self.public_key_entry.get().strip()
        private_key = self.private_key_entry.get().strip()
        preshared_key = self.preshared_key_entry.get().strip()
        
        if not all([name, server, public_key, private_key]):
            messagebox.showwarning("Warning", "Please fill in all required fields")
            return
        
        self.result = (name, server, public_key, private_key, preshared_key)
        self.dialog.destroy()
    
    def _cancel_clicked(self):
        """Handle Cancel button"""
        self.dialog.destroy()


if __name__ == "__main__":
    # Import tkinter.simpledialog for profile name input
    import tkinter.simpledialog
    
    try:
        client = VPNClient()
        client.run()
    except KeyboardInterrupt:
        print("Client terminated by user")
    except Exception as e:
        print(f"Client error: {e}")
        messagebox.showerror("Error", f"Application error: {e}")
