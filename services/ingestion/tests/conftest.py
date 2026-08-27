import os

# ---------------------------------------------------------------------------
# Test environment variables — must be set BEFORE any app.* import so that
# pydantic-settings can validate Settings() at module level in app.config.
# ---------------------------------------------------------------------------
os.environ.setdefault("RABBITMQ_USER", "test")
os.environ.setdefault("RABBITMQ_PASSWORD", "test")
