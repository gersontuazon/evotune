"""Credential checks for persistent configuration and redaction of provider output."""
import os
import re
from ipaddress import ip_address
from urllib.parse import urlsplit

_CREDENTIAL = re.compile(
    r"(?:^|_)(?:api_?keys?|access_?tokens?|auth_?tokens?|bearer_?tokens?|tokens?|"
    r"authorization|credentials?|passwords?|secrets?)(?:$|_)", re.I,
)


def credential_key(key):
    key = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", key).replace("-", "_")
    # Resource and inference settings legitimately refer to tokens.
    return key.lower() not in {"max_tokens", "max_output_tokens", "max_total_tokens",
                               "token_efficiency", "token_source"} and bool(_CREDENTIAL.search(key))


def contains_credentials(value):
    if isinstance(value, dict):
        return any(credential_key(key) or contains_credentials(item) for key, item in value.items())
    if isinstance(value, list):
        return any(contains_credentials(item) for item in value)
    if isinstance(value, str) and value.startswith(("http://", "https://")):
        try:
            url = urlsplit(value)
            return url.username is not None or url.password is not None or bool(url.query or url.fragment)
        except ValueError:
            return True
    return False


def redact(value):
    secrets = {os.environ[k] for k in os.environ if credential_key(k) and os.environ[k]}
    secrets = sorted(secrets, key=len, reverse=True)

    def clean(item):
        if isinstance(item, str):
            for secret in secrets:
                if item == secret:
                    return "[redacted]"
                if len(secret) >= 8:
                    item = item.replace(secret, "[redacted]")
        elif isinstance(item, dict):
            return {key: clean(val) for key, val in item.items()}
        elif isinstance(item, (list, tuple)):
            return [clean(val) for val in item]
        return item

    return clean(value)


def local_host(host):
    if host == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


def provider_endpoint(value):
    if not isinstance(value, str):
        raise ValueError("Invalid provider endpoint")
    url = urlsplit(value if "://" in value else f"http://{value}")
    if (url.scheme not in {"http", "https"} or not url.hostname or url.username is not None
            or url.password is not None or url.query or url.fragment):
        raise ValueError("Invalid provider endpoint")
    _ = url.port  # Reject malformed ports.
    return url.hostname


def check_provider_access(config, provider):
    if provider.is_paid and not config.budget.max_cost_usd:
        raise ValueError("Paid providers require max_cost_usd > 0")
    endpoints = [config.provider_options.get(key) for key in ("base_url", "api_base", "host")]
    endpoints.append(getattr(provider, "base_url", None))
    remote_endpoint = any(not local_host(provider_endpoint(url)) for url in endpoints if url is not None)
    if (provider.is_paid or not provider.capabilities().local or remote_endpoint) and not config.allow_remote:
        raise ValueError("Remote providers and endpoints require allow_remote=true")
