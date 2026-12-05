#!/usr/bin/env python3
import subprocess
import sys
import time

PREFIX = "clab-netsec-lab-"

#Method to run a command on a node:
def run_cmd(node: str, cmd: str, check_rc: bool = False):
    full_cmd = ["docker" , "exec" , f"{PREFIX}{node}" , "sh" , "-c" , cmd]
    return subprocess.run(full_cmd, capture_output=True, text=True, check=check_rc)



def wait_for_route(node: str, prefix: str, expected_nexthop: str, timeout: int = 20) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        res = run_cmd(node , f'vtysh -c "show ip route {prefix}"')
        if expected_nexthop in res.stdout:
            return True
        time.sleep(1)
    return False


def wait_for_alerts(required_sids: list[str], start_offset: int, timeout: int = 10) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        log = run_cmd("hq-ids", "cat /var/log/suricata/fast.log").stdout[start_offset:]
        found = True
        for sid in required_sids:
            if sid not in log: 
                found = False
                break
        if found:
            return True
        time.sleep(1)
    return False


def main() -> int:
    passed = 0
    failed = 0

    def report(name: str, ok: bool):
        nonlocal passed, failed
        status = "[PASS]" if ok else "[FAIL]"
        print(f"{status} {name}")
        if ok:
            passed += 1
        else:
            failed += 1

    print("****  Full Lab Verification: OSPF + WireGuard VPN + Zero-Trust nftables + Suricata IDS  ****\n")

    #1. Infrastructure and VPN
    res = run_cmd("isp-r1", 'vtysh -c "show ip ospf neighbor"')
    ospf_ok = "2.2.2.2" in res.stdout and "3.3.3.3" in res.stdout and res.stdout.count("Full") >= 2
    report("OSPF neighbors on isp-r1 are Full (isp-r2 & isp-r3)", ospf_ok)

    primary_ok = wait_for_route("isp-r1", "203.0.113.4/30", "198.51.100.2", timeout=15)
    report("Primary OSPF route to Branch WAN via isp-r2 (198.51.100.2)", primary_ok)

    res = run_cmd("hq-fw", "ping -c 2 -W 2 203.0.113.6")
    report("Underlay WAN ping: hq-fw -> branch-fw (203.0.113.6)", res.returncode == 0)

    ping_wg = run_cmd("hq-fw", "ping -c 2 -W 2 172.16.0.2")
    hs = run_cmd("hq-fw", "wg show wg0 latest-handshakes")
    hs_ok = any(
        len(parts) == 2 and parts[1].isdigit() and int(parts[1]) > 0
        for line in hs.stdout.strip().splitlines()
        for parts in [line.split()]
    )
    report("WireGuard tunnel ping (172.16.0.2) & active handshake", ping_wg.returncode == 0 and hs_ok)

    res = run_cmd("hq-employee", "ping -c 2 -W 2 10.20.10.10")
    report("Allowed VPN: hq-employee -> branch-client (10.20.10.10)", res.returncode == 0)

    res = run_cmd("branch-client", "curl -sf --max-time 3 http://10.10.20.10")
    report("Allowed VPN HTTP: branch-client -> hq-dmz-web (10.10.20.10:80)", res.returncode == 0)

    res = run_cmd("hq-admin", "ping -c 2 -W 2 10.20.10.10")
    report("Allowed Admin: hq-admin -> branch-client (10.20.10.10)", res.returncode == 0)

    #2. Zero-Trust firewall and DNAT
    print("\nTesting Zero-Trust Firewall Policies & DNAT...")
    res = run_cmd("ext-attacker", "curl -sf --max-time 3 http://203.0.113.2")
    report("Allowed DNAT: ext-attacker -> HQ WAN:80 (DMZ Nginx)", res.returncode == 0)

    res = run_cmd("ext-attacker", "ping -c 2 -W 1 203.0.113.2")
    report("Blocked External Recon: ext-attacker -> HQ WAN ICMP dropped", res.returncode != 0)

    res = run_cmd("branch-client", "ping -c 2 -W 1 10.10.30.10")
    report("Blocked Zero-Trust: branch-client -> hq-admin dropped", res.returncode != 0)

    res = run_cmd("hq-employee", "ping -c 2 -W 1 10.10.30.10")
    report("Blocked Zero-Trust: hq-employee -> hq-admin dropped", res.returncode != 0)

    res = run_cmd("hq-dmz-web", "ping -c 2 -W 1 10.10.30.10")
    report("Blocked Lateral Movement: hq-dmz-web -> hq-admin dropped", res.returncode != 0)

    #3.IDS
    print("\nTesting Suricata IDS Live Alerting...")
    ids_offset = len(run_cmd("hq-ids", "cat /var/log/suricata/fast.log").stdout)
    run_cmd("ext-attacker", "ping -c 1 -W 1 203.0.113.2")
    run_cmd("ext-attacker", "nmap -Pn -sS -T4 -p 22,443,445,3389 --max-retries 0 203.0.113.2")
    run_cmd("ext-attacker", 'curl -s --max-time 3 "http://203.0.113.2/?file=../../etc/passwd"')

    ids_ok = wait_for_alerts(["1:1000001:", "1:1000002:", "1:1000004:"], ids_offset, timeout=10)
    report("Suricata IDS detected ICMP recon, Nmap SYN scan & HTTP path traversal", ids_ok)

    #4. OSPF failover and VPN continuity
    print("\nTesting OSPF Failover (bringing isp-r2:eth1 DOWN)...")
    try:
        run_cmd("isp-r2", "ip link set eth1 down", check_rc=True)

        r1_switched = wait_for_route("isp-r1", "203.0.113.4/30", "198.51.100.6", timeout=20)
        r4_switched = wait_for_route("isp-r4", "203.0.113.0/30", "198.51.100.13", timeout=20)
        report("OSPF failover switched WAN routes to isp-r3 (Backup)", r1_switched and r4_switched)

        res = run_cmd("hq-employee", "ping -c 3 -W 2 10.20.10.10")
        report("WireGuard VPN stays alive during primary ISP failure", res.returncode == 0)
    finally:
        print("Restoring Primary ISP link (bringing isp-r2:eth1 UP)...")
        run_cmd("isp-r2", "ip link set eth1 up")

    recovery_ok = wait_for_route("isp-r1", "203.0.113.4/30", "198.51.100.2", timeout=20)
    report("OSPF failback restored primary route via isp-r2 (198.51.100.2)", recovery_ok)

    print(f"\n[[Summary]]  passed: {passed} ,  failed: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
