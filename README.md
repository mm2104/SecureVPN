# SecureVPN - Modern VPN Server & Client

A secure, cross-platform VPN solution built with WireGuard protocol, featuring strong encryption, multi-user support, and comprehensive security features.

## Features

### Server Features
- **WireGuard Protocol**: Modern, fast, and secure VPN protocol
- **Strong Encryption**: ChaCha20-Poly1305 with Perfect Forward Secrecy
- **Multi-User Support**: Individual key management for multiple users
- **No-Logs Policy**: No permanent storage of user activities
- **Easy Deployment**: Docker and script-based installation
- **Linux Support**: Optimized for Ubuntu/Debian

### Client Features
- **Cross-Platform**: Windows, Linux, Android support
- **Simple GUI**: Easy-to-use interface with server selection
- **Kill Switch**: Automatic internet disconnection on VPN failure
- **DNS Leak Protection**: Secure DNS routing
- **IPv6 Leak Protection**: Prevents IPv6 traffic leaks
- **Auto-Connect**: Automatic connection on system startup
- **Multi-Hop Support**: Optional routing through multiple servers

## Project Structure

```
SecureVPN/
├── server/                 # VPN Server components
│   ├── docker/            # Docker deployment files
│   ├── scripts/           # Installation and management scripts
│   ├── config/            # Configuration templates
│   └── src/               # Server source code
├── client/                # VPN Client applications
│   ├── windows/           # Windows client
│   ├── linux/             # Linux client
│   ├── android/           # Android client
│   └── shared/            # Shared client libraries
├── docs/                  # Documentation
└── tests/                 # Test suites
```

## Quick Start

### Server Setup
1. Run the server installation script
2. Configure users and generate keys
3. Start the VPN server

### Client Setup
1. Install the client for your platform
2. Import server configuration
3. Connect to the VPN

## Security

- **Encryption**: ChaCha20-Poly1305 authenticated encryption
- **Key Exchange**: Curve25519 for key agreement
- **Authentication**: Ed25519 for digital signatures
- **Forward Secrecy**: Keys are rotated regularly
- **No Logs**: No user activity or connection logs stored

## License

MIT License - See LICENSE file for details
