# SecureVPN Testing Guide

This document outlines comprehensive testing procedures for the SecureVPN system to ensure security, performance, and reliability.

## Testing Overview

### Test Categories

1. **Security Testing** - Encryption, authentication, leak protection
2. **Performance Testing** - Speed, latency, throughput
3. **Compatibility Testing** - Cross-platform client support
4. **Reliability Testing** - Connection stability, failover
5. **Usability Testing** - User interface, ease of use

## Security Testing

### 1. Encryption Verification

**Test WireGuard Encryption**
```bash
# Verify ChaCha20-Poly1305 is being used
sudo wg show wg0 | grep -i chacha

# Check key exchange
sudo wg show wg0 dump

# Verify Perfect Forward Secrecy
# Keys should rotate regularly
```

**Network Traffic Analysis**
```bash
# Capture VPN traffic
sudo tcpdump -i wg0 -w vpn_traffic.pcap

# Analyze with Wireshark
wireshark vpn_traffic.pcap

# Verify all traffic is encrypted
# No plaintext should be visible
```

### 2. DNS Leak Testing

**Automated DNS Leak Test**
```bash
#!/bin/bash
# dns_leak_test.sh

echo "Testing DNS leak protection..."

# Get DNS servers before VPN
echo "DNS servers before VPN:"
cat /etc/resolv.conf

# Connect to VPN
sudo wg-quick up client

# Get DNS servers after VPN
echo "DNS servers after VPN:"
cat /etc/resolv.conf

# Test DNS resolution
echo "Testing DNS resolution:"
nslookup google.com

# Check for leaks using external service
curl -s https://www.dnsleaktest.com/results.json

# Disconnect
sudo wg-quick down client
```

**Manual DNS Leak Test**
1. Visit https://dnsleaktest.com
2. Run standard test
3. Verify only VPN DNS servers appear
4. No ISP DNS servers should be visible

### 3. IPv6 Leak Testing

```bash
#!/bin/bash
# ipv6_leak_test.sh

echo "Testing IPv6 leak protection..."

# Check IPv6 connectivity before VPN
echo "IPv6 before VPN:"
curl -6 -s https://ipv6.icanhazip.com || echo "No IPv6"

# Connect to VPN
sudo wg-quick up client

# Check IPv6 after VPN (should be blocked)
echo "IPv6 after VPN:"
curl -6 -s --max-time 5 https://ipv6.icanhazip.com || echo "IPv6 blocked (good)"

# Disconnect
sudo wg-quick down client
```

### 4. Kill Switch Testing

**Connection Drop Simulation**
```bash
#!/bin/bash
# kill_switch_test.sh

echo "Testing kill switch functionality..."

# Connect to VPN
sudo wg-quick up client

# Get current public IP (should be VPN IP)
VPN_IP=$(curl -s https://ipv4.icanhazip.com)
echo "VPN IP: $VPN_IP"

# Simulate connection drop
sudo wg-quick down client

# Try to access internet (should be blocked)
timeout 5 curl -s https://ipv4.icanhazip.com || echo "Internet blocked (kill switch working)"

# Restore connection
sudo wg-quick up client
```

### 5. Authentication Testing

**Key-based Authentication**
```bash
# Test with valid keys
sudo wg-quick up valid_client

# Test with invalid keys (should fail)
sudo wg-quick up invalid_client

# Test key rotation
python3 test_key_rotation.py
```

## Performance Testing

### 1. Speed Testing

**Bandwidth Test Script**
```bash
#!/bin/bash
# speed_test.sh

echo "VPN Performance Testing"

# Test without VPN
echo "Testing without VPN..."
speedtest-cli --simple > baseline_speed.txt

# Connect to VPN
sudo wg-quick up client

# Test with VPN
echo "Testing with VPN..."
speedtest-cli --simple > vpn_speed.txt

# Compare results
echo "Baseline speeds:"
cat baseline_speed.txt
echo "VPN speeds:"
cat vpn_speed.txt

# Calculate overhead
python3 calculate_overhead.py baseline_speed.txt vpn_speed.txt

# Disconnect
sudo wg-quick down client
```

