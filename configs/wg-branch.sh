#!/bin/sh
set -e
ip link del wg0 2>/dev/null || true
ip link add dev wg0 type wireguard
ip addr add 172.16.0.2/30 dev wg0
wg set wg0 \
  listen-port 51820 \
  private-key /etc/wireguard/private.key \
  peer "$(cat /etc/wireguard/peer.pub)" \
  endpoint 203.0.113.2:51820 \
  allowed-ips 172.16.0.1/32,10.10.10.0/24,10.10.20.0/24,10.10.30.0/24 \
  persistent-keepalive 15
ip link set wg0 up
ip route replace 10.10.10.0/24 dev wg0
ip route replace 10.10.20.0/24 dev wg0
ip route replace 10.10.30.0/24 dev wg0