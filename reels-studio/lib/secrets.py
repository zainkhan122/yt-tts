"""Credentials live in GitHub Actions secrets or chmod-600 files OUTSIDE the repo.
Never print them or commit them. GH_TOKEN / BUFFER_API_KEY override local files.
"""
import os
import json
import re
from pathlib import Path

PATHS = [Path("/var/tmp/gh/token"), Path.home() / ".config/reels-studio/gh_token"]
BUFFER_PATH = Path.home() / ".config/reels-studio/buffer_token"
YOUTUBE_PATH = Path.home() / ".config/reels-studio/youtube_oauth.json"
YOUTUBE_KEY_PATH = Path.home() / ".config/reels-studio/youtube_state_key"
OPENROUTER_PATH = Path.home() / ".config/reels-studio/openrouter_token"
OPENRSS_PATH = Path.home() / ".config/reels-studio/openrss_token"
_RUNTIME = set()
VAULT_PERMISSION_REPAIRS = []


def secure_vault():
    # Workspace restoration may normalize modes. Reassert restrictions before
    # reading any private file, even when a particular call uses an env override.
    vault = Path.home() / ".config/reels-studio"
    if vault.is_symlink():
        raise RuntimeError("Private credential vault must not be a symlink")
    if vault.exists():
        if (vault.stat().st_mode & 0o777) != 0o700:
            vault.chmod(0o700)
            VAULT_PERMISSION_REPAIRS.append("vault-directory")
        for path in vault.iterdir():
            if path.is_symlink():
                raise RuntimeError("Symlink found in private credential vault; refusing secret access")
            if path.is_file() and (path.stat().st_mode & 0o777) != 0o600:
                path.chmod(0o600)
                VAULT_PERMISSION_REPAIRS.append(path.name)


secure_vault()
PATTERN = re.compile(r"github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|sk-or-v1-[A-Za-z0-9_-]{20,}|GOCSPX-[A-Za-z0-9_-]{15,}")


def gh_token():
    t = os.environ.get("GH_TOKEN", "").strip()
    if t:
        return t
    for p in PATHS:
        if p.exists():
            if p.is_symlink():
                raise RuntimeError("Credential path must not be a symlink")
            p.chmod(0o600)
            if p.read_text().strip():
                return p.read_text().strip()
    return None


def buffer_token():
    """The Buffer API key.

    Two environment names are accepted because both are in use in this
    workspace: `BUFFER_API_KEY` (the documented name, and the repo secret in
    Actions) and `BUFFER_API_KEY_HL` (the local operator's key). Accepting only
    the documented name made a healthy local setup look like a 401 mid-publish,
    which cost a failed create and a re-plan.
    """
    for name in ("BUFFER_API_KEY", "BUFFER_API_KEY_HL"):
        token = os.environ.get(name, "").strip()
        if token:
            return token
    if BUFFER_PATH.exists():
        return BUFFER_PATH.read_text().strip() or None
    return None


def missing(names):
    """Which of the named credentials are unavailable, by NAME only.

    Values are never returned or printed. Used by the publish preflight so a
    missing key is reported before a platform is touched, not after.
    """
    providers = {
        "GH_TOKEN": gh_token,
        "BUFFER_API_KEY": buffer_token,
        "YOUTUBE_OAUTH_JSON": youtube_credentials,
        "YOUTUBE_STATE_KEY": youtube_state_key,
    }
    out = []
    for name in names:
        getter = providers.get(name)
        if getter is None:
            out.append(name)
            continue
        try:
            if not getter():
                out.append(name)
        except Exception:
            out.append(name)
    return out


def openrouter_token():
    value = os.environ.get("OPENROUTER_API_KEY", "").strip()
    return value or (OPENROUTER_PATH.read_text().strip() if OPENROUTER_PATH.exists() else None)


def openrss_token():
    """Open RSS feed token (repo secret OPENRSS in Actions; vault file locally). Never logged."""
    value = os.environ.get("OPENRSS", "").strip()
    return value or (OPENRSS_PATH.read_text().strip() if OPENRSS_PATH.exists() else None)


def youtube_credentials():
    raw = os.environ.get("YOUTUBE_OAUTH_JSON", "").strip()
    if not raw and YOUTUBE_PATH.exists():
        raw = YOUTUBE_PATH.read_text()
    value = json.loads(raw) if raw else None
    if value is not None and not isinstance(value, dict):
        raise ValueError("YouTube OAuth configuration must be a JSON object")
    return value


def youtube_state_key():
    value = os.environ.get("YOUTUBE_STATE_KEY", "").strip()
    return value or (YOUTUBE_KEY_PATH.read_text().strip() if YOUTUBE_KEY_PATH.exists() else None)


def register_sensitive(value):
    if value:
        _RUNTIME.add(str(value))


def _known_values():
    values = [gh_token(), buffer_token(), youtube_state_key(), openrouter_token(), openrss_token(), *_RUNTIME]
    try:
        creds = youtube_credentials() or {}
        values += [creds.get(k) for k in ("client_secret", "refresh_token", "access_token")]
    except (ValueError, OSError):
        pass
    for path in [*PATHS, BUFFER_PATH, OPENROUTER_PATH, OPENRSS_PATH]:
        if path.exists():
            values.append(path.read_text().strip())
    return [v for v in set(values) if v and len(v) >= 12]


def contains_secret(text):
    text = text or ""
    return bool(PATTERN.search(text)) or any(v in text for v in _known_values())


def redact(text):
    result = PATTERN.sub("[REDACTED]", str(text))
    result = re.sub(r"([?&]upload_id=)[^&\s]+", r"\1[REDACTED]", result)
    for value in _known_values():
        result = result.replace(value, "[REDACTED]")
    return result
