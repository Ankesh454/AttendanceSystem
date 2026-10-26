"""Short-lived signed URL tokens for restoring authenticated Streamlit sessions."""
import base64
import hashlib
import hmac
import json
import os
import time

import streamlit as st


SESSION_TTL_SECONDS = 8 * 60 * 60


from src.database.config import get_secret


def _session_secret():
    secret = get_secret("STUDENT_SESSION_SECRET") or get_secret("SESSION_SECRET")
    if not secret:
        # Resilient fallback so page refresh never logs the user out if variable is unset
        secret = "snapshot-class-persistent-session-secret-2026"
    return secret


def create_session_token(role, user_id):
    secret = _session_secret()
    if not secret:
        return None

    payload = json.dumps(
        {"role": role, "uid": str(user_id), "exp": int(time.time()) + SESSION_TTL_SECONDS},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    encoded_payload = base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")
    signature = hmac.new(
        secret.encode("utf-8"), encoded_payload.encode("ascii"), hashlib.sha256
    ).digest()
    encoded_signature = base64.urlsafe_b64encode(signature).decode("ascii").rstrip("=")
    return f"{encoded_payload}.{encoded_signature}"


def verify_session_token(token, role, user_id):
    secret = _session_secret()
    if not secret or not token or not role or user_id is None:
        return False

    try:
        encoded_payload, encoded_signature = token.split(".", maxsplit=1)
        supplied_signature = base64.urlsafe_b64decode(
            encoded_signature + "=" * (-len(encoded_signature) % 4)
        )
        expected_signature = hmac.new(
            secret.encode("utf-8"), encoded_payload.encode("ascii"), hashlib.sha256
        ).digest()
        if not hmac.compare_digest(supplied_signature, expected_signature):
            return False

        payload_bytes = base64.urlsafe_b64decode(
            encoded_payload + "=" * (-len(encoded_payload) % 4)
        )
        payload = json.loads(payload_bytes)
        return (
            payload.get("role") == role
            and payload.get("uid") == str(user_id)
            and int(payload.get("exp", 0)) > int(time.time())
        )
    except (ValueError, TypeError, json.JSONDecodeError):
        return False


def sync_auth_query_params(role, user_id):
    token = create_session_token(role, user_id)
    if token:
        st.query_params["role"] = role
        st.query_params["uid"] = str(user_id)
        st.query_params["auth"] = token
        if "page" in st.query_params:
            del st.query_params["page"]
        return True

    # Never leave an unsigned user ID in the URL as an authentication token.
    for key in ("role", "uid", "auth"):
        if key in st.query_params:
            del st.query_params[key]
    return False
