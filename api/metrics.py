# api/metrics.py
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

# Counters (add more later if you want)
notif_requests = Counter("notif_requests_total", "Notify requests", ["channel"])
notif_published = Counter("notif_published_total", "Published to queue", ["channel"])

# Optional example histogram (not used yet)
notif_latency = Histogram("notif_latency_seconds", "End-to-end latency seconds")
