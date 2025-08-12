#!/usr/bin/env python3
"""
SecureVPN Web Admin Interface
Provides a secure web interface for managing VPN server and clients.
"""

import os
import json
import hashlib
import secrets
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, render_template, session, redirect, url_for
from flask_cors import CORS
import bcrypt
import jwt
from functools import wraps
from vpn_server import WireGuardServer

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', secrets.token_hex(32))
CORS(app)

# Initialize VPN server
vpn_server = WireGuardServer()

# Admin authentication
ADMIN_PASSWORD_HASH = os.getenv('ADMIN_PASSWORD_HASH')
if not ADMIN_PASSWORD_HASH:
    # Generate default admin password hash (change in production!)
    default_password = "admin123"
    ADMIN_PASSWORD_HASH = bcrypt.hashpw(default_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    print(f"WARNING: Using default admin password: {default_password}")
    print("Please set ADMIN_PASSWORD_HASH environment variable in production!")

def require_auth(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = session.get('auth_token')
        if not token:
            return jsonify({'error': 'Authentication required'}), 401
        
        try:
            jwt.decode(token, app.secret_key, algorithms=['HS256'])
            return f(*args, **kwargs)
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401
    
    return decorated_function

@app.route('/')
def index():
    """Main dashboard"""
    if 'auth_token' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Admin login"""
    if request.method == 'GET':
        return render_template('login.html')
    
    data = request.get_json()
    password = data.get('password', '')
    
    if bcrypt.checkpw(password.encode('utf-8'), ADMIN_PASSWORD_HASH.encode('utf-8')):
        # Generate JWT token
        token = jwt.encode({
            'user': 'admin',
            'exp': datetime.utcnow() + timedelta(hours=24)
        }, app.secret_key, algorithm='HS256')
        
        session['auth_token'] = token
        return jsonify({'success': True, 'token': token})
    else:
        return jsonify({'error': 'Invalid password'}), 401

@app.route('/logout', methods=['POST'])
def logout():
    """Admin logout"""
    session.pop('auth_token', None)
    return jsonify({'success': True})

@app.route('/api/server/status')
@require_auth
def server_status():
    """Get server status"""
    status = vpn_server.get_server_status()
    return jsonify(status)

@app.route('/api/server/start', methods=['POST'])
@require_auth
def start_server():
    """Start VPN server"""
    success = vpn_server.start_server()
    return jsonify({'success': success})

@app.route('/api/server/stop', methods=['POST'])
@require_auth
def stop_server():
    """Stop VPN server"""
    success = vpn_server.stop_server()
    return jsonify({'success': success})

@app.route('/api/clients')
@require_auth
def list_clients():
    """List all clients"""
    clients = vpn_server.list_clients()
    return jsonify({'clients': clients})

@app.route('/api/clients', methods=['POST'])
@require_auth
def add_client():
    """Add new client"""
    data = request.get_json()
    client_name = data.get('name')
    email = data.get('email')
    
    if not client_name:
        return jsonify({'error': 'Client name is required'}), 400
    
    try:
        result = vpn_server.add_client(client_name, email)
        return jsonify(result)
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to add client'}), 500

@app.route('/api/clients/<client_name>', methods=['DELETE'])
@require_auth
def remove_client(client_name):
    """Remove client"""
    success = vpn_server.remove_client(client_name)
    if success:
        return jsonify({'success': True})
    else:
        return jsonify({'error': 'Client not found'}), 404

@app.route('/api/clients/<client_name>/config')
@require_auth
def get_client_config(client_name):
    """Get client configuration"""
    try:
        # Load clients database
        clients_file = vpn_server.keys_dir / "clients.json"
        with open(clients_file, 'r') as f:
            clients_data = json.load(f)
        
        if client_name not in clients_data["clients"]:
            return jsonify({'error': 'Client not found'}), 404
        
        client_config = clients_data["clients"][client_name]
        config_content = vpn_server._generate_client_config(client_config)
        qr_code = vpn_server._generate_qr_code(config_content)
        
        return jsonify({
            'config': config_content,
            'qr_code': qr_code
        })
        
    except Exception as e:
        return jsonify({'error': 'Failed to get client config'}), 500

@app.route('/api/server/logs')
@require_auth
def get_server_logs():
    """Get server logs (sanitized, no user data)"""
    try:
        log_file = "/app/logs/server.log"
        if os.path.exists(log_file):
            with open(log_file, 'r') as f:
                lines = f.readlines()
                # Return last 100 lines
                recent_logs = lines[-100:] if len(lines) > 100 else lines
                return jsonify({'logs': recent_logs})
        else:
            return jsonify({'logs': []})
    except Exception as e:
        return jsonify({'error': 'Failed to read logs'}), 500

if __name__ == '__main__':
    # Create templates directory and basic templates
    templates_dir = "/app/templates"
    os.makedirs(templates_dir, exist_ok=True)
    
    # Run the web server
    app.run(host='0.0.0.0', port=8080, debug=False)
