"""Read-only server checks backed by Prometheus.

The assistant never runs commands. It only reads metrics that Prometheus
already collects, and the results are passed to the model as context.
"""

import json
import os
import re
from urllib.parse import urlencode
from urllib.request import urlopen

PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://127.0.0.1:9090")
TIMEOUT = 5
EXPECTED_CONTAINERS = ("cloudops-backend", "cloudops-frontend")

# Only react to questions about "my server", "the app" and similar,
# so general questions like "Explain Docker containers" go to the model.
SCOPE = re.compile(
    r"\b(my|the|this|your|our)\s+"
    r"(server|instance|ec2|app|application|containers?|deployment|system)\b"
)

KEYWORDS = {
    "status": {"status", "running", "uptime", "down"},
    "resources": {"cpu", "memory", "ram", "load"},
    "disk": {"disk", "storage", "space"},
    "alerts": {"alert", "alerts", "firing"},
}


def prom_query(expr: str) -> list[dict]:
    url = f"{PROMETHEUS_URL}/api/v1/query?" + urlencode({"query": expr})
    with urlopen(url, timeout=TIMEOUT) as response:
        data = json.loads(response.read().decode("utf-8"))
    if data.get("status") != "success":
        raise RuntimeError("Prometheus query failed")
    return data["data"]["result"]


def prom_alerts() -> list[dict]:
    url = f"{PROMETHEUS_URL}/api/v1/alerts"
    with urlopen(url, timeout=TIMEOUT) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["data"]["alerts"]


def _number(expr: str) -> float | None:
    results = prom_query(expr)
    if not results:
        return None
    return float(results[0]["value"][1])


def _percent(value: float | None) -> str:
    return "unavailable" if value is None else f"{value:.1f}%"


def check_status() -> str:
    results = prom_query('time() - container_last_seen{name=~"cloudops-.*"}')
    ages = {r["metric"].get("name", "?"): float(r["value"][1]) for r in results}
    lines = []
    for name in EXPECTED_CONTAINERS:
        if name not in ages:
            lines.append(f"- {name}: not reported")
        elif ages[name] < 90:
            lines.append(f"- {name}: running")
        else:
            lines.append(f"- {name}: not seen for {int(ages[name])}s")
    return "Containers:\n" + "\n".join(lines)


def check_resources() -> str:
    cpu = _number(
        '100 * (1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m])))'
    )
    memory = _number(
        "100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)"
    )
    return (
        f"CPU usage (5 minute average): {_percent(cpu)}\n"
        f"Memory used: {_percent(memory)}"
    )


def check_disk() -> str:
    disk = _number(
        "max((1 - node_filesystem_avail_bytes{fstype=~\"ext4|xfs\"}"
        " / node_filesystem_size_bytes{fstype=~\"ext4|xfs\"}) * 100)"
    )
    if disk is None:
        return "Disk used (root volume): unavailable"
    return (
        f"Disk used (root volume): {disk:.1f}%\n"
        f"Disk free (root volume): {100 - disk:.1f}%"
    )

def check_alerts() -> str:
    firing = [a for a in prom_alerts() if a.get("state") == "firing"]
    if not firing:
        return "Alerts: none firing."
    names = ", ".join(a["labels"].get("alertname", "unknown") for a in firing)
    return f"Alerts firing: {names}"


RUNNERS = {
    "status": check_status,
    "resources": check_resources,
    "disk": check_disk,
    "alerts": check_alerts,
}
CHECKS = tuple(RUNNERS)


def pick_checks(text: str) -> list[str]:
    """Choose which checks to run for a chat message (rule-based)."""
    cleaned = text.strip().lower()
    if cleaned in ("/status", "/health"):
        return list(CHECKS)
    if not SCOPE.search(cleaned):
        return []
    words = set(re.findall(r"[a-z]+", cleaned))
    if words & {"health", "healthy"}:
        return list(CHECKS)
    return [name for name, keys in KEYWORDS.items() if words & keys]


def run_checks(names: list[str]) -> str:
    parts = []
    for name in names:
        try:
            parts.append(RUNNERS[name]())
        except (OSError, ValueError, KeyError, IndexError, RuntimeError) as error:
            parts.append(f"{name}: could not be read ({type(error).__name__}).")
    return "\n".join(parts)
