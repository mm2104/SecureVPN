#!/bin/bash
"""
SecureVPN Server Installation Script
Automated installation for Ubuntu/Debian systems.
"""

set -e

echo "=== SecureVPN Server Installation ==="
echo "Installing WireGuard VPN Server..."

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo "This script must be run as root (use sudo)" 
   exit 1
fi

# Update system
echo "Updating system packages..."
apt-get update

# Install WireGuard and dependencies
echo "Installing WireGuard and dependencies..."
apt-get install -y \
    wireguard \
    wireguard-tools \
    iptables \
    python3 \
    python3-pip \
    curl \
    qrencode \
    ufw

# Install Python dependencies
echo "Installing Python dependencies..."
pip3 install -r requirements.txt

# Enable IP forwarding
echo "Configuring IP forwarding..."
echo 'net.ipv4.ip_forward=1' >> /etc/sysctl.conf
echo 'net.ipv6.conf.all.forwarding=1' >> /etc/sysctl.conf
sysctl -p

# Configure firewall
echo "Configuring firewall..."
ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw allow ssh
ufw allow 51820/udp  # WireGuard
ufw allow 8080/tcp   # Web admin (restrict this in production)
ufw --force enable

# Create directories
echo "Creating directories..."
mkdir -p /etc/wireguard
mkdir -p /opt/securevpn/{config,keys,logs}
chmod 700 /etc/wireguard /opt/securevpn/keys

# Copy application files
echo "Installing application files..."
cp -r src/ /opt/securevpn/
cp -r scripts/ /opt/securevpn/
cp -r config/ /opt/securevpn/
chmod +x /opt/securevpn/scripts/*.sh

# Create systemd service
echo "Creating systemd service..."
cat > /etc/systemd/system/securevpn.service << EOF
[Unit]
Description=SecureVPN WireGuard Server
After=network.target

[Service]
Type=forking
User=root
WorkingDirectory=/opt/securevpn
ExecStart=/opt/securevpn/scripts/start_server.sh
ExecStop=/opt/securevpn/scripts/stop_server.sh
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable and start service
systemctl daemon-reload
systemctl enable securevpn

# Initialize server
echo "Initializing VPN server..."
cd /opt/securevpn
python3 src/vpn_server.py

echo ""
echo "=== Installation Complete ==="
echo "SecureVPN server has been installed successfully!"
echo ""
echo "Next steps:"
echo "1. Configure your server endpoint in the environment:"
echo "   export SERVER_ENDPOINT='your-public-ip:51820'"
echo ""
echo "2. Start the server:"
echo "   systemctl start securevpn"
echo ""
echo "3. Access the web admin interface:"
echo "   http://your-server-ip:8080"
echo "   Default password: admin123 (CHANGE THIS!)"
echo ""
echo "4. Add your first client:"
echo "   python3 /opt/securevpn/src/vpn_server.py add-client myclient"
echo ""
echo "For security, consider:"
echo "- Changing the default admin password"
echo "- Restricting web admin access (port 8080)"
echo "- Setting up SSL/TLS for the web interface"
echo ""
