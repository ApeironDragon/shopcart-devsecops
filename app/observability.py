import datetime, json, logging, re, secrets, sys, time, uuid
from flask import g, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest

logger = logging.getLogger("shopcart")
SENSITIVE = ("password", "token", "authorization", "secret")
ATTACK_RE = re.compile(r"('|--|\bunion\b|\bselect\b|<script|onerror=|\.\./)", re.I)

REQUESTS = Counter("shopcart_http_requests_total", "HTTP requests", ["method", "endpoint", "status"])
EVENTS = Counter("shopcart_security_events_total", "Security events", ["event"])


def log(level, event, **fields):
    user = g.get("user") or {}
    entry = {
        "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "level": level, "event": event, "request_id": g.get("request_id"),
        "src_ip": request.remote_addr, "user": user.get("username"),
        "method": request.method, "path": request.path,
    }
    for key, value in fields.items():
        entry[key] = "[REDACTED]" if any(s in key.lower() for s in SENSITIVE) else value
    logger.info(json.dumps(entry, default=str))


def security_event(event, **fields):
    EVENTS.labels(event).inc()
    log("WARNING", event, **fields)


def init_observability(app):
    logger.handlers = [logging.StreamHandler(sys.stdout)]
    logger.setLevel(logging.INFO)
    logger.propagate = False

    @app.before_request
    def start():
        g.request_id = uuid.uuid4().hex
        g.csp_nonce = secrets.token_urlsafe(16)
        g.start = time.perf_counter()
        for name, value in request.args.items():
            if ATTACK_RE.search(value):
                security_event("suspicious_input", param=name, sample=value[:80])

    @app.after_request
    def end(resp):
        endpoint = request.url_rule.rule if request.url_rule else "unmatched"
        REQUESTS.labels(request.method, endpoint, resp.status_code).inc()
        log("INFO", "http_request", status=resp.status_code,
            duration_ms=round((time.perf_counter() - g.start) * 1000, 1))
        resp.headers["X-Request-ID"] = g.request_id
        resp.headers["Content-Security-Policy"] = (
            f"default-src 'self'; script-src 'self' 'nonce-{g.csp_nonce}'; "
            "frame-ancestors 'none'")
        resp.headers["X-Content-Type-Options"] = "nosniff"
        return resp

    @app.get("/metrics")
    def metrics():
        return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}