### 2. Latency Testing

```bash
#!/bin/bash
# latency_test.sh

# Test latency to various servers
SERVERS=("8.8.8.8" "1.1.1.1" "google.com" "github.com")

echo "Latency testing without VPN:"
for server in "${SERVERS[@]}"; do
    echo "Ping $server:"
    ping -c 10 $server | tail -1
done

# Connect to VPN
sudo wg-quick up client

echo "Latency testing with VPN:"
for server in "${SERVERS[@]}"; do
    echo "Ping $server:"
    ping -c 10 $server | tail -1
done

sudo wg-quick down client
```

### 3. Throughput Testing

```bash
# Install iperf3 on both client and server
sudo apt install iperf3

# On server
iperf3 -s

# On client (without VPN)
iperf3 -c server_ip -t 60

# On client (with VPN)
sudo wg-quick up client
iperf3 -c server_ip -t 60
sudo wg-quick down client
```

## Compatibility Testing

### 1. Cross-Platform Client Testing

**Windows Client Test**
```powershell
# Test Windows client functionality
python client/windows/vpn_client.py

# Test features:
# - Profile import/export
# - Connection/disconnection
# - Kill switch
# - DNS leak protection
# - Auto-connect
```

**Linux Client Test**
```bash
# Test Linux client
python3 client/linux/vpn_client_linux.py

# Test command-line operations
sudo wg-quick up test_profile
sudo wg show
sudo wg-quick down test_profile
```

**Android Client Test**
- Install WireGuard app
- Import configuration via QR code
- Test connection stability
- Verify kill switch functionality
- Test auto-reconnect

### 2. Network Environment Testing

**Different Network Types**
- Home broadband
- Mobile data (4G/5G)
- Public WiFi
- Corporate networks
- Restricted networks (China, Iran, etc.)

**NAT Traversal Testing**
```bash
# Test behind different NAT types
# - Full cone NAT
# - Restricted cone NAT
# - Port restricted cone NAT
# - Symmetric NAT

# Use STUN to determine NAT type
stun your-server-ip 3478
```

## Reliability Testing

### 1. Connection Stability

**Long-Duration Test**
```bash
#!/bin/bash
# stability_test.sh

echo "Starting 24-hour stability test..."

# Connect to VPN
sudo wg-quick up client

# Monitor connection for 24 hours
for i in {1..1440}; do  # 1440 minutes = 24 hours
    # Check if connection is still up
    if ! sudo wg show wg0 > /dev/null 2>&1; then
        echo "Connection lost at minute $i"
        exit 1
    fi
    
    # Test connectivity
    if ! ping -c 1 8.8.8.8 > /dev/null 2>&1; then
        echo "Connectivity lost at minute $i"
        exit 1
    fi
    
    sleep 60  # Wait 1 minute
done

echo "24-hour stability test completed successfully"
sudo wg-quick down client
```

### 2. Reconnection Testing

```bash
#!/bin/bash
# reconnection_test.sh

echo "Testing automatic reconnection..."

for i in {1..10}; do
    echo "Test iteration $i"
    
    # Connect
    sudo wg-quick up client
    sleep 10
    
    # Verify connection
    ping -c 1 8.8.8.8
    
    # Disconnect
    sudo wg-quick down client
    sleep 5
done
```

### 3. Server Load Testing

