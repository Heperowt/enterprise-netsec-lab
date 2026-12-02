#!/usr/bin/env python3
import subprocess
import sys
import time

PREFIX = "clab-netsec-lab-"

#Method for running commands on any device
def run_cmd(node: str, cmd: str, check_rc: bool = False):
    full_cmd = ["docker", "exec", f"{PREFIX}{node}", "sh", "-c", cmd]
    return subprocess.run(full_cmd , capture_output=True , text=True , check=check_rc)


def wait_for_route(node: str, prefix: str, expected_nexthop: str, timeout: int = 20) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        res = run_cmd(node, f'vtysh -c "show ip route {prefix}"')
        if expected_nexthop in res.stdout:
            return True
        time.sleep(1)
    return False


def main() -> int:
    passed = 0
    failed = 0

    def report(name: str , ok: bool):
        nonlocal passed , failed
        status = "[PASS]" if ok else "[FAIL]"
        print(f"{status} {name}")
        if ok:
            passed += 1
        else:
            failed += 1






    print("********Phase 2 Verification: OSPF Backbone + WireGuard Site-to-Site VPN********\n")

    #1: OSPF neighbor test for isp-r1
    res = run_cmd("isp-r1", 'vtysh -c "show ip ospf neighbor"')
    ospf_ok = "2.2.2.2" in res.stdout and "3.3.3.3" in res.stdout and res.stdout.count("Full") >= 2
    report("OSPF neighbors on isp-r1 are Full (isp-r2 & isp-r3)" , ospf_ok)

    #2: primary underlay route check (Cost 10 via isp-r2)
    primary_ok = wait_for_route("isp-r1", "203.0.113.4/30", "198.51.100.2", timeout=15)
    report("Primary OSPF route to Branch WAN via isp-r2 (198.51.100.2)", primary_ok)

    #3: underlay WAN connectivity (hq-fw -> branch-fw)
    res = run_cmd("hq-fw", "ping -c 2 -W 2 203.0.113.6")
    report("Underlay WAN ping: hq-fw -> branch-fw (203.0.113.6)", res.returncode == 0)

    #4: WireGuard tunnel endpoint ping and handshake
    ping_wg = run_cmd("hq-fw", "ping -c 2 -W 2 172.16.0.2")
    hs = run_cmd("hq-fw", "wg show wg0 latest-handshakes")
    hs_ok = False
    for line in hs.stdout.strip().splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].isdigit() and int(parts[1]) > 0:
            hs_ok = True
    report("WireGuard tunnel ping (172.16.0.2) & active handshake", ping_wg.returncode == 0 and hs_ok)

    #5: encrypted Site-to-Site LAN reachability
    res = run_cmd("hq-employee", "ping -c 3 -W 2 10.20.10.10")
    report("Site-to-Site VPN ping: hq-employee -> branch-client (10.20.10.10)", res.returncode == 0)

    res = run_cmd("branch-client", "ping -c 3 -W 2 10.10.30.10")
    report("Site-to-Site VPN ping: branch-client -> hq-admin (10.10.30.10)", res.returncode == 0)

    #6: Branch -> HQ DMZ Web Server over VPN (HTTP 200)
    res = run_cmd("branch-client", "curl -sf --max-time 3 http://10.10.20.10")
    report("Branch -> HQ DMZ Nginx HTTP 200 over VPN (10.10.20.10)", res.returncode == 0)

    #7: OSPF failover & VPN continuity test
    print("\n--- Testing OSPF Failover (bringing isp-r2:eth1 DOWN) ---")
    try:
        run_cmd("isp-r2", "ip link set eth1 down", check_rc=True)

        r1_switched = wait_for_route("isp-r1", "203.0.113.4/30", "198.51.100.6", timeout=20)
        r4_switched = wait_for_route("isp-r4", "203.0.113.0/30", "198.51.100.13", timeout=20)
        report("OSPF failover switched WAN routes to isp-r3 (Backup)" , r1_switched and r4_switched)

        res = run_cmd("hq-employee", "ping -c 3 -W 2 10.20.10.10")
        report("WireGuard VPN stays alive during primary ISP failure", res.returncode == 0)
    finally:
        print("Restoring Primary ISP link (bringing isp-r2:eth1 UP)")
        run_cmd("isp-r2", "ip link set eth1 up")

    recovery_ok = wait_for_route("isp-r1", "203.0.113.4/30", "198.51.100.2", timeout=20)
    report("OSPF failback restored primary route via isp-r2 (198.51.100.2)", recovery_ok)

    print(f"\nSummary: {passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
