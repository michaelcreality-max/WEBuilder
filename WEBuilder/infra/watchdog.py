from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class Target:
    name: str
    url: str
    restart_target: str


def parse_targets(raw: str) -> list[Target]:
    targets: list[Target] = []
    for item in raw.split(","):
        if not item.strip():
            continue
        name, url, restart_target = item.split("|", maxsplit=2)
        targets.append(Target(name=name, url=url, restart_target=restart_target))
    return targets


def healthcheck(url: str) -> bool:
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=4) as response:
            return 200 <= response.status < 300
    except (urllib.error.URLError, TimeoutError):
        return False


def restart_target(target: Target, mode: str) -> None:
    if mode == "docker":
        command = ["docker", "restart", target.restart_target]
    elif mode == "pm2":
        command = ["pm2", "restart", target.restart_target]
    elif mode == "supervisor":
        command = ["supervisorctl", "restart", target.restart_target]
    else:
        raise RuntimeError(f"Unsupported WATCHDOG_RESTART_MODE: {mode}")

    subprocess.run(command, check=False)


def main() -> None:
    interval = int(os.getenv("WATCHDOG_INTERVAL_SECONDS", "10"))
    threshold = int(os.getenv("WATCHDOG_FAILURE_THRESHOLD", "2"))
    restart_mode = os.getenv("WATCHDOG_RESTART_MODE", "docker")
    targets = parse_targets(os.getenv("WATCHDOG_TARGETS", ""))
    failures = {target.name: 0 for target in targets}

    while True:
        for target in targets:
            healthy = healthcheck(target.url)
            event = {
                "target": target.name,
                "url": target.url,
                "healthy": healthy,
                "timestamp": int(time.time()),
            }
            if healthy:
                failures[target.name] = 0
            else:
                failures[target.name] += 1
                event["failures"] = failures[target.name]
                if failures[target.name] >= threshold:
                    restart_target(target, restart_mode)
                    event["action"] = f"restart:{restart_mode}"
                    failures[target.name] = 0
            print(json.dumps(event), flush=True)
        time.sleep(interval)


if __name__ == "__main__":
    main()
