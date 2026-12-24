"""Run against a fresh local test server, then capture README screenshots.

Install the optional runner with: pip install playwright
Run from the repository root: python scripts/test_console_browser.py
Uses the installed Google Chrome, the built console, and a temporary SQLite DB.
"""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def run():
    with tempfile.TemporaryDirectory(prefix="docsentinel-browser-") as temporary:
        test_root = Path(temporary)
        workspace = test_root / "workspace"
        workspace.mkdir()
        (workspace / "README.md").write_text("# Browser test fixture\n")
        (workspace / "test-results.xml").write_text(
            '<testsuite tests="1" failures="0"><testcase name="fixture"/></testsuite>'
        )
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        env = {
            **os.environ,
            "DATABASE_URL": f"sqlite:///{test_root}/browser.db",
            "AUTH_ENABLED": "true", "ENV": "development",
            "INITIAL_ADMIN_EMAIL": "browser@example.com",
            "INITIAL_ADMIN_PASSWORD": "browser-test-password",
            "AI_SSDLC_WORKSPACE_ROOTS": str(workspace),
            "AI_SSDLC_EXECUTOR_PREFERENCE": "browser-test",
            "AI_SSDLC_EXECUTION_ENABLED": "true",
            "KB_AUTO_SYNC_INTERVAL_SECONDS": "0",
        }
        with (test_root / "server.log").open("w+") as log:
            server = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "tests.browser_server:app",
                 "--host", "127.0.0.1", "--port", str(port)],
                cwd=ROOT, env=env, stdout=log, stderr=log,
            )
            try:
                for _ in range(120):
                    try:
                        with urlopen(base + "/health", timeout=1) as response:
                            if response.status == 200:
                                break
                    except OSError as exc:
                        if server.poll() is not None:
                            log.seek(0)
                            raise RuntimeError(log.read()) from exc
                        time.sleep(0.25)
                else:
                    raise RuntimeError("Browser server did not start")
                exercise(base)
            finally:
                server.terminate()
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()


def exercise(base):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1100})
        page.set_default_timeout(15000)
        errors = []
        failures = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda response:
                failures.append(f"{response.status} {response.url}")
                if response.status >= 400 else None)
        page.goto(base + "/console/login")
        page.get_by_label("Email or username").fill("browser@example.com")
        page.get_by_label("Password", exact=True).fill("browser-test-password")
        page.get_by_role("button", name="Sign in", exact=True).click()
        page.wait_for_url("**/console/governance")
        page.goto(base + "/console/ai-ssdlc")
        expect(page.get_by_text("browser-test-history", exact=False)).to_have_count(20)
        page.get_by_role("button", name="Next", exact=True).click()
        expect(page.get_by_text("Page 2", exact=True)).to_be_visible()
        expect(page.get_by_text("browser-test-history", exact=False)).to_have_count(1)
        expect(page.get_by_role("button", name="Next", exact=True)).to_be_disabled()
        page.get_by_role("button", name="Previous", exact=True).click()
        expect(page.get_by_text("Page 1", exact=True)).to_be_visible()
        page.get_by_role("button", name="Start read-only workflow").click()
        expect(page.get_by_role("button", name="Approve release")).to_be_visible()
        images = ROOT / "docs/images"
        page.screenshot(path=str(images / "ai-ssdlc-review.png"), full_page=True)
        page.get_by_role("button", name="Approve release").click()
        expect(page.get_by_role("button", name="Approve release")).to_have_count(0)
        page.reload()
        page.get_by_role("button", name="assurance-loop ·").first.click()
        expect(page.get_by_text("Deterministic release gate")).to_be_visible()
        expect(page.get_by_role("button", name="Approve release")).to_have_count(0)
        # Capture a compact history page with the test executor clearly identified.
        page.get_by_role("button", name="Next", exact=True).click()
        page.get_by_role("button", name="Previous", exact=True).click()
        expect(page.get_by_text("Page 1", exact=True)).to_be_visible()
        page.screenshot(
            path=str(images / "react-console-dashboard.png"), full_page=True
        )
        page.get_by_role("button", name="Start read-only workflow").click()
        expect(page.get_by_role("button", name="Approve release")).to_be_visible()
        page.get_by_role("button", name="Reject", exact=True).click()
        expect(page.get_by_role("button", name="Reject", exact=True)).to_have_count(0)
        expect(page.get_by_text("rejected", exact=True)).to_have_count(2)
        page.get_by_role("button", name="Start read-only workflow").click()
        page.get_by_role("button", name="Cancel workflow", exact=True).click()
        expect(page.get_by_text("cancelled", exact=True)).to_have_count(2)
        page.set_viewport_size({"width": 390, "height": 844})
        expect(page.get_by_role(
            "button", name="Start read-only workflow"
        )).to_be_visible()
        assert page.evaluate(
            "document.documentElement.scrollWidth <= window.innerWidth"
        ), "Mobile layout overflows horizontally"
        assert not errors, errors
        assert not failures, failures
        print(json.dumps({
            "passed": ["login", "history pagination", "create workflow",
                       "review detail", "approve", "persist after reload",
                       "reject", "cancel", "mobile layout",
                       "no browser errors or failed responses"],
            "screenshots": ["react-console-dashboard.png", "ai-ssdlc-review.png"],
            "executor": "deterministic fixture",
        }, indent=2))
        browser.close()


if __name__ == "__main__":
    run()
