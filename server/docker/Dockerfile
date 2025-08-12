FROM ubuntu:22.04

# Install WireGuard and dependencies
RUN apt-get update && apt-get install -y \
    wireguard \
    wireguard-tools \
    iptables \
    iproute2 \
    python3 \
    python3-pip \
    curl \
    qrencode \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt /tmp/
RUN pip3 install -r /tmp/requirements.txt

# Create directories
RUN mkdir -p /etc/wireguard /app/config /app/keys /app/logs

# Copy application files
COPY src/ /app/
COPY config/ /app/config/
COPY scripts/ /app/scripts/

# Set permissions
RUN chmod +x /app/scripts/*.sh
RUN chmod 600 /etc/wireguard

# Expose WireGuard port
EXPOSE 51820/udp

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD /app/scripts/health_check.sh

WORKDIR /app
CMD ["/app/scripts/start_server.sh"]
