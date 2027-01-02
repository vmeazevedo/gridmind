"""Start both GridMind services in one terminal for local development."""

import json
import os
import socket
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


def healthy(url, service):
    try:
        with urlopen(f"{url}/health", timeout=2) as response:
            result = json.loads(response.read(4096))
        return isinstance(result, dict) and result.get("service") == service and result.get("status") == "ok"
    except (OSError, ValueError):
        return False


def port_available(port):
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
        return True


def wait_for_service(process, url, service):
    for _ in range(60):
        if process.poll() is not None:
            raise SystemExit(f"{service} terminou antes de iniciar. Confira as mensagens acima.")
        if healthy(url, service):
            return
        time.sleep(0.5)
    raise SystemExit(f"Falha ao iniciar {service} em {url}")


def main():
    api_port = int(os.getenv("GRIDMIND_API_PORT", "8000"))
    dashboard_port = int(os.getenv("GRIDMIND_DASHBOARD_PORT", "8501"))
    if api_port == dashboard_port or not all(1 <= port <= 65535 for port in (api_port, dashboard_port)):
        raise SystemExit("Informe portas diferentes entre 1 e 65535.")
    api_url = f"http://127.0.0.1:{api_port}"
    dashboard_url = f"http://127.0.0.1:{dashboard_port}"
    links = f"Dashboard: {dashboard_url} | API: {api_url}/docs"
    busy = [port for port in (api_port, dashboard_port) if not port_available(port)]
    if busy:
        if len(busy) == 2 and healthy(api_url, "gridmind-api") and healthy(dashboard_url, "gridmind-dashboard"):
            print(f"GridMind já está em execução.\n{links}")
            return
        ports = ", ".join(map(str, busy))
        raise SystemExit(
            f"Portas indisponíveis: {ports}. Confira 'docker compose ps'. "
            "Para rodar em paralelo, defina GRIDMIND_API_PORT e GRIDMIND_DASHBOARD_PORT no terminal."
        )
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
        print(f"{links} | Ctrl+C para encerrar", flush=True)
        while api.poll() is None and dashboard.poll() is None:
            time.sleep(1)
        raise SystemExit("Um dos serviços foi encerrado.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
