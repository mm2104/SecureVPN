#!/usr/bin/env python3
"""
SecureVPN Linux Client
Linux-specific VPN client with system integration.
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
import requests
from datetime import datetime

class LinuxVPNClient:
    """WireGuard VPN Client for Linux"""
    
    def __init__(self):
        self.config_dir = Path.home() / ".config" / "securevpn"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        self.profiles_file = self.config_dir / "profiles.json"
        self.settings_file = self.config_dir / "settings.json"
        
        # Default settings
        self.settings = {
            "auto_connect": False,
            "kill_switch": True,
            "dns_leak_protection": True,
            "ipv6_leak_protection": True,
            "auto_start": False,
            "selected_profile": None,
            "system_tray": True
        }
        
        self.profiles = {}
        self.connected_profile = None
        self.is_connected = False
        self.interface_name = "wg-securevpn"
        
        self._load_settings()
        self._load_profiles()
        
        # Check for WireGuard tools
        if not self._check_wireguard():
            print("Error: WireGuard tools not found. Please install wireguard-tools package.")
            sys.exit(1)
        
        # Initialize GUI
        self.root = tk.Tk()
        self.root.title("SecureVPN Client - Linux")
        self.root.geometry("650x550")
        self.root.resizable(True, True)
        
        self._create_gui()
        self._start_monitoring()
    
    def _check_wireguard(self) -> bool:
        """Check if WireGuard tools are available"""
        try:
            subprocess.run(["wg", "--version"], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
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
                               font=("Sans", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Connection status
        self.status_frame = ttk.LabelFrame(main_frame, text="Connection Status", padding="10")
        self.status_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.status_label = ttk.Label(self.status_frame, text="Disconnected", 
                                     font=("Sans", 12, "bold"), foreground="red")
        self.status_label.grid(row=0, column=0, sticky=tk.W)
        
        self.ip_label = ttk.Label(self.status_frame, text="Public IP: Unknown")
        self.ip_label.grid(row=1, column=0, sticky=tk.W)
        
        self.interface_label = ttk.Label(self.status_frame, text="Interface: None")
        self.interface_label.grid(row=2, column=0, sticky=tk.W)
        
        # Profile management
        profile_frame = ttk.LabelFrame(main_frame, text="VPN Profiles", padding="10")
        profile_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        profile_frame.columnconfigure(1, weight=1)
        
        ttk.Label(profile_frame, text="Select Profile:").grid(row=0, column=0, sticky=tk.W)
        
        self.profile_var = tk.StringVar()
        self.profile_combo = ttk.Combobox(profile_frame, textvariable=self.profile_var, 
                                         state="readonly", width=30)
        self.profile_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0))
        self.profile_combo.bind('<<ComboboxSelected>>', self._on_profile_selected)
        
        # Profile buttons
        profile_btn_frame = ttk.Frame(profile_frame)
        profile_btn_frame.grid(row=1, column=0, columnspan=2, pady=(10, 0))
        
        ttk.Button(profile_btn_frame, text="Import Config", 
                  command=self._import_config).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(profile_btn_frame, text="Add Profile", 
                  command=self._add_profile).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(profile_btn_frame, text="Delete Profile", 
                  command=self._delete_profile).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(profile_btn_frame, text="Export Config", 
                  command=self._export_config).pack(side=tk.LEFT)
        
        # Connection controls
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=3, column=0, columnspan=3, pady=(0, 10))
        
        self.connect_btn = ttk.Button(control_frame, text="Connect", 
                                     command=self._toggle_connection, width=15)
        self.connect_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(control_frame, text="Quick Connect", 
                  command=self._quick_connect, width=15).pack(side=tk.LEFT, padx=(0, 10))
        
        # Advanced settings
        settings_frame = ttk.LabelFrame(main_frame, text="Security Settings", padding="10")
        settings_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.auto_connect_var = tk.BooleanVar(value=self.settings["auto_connect"])
        ttk.Checkbutton(settings_frame, text="Auto-connect on startup", 
                       variable=self.auto_connect_var,
                       command=self._update_settings).grid(row=0, column=0, sticky=tk.W)
        
        self.kill_switch_var = tk.BooleanVar(value=self.settings["kill_switch"])
        ttk.Checkbutton(settings_frame, text="Kill switch (requires sudo)", 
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
        
        self.system_tray_var = tk.BooleanVar(value=self.settings["system_tray"])
        ttk.Checkbutton(settings_frame, text="Minimize to system tray", 
                       variable=self.system_tray_var,
                       command=self._update_settings).grid(row=4, column=0, sticky=tk.W)
        
        # Network information
        network_frame = ttk.LabelFrame(main_frame, text="Network Information", padding="10")
        network_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.local_ip_label = ttk.Label(network_frame, text="Local IP: Unknown")
        self.local_ip_label.grid(row=0, column=0, sticky=tk.W)
        
        self.dns_label = ttk.Label(network_frame, text="DNS Servers: Unknown")
        self.dns_label.grid(row=1, column=0, sticky=tk.W)
        
        # Log area
        log_frame = ttk.LabelFrame(main_frame, text="Connection Log", padding="10")
        log_frame.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(6, weight=1)
        
        self.log_text = tk.Text(log_frame, height=6, wrap=tk.WORD)
        log_scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Update GUI
        self._update_profile_list()
        self._update_gui_state()
        self._log("SecureVPN Linux Client started")
    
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
        self.settings["system_tray"] = self.system_tray_var.get()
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
                
                profile_name = Path(file_path).stem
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
        # Simple implementation - in production, use a proper dialog
        profile_name = tk.simpledialog.askstring("Profile Name", "Enter profile name:")
        if not profile_name:
            return
        
        server_endpoint = tk.simpledialog.askstring("Server", "Enter server endpoint (ip:port):")
        if not server_endpoint:
            return
        
        # For now, create a basic template
        config = f"""[Interface]
