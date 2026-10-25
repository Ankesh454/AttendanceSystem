
import os
import json
from pathlib import Path
import streamlit as st
from supabase import create_client
from streamlit.errors import StreamlitSecretNotFoundError


try:
    from dotenv import load_dotenv
except ModuleNotFoundError:
    def load_dotenv(override=False):
        """Small stdlib fallback so a wrong/missing env install won't break app import."""
        env_file = Path(__file__).resolve().parents[2] / ".env"
        if not env_file.is_file():
            return False
        loaded = False
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:].lstrip()
            key, separator, value = line.partition("=")
            key, value = key.strip(), value.strip()
            if not separator or not key:
                continue
            if value[:1] in {"'", '"'} and value[-1:] == value[:1]:
                if value.startswith('"'):
                    try:
                        value = json.loads(value)
                    except ValueError:
                        value = value[1:-1]
                else:
                    value = value[1:-1].replace("\\'", "'").replace("\\\\", "\\")
            elif " #" in value:
                value = value.split(" #", 1)[0].rstrip()
            if override or key not in os.environ:
                os.environ[key] = value
            loaded = True
        return loaded


# Load an ignored local .env for development without overriding deployment
# environment variables. Streamlit secrets remain a separate supported source.
load_dotenv(override=False)


def get_secret(key):
    # Streamlit keeps imported modules alive across reruns. Refresh absent
    # values so keys added to .env while the server is running become visible.
    # Existing process/deployment variables keep precedence (override=False).
    load_dotenv(override=False)
    # First, check process variables (including non-overridden local .env).
    value = os.getenv(key)

    if value:
        return value

    # If not found, check local Streamlit secrets
    try:
        return st.secrets[key]
    except (KeyError, StreamlitSecretNotFoundError):
        return None


SUPABASE_URL = get_secret("SUPABASE_URL")
SUPABASE_KEY = get_secret("SUPABASE_KEY")

class _LazySupabaseClient:
    """Defer credential validation until a database operation is requested.

    This lets the public landing page render when deployment secrets have not
    been configured yet, while keeping database failures explicit at use time.
    """

    def __init__(self):
        self._client = None

    def _get_client(self):
        url = get_secret("SUPABASE_URL")
        key = get_secret("SUPABASE_KEY")
        if not url or not key:
            raise RuntimeError(
                "Supabase is not configured. Set SUPABASE_URL and SUPABASE_KEY."
            )
        if self._client is None:
            self._client = create_client(url, key)
        return self._client

    def table(self, name):
        return self._get_client().table(name)


supabase = _LazySupabaseClient()
