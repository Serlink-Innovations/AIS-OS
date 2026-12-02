"""Start SIAIOS.  python run.py

Uses HTTPS automatically when certs/siaios.crt exists (needed for the mic on
any address other than localhost). Create one with scripts/make_cert.py.
"""
import logging
import sys

import uvicorn

from app.config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

# Always require a token: even on 127.0.0.1, Tailscale Serve or a tunnel can proxy
# outside traffic in, and SIAIOS can read the pipeline and run scripts.
if len(settings.token) < 16:
    sys.exit("Set SIAIOS_TOKEN in siaios/.env (16+ chars). Generate one with:\n"
             '  python -c "import secrets;print(secrets.token_urlsafe(24))"')

tls = settings.cert_file.exists() and settings.key_file.exists()
scheme = "https" if tls else "http"
print(f"\n  SIAIOS online at {scheme}://{settings.host}:{settings.port}\n")

uvicorn.run(
    "app.main:app",
    host=settings.host,
    port=settings.port,
    ssl_certfile=str(settings.cert_file) if tls else None,
    ssl_keyfile=str(settings.key_file) if tls else None,
    ws_max_size=4 * 1024 * 1024,
    log_level="info",
    access_log=False,  # the HUD passes ?token=... in URLs; access logs would record it
)
