import os
import shutil
import socket
import subprocess
import urllib.request
from datetime import datetime, timezone

ALERT_LOG_PATH = "logs/alerts.log"
EXPECTED_CONTAINERS = ["heliosud-storage", "heliosud-redpanda"]
S3_HEALTH_URL = "http://localhost:8333/status"
REDPANDA_HOST = "localhost"
REDPANDA_PORT = 9092
DISK_WARN_PCT = 85.0
RAM_WARN_PCT = 85.0


def log_alert(message: str) -> None:
    os.makedirs(os.path.dirname(ALERT_LOG_PATH), exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    line = f"[{ts}] [ALERT] {message}"
    print(line)
    with open(ALERT_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def log_ok(message: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"[{ts}] [OK]    {message}")


def check_system_resources() -> bool:
    ok = True

    # Disk usage on current filesystem
    usage = shutil.disk_usage(".")
    disk_pct = (usage.used / usage.total) * 100.0
    free_gb = usage.free / (1024 ** 3)
    if disk_pct >= DISK_WARN_PCT:
        log_alert(f"High disk usage: {disk_pct:.1f}% used ({free_gb:.1f} GB free)")
        ok = False
    else:
        log_ok(f"Disk usage: {disk_pct:.1f}% used ({free_gb:.1f} GB free)")

    # Memory check (macOS vm_stat + sysctl fallback)
    try:
        page_size = int(subprocess.check_output(["sysctl", "-n", "hw.pagesize"], text=True).strip())
        total_mem = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip())
        vm_out = subprocess.check_output(["vm_stat"], text=True)
        free_pages = 0
        speculative_pages = 0
        for line in vm_out.splitlines():
            if "Pages free:" in line:
                free_pages = int(line.split(":")[1].strip().rstrip("."))
            elif "Pages speculative:" in line:
                speculative_pages = int(line.split(":")[1].strip().rstrip("."))
        avail_bytes = (free_pages + speculative_pages) * page_size
        used_pct = ((total_mem - avail_bytes) / total_mem) * 100.0
        total_gb = total_mem / (1024 ** 3)
        if used_pct >= RAM_WARN_PCT:
            log_alert(f"High memory pressure: {used_pct:.1f}% of {total_gb:.1f} GB RAM")
            ok = False
        else:
            log_ok(f"Memory usage: {used_pct:.1f}% of {total_gb:.1f} GB RAM")
    except Exception as exc:
        log_ok(f"Memory check skipped ({exc})")

    # Load average
    load1, load5, load15 = os.getloadavg()
    log_ok(f"CPU load average (1m/5m/15m): {load1:.2f} / {load5:.2f} / {load15:.2f}")
    return ok


def check_docker_and_services() -> bool:
    ok = True

    try:
        running_raw = subprocess.check_output(
            ["docker", "ps", "--format", "{{.Names}}"],
            text=True,
            stderr=subprocess.STDOUT,
        )
        running_containers = set(running_raw.strip().splitlines())
    except Exception as exc:
        log_alert(f"Docker daemon unreachable: {exc}")
        return False

    for name in EXPECTED_CONTAINERS:
        if name in running_containers:
            log_ok(f"Container '{name}' is running")
        else:
            log_alert(f"Container '{name}' is NOT running")
            ok = False

    # Check SeaweedFS HTTP endpoint
    try:
        with urllib.request.urlopen(S3_HEALTH_URL, timeout=3) as resp:
            if resp.status == 200:
                log_ok(f"SeaweedFS endpoint reachable ({S3_HEALTH_URL}, HTTP 200)")
            else:
                log_alert(f"SeaweedFS unexpected HTTP status: {resp.status}")
                ok = False
    except Exception as exc:
        log_alert(f"SeaweedFS health check failed ({S3_HEALTH_URL}): {exc}")
        ok = False

    # Check Redpanda TCP port
    try:
        with socket.create_connection((REDPANDA_HOST, REDPANDA_PORT), timeout=3):
            log_ok(f"Redpanda broker reachable on {REDPANDA_HOST}:{REDPANDA_PORT}")
    except Exception as exc:
        log_alert(f"Redpanda broker unreachable on {REDPANDA_HOST}:{REDPANDA_PORT}: {exc}")
        ok = False

    return ok


def main() -> None:
    print("=== HélioSud Data Lake Health & Alert Check ===")
    sys_ok = check_system_resources()
    svc_ok = check_docker_and_services()
    if sys_ok and svc_ok:
        print("OVERALL STATUS: HEALTHY")
    else:
        print(f"OVERALL STATUS: DEGRADED (see {ALERT_LOG_PATH} for alert history)")


if __name__ == "__main__":
    main()