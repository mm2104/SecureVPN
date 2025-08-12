# SecureVPN Deployment Guide

This guide covers deploying the SecureVPN server and configuring clients.

## Server Deployment

### Option 1: Docker Deployment (Recommended)

1. **Prerequisites**
   ```bash
   # Install Docker and Docker Compose
   curl -fsSL https://get.docker.com -o get-docker.sh
   sh get-docker.sh
   sudo usermod -aG docker $USER
   sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
   sudo chmod +x /usr/local/bin/docker-compose
   ```

2. **Clone and Configure**
   ```bash
   git clone <your-repo-url>
   cd SecureVPN/server
   
   # Create environment file
   cp .env.example .env
   nano .env
   ```

3. **Environment Configuration**
   ```bash
   # .env file
   SERVER_ENDPOINT=your-public-ip:51820
   ADMIN_PASSWORD_HASH=your-bcrypt-hashed-password
   SECRET_KEY=your-secret-key-here
   ```

4. **Deploy**
   ```bash
   # Create data directories
   mkdir -p docker/data/{config,keys,logs}
   
   # Start services
   docker-compose -f docker/docker-compose.yml up -d
   
   # Check status
   docker-compose -f docker/docker-compose.yml ps
   ```

### Option 2: Native Installation

1. **Run Installation Script**
   ```bash
   sudo ./scripts/install.sh
   ```

2. **Configure Environment**
   ```bash
   export SERVER_ENDPOINT='your-public-ip:51820'
   export ADMIN_PASSWORD_HASH='your-bcrypt-password-hash'
   ```

3. **Start Service**
   ```bash
   sudo systemctl start securevpn
   sudo systemctl enable securevpn
   ```

## Server Configuration

### 1. Initial Setup

Access the web admin interface:
- URL: `http://your-server-ip:8080`
- Default password: `admin123` (CHANGE THIS!)

### 2. Security Hardening

1. **Change Admin Password**
   ```python
   import bcrypt
   password = "your-new-secure-password"
   hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
   print(hash.decode('utf-8'))
   ```

2. **Enable HTTPS** (Production)
   ```bash
   # Install Nginx and Certbot
   sudo apt install nginx certbot python3-certbot-nginx
   
   # Configure Nginx proxy
   sudo nano /etc/nginx/sites-available/securevpn
   ```

3. **Firewall Configuration**
   ```bash
   sudo ufw allow 51820/udp  # WireGuard
   sudo ufw allow 443/tcp    # HTTPS (if using)
   sudo ufw enable
   ```

### 3. Client Management

1. **Add Client via Web Interface**
   - Go to Admin Dashboard
   - Enter client name and email
   - Download configuration or scan QR code

2. **Add Client via Command Line**
   ```bash
   python3 /opt/securevpn/src/vpn_server.py add-client "client-name" "email@example.com"
   ```

## Client Setup

### Windows Client

1. **Install WireGuard**
   - Download from: https://www.wireguard.com/install/
   - Install WireGuard for Windows

2. **Install SecureVPN Client**
   ```bash
   # Install Python dependencies
   pip install -r client/requirements.txt
   
   # Run client
   python client/windows/vpn_client.py
   ```

3. **Import Configuration**
   - Use "Import Config" button
   - Select `.conf` file from server
   - Or scan QR code with mobile app

### Linux Client

1. **Install WireGuard Tools**
   ```bash
   # Ubuntu/Debian
   sudo apt install wireguard-tools
   
   # CentOS/RHEL
   sudo yum install wireguard-tools
   ```

2. **Install SecureVPN Client**
   ```bash
   pip3 install -r client/requirements.txt
   python3 client/linux/vpn_client_linux.py
   ```

3. **Manual Configuration** (Alternative)
   ```bash
   # Copy config file
   sudo cp client.conf /etc/wireguard/
   
   # Start connection
   sudo wg-quick up client
   ```

### Android Client

1. **Install WireGuard App**
   - Download from Google Play Store
   - Or use F-Droid version