**Multiple Client Simulation**
```python
#!/usr/bin/env python3
# load_test.py

import subprocess
import threading
import time

def simulate_client(client_id):
    """Simulate a VPN client connection"""
    config_file = f"test_client_{client_id}.conf"
    
    try:
        # Connect
        subprocess.run(["sudo", "wg-quick", "up", config_file], check=True)
        
        # Maintain connection for 5 minutes
        time.sleep(300)
        
        # Disconnect
        subprocess.run(["sudo", "wg-quick", "down", config_file])
        
    except subprocess.CalledProcessError as e:
        print(f"Client {client_id} failed: {e}")

# Simulate 50 concurrent clients
threads = []
for i in range(50):
    thread = threading.Thread(target=simulate_client, args=(i,))
    threads.append(thread)
    thread.start()

# Wait for all clients to complete
for thread in threads:
    thread.join()
```

## Usability Testing

### 1. User Interface Testing

**Web Admin Interface**
- [ ] Login functionality
- [ ] Dashboard displays correct information
- [ ] Client management (add/remove/view)
- [ ] Configuration download
- [ ] QR code generation
- [ ] Server controls (start/stop)

**Desktop Client Testing**
- [ ] Installation process
- [ ] Profile import/export
- [ ] Connection process
- [ ] Settings configuration
- [ ] System tray integration
- [ ] Auto-start functionality

### 2. Documentation Testing

**Installation Guides**
- [ ] Server installation (Docker)
- [ ] Server installation (native)
- [ ] Client installation (Windows)
- [ ] Client installation (Linux)
- [ ] Client installation (Android)

**Configuration Guides**
- [ ] Initial server setup
- [ ] Client configuration
- [ ] Security hardening
- [ ] Troubleshooting steps

## Automated Testing Suite

### Test Automation Script

```bash
#!/bin/bash
# run_all_tests.sh

echo "SecureVPN Automated Test Suite"
echo "==============================="

# Set test environment
export TEST_SERVER_IP="10.8.0.1"
export TEST_CLIENT_CONFIG="test_client.conf"

# Security tests
echo "Running security tests..."
./tests/dns_leak_test.sh
./tests/ipv6_leak_test.sh
./tests/kill_switch_test.sh

# Performance tests
echo "Running performance tests..."
./tests/speed_test.sh
./tests/latency_test.sh

# Reliability tests
echo "Running reliability tests..."
./tests/reconnection_test.sh

# Generate test report
python3 tests/generate_report.py

echo "All tests completed. Check test_report.html for results."
```

### Continuous Integration

```yaml
# .github/workflows/test.yml
name: SecureVPN Tests

on: [push, pull_request]

jobs:
  security-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Install WireGuard
        run: sudo apt install wireguard-tools
      - name: Run security tests
        run: ./tests/run_security_tests.sh

  performance-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Install dependencies
        run: sudo apt install wireguard-tools iperf3
      - name: Run performance tests
        run: ./tests/run_performance_tests.sh
```

## Test Results Documentation

### Expected Results

**Security Tests**
- ✅ All traffic encrypted with ChaCha20-Poly1305
- ✅ No DNS leaks detected
- ✅ IPv6 traffic blocked
- ✅ Kill switch prevents internet access when VPN fails
- ✅ Authentication requires valid keys

**Performance Tests**
- ✅ Speed reduction < 20% of baseline
- ✅ Latency increase < 50ms
- ✅ Throughput > 100 Mbps on gigabit connection

**Reliability Tests**
- ✅ 99.9% uptime over 24 hours
- ✅ Automatic reconnection within 30 seconds
- ✅ Server handles 100+ concurrent clients

### Failure Investigation

When tests fail:

1. **Check logs**
   ```bash
   sudo journalctl -u securevpn -n 100
   tail -f /opt/securevpn/logs/server.log
   ```

2. **Verify configuration**
   ```bash
   sudo wg show
   cat /etc/wireguard/wg0.conf
   ```

3. **Network diagnostics**
   ```bash
   sudo netstat -ulnp | grep 51820
   sudo iptables -L -v -n
   ```

4. **Performance analysis**
   ```bash
   htop
   iotop
   nethogs
   ```

Remember to document all test results and maintain a testing log for compliance and improvement purposes.
