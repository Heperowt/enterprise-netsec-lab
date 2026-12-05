# Enterprise Network Security Lab

[![CI](https://github.com/Heperowt/enterprise-netsec-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/Heperowt/enterprise-netsec-lab/actions/workflows/ci.yml)

A fully containerized, Infrastructure-as-Code (IaC) multi-site enterprise networking and security lab built with **Docker**, **Containerlab**, **FRRouting (FRR)**, **WireGuard**, **nftables**, and **Suricata IDS**. The project emulates a redundant OSPF ISP backbone, encrypted Site-to-Site VPN connectivity, stateful Zero-Trust firewall segmentation, and real-time intrusion detection — validated end-to-end by an automated 16-check Python verification suite.

> **Status:** Complete — Phases 1–3 Implemented & Verified (`16/16` Automated Checks Passing)

---

## Architecture Overview

<p align="center">
  <a href="docs/topology.png">
    <img src="docs/topology.png" alt="Enterprise Multi-Site Network and Security Architecture" width="100%">
  </a>
  <br>
  <em>12-Node Multi-Site Enterprise Network &amp; Security Topology (Click to enlarge · Source: <a href="docs/enterprise-topology.drawio">draw.io</a>)</em>
</p>

The 12-node topology connects an enterprise **HQ** (segmented into Employee, DMZ, and Admin zones) and a remote **Branch** office across a redundant 4-router **OSPF Area 0** ISP core (`198.51.100.0/24`). Corporate site-to-site traffic traverses a kernel-level **WireGuard VPN** (`wg0`, UDP `51820`, `172.16.0.0/30`) over the ISP underlay. Both perimeter firewalls (`hq-fw`, `branch-fw`) enforce stateful **Zero-Trust (`policy drop`)** rulesets, while a **Suricata 7 IDS** sidecar (`hq-ids`) shares `hq-fw`'s network namespace to passively inspect WAN traffic on `eth1`.

### Key Capabilities
- **Redundant OSPF ISP Core:** 4-router FRR OSPF Area 0 backbone (`isp-r1`–`isp-r4`) with deterministic Primary (`isp-r2`, Cost `10`) and Backup (`isp-r3`, Cost `100`) path selection, automatic failover/failback, and `passive-interface` hardening on edge ports facing customer and external links.
- **WireGuard Site-to-Site VPN & Secret Hygiene:** Automated Curve25519 keypair provisioning (`scripts/gen-keys.sh`) with strict `.gitignore` enforcement so private keys (`secrets/`) never enter version control.
- **Stateful Zero-Trust `nftables` Firewalls:** Default-deny (`policy drop`) policies on both `hq-fw` and `branch-fw` enforcing defense-in-depth, DMZ lateral-movement containment, source-restricted WireGuard ingress (`UDP 51820` only from peer WAN IP), and WAN-to-DMZ HTTP DNAT (`203.0.113.2:80` → `10.10.20.10:80`).
- **Real-Time Suricata IDS Monitoring:** Passive WAN sensor (`hq-ids`) running custom detection rules (`configs/suricata-local.rules`) for external ICMP recon (`SID 1000001`), Nmap SYN port scans (`SID 1000002`), unauthorized WireGuard probes (`SID 1000003`), and HTTP path traversal attempts (`SID 1000004`).
- **Automated Verification Suite (`verify_network.py`):** Single-command Python test suite verifying OSPF adjacencies, primary route selection, active WireGuard handshakes, allowed/blocked Zero-Trust traffic flows, live Suricata alerting, and OSPF failover/failback without dropping VPN connectivity.
- **CI Validation Pipeline (`.github/workflows/ci.yml`):** GitHub Actions workflow automatically validating Python syntax, Containerlab YAML structure, POSIX shell scripts via ShellCheck, and clean Docker image builds on every push.

---

## Security Policy Matrix

| Source | Destination | Policy | Security Purpose |
| :--- | :--- | :--- | :--- |
| External (`ext-attacker`) | `hq-fw` WAN TCP `80` | **DNAT → `hq-dmz-web:80`** | Exposes only the public DMZ web server while concealing internal addressing |
| External (`ext-attacker`) | `hq-fw` WAN (ICMP / Other Ports / UDP `51820`) | **DROP + IDS Alert** | Blocks reconnaissance, port scans, and unauthorized VPN probes |
| `hq-dmz-web` (DMZ) | `hq-admin`, `hq-employee`, `branch-client` | **DROP** | Prevents lateral movement from a potentially compromised DMZ host |
| `hq-employee` & `branch-client` | `hq-admin` (`10.10.30.0/24`) | **DROP** | Isolates privileged administrative zone (enforced on both firewalls) |
| `hq-employee` ↔ `branch-client` | Cross-Site LAN & DMZ TCP `80` | **ACCEPT (over `wg0`)** | Permits authorized corporate traffic through encrypted WireGuard tunnel |
| `hq-admin` | All Internal Segments & Branch | **ACCEPT** | Grants centralized administrative access from the Admin zone |

---

## Repository Structure

~~~text
enterprise-netsec-lab/
├── .github/
│   └── workflows/
│       └── ci.yml                 # GitHub Actions CI (syntax, YAML, ShellCheck, Docker build)
├── configs/
│   ├── frr-daemons                # FRRouting daemon activation settings
│   ├── vtysh.conf                 # Integrated FRR vtysh configuration
│   ├── isp-r1.conf                # OSPF, WAN/attacker interfaces & passive-interface config
│   ├── isp-r2.conf                # Primary ISP transit router config (Cost 10)
│   ├── isp-r3.conf                # Backup ISP transit router config (Cost 100)
│   ├── isp-r4.conf                # OSPF & Branch WAN edge config
│   ├── wg-hq.sh                   # HQ firewall WireGuard tunnel & routing setup
│   ├── wg-branch.sh               # Branch firewall WireGuard tunnel & routing setup
│   ├── hq-fw.nft                  # HQ stateful Zero-Trust nftables filter & NAT policy
│   ├── branch-fw.nft              # Branch stateful Zero-Trust nftables policy
│   ├── suricata-local.rules       # Custom Suricata IDS detection signatures
│   └── ids-start.sh               # Suricata startup wrapper waiting for hq-fw:eth1
├── docs/
│   ├── topology.png               # Rendered 12-node network & security topology diagram
│   └── enterprise-topology.drawio # Editable Draw.io topology source
├── images/
│   └── Dockerfile                 # Custom netsec-node:latest Alpine image definition
├── scripts/
│   └── gen-keys.sh                # Local WireGuard keypair generator (outputs to secrets/)
├── .gitignore                     # Excludes secrets/ private keys & Containerlab runtime files
├── LICENSE                        # MIT License
├── topology.clab.yml              # Containerlab declarative 12-node topology definition
└── verify_network.py              # Automated 16-check OSPF, VPN, Firewall, IDS & failover suite
~~~

---

## Prerequisites

- Linux environment (native Linux or WSL2)
- [Docker](https://docs.docker.com/engine/install/)
- [Containerlab](https://containerlab.dev/install/)
- Python 3.9+

---

## Quick Start

1. **Clone the repository:**
   ~~~bash
   git clone https://github.com/Heperowt/enterprise-netsec-lab.git
   cd enterprise-netsec-lab
   ~~~

2. **Build the custom security node image:**
   ~~~bash
   docker build -t netsec-node:latest images/
   ~~~

3. **Generate local WireGuard keypairs (stored in `secrets/`, excluded by `.gitignore`):**
   ~~~bash
   ./scripts/gen-keys.sh
   ~~~

4. **Deploy the 12-node Containerlab topology:**
   ~~~bash
   sudo containerlab deploy -t topology.clab.yml
   ~~~

5. **Run the automated 16-check verification suite:**
   ~~~bash
   python3 verify_network.py
   ~~~

6. **Destroy the lab when finished:**
   ~~~bash
   sudo containerlab destroy -t topology.clab.yml
   ~~~

---

## Roadmap

- [x] **Phase 1:** 4-router FRR OSPF ISP core (`isp-r1`–`isp-r4`), primary/backup routing, and automated verification
- [x] **Phase 2:** Multi-site HQ/Branch topology, custom `netsec-node` image, WireGuard Site-to-Site VPN automation with strict secret hygiene, and failover continuity tests
- [x] **Phase 3:** `nftables` stateful Zero-Trust firewall policies, WAN-to-DMZ DNAT, Suricata 7 IDS sidecar monitoring, and automated attack-defense verification

---

## License

This project is licensed under the [MIT License](LICENSE).
