#!/bin/bash
"""
SecureVPN Health Check Script
Monitors server health for Docker health checks.
"""

# Check if WireGuard interface is up
if ! wg show wg0 > /dev/null 2>&1; then
    echo "WireGuard interface is down"
    exit 1
fi

# Check if web admin is responding
if ! curl -f http://localhost:8080/api/server/status > /dev/null 2>&1; then
    echo "Web admin interface is not responding"
    exit 1
fi

echo "Server is healthy"
exit 0
