import re
import logging

logger = logging.getLogger(__name__)

# Format nginx combined suivi de $request_time, par exemple :
# 203.0.113.7 - - [20/Nov/2026:02:07:13 +0100] "GET /api/orders?id=4 HTTP/1.1" 502 157 "-" "curl/8.5" 0.342
LOG_RE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ '
    r'\[(?P<date>[^\]]+)\] '
    r'"(?P<method>[A-Z]+) (?P<url>\S+) [^"]*" '
    r'(?P<status>\d{3}) (?P<size>\d+|-) '
    r'"[^"]*" "[^"]*" '
    r'(?P<latency>\d+(?:\.\d+)?)$'
)


def new_stats():
    return {"valid": 0, "invalid": 0, "excluded": 0, "invalid_samples": []}


def read_logs(chemin, exclude_paths, stats):
    # Générateur : renvoie les requêtes une par une, sans charger tout le fichier en mémoire.
    # Les compteurs de lignes sont mis à jour dans stats au fil de la lecture.
    with open(chemin, "r", encoding="utf-8", errors="replace") as file:
        for line_number, line in enumerate(file, start=1):
            line = line.rstrip("\n")

            m = LOG_RE.match(line)
            if m is None:
                logger.debug("ligne %d invalide : %r", line_number, line)
                stats["invalid"] += 1
                if len(stats["invalid_samples"]) < 5:
                    stats["invalid_samples"].append(line)
                continue

            # Sans la query string, /api/orders?id=4 et /api/orders?id=5 comptent comme la même route.
            path = m["url"].split("?")[0]
            if path in exclude_paths:
                stats["excluded"] += 1
                continue

            stats["valid"] += 1
            yield {
                "ip": m["ip"],
                "minute": m["date"][:17],  # "20/Nov/2026:02:07" : on coupe les secondes et le fuseau
                "path": path,
                "status": int(m["status"]),
                "latency": float(m["latency"]),
            }