PrivateKey = YOUR_PRIVATE_KEY_HERE
Address = 10.8.0.0/24
DNS = 1.1.1.1, 1.0.0.1

[Peer]
PublicKey = YOUR_SERVER_PUBLIC_KEY_HERE
Endpoint = {server_endpoint}
AllowedIPs = 0.0.0.0/0, ::/0
PersistentKeepalive = 25
"""
        
        self.profiles[profile_name] = {
            "config": config,
            "created_at": datetime.now().isoformat(),
            "type": "manual"
        }
        self._save_profiles()
        self._update_profile_list()
        self._log(f"Added profile template: {profile_name}")
        messagebox.showinfo("Profile Added", "Profile template created. Please edit the configuration file to add your keys.")
    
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
    
    def _export_config(self):
        """Export selected profile configuration"""
        selected = self.profile_var.get()
        if not selected or selected not in self.profiles:
            messagebox.showwarning("Warning", "Please select a profile to export")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="Export Configuration",
            defaultextension=".conf",
            filetypes=[("WireGuard Config", "*.conf"), ("All Files", "*.*")],
            initialvalue=f"{selected}.conf"
        )
        
        if file_path:
            try:
                with open(file_path, 'w') as f:
                    f.write(self.profiles[selected]["config"])
                self._log(f"Exported {selected} to {file_path}")
                messagebox.showinfo("Export Complete", f"Configuration exported to {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export configuration: {e}")
    
    def _toggle_connection(self):
        """Toggle VPN connection"""
        if self.is_connected:
            self._disconnect()
        else:
            self._connect()
    
    def _quick_connect(self):
        """Quick connect to first available profile"""
        if self.profiles:
            first_profile = list(self.profiles.keys())[0]
            self.profile_var.set(first_profile)
            self._connect()
        else:
            messagebox.showwarning("Warning", "No profiles available for quick connect")
    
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
        threading.Thread(
            target=self._connect_worker, 
            args=(selected_profile,),
            daemon=True
        ).start()
    
    def _connect_worker(self, profile_name: str):
        """Worker thread for VPN connection"""
        try:
            profile = self.profiles[profile_name]
            config_content = profile["config"]
            
            # Apply security settings
            if self.settings["dns_leak_protection"]:
                config_content = self._apply_dns_protection(config_content)
            
            if self.settings["ipv6_leak_protection"]:
                config_content = self._apply_ipv6_protection(config_content)
            
            # Write configuration file
            config_file = f"/tmp/securevpn_{profile_name}.conf"
            with open(config_file, 'w') as f:
                f.write(config_content)
            os.chmod(config_file, 0o600)
            
            # Apply kill switch before connecting
            if self.settings["kill_switch"]:
                self._enable_kill_switch()
            
            # Connect using WireGuard
            cmd = ["sudo", "wg-quick", "up", config_file]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                self.is_connected = True
                self.connected_profile = profile_name
                self._log(f"Connected to {profile_name}")
                
                # Update GUI in main thread
                self.root.after(0, self._update_gui_state)
                
                # Clean up temp config file
                os.remove(config_file)
                
            else:
                self._log(f"Connection failed: {result.stderr}")
                if self.settings["kill_switch"]:
                    self._disable_kill_switch()
                messagebox.showerror("Connection Error", f"Failed to connect: {result.stderr}")
                
        except Exception as e:
            self._log(f"Connection error: {e}")
            if self.settings["kill_switch"]:
                self._disable_kill_switch()
            messagebox.showerror("Error", f"Connection failed: {e}")
    
    def _disconnect(self):
        """Disconnect from VPN"""
        if not self.is_connected:
            return
        
        self._log("Disconnecting...")
        
        try:
            # Find and bring down the interface
            result = subprocess.run(["sudo", "wg", "show"], capture_output=True, text=True)
            if result.returncode == 0:
                # Find our interface
                for line in result.stdout.split('\n'):
                    if line.startswith('interface:'):
                        interface = line.split(':')[1].strip()
                        subprocess.run(["sudo", "wg-quick", "down", interface])
                        break
            
            # Disable kill switch
            if self.settings["kill_switch"]:
                self._disable_kill_switch()
            
            self.is_connected = False
            self.connected_profile = None
            self._log("Disconnected")
            self._update_gui_state()
            
        except Exception as e:
            self._log(f"Disconnection error: {e}")
    
    def _apply_dns_protection(self, config: str) -> str:
        """Apply DNS leak protection"""
        lines = config.split('\n')
        interface_section = False
        dns_found = False
        
        for i, line in enumerate(lines):
            if line.strip() == "[Interface]":
                interface_section = True
            elif line.strip().startswith("["):
                interface_section = False
            elif interface_section and line.strip().startswith("DNS"):
                dns_found = True
                # Ensure secure DNS servers
                lines[i] = "DNS = 1.1.1.1, 1.0.0.1"
        
        # Add DNS if not present
        if not dns_found:
            for i, line in enumerate(lines):
                if line.strip() == "[Interface]":
                    lines.insert(i + 1, "DNS = 1.1.1.1, 1.0.0.1")
                    break
        
        return '\n'.join(lines)
    
    def _apply_ipv6_protection(self, config: str) -> str:
        """Apply IPv6 leak protection"""
        lines = config.split('\n')
        interface_section = False
        
        for i, line in enumerate(lines):
            if line.strip() == "[Interface]":
                interface_section = True
            elif line.strip().startswith("["):
                interface_section = False
            elif interface_section and line.strip().startswith("PostUp"):
                # Add IPv6 blocking
                lines[i] += "; ip6tables -I OUTPUT -j DROP; ip6tables -I OUTPUT -o %i -j ACCEPT; ip6tables -I OUTPUT -o lo -j ACCEPT"
                break
        else:
            # Add PostUp if not present
            for i, line in enumerate(lines):
                if line.strip() == "[Interface]":
                    lines.insert(i + 1, "PostUp = ip6tables -I OUTPUT -j DROP; ip6tables -I OUTPUT -o %i -j ACCEPT; ip6tables -I OUTPUT -o lo -j ACCEPT")
                    lines.insert(i + 2, "PostDown = ip6tables -D OUTPUT -j DROP; ip6tables -D OUTPUT -o %i -j ACCEPT; ip6tables -D OUTPUT -o lo -j ACCEPT")
                    break
        
        return '\n'.join(lines)
    
    def _enable_kill_switch(self):
        """Enable kill switch using iptables"""
        try:
            # Save current iptables rules
            subprocess.run(["sudo", "iptables-save"], stdout=open("/tmp/securevpn_iptables_backup", "w"))
            
            # Block all traffic except VPN
            subprocess.run(["sudo", "iptables", "-I", "OUTPUT", "1", "-j", "DROP"])
            subprocess.run(["sudo", "iptables", "-I", "OUTPUT", "1", "-o", "lo", "-j", "ACCEPT"])
            subprocess.run(["sudo", "iptables", "-I", "OUTPUT", "1", "-p", "udp", "--dport", "51820", "-j", "ACCEPT"])
            
            self._log("Kill switch enabled")
            
        except Exception as e:
            self._log(f"Failed to enable kill switch: {e}")
    
    def _disable_kill_switch(self):
        """Disable kill switch"""
        try:
            # Restore iptables rules
            if os.path.exists("/tmp/securevpn_iptables_backup"):
                subprocess.run(["sudo", "iptables-restore", "/tmp/securevpn_iptables_backup"])
                os.remove("/tmp/securevpn_iptables_backup")
            else:
                # Fallback: remove our rules
                subprocess.run(["sudo", "iptables", "-D", "OUTPUT", "-j", "DROP"], stderr=subprocess.DEVNULL)
                subprocess.run(["sudo", "iptables", "-D", "OUTPUT", "-o", "lo", "-j", "ACCEPT"], stderr=subprocess.DEVNULL)
                subprocess.run(["sudo", "iptables", "-D", "OUTPUT", "-p", "udp", "--dport", "51820", "-j", "ACCEPT"], stderr=subprocess.DEVNULL)
            
            self._log("Kill switch disabled")
            
        except Exception as e:
            self._log(f"Failed to disable kill switch: {e}")
    
    def _start_monitoring(self):
        """Start connection monitoring thread"""
        threading.Thread(target=self._monitor_connection, daemon=True).start()
    
    def _monitor_connection(self):
        """Monitor VPN connection status"""
        while True:
            try:
                if self.is_connected:
                    # Check if WireGuard interface is still up
                    result = subprocess.run(["wg", "show"], capture_output=True, text=True)
                    if result.returncode != 0 or not result.stdout.strip():
                        self.is_connected = False
                        self.root.after(0, self._update_gui_state)
                        self._log("Connection lost")
                
                # Update network information
                self._update_network_info()
                
                time.sleep(5)  # Check every 5 seconds
                
            except Exception as e:
                print(f"Monitoring error: {e}")
                time.sleep(30)
    
    def _update_network_info(self):
        """Update network information display"""
        try:
            # Get public IP
            response = requests.get("https://api.ipify.org", timeout=5)
            if response.status_code == 200:
                ip = response.text.strip()
                self.root.after(0, lambda: self.ip_label.config(text=f"Public IP: {ip}"))
            
            # Get local IP
            result = subprocess.run(["hostname", "-I"], capture_output=True, text=True)
            if result.returncode == 0:
                local_ip = result.stdout.strip().split()[0]
                self.root.after(0, lambda: self.local_ip_label.config(text=f"Local IP: {local_ip}"))
            
            # Get DNS servers
            try:
                with open("/etc/resolv.conf", "r") as f:
                    dns_servers = []
                    for line in f:
                        if line.startswith("nameserver"):
                            dns_servers.append(line.split()[1])
                    if dns_servers:
                        dns_text = ", ".join(dns_servers[:3])  # Show first 3
                        self.root.after(0, lambda: self.dns_label.config(text=f"DNS Servers: {dns_text}"))
            except:
                pass
                
        except:
            pass  # Ignore errors in background monitoring
    
    def _update_gui_state(self):
        """Update GUI based on connection state"""
        if self.is_connected:
            self.status_label.config(text=f"Connected to {self.connected_profile}", 
                                   foreground="green")
            self.connect_btn.config(text="Disconnect")
            self.interface_label.config(text=f"Interface: {self.interface_name}")
        else:
            self.status_label.config(text="Disconnected", foreground="red")
            self.connect_btn.config(text="Connect")
            self.interface_label.config(text="Interface: None")
    
    def run(self):
        """Start the GUI application"""
        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        # Auto-connect if enabled
        if self.settings["auto_connect"] and self.settings["selected_profile"]:
            self.root.after(2000, self._connect)  # Connect after 2 seconds
        
        self.root.mainloop()
    
    def _on_closing(self):
        """Handle application closing"""
        if self.is_connected:
            self._disconnect()
        self.root.destroy()


if __name__ == "__main__":
    import tkinter.simpledialog
    
    try:
        client = LinuxVPNClient()
        client.run()
    except KeyboardInterrupt:
        print("Client terminated by user")
    except Exception as e:
        print(f"Client error: {e}")
        if 'messagebox' in globals():
            messagebox.showerror("Error", f"Application error: {e}")
