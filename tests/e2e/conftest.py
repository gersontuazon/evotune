"""Run the real API and production dashboard against isolated local state."""

import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest
from playwright.sync_api import Error, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
DASHBOARD = ROOT / "dashboard"


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def server(command, *, cwd, env, url, log):
    with log.open("w+") as output:
        process = subprocess.Popen(
            command, cwd=cwd, env=env, stdout=output, stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            with httpx.Client(trust_env=False, timeout=1) as client:
                deadline = time.monotonic() + 45
                while process.poll() is None and time.monotonic() < deadline:
                    try:
                        if client.get(url).is_success:
                            break
                    except httpx.TransportError:
                        pass
                    time.sleep(0.1)
                else:
                    output.seek(0)
                    pytest.fail(f"Server failed to become ready at {url}:\n{output.read()}")
            yield process
        finally:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()


@pytest.fixture(scope="session")
def dashboard_port():
    return free_port()


@pytest.fixture(scope="session")
def api_server_factory(tmp_path_factory, dashboard_port):
    def create_server():
        directory = tmp_path_factory.mktemp("api")
        port = free_port()
        base_url = f"http://127.0.0.1:{port}"
        # Override endpoint discovery so catalog probes stay on loopback, even with
        # developer provider settings in the parent environment.
        env = {key: value for key, value in os.environ.items() if not key.startswith("EVOTUNE_")}
        env.update(
            EVOTUNE_HOST="127.0.0.1",
            EVOTUNE_PORT=str(port),
            EVOTUNE_DB_URL=f"sqlite:///{directory / 'evotune.db'}",
            EVOTUNE_CORS_ORIGINS=f"http://127.0.0.1:{dashboard_port}",
            OLLAMA_HOST="http://127.0.0.1:1",
            LLAMACPP_HOST="http://127.0.0.1:1",
            OPENAI_COMPAT_BASE_URL="http://127.0.0.1:1",
            NO_PROXY="127.0.0.1,localhost",
        )

        @contextmanager
        def launch():
            with server(
                [sys.executable, "-m", "evotune.api"], cwd=ROOT, env=env,
                url=f"{base_url}/health", log=directory / "api.log",
            ) as process:
                yield process

        return base_url, launch

    return create_server


@pytest.fixture(scope="session")
def api_url(api_server_factory):
    base_url, launch = api_server_factory()
    with launch():
        yield base_url


@pytest.fixture
def api(api_url):
    with httpx.Client(base_url=api_url, trust_env=False) as client:
        yield client


@pytest.fixture(scope="session")
def chromium_ready():
    with sync_playwright() as playwright:
        if not Path(playwright.chromium.executable_path).is_file():
            pytest.skip("Playwright Chromium is missing. Install it with python -m playwright install chromium.")
        try:
            browser = playwright.chromium.launch()
        except Error as exc:
            if "Executable doesn't exist" in str(exc) or "Host system is missing" in str(exc):
                pytest.skip(f"Playwright Chromium cannot launch: {exc}")
            raise
        browser.close()


@pytest.fixture(scope="session")
def dashboard_url(chromium_ready, api_url, dashboard_port, tmp_path_factory):
    if not shutil.which("node") or not shutil.which("npm"):
        pytest.skip("Node.js and npm are required to build and start the dashboard.")

    env = os.environ | {
        "NEXT_PUBLIC_EVOTUNE_API": api_url,
        "NEXT_TELEMETRY_DISABLED": "1",
    }
    if not (DASHBOARD / "node_modules/.bin/next").exists():
        subprocess.run(
            ["npm", "ci", "--offline", "--no-audit", "--no-fund"],
            cwd=DASHBOARD, env=env, check=True, timeout=180,
        )

    # NEXT_PUBLIC settings are inlined during build. Keep this URL-specific
    # build separate from any developer build or running dev server.
    build = tmp_path_factory.mktemp("dashboard")
    shutil.copytree(
        DASHBOARD, build, dirs_exist_ok=True,
        ignore=shutil.ignore_patterns(".next", "node_modules", ".env*", "*.tsbuildinfo"),
    )
    (build / "node_modules").symlink_to(DASHBOARD / "node_modules", target_is_directory=True)
    subprocess.run(["npm", "run", "build"], cwd=build, env=env, check=True, timeout=180)

    base_url = f"http://127.0.0.1:{dashboard_port}"
    with server(
        ["npm", "run", "start", "--", "--hostname", "127.0.0.1", "--port", str(dashboard_port)],
        cwd=build, env=env, url=base_url, log=build / "dashboard.log",
    ):
        yield base_url


@pytest.fixture
def app_page(dashboard_url, page):
    # All app and API traffic must stay local.
    def route_request(route):
        if route.request.url.startswith(("http://127.0.0.1:", "blob:")):
            route.continue_()
        else:
            route.abort()

    page.route("**/*", route_request)
    page.goto(dashboard_url)
    return page
