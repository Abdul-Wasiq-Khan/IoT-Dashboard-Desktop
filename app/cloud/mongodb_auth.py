"""Secure MongoDB credential helpers using the OS keyring."""

import keyring


SERVICE_NAME = "IoT-Dashboard-Builder"


def save_uri(database_label: str, uri: str) -> bool:
    """Persist a MongoDB URI in the OS keyring. Returns False if unavailable."""
    try:
        keyring.set_password(SERVICE_NAME, f"{database_label}:uri", uri)
        return True
    except Exception:
        return False


def load_uri(database_label: str) -> str | None:
    """Load a saved MongoDB URI from the OS keyring, or None if missing/unavailable."""
    try:
        return keyring.get_password(SERVICE_NAME, f"{database_label}:uri")
    except Exception:
        return None


def delete_uri(database_label: str) -> bool:
    """Delete a saved MongoDB URI from the OS keyring."""
    try:
        keyring.delete_password(SERVICE_NAME, f"{database_label}:uri")
        return True
    except Exception:
        return False
