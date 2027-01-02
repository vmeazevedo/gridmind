"""Start both GridMind services in one terminal for local development."""

import json
import os
import subprocess
import sys
import time
from contextlib import ExitStack
from urllib.request import urlopen


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def wait_for_service(process, url, service):
    for _ in range(60):
        if process.poll() is not None:
            raise SystemExit(f"{service} terminou antes de iniciar. Confira as mensagens acima.")
        try:
            with urlopen(f"{url}/health", timeout=2) as response:
                result = json.load(response)
            if result.get("service") == service and result.get("status") == "ok":
                return
        except (OSError, ValueError):
            pass
        time.sleep(0.5)
    raise SystemExit(f"Falha ao iniciar {service} em {url}")


def main():
    api_port = int(os.getenv("GRIDMIND_API_PORT", "8000"))
    dashboard_port = int(os.getenv("GRIDMIND_DASHBOARD_PORT", "8501"))
    if api_port == dashboard_port or not all(1 <= port <= 65535 for port in (api_port, dashboard_port)):
        raise SystemExit("Informe portas diferentes entre 1 e 65535.")
    api_url = f"http://127.0.0.1:{api_port}"
    dashboard_url = f"http://127.0.0.1:{dashboard_port}"
    with ExitStack() as stack:
        api = subprocess.Popen([
            sys.executable, "-m", "uvicorn", "gridmind.api.app:app",
            "--host", "127.0.0.1", "--port", str(api_port),
        ])
        stack.callback(stop, api)
        wait_for_service(api, api_url, "gridmind-api")
        dashboard = subprocess.Popen(
            [sys.executable, "-m", "gridmind.dashboard.app"],
            env={**os.environ, "GRIDMIND_API_URL": api_url, "GRIDMIND_DASHBOARD_HOST": "127.0.0.1"},
        )
        stack.callback(stop, dashboard)
        wait_for_service(dashboard, dashboard_url, "gridmind-dashboard")
        print(f"Dashboard: {dashboard_url} | API: {api_url}/docs | Ctrl+C para encerrar", flush=True)
        while api.poll() is None and dashboard.poll() is None:
            time.sleep(1)
        raise SystemExit("Um dos serviços foi encerrado.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
