import hashlib, hmac, time


def sign(raw_body: bytes, timestamp: str, secret: str) -> str:
    return hmac.new(secret.encode(), timestamp.encode() + b"." + raw_body, hashlib.sha256).hexdigest()


def verify(raw_body: bytes, timestamp: str, signature: str, secret: str, tolerance=300, now=None) -> bool:
    try:
        age = abs((now or time.time()) - int(timestamp))
    except (TypeError, ValueError):
        return False
    if age > tolerance:            # replay protection
        return False
    return hmac.compare_digest(sign(raw_body, timestamp, secret), signature or "")