2. **Import Configuration**
   - Scan QR code from web admin
   - Or import `.conf` file
   - Enable "Always-on VPN" in Android settings

## Network Configuration

### Port Forwarding

Configure your router/firewall to forward UDP port 51820 to your server:

```
Protocol: UDP
External Port: 51820
Internal Port: 51820
Internal IP: your-server-local-ip
```

### DNS Configuration

For better performance, configure DNS records:

```
vpn.yourdomain.com A your-public-ip
```

Then use `vpn.yourdomain.com:51820` as the server endpoint.

## Monitoring and Maintenance

### 1. Server Status

```bash
# Check service status
sudo systemctl status securevpn

# View logs
sudo journalctl -u securevpn -f

# Check WireGuard status
sudo wg show
```

### 2. Client Connections

```bash
# List connected clients
sudo wg show wg0

# View detailed peer information
sudo wg show wg0 dump
```

### 3. Performance Monitoring

```bash
# Monitor bandwidth usage
sudo wg show wg0 transfer

# Check system resources
htop
iotop
```

### 4. Backup and Recovery

```bash
# Backup configuration and keys
sudo tar -czf securevpn-backup-$(date +%Y%m%d).tar.gz \
    /etc/wireguard/ \
    /opt/securevpn/keys/ \
    /opt/securevpn/config/

# Restore from backup
sudo tar -xzf securevpn-backup-YYYYMMDD.tar.gz -C /
```

## Troubleshooting

### Common Issues

1. **Connection Fails**
   ```bash
   # Check if port is open
   sudo netstat -ulnp | grep 51820
   
   # Test connectivity
   nc -u your-server-ip 51820
   ```

2. **DNS Not Working**
   ```bash
   # Check DNS resolution
   nslookup google.com
   
   # Verify DNS settings
   cat /etc/resolv.conf
   ```

3. **Kill Switch Issues**
   ```bash
   # Check iptables rules
   sudo iptables -L OUTPUT -v -n
   
   # Reset iptables (if needed)
   sudo iptables -F OUTPUT
   ```

### Log Analysis

```bash
# Server logs
tail -f /opt/securevpn/logs/server.log

# System logs
sudo journalctl -u securevpn -n 50

# WireGuard kernel logs
sudo dmesg | grep wireguard
```

## Security Best Practices

1. **Regular Updates**
   ```bash
   # Update system packages
   sudo apt update && sudo apt upgrade
   
   # Update SecureVPN
   git pull origin main
   docker-compose pull
   ```

2. **Key Rotation**
   - Regenerate server keys periodically
   - Revoke compromised client keys immediately
   - Use strong, unique pre-shared keys

3. **Access Control**
   - Restrict web admin access by IP
   - Use strong admin passwords
   - Enable two-factor authentication (if implemented)

4. **Network Segmentation**
   - Isolate VPN traffic from internal networks
   - Use separate VLANs for VPN clients
   - Implement proper firewall rules

## Performance Optimization

1. **Server Tuning**
   ```bash
   # Optimize network settings
   echo 'net.core.rmem_max = 26214400' >> /etc/sysctl.conf
   echo 'net.core.rmem_default = 26214400' >> /etc/sysctl.conf
   echo 'net.core.wmem_max = 26214400' >> /etc/sysctl.conf
   echo 'net.core.wmem_default = 26214400' >> /etc/sysctl.conf
   sysctl -p
   ```

2. **Client Optimization**
   - Use persistent keepalive for NAT traversal
   - Optimize MTU size for your network
   - Enable hardware acceleration if available

## Scaling

For high-traffic deployments:

1. **Load Balancing**
   - Deploy multiple VPN servers
   - Use DNS round-robin or load balancer
   - Implement health checks

2. **Database Backend**
   - Replace JSON files with database
   - Use Redis for session management
   - Implement user authentication system

3. **Monitoring**
   - Set up Prometheus metrics
   - Use Grafana for visualization
   - Implement alerting for issues
