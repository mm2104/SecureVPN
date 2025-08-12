#!/usr/bin/env python3
"""
SecureVPN Demo Server
A simplified demo version for testing the VPN system on Windows without Docker.
"""

import os
import sys
import json
import threading
import time
from pathlib import Path
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import secrets
import bcrypt

# Add server source to path
sys.path.append(str(Path(__file__).parent / "server" / "src"))

app = Flask(__name__, 
           template_folder=str(Path(__file__).parent / "server" / "src" / "templates"))
app.secret_key = secrets.token_hex(32)

# Demo configuration
DEMO_CONFIG = {
    "server_ip": "10.8.0.1",
    "server_port": 51820,
    "server_endpoint": "demo-server:51820",
    "dns_servers": ["1.1.1.1", "1.0.0.1"]
}

# Demo admin password (admin123)
ADMIN_PASSWORD_HASH = bcrypt.hashpw("admin123".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

# Demo clients database
demo_clients = {
    "clients": {
        "demo-client": {
            "name": "demo-client",
            "email": "demo@example.com",
            "private_key": "cGRpdmF0ZWtleWRlbW8xMjM0NTY3ODkwYWJjZGVmZ2hpams=",
            "public_key": "cHVibGlja2V5ZGVtbzEyMzQ1Njc4OTBhYmNkZWZnaGlqaw==",
            "preshared_key": "cHJlc2hhcmVka2V5ZGVtbzEyMzQ1Njc4OTBhYmNkZWY=",
            "ip_address": "10.8.0.2",
            "created_at": "2025-01-13T00:00:00",
            "enabled": True
        }
    },
    "next_ip": 3
}

def require_auth(f):
    """Decorator to require authentication"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'authenticated' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
@require_auth
def dashboard():
    """Main dashboard"""
    return render_template('dashboard.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Admin login"""
    if request.method == 'GET':
        return render_template('login.html')
    
    data = request.get_json()
    password = data.get('password', '')
    
    if bcrypt.checkpw(password.encode('utf-8'), ADMIN_PASSWORD_HASH.encode('utf-8')):
        session['authenticated'] = True
        return jsonify({'success': True})
    else:
        return jsonify({'error': 'Invalid password'}), 401

@app.route('/logout', methods=['POST'])
def logout():
    """Admin logout"""
    session.pop('authenticated', None)
    return jsonify({'success': True})

@app.route('/api/server/status')
@require_auth
def server_status():
    """Get server status (demo)"""
    return jsonify({
        "status": "running",
        "clients_connected": len([c for c in demo_clients["clients"].values() if c["enabled"]]),
        "interface": "wg0",
        "listen_port": DEMO_CONFIG["server_port"]
    })

@app.route('/api/server/start', methods=['POST'])
@require_auth
def start_server():
    """Start VPN server (demo)"""
    return jsonify({'success': True, 'message': 'Demo server is always running'})

@app.route('/api/server/stop', methods=['POST'])
@require_auth
def stop_server():
    """Stop VPN server (demo)"""
    return jsonify({'success': True, 'message': 'Demo server cannot be stopped'})

@app.route('/api/clients')
@require_auth
def list_clients():
    """List all clients"""
    clients = []
    for name, client in demo_clients["clients"].items():
        clients.append({
            "name": name,
            "email": client.get("email"),
            "ip_address": client["ip_address"],
            "created_at": client["created_at"],
            "enabled": client["enabled"]
        })
    return jsonify({'clients': clients})

@app.route('/api/clients', methods=['POST'])
@require_auth
def add_client():
    """Add new client (demo)"""
    data = request.get_json()
    client_name = data.get('name')
    email = data.get('email')
    
    if not client_name:
        return jsonify({'error': 'Client name is required'}), 400
    
    if client_name in demo_clients["clients"]:
        return jsonify({'error': 'Client already exists'}), 400
    
    # Generate demo keys (base64 encoded strings)
    import base64
    private_key = base64.b64encode(f"private_key_{client_name}".encode()).decode()
    public_key = base64.b64encode(f"public_key_{client_name}".encode()).decode()
    preshared_key = base64.b64encode(f"preshared_{client_name}".encode()).decode()
    
    # Create client config
    client_ip = f"10.8.0.{demo_clients['next_ip']}"
    demo_clients['next_ip'] += 1
    
    client_config = {
        "name": client_name,
        "email": email,
        "private_key": private_key,
        "public_key": public_key,
        "preshared_key": preshared_key,
        "ip_address": client_ip,
        "created_at": "2025-01-13T01:00:00",
        "enabled": True
    }
    
    demo_clients["clients"][client_name] = client_config
    
    # Generate client configuration file
    config_content = f"""[Interface]
PrivateKey = {private_key}
Address = {client_ip}/24
DNS = {','.join(DEMO_CONFIG['dns_servers'])}

[Peer]
PublicKey = server_public_key_demo
PresharedKey = {preshared_key}
Endpoint = {DEMO_CONFIG['server_endpoint']}
AllowedIPs = 0.0.0.0/0, ::/0
PersistentKeepalive = 25
"""
    
    # Generate simple QR code placeholder
    qr_placeholder = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
    
    return jsonify({
        "name": client_name,
        "ip_address": client_ip,
        "config": config_content,
        "qr_code": qr_placeholder
    })

@app.route('/api/clients/<client_name>', methods=['DELETE'])
@require_auth
def remove_client(client_name):
    """Remove client"""
    if client_name in demo_clients["clients"]:
        del demo_clients["clients"][client_name]
        return jsonify({'success': True})
    else:
        return jsonify({'error': 'Client not found'}), 404

@app.route('/api/clients/<client_name>/config')
@require_auth
def get_client_config(client_name):
    """Get client configuration"""
    if client_name not in demo_clients["clients"]:
        return jsonify({'error': 'Client not found'}), 404
    
    client = demo_clients["clients"][client_name]
    
    config_content = f"""[Interface]
PrivateKey = {client['private_key']}
Address = {client['ip_address']}/24
DNS = {','.join(DEMO_CONFIG['dns_servers'])}

[Peer]
PublicKey = server_public_key_demo
PresharedKey = {client['preshared_key']}
Endpoint = {DEMO_CONFIG['server_endpoint']}
AllowedIPs = 0.0.0.0/0, ::/0
PersistentKeepalive = 25
"""
    
    qr_placeholder = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
    
    return jsonify({
        'config': config_content,
        'qr_code': qr_placeholder
    })

if __name__ == '__main__':
    print("=" * 50)
    print("SecureVPN Demo Server Starting")
    print("=" * 50)
    print(f"Web Admin: http://localhost:8080")
    print(f"Username: admin")
    print(f"Password: admin123")
    print("=" * 50)
    print("This is a demo server for testing the VPN client.")
    print("It simulates a real VPN server without requiring")
    print("actual WireGuard installation or Docker.")
    print("=" * 50)
    
    app.run(host='0.0.0.0', port=8080, debug=False)
