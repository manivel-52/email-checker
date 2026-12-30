import os
import smtplib
import socket
import time
import uuid

import dns.resolver

_LAST_CHECK = {}


def _is_enabled():
    return os.environ.get("SMTP_CHECK_ENABLED", "false").lower() in ("true", "1", "yes")


def _rate_limit(domain):
    delay = float(os.environ.get("SMTP_DOMAIN_DELAY", "1.0"))
    if delay <= 0:
        return
    now = time.monotonic()
    last = _LAST_CHECK.get(domain)
    if last is not None:
        wait = delay - (now - last)
        if wait > 0:
            time.sleep(wait)
    _LAST_CHECK[domain] = time.monotonic()


def clear_rate_limit():
    _LAST_CHECK.clear()


def _get_mx_host(domain):
    records = sorted(dns.resolver.resolve(domain, "MX"), key=lambda r: r.preference)
    return str(records[0].exchange).rstrip(".")


def check(email):
    if not _is_enabled():
        return None

    domain = email.split("@")[1].lower()
    _rate_limit(domain)

    timeout = float(os.environ.get("SMTP_TIMEOUT", "10"))
    from_email = os.environ.get("SMTP_FROM_EMAIL", "verify@example.com")

    try:
        mx_host = _get_mx_host(domain)
        server = smtplib.SMTP(mx_host, 25, timeout=timeout)
        try:
            server.ehlo()
            server.mail(from_email)
            code, _ = server.rcpt(email)

            if code in (550, 551, 553):
                return ("invalid", "Mailbox does not exist")

            if code in (250, 251):
                probe = f"check-{uuid.uuid4().hex[:12]}@{domain}"
                probe_code, _ = server.rcpt(probe)
                if probe_code in (250, 251):
                    return ("risky", "Catch-all domain")
                return None

            return ("risky", "SMTP check blocked or deferred")
        finally:
            try:
                server.quit()
            except Exception:
                pass
    except (TimeoutError, socket.timeout):
        return ("risky", "SMTP timeout")
    except Exception:
        return ("risky", "Could not verify mailbox")
