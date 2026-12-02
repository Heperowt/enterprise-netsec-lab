# Enterprise Network Security Lab

An ongoing, containerized multi-site enterprise networking and security lab built with **Docker**, **Containerlab**, **FRRouting (FRR)**, and **WireGuard**. The project models a reproducible, Infrastructure-as-Code (IaC) environment featuring dynamic OSPF primary/backup routing, encrypted Site-to-Site VPN connectivity, and automated Python verification.

> **Status:** Active Development — Phase 1 (OSPF ISP Core) and Phase 2 (11-Node Multi-Site Topology & WireGuard Site-to-Site VPN) are live and verified; Phase 3 (`nftables` Zero-Trust Firewall & Suricata IDS) is next.

---

## Architecture Overview

The topology emulates an 11-node multi-site enterprise network connected across a redundant 4-router ISP backbone running **OSPF Area 0**. Corporate LAN traffic between HQ and Branch offices is encapsulated inside an encrypted **WireGuard Site-to-Site VPN** (`wg0`, UDP 51820) over the ISP underlay, while ISP edge interfaces facing external networks use OSPF `passive-interface` to prevent unauthorized routing adjacencies.

```text
                                      [ ext-attacker ]
                                             │ (192.0.2.0/24)
                                             │
[ hq-employee ] ──┐                   ┌── [ isp-r1 ] ── Primary (Cost 10) ── [ isp-r2 ] ──┐
[ hq-dmz-web  ] ──┼── [ hq-fw ] ──────┘      │                                            ├── [ isp-r4 ] ── [ branch-fw ] ── [ branch-client ]
[ hq-admin    ] ──┘       │           └──────┴───────── Backup (Cost 100) ─── [ isp-r3 ] ──┘                       │
                          │                                                                                       │
                          └─────────────────── WireGuard Site-to-Site VPN (172.16.0.0/30) ────────────────────────┘
```

### Currently Implemented (Phase 1 & Phase 2)
- **Declarative Multi-Site Topology:** Full 11-node environment (ISP core, HQ segmented zones, Branch office, Nginx DMZ web server, and external attacker host) orchestrated via `topology.clab.yml`.
- **Dynamic OSPF Backbone & Failover:** 4-router FRR OSPF Area 0 core (`isp-r1`–`isp-r4`) with deterministic Primary (`isp-r2`, Cost 10) / Backup (`isp-r3`, Cost 100) path selection and `passive-interface` hardening on edge ports.
- **Custom Security Node Image:** Lightweight Alpine-based container image (`images/Dockerfile`) bundling `wireguard-tools`, `nftables`, `iproute2`, `curl`, `tcpdump`, `nmap`, and `openssh`.
- **WireGuard Site-to-Site VPN & Secret Hygiene:** Kernel-level `wg0` tunnel provisioning (`configs/wg-hq.sh`, `configs/wg-branch.sh`) using Curve25519 keypairs generated locally via `scripts/gen-keys.sh`. Private keys remain strictly excluded from version control via `.gitignore`.
- **Automated Verification Suite:** Python script (`verify_network.py`) validating OSPF neighbor states, primary route selection, WAN underlay reachability, active WireGuard handshakes, cross-site LAN and DMZ HTTP reachability, and live OSPF failover/failback without dropping VPN connectivity.

---

## Repository Structure

```text
enterprise-netsec-lab/
├── configs/
│   ├── frr-daemons          # FRRouting daemon activation settings
│   ├── vtysh.conf           # Integrated FRR vtysh configuration
│   ├── isp-r1.conf          # OSPF, WAN/attacker interfaces & passive-interface config
│   ├── isp-r2.conf          # Primary ISP transit router config (Cost 10)
│   ├── isp-r3.conf          # Backup ISP transit router config (Cost 100)
│   ├── isp-r4.conf          # OSPF & Branch WAN edge config
│   ├── wg-hq.sh             # HQ firewall WireGuard tunnel & routing setup
│   └── wg-branch.sh         # Branch firewall WireGuard tunnel & routing setup
├── images/
│   └── Dockerfile           # Custom netsec-node:latest Alpine image definition
├── scripts/
│   └── gen-keys.sh          # Local WireGuard keypair generator (outputs to secrets/)
├── .gitignore               # Excludes secrets/ private keys & Containerlab runtime files
├── topology.clab.yml        # Containerlab declarative 11-node topology definition
└── verify_network.py        # Automated OSPF, VPN, HTTP & failover verification suite
```

---

## Prerequisites

- Linux environment (native Linux or WSL2)
- [Docker](https://docs.docker.com/engine/install/)
- [Containerlab](https://containerlab.dev/install/)
- Python 3.8+

---

## Quick Start

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/Heperowt/enterprise-netsec-lab.git](https://github.com/Heperowt/enterprise-netsec-lab.git)
   cd enterprise-netsec-lab
   ```

2. **Build the custom security node image:**
   ```bash
   docker build -t netsec-node:latest images/
   ```

3. **Generate local WireGuard keypairs (stored in `secrets/`, ignored by Git):**
   ```bash
   ./scripts/gen-keys.sh
   ```

4. **Deploy the Containerlab topology:**
   ```bash
   sudo containerlab deploy -t topology.clab.yml
   ```

5. **Run the automated verification suite:**
   ```bash
   python3 verify_network.py
   ```

6. **Destroy the lab when finished:**
   ```bash
   sudo containerlab destroy -t topology.clab.yml
   ```

---

## Roadmap

- [x] **Phase 1:** 4-router FRR OSPF ISP core (`isp-r1`–`isp-r4`), primary/backup routing, and automated verification
- [x] **Phase 2:** 11-node HQ/Branch topology, custom `netsec-node` image, WireGuard Site-to-Site VPN automation with strict secret hygiene, and failover continuity tests
- [ ] **Phase 3 (Next):** `nftables` stateful Zero-Trust firewall policies, NAT/DMZ exposure controls, Suricata IDS monitoring, and controlled attack-defense verification
