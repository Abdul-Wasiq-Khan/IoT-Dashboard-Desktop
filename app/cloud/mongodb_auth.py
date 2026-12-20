"""Secure MongoDB credential helpers using the OS keyring."""

from typing import Any

import keyring


SERVICE_NAME = "IoT-Dashboard-Builder"


def save_uri(database_label: str, uri: str) -> None:
    keyring.set_password(SERVICE_NAME, f"{database_label}:uri", uri)


def load_uri(database_label: str) -> str | None:
    return keyring.get_password(SERVICE_NAME, f"{database_label}:uri")


def delete_uri(database_label: str) -> None:
    try:
        keyring.delete_password(SERVICE_NAME, f"{database_label}:uri")
    except keyring.errors.PasswordDeleteError:
        return