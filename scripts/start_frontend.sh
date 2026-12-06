#!/usr/bin/env bash

set -euo pipefail

export PORT="${PORT:-10000}"
export COOKIE_SECURE=true
export PYTHONUNBUFFERED=1

: "${BACKEND_URL:?BACKEND_URL is required}"
: "${PUBLIC_APP_URL:?PUBLIC_APP_URL is required}"
: "${PUBLIC_LOGIN_URL:?PUBLIC_LOGIN_URL is required}"
: "${JWT_SECRET_KEY:?JWT_SECRET_KEY is required}"

if [[ "$PUBLIC_APP_URL" != https://* ]]; then
    echo "Public application URL must use HTTPS."
    exit 1
fi

PIDS=()

cleanup() {
    trap - EXIT TERM INT

    echo "Stopping FraudShield frontend services..."

    for pid in "${PIDS[@]}"; do
        kill "$pid" 2>/dev/null || true
    done

    wait || true
}

trap cleanup EXIT
trap 'exit 143' TERM
trap 'exit 130' INT

echo "Starting FraudShield Session Gateway..."

python -m uvicorn frontend.session_gateway:app \
    --host 127.0.0.1 \
    --port 8001 \
    --workers 1 &

PIDS+=("$!")

echo "Starting FraudShield Streamlit Dashboard..."

python -m streamlit run frontend/app.py \
    --server.address 127.0.0.1 \
    --server.port 8501 \
    --server.headless true \
    --browser.gatherUsageStats false &

PIDS+=("$!")

echo "Waiting for frontend services to become ready..."

python - <<'READINESS'
import time
import urllib.request

services = {
    "Session Gateway": "http://127.0.0.1:8001/session/login",
    "Streamlit": "http://127.0.0.1:8501/_stcore/health",
}

deadline = time.monotonic() + 180
pending = dict(services)

while pending and time.monotonic() < deadline:
    for name, url in list(pending.items()):
        try:
            with urllib.request.urlopen(url, timeout=3) as response:
                if response.status == 200:
                    print(f"{name}: READY", flush=True)
                    pending.pop(name)
        except Exception:
            pass

    if pending:
        time.sleep(2)

if pending:
    raise SystemExit(
        "Startup readiness timeout: " + ", ".join(pending)
    )

print("All frontend services are ready.", flush=True)
READINESS

echo "Starting Caddy Reverse Proxy..."

caddy run \
    --config deployment/Caddyfile.cloud \
    --adapter caddyfile &

PIDS+=("$!")

echo "FraudShield frontend services launched."

wait -n "${PIDS[@]}"

echo "A frontend service stopped unexpectedly."
exit 1
