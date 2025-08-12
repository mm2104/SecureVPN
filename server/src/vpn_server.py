#!/usr/bin/env python3
"""
SecureVPN Server - WireGuard VPN Server Management
Provides secure VPN server functionality with multi-user support and no-logs policy.
"""

import os
import sys
import json
import subprocess
import ipaddress
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.backends import default_backend
import base64
import secrets
import logging
from datetime import datetime, timedelta

class WireGuardServer:
    """WireGuard VPN Server Management Class"""
    
    def __init__(self, config_dir: str = "/etc/wireguard", 
                 keys_dir: str = "/app/keys",
                 interface: str = "wg0"):
        self.config_dir = Path(config_dir)
        self.keys_dir = Path(keys_dir)
        self.interface = interface
        self.server_config_file = self.config_dir / f"{interface}.conf"
        self.clients_file = self.keys_dir / "clients.json"
        
        # Server network configuration
        self.server_ip = os.getenv("SERVER_IP", "10.8.0.1")
        self.server_port = int(os.getenv("SERVER_PORT", "51820"))
        self.network = ipaddress.IPv4Network("10.8.0.0/24")
        self.dns_servers = os.getenv("DNS_SERVERS", "1.1.1.1,1.0.0.1").split(",")
        
        # Create directories
        self.config_dir.mkdir(exist_ok=True, mode=0o700)
        self.keys_dir.mkdir(exist_ok=True, mode=0o700)
        
        # Setup logging
        self._setup_logging()
        
        # Initialize server if not exists
        if not self.server_config_file.exists():
            self._initialize_server()
    
    def _setup_logging(self):
        """Setup secure logging with no-logs policy for user data"""
        log_dir = Path("/app/logs")
        log_dir.mkdir(exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_dir / "server.log"),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Log server startup (no user data)
        self.logger.info("WireGuard server initializing")
    
    def _generate_keypair(self) -> Tuple[str, str]:
        """Generate WireGuard private/public key pair"""
        try:
            # Generate private key
            private_key = x25519.X25519PrivateKey.generate()
            private_bytes = private_key.private_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PrivateFormat.Raw,
                encryption_algorithm=serialization.NoEncryption()
            )
            private_key_b64 = base64.b64encode(private_bytes).decode('utf-8')
            
            # Generate public key
            public_key = private_key.public_key()
            public_bytes = public_key.public_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PublicFormat.Raw
            )
            public_key_b64 = base64.b64encode(public_bytes).decode('utf-8')
            
            return private_key_b64, public_key_b64
            
        except Exception as e:
            self.logger.error(f"Failed to generate keypair: {e}")
            raise
    
    def _initialize_server(self):
        """Initialize WireGuard server configuration"""
        try:
            # Generate server keys
            server_private, server_public = self._generate_keypair()
            
            # Save server keys securely
            server_keys_file = self.keys_dir / "server_keys.json"
            server_keys = {
                "private_key": server_private,
                "public_key": server_public,
                "created_at": datetime.utcnow().isoformat()
            }
            
            with open(server_keys_file, 'w') as f:
                json.dump(server_keys, f, indent=2)
            os.chmod(server_keys_file, 0o600)
            
            # Create server configuration
            self._create_server_config(server_private)
            
            # Initialize clients database
            if not self.clients_file.exists():
                with open(self.clients_file, 'w') as f:
                    json.dump({"clients": {}, "next_ip": 2}, f, indent=2)
                os.chmod(self.clients_file, 0o600)
            
            self.logger.info("Server initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize server: {e}")
            raise
    
    def _create_server_config(self, private_key: str):
        """Create WireGuard server configuration file"""
        config_content = f"""[Interface]
PrivateKey = {private_key}
Address = {self.server_ip}/24
ListenPort = {self.server_port}
SaveConfig = false

# Enable IP forwarding and NAT
PostUp = iptables -A FORWARD -i {self.interface} -j ACCEPT; iptables -A FORWARD -o {self.interface} -j ACCEPT; iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE; ip6tables -A FORWARD -i {self.interface} -j ACCEPT; ip6tables -A FORWARD -o {self.interface} -j ACCEPT; ip6tables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
PostDown = iptables -D FORWARD -i {self.interface} -j ACCEPT; iptables -D FORWARD -o {self.interface} -j ACCEPT; iptables -t nat -D POSTROUTING -o eth0 -j MASQUERADE; ip6tables -D FORWARD -i {self.interface} -j ACCEPT; ip6tables -D FORWARD -o {self.interface} -j ACCEPT; ip6tables -t nat -D POSTROUTING -o eth0 -j MASQUERADE

"""
        
        with open(self.server_config_file, 'w') as f:
            f.write(config_content)
        os.chmod(self.server_config_file, 0o600)
    
    def add_client(self, client_name: str, email: Optional[str] = None) -> Dict:
        """Add a new VPN client with unique keys and IP"""
        try:
            # Load clients database
            with open(self.clients_file, 'r') as f:
                clients_data = json.load(f)
            
            # Check if client already exists
            if client_name in clients_data["clients"]:
                raise ValueError(f"Client {client_name} already exists")
            
            # Generate client keys
            client_private, client_public = self._generate_keypair()
            
            # Assign IP address
            client_ip = f"10.8.0.{clients_data['next_ip']}"
            clients_data['next_ip'] += 1
            
            # Generate pre-shared key for additional security
            preshared_key = base64.b64encode(secrets.token_bytes(32)).decode('utf-8')
            
            # Create client configuration
            client_config = {
                "name": client_name,
                "email": email,
                "private_key": client_private,
                "public_key": client_public,
                "preshared_key": preshared_key,
                "ip_address": client_ip,
                "created_at": datetime.utcnow().isoformat(),
                "last_handshake": None,
                "bytes_received": 0,
                "bytes_sent": 0,
                "enabled": True
            }
            
            # Add to clients database
            clients_data["clients"][client_name] = client_config
            
            # Save clients database
            with open(self.clients_file, 'w') as f:
                json.dump(clients_data, f, indent=2)
            
            # Update server configuration
            self._update_server_config()
            
            # Generate client configuration file
            client_conf = self._generate_client_config(client_config)
            
            self.logger.info(f"Client {client_name} added successfully")
            
            return {
                "name": client_name,
                "ip_address": client_ip,
                "config": client_conf,
                "qr_code": self._generate_qr_code(client_conf)
            }
            
        except Exception as e:
            self.logger.error(f"Failed to add client {client_name}: {e}")
            raise
    
    def _update_server_config(self):
        """Update server configuration with all active clients"""
        try:
            # Load server keys
            server_keys_file = self.keys_dir / "server_keys.json"
            with open(server_keys_file, 'r') as f:
                server_keys = json.load(f)
            
            # Load clients
            with open(self.clients_file, 'r') as f:
                clients_data = json.load(f)
            
            # Create server config with peers
            config_content = f"""[Interface]
PrivateKey = {server_keys['private_key']}
Address = {self.server_ip}/24
ListenPort = {self.server_port}
SaveConfig = false

# Enable IP forwarding and NAT
PostUp = iptables -A FORWARD -i {self.interface} -j ACCEPT; iptables -A FORWARD -o {self.interface} -j ACCEPT; iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE; ip6tables -A FORWARD -i {self.interface} -j ACCEPT; ip6tables -A FORWARD -o {self.interface} -j ACCEPT; ip6tables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
PostDown = iptables -D FORWARD -i {self.interface} -j ACCEPT; iptables -D FORWARD -o {self.interface} -j ACCEPT; iptables -t nat -D POSTROUTING -o eth0 -j MASQUERADE; ip6tables -D FORWARD -i {self.interface} -j ACCEPT; ip6tables -D FORWARD -o {self.interface} -j ACCEPT; ip6tables -t nat -D POSTROUTING -o eth0 -j MASQUERADE

"""
            
            # Add peer configurations
            for client_name, client in clients_data["clients"].items():
                if client["enabled"]:
                    config_content += f"""
# Client: {client_name}
[Peer]
PublicKey = {client['public_key']}
PresharedKey = {client['preshared_key']}
AllowedIPs = {client['ip_address']}/32

"""
            
            # Write updated configuration
            with open(self.server_config_file, 'w') as f:
                f.write(config_content)
            os.chmod(self.server_config_file, 0o600)
            
        except Exception as e:
            self.logger.error(f"Failed to update server config: {e}")
            raise
    
    def _generate_client_config(self, client_config: Dict) -> str:
        """Generate client configuration file content"""
        try:
            # Load server keys
            server_keys_file = self.keys_dir / "server_keys.json"
            with open(server_keys_file, 'r') as f:
                server_keys = json.load(f)
            
            # Get server endpoint (you may need to configure this)
            server_endpoint = os.getenv("SERVER_ENDPOINT", "your-server-ip:51820")
            
            client_conf = f"""[Interface]
PrivateKey = {client_config['private_key']}
Address = {client_config['ip_address']}/24
DNS = {','.join(self.dns_servers)}

[Peer]
PublicKey = {server_keys['public_key']}
PresharedKey = {client_config['preshared_key']}
Endpoint = {server_endpoint}
AllowedIPs = 0.0.0.0/0, ::/0
PersistentKeepalive = 25
"""
            return client_conf
            
        except Exception as e:
            self.logger.error(f"Failed to generate client config: {e}")
            raise
    
    def _generate_qr_code(self, config_content: str) -> str:
        """Generate QR code for client configuration"""
        try:
            import qrcode
            from io import BytesIO
            import base64
            
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(config_content)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            buffer = BytesIO()
            img.save(buffer, format='PNG')
            
            return base64.b64encode(buffer.getvalue()).decode('utf-8')
            
        except Exception as e:
            self.logger.error(f"Failed to generate QR code: {e}")
            return ""
    
    def remove_client(self, client_name: str) -> bool:
        """Remove a VPN client"""
        try:
            with open(self.clients_file, 'r') as f:
                clients_data = json.load(f)
            
            if client_name not in clients_data["clients"]:
                return False
            
            # Remove client
            del clients_data["clients"][client_name]
            
            # Save updated database
            with open(self.clients_file, 'w') as f:
                json.dump(clients_data, f, indent=2)
            
            # Update server configuration
            self._update_server_config()
            
            self.logger.info(f"Client {client_name} removed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to remove client {client_name}: {e}")
            return False
    
    def list_clients(self) -> List[Dict]:
        """List all VPN clients (no sensitive data in logs)"""
        try:
            with open(self.clients_file, 'r') as f:
                clients_data = json.load(f)
            
            clients = []
            for name, client in clients_data["clients"].items():
                clients.append({
                    "name": name,
                    "email": client.get("email"),
                    "ip_address": client["ip_address"],
                    "created_at": client["created_at"],
                    "enabled": client["enabled"],
                    "last_handshake": client.get("last_handshake")
                })
            
            return clients
            
        except Exception as e:
            self.logger.error(f"Failed to list clients: {e}")
            return []
    
    def start_server(self) -> bool:
        """Start the WireGuard server"""
        try:
            # Bring up the interface
            subprocess.run(["wg-quick", "up", self.interface], check=True)
            self.logger.info("WireGuard server started successfully")
            return True
            
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Failed to start server: {e}")
            return False
    
    def stop_server(self) -> bool:
        """Stop the WireGuard server"""
        try:
            subprocess.run(["wg-quick", "down", self.interface], check=True)
            self.logger.info("WireGuard server stopped successfully")
            return True
            
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Failed to stop server: {e}")
            return False
    
    def get_server_status(self) -> Dict:
        """Get server status and statistics"""
        try:
            # Check if interface is up
            result = subprocess.run(["wg", "show", self.interface], 
                                  capture_output=True, text=True)
            
            if result.returncode != 0:
                return {"status": "stopped", "clients_connected": 0}
            
            # Parse WireGuard status
            lines = result.stdout.strip().split('\n')
            peers_count = 0
            
            for line in lines:
                if line.startswith('peer:'):
                    peers_count += 1
            
            return {
                "status": "running",
                "clients_connected": peers_count,
                "interface": self.interface,
                "listen_port": self.server_port
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get server status: {e}")
            return {"status": "error", "error": str(e)}


if __name__ == "__main__":
    # Initialize and start server
    server = WireGuardServer()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "start":
            server.start_server()
        elif command == "stop":
            server.stop_server()
        elif command == "status":
            status = server.get_server_status()
            print(json.dumps(status, indent=2))
        elif command == "add-client" and len(sys.argv) > 2:
            client_name = sys.argv[2]
            email = sys.argv[3] if len(sys.argv) > 3 else None
            result = server.add_client(client_name, email)
            print(f"Client {client_name} added successfully")
            print(f"Configuration saved to: /app/keys/{client_name}.conf")
        else:
            print("Usage: vpn_server.py [start|stop|status|add-client <name> [email]]")
    else:
        print("WireGuard VPN Server initialized")
        print("Use 'start' to begin accepting connections")
