"""Security headers, safe request logging, and login rate-limiting middleware."""

import logging
import threading
import time
from collections import defaultdict, deque

from flask import Flask, g, jsonify, make_response, request

logger = logging.getLogger("lsp.security")


class LoginRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter for login attempts."""

    def __init__(self, max_attempts: int = 5, window_seconds: int = 300) -> None:
        self.max_attempts = max(1, max_attempts)
        self.window_seconds = max(1, window_seconds)
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float) -> deque[float]:
        bucket = self._attempts[key]
        cutoff = now - self.window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        return bucket

    def is_limited(self, key: str) -> tuple[bool, int]:
        """Check whether the given client key has exceeded the login attempt limit."""
        now = time.monotonic()
        with self._lock:
            bucket = self._prune(key, now)
            if len(bucket) >= self.max_attempts:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
                return True, retry_after
            return False, 0

    def record_failure(self, key: str) -> None:
        """Record a failed login attempt for the given client key."""
        now = time.monotonic()
        with self._lock:
            bucket = self._prune(key, now)
            bucket.append(now)

    def reset(self, key: str | None = None) -> None:
        """Clear recorded attempts for a single key or all keys."""
        with self._lock:
            if key is None:
                self._attempts.clear()
            else:
                self._attempts.pop(key, None)


def get_client_rate_limit_key() -> str:
    """Derive a rate-limit key from client IP without trusting spoofable headers blindly."""
    remote_addr = request.remote_addr or "unknown"
    return f"login:{remote_addr}"


def register_security_middleware(app: Flask) -> None:
    """Register security headers, request timing logs, and login rate limiting."""

    rate_limiter = LoginRateLimiter(
        max_attempts=app.config.get("LOGIN_RATE_LIMIT_MAX_ATTEMPTS", 5),
        window_seconds=app.config.get("LOGIN_RATE_LIMIT_WINDOW_SECONDS", 300),
    )
    app.extensions["login_rate_limiter"] = rate_limiter

    @app.before_request
    def security_before_request():
        g.request_start_time = time.monotonic()

        if request.path == "/api/auth/login" and request.method == "POST":
            key = get_client_rate_limit_key()
            limited, retry_after = rate_limiter.is_limited(key)
            if limited:
                logger.warning(
                    "Login rate limit exceeded for client=%s", request.remote_addr
                )
                response = make_response(
                    jsonify(
                        {
                            "success": False,
                            "message": (
                                f"Too many failed login attempts. Please retry in {retry_after} seconds."
                            ),
                            "error": {
                                "code": "RATE_LIMIT_EXCEEDED",
                                "details": {"retry_after_seconds": retry_after},
                            },
                        }
                    ),
                    429,
                )
                response.headers["Retry-After"] = str(retry_after)
                return response
        return None

    @app.after_request
    def apply_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"

        if request.path.startswith("/api/auth/"):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"

        if request.is_secure:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )

        # Safe access log: never log request bodies, passwords, tokens, or PAN numbers.
        start = getattr(g, "request_start_time", None)
        duration_ms = round((time.monotonic() - start) * 1000, 2) if start else 0.0
        logger.info(
            "%s %s -> %s (%.2fms)",
            request.method,
            request.path,
            response.status_code,
            duration_ms,
        )
        return response
