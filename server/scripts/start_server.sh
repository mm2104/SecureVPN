#!/bin/bash
"""
SecureVPN Server Startup Script
Initializes and starts the WireGuard VPN server with web admin interface.
"""

set -e

echo "Starting SecureVPN Server..."

# Enable IP forwarding
echo 'net.ipv4.ip_forward=1' >> /etc/sysctl.conf
echo 'net.ipv6.conf.all.forwarding=1' >> /etc/sysctl.conf
sysctl -p

# Load WireGuard kernel module
modprobe wireguard

# Initialize server if needed
cd /app
python3 src/vpn_server.py

# Start WireGuard interface
echo "Starting WireGuard interface..."
python3 src/vpn_server.py start

# Start web admin interface in background
echo "Starting web admin interface..."
python3 src/web_admin.py &

# Keep container running and monitor WireGuard
while true; do
    if ! wg show wg0 > /dev/null 2>&1; then
        echo "WireGuard interface down, restarting..."
        python3 src/vpn_server.py start
    fi
    sleep 30
done
