# Enterprise Network Security Lab

An ongoing, containerized multi-site enterprise networking and security lab built with **Docker**, **Containerlab**, and **FRRouting (FRR)**. The project models a reproducible, Infrastructure-as-Code (IaC) network environment with dynamic OSPF routing, primary/backup failover, and automated Python verification.

> **Status:** Active Development — Phase 1 (4-Router OSPF ISP Core & Automated Verification) is live; Phase 2 (WireGuard Site-to-Site VPN Automation) is currently being staged and will be committed next.

---

## Architecture Overview

The current topology emulates a redundant 4-router ISP core (`isp-r1` through `isp-r4`) running **FRRouting (FRR)** inside lightweight containers orchestrated by Containerlab:

```text
          [ isp-r1 ] ──── Primary Path ──── [ isp-r2 ]
               │                                 │
          Backup Link                       Backup Link
               │                                 │
          [ isp-r3 ] ──── Backup Path ───── [ isp-r4 ]
```

### Currently Implemented (Phase 1)
* **Declarative Lab Deployment:** Full multi-router topology defined in `topology.clab.yml` for single-command spin-up and teardown.
* **Dynamic Routing & Failover:** 4-router FRR OSPF core (`configs/isp-r1.conf` – `configs/isp-r4.conf`) engineered for primary/backup path selection and automatic convergence upon link failure.
* **Automated Verification:** Python test script (`verify_network.py`) validating OSPF neighbor adjacencies, routing convergence, and end-to-end reachability across the lab.
* **Secret Hygiene Baseline:** `.gitignore` configured from the start to prevent ephemeral artifacts and upcoming VPN private keys from being committed to version control.

---

## Repository Structure

```text
enterprise-netsec-lab/
├── configs/
│   ├── frr-daemons          # FRRouting daemon activation settings
│   ├── isp-r1.conf          # OSPF & interface configuration for isp-r1
│   ├── isp-r2.conf          # OSPF & interface configuration for isp-r2
│   ├── isp-r3.conf          # OSPF & interface configuration for isp-r3
│   └── isp-r4.conf          # OSPF & interface configuration for isp-r4
├── .gitignore               # Secret hygiene & lab runtime exclusions
├── topology.clab.yml        # Containerlab declarative topology definition
└── verify_network.py        # Automated OSPF & connectivity verification script
```

---

## Prerequisites

* Linux environment (native Linux or WSL2)
* [Docker](https://docs.docker.com/engine/install/)
* [Containerlab](https://containerlab.dev/install/)
* Python 3.8+

---

## Quick Start

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/Heperowt/enterprise-netsec-lab.git](https://github.com/Heperowt/enterprise-netsec-lab.git)
   cd enterprise-netsec-lab
   ```

2. **Deploy the Containerlab topology:**
   ```bash
   sudo containerlab deploy -t topology.clab.yml
   ```

3. **Run the automated network verification suite:**
   ```bash
   python3 verify_network.py
   ```

4. **Destroy the lab when finished:**
   ```bash
   sudo containerlab destroy -t topology.clab.yml
   ```

---

## Roadmap

* [x] **Phase 1:** 4-router FRR OSPF ISP core (`isp-r1`–`isp-r4`), primary/backup routing, and automated verification (`verify_network.py`)
* [ ] **Phase 2 (In Progress):** Encrypted WireGuard site-to-site VPN provisioning via Bash scripts with strict key-management hygiene and tunnel reachability tests
* [ ] **Phase 3 (Planned):** Edge firewall policies, packet capture / IDS monitoring, and controlled network attack-defense scenarios
