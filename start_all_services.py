# -*- coding: utf-8 -*-
"""
Start ALL Services for 2PC Demo
Includes: 3 Sites + 2 Coordinators (PA + Basic)
Binds to 0.0.0.0 for network access
"""
import subprocess
import time
import sys
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

def start_service(module_name, port, name):
    """Start a service in background"""
    print(f"Starting {name} on port {port}...")
    p = subprocess.Popen(
        [sys.executable, "-m", module_name],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=os.path.dirname(os.path.abspath(__file__))
    )
    return p, name

def wait_for_service(url, name, timeout=15):
    """Wait for service to be ready"""
    import requests
    print(f"  Waiting for {name}...")
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get(url, timeout=1)
            if r.status_code == 200:
                print(f"  [OK] {name} ready at {url}")
                return True
        except:
            pass
        time.sleep(0.5)
    print(f"  [WARN] {name} not responding")
    return False

def main():
    print("=" * 60)
    print("   2PC PRESUMED ABORT - STARTING ALL SERVICES")
    print("=" * 60)

    processes = []

    # Start 3 Sites
    print("\n[1/5] Starting Order Site (8001)...")
    p1 = start_service("src.sites.order_site", 8001, "Order Site")
    processes.append(p1)
    wait_for_service("http://127.0.0.1:8001/status", "Order Site", timeout=10)

    print("\n[2/5] Starting Inventory Site (8002)...")
    p2 = start_service("src.sites.inventory_site", 8002, "Inventory Site")
    processes.append(p2)
    wait_for_service("http://127.0.0.1:8002/status", "Inventory Site", timeout=10)

    print("\n[3/5] Starting Payment Site (8003)...")
    p3 = start_service("src.sites.payment_site", 8003, "Payment Site")
    processes.append(p3)
    wait_for_service("http://127.0.0.1:8003/status", "Payment Site", timeout=10)

    # Start Presumed Abort Coordinator
    print("\n[4/5] Starting Presumed Abort Coordinator (9000)...")
    p4 = start_service("src.coordinator.coordinator", 9000, "PA Coordinator")
    processes.append(p4)
    wait_for_service("http://127.0.0.1:9000/status", "PA Coordinator", timeout=10)

    # Start Basic 2PC Coordinator (REQUIRED for Benchmark!)
    print("\n[5/5] Starting Basic 2PC Coordinator (9001)...")
    p5 = start_service("src.coordinator.basic_coordinator", 9001, "Basic Coordinator")
    processes.append(p5)
    wait_for_service("http://127.0.0.1:9001/status", "Basic Coordinator", timeout=10)

    print("\n" + "=" * 60)
    print("   ALL SERVICES STARTED!")
    print("=" * 60)
    print("\nNow open a NEW terminal and run:")
    print("   python web_dashboard.py")
    print("\nDashboard will be available at: http://localhost:5000")
    print("or: http://127.0.0.1:5000")
    print("\nPress Ctrl+C to stop all services...")
    print("=" * 60)

    # Keep running
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\nStopping services...")
        for p, name in processes:
            print(f"  Stopping {name}...")
            p.terminate()
        print("Done!")

if __name__ == "__main__":
    main()
