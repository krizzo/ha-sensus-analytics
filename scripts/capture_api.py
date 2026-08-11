"""Capture Sensus Analytics portal login flow and data endpoints.

Run with:
    uv run python scripts/capture_api.py

The script opens a real Firefox window, logs in, then intercepts all network
requests to identify:
  - The exact login POST URL and form fields
  - Session cookies set by the portal
  - The XHR/fetch URL that returns meter JSON data
  - The shape of that JSON response
"""
from __future__ import annotations

import asyncio
import getpass
import io
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.async_api import async_playwright, Request, Response

SUBDOMAIN  = "spf"
BASE_URL   = f"https://my-{SUBDOMAIN}.sensus-analytics.com"
OUTPUT_FILE = Path(__file__).parent / "script_output.txt"

# Requests whose URLs contain any of these fragments will be printed.
JSON_HINTS = ("api", "usage", "meter", "account", "data", "consumption", "read", "device", "dashboard", "widget", "summary")


class _Tee(io.TextIOBase):
    """Write to both the real stdout and a log file simultaneously."""

    def __init__(self, filepath: Path) -> None:
        self._file = filepath.open("w", encoding="utf-8")
        self._stdout = sys.__stdout__

    def write(self, s: str) -> int:
        self._stdout.write(s)
        self._file.write(s)
        return len(s)

    def flush(self) -> None:
        self._stdout.flush()
        self._file.flush()

    def close(self) -> None:
        self._file.close()


def _section(title: str) -> None:
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


async def main() -> None:
    tee = _Tee(OUTPUT_FILE)
    sys.stdout = tee

    print(f"Target portal: {BASE_URL}")
    print(f"Output also saved to: {OUTPUT_FILE}")
    username = input("Username/email: ").strip()
    password = getpass.getpass("Password: ").strip()

    captured_login: dict   = {}
    captured_xhr:   list   = []

    async def on_request(req: Request) -> None:
        """Capture login POST and all subsequent portal POST bodies (e.g. byPage)."""
        if req.method == "POST" and BASE_URL in req.url:
            try:
                body = req.post_data
            except Exception:
                body = None

            if not captured_login:
                # First POST is always the login form.
                captured_login["url"]       = req.url
                captured_login["method"]    = req.method
                captured_login["post_data"] = body
            else:
                # Subsequent POSTs — log URL + body so we see byPage parameters.
                parsed = urlparse(req.url)
                if any(h in parsed.path.lower() for h in JSON_HINTS):
                    print(f"  XHR POST → {req.url}  body={body!r}")

    async def on_response(resp: Response) -> None:
        """Intercept every response — look for JSON that smells like meter data."""
        ct = resp.headers.get("content-type", "")
        if "json" not in ct:
            return
        url_lower = resp.url.lower()
        if not any(h in url_lower for h in JSON_HINTS):
            return
        try:
            body = await resp.json()
        except Exception:
            return
        captured_xhr.append({
            "url":    resp.url,
            "status": resp.status,
            "body":   body,
        })

    async with async_playwright() as pw:
        browser = await pw.firefox.launch(headless=False, slow_mo=200)
        ctx     = await browser.new_context()
        page    = await ctx.new_page()

        page.on("request",  on_request)
        page.on("response", on_response)

        print(f"\nOpening {BASE_URL} …")
        await page.goto(BASE_URL, wait_until="networkidle")

        # Print the login form's action so we know the exact POST target.
        form_action = await page.locator("form").first.get_attribute("action")
        print(f"\nLogin form action: {form_action}")

        # Use the real field names discovered from the portal.
        await page.fill('[name="j_username"]', username)
        print("  Filled j_username")
        await page.fill('[name="j_password"]', password)
        print("  Filled j_password")

        print("\nCredentials filled in. You have 3 seconds to verify before submitting …")
        await asyncio.sleep(3)
        await page.locator('[type="submit"], button[type="submit"], input[type="submit"]').first.click()

        # Wait for the post-login redirect to settle.
        try:
            await page.wait_for_load_state("networkidle", timeout=15_000)
        except Exception:
            pass

        # Let the first dashboard (default water meter) fire all its XHR calls.
        print("\nOn initial dashboard — waiting 8 seconds for XHR calls …")
        await asyncio.sleep(8)

        # Parse account number from the redirected URL:
        # main.html#/dashboard/{accountNumber}/{commodity}/{deviceId}
        hash_parts = page.url.split("#/dashboard/")
        account_number = hash_parts[1].split("/")[0] if len(hash_parts) > 1 else None
        print(f"Account number from URL: {account_number}")

        # Pull device IDs from the already-captured /account/details response.
        account_resp = next((x for x in captured_xhr if "account/details" in x["url"]), None)
        device_ids = list(account_resp["body"]["devices"].keys()) if account_resp else []
        print(f"Devices from account/details: {device_ids}")

        # Navigate to every device × commodity combination we haven't seen yet.
        # The portal will redirect or return empty data for invalid combos — that's fine.
        visited: set[str] = {page.url}
        for device_id in device_ids:
            for commodity in ["water", "electric"]:
                target = f"{BASE_URL}/main.html#/dashboard/{account_number}/{commodity}/{device_id}"
                if target in visited:
                    continue
                print(f"\nNavigating → {commodity} / device {device_id} …")
                try:
                    await page.goto(target, wait_until="networkidle", timeout=12_000)
                except Exception:
                    pass
                await asyncio.sleep(8)
                visited.add(page.url)  # use actual URL in case portal redirected

        final_url = page.url
        cookies   = await ctx.cookies()
        await browser.close()

    # ------------------------------------------------------------------ report
    _section("LOGIN POST REQUEST")
    if captured_login:
        print(f"  URL:    {captured_login.get('url')}")
        print(f"  Method: {captured_login.get('method')}")
        raw_post = captured_login.get("post_data") or ""
        print("  Form fields sent:")
        for k, v in parse_qs(raw_post).items():
            masked = "***" if "pass" in k.lower() else v
            print(f"    {k} = {masked}")
    else:
        print("  (no POST to a /login URL detected — may use a different endpoint)")

    _section("FINAL URL AFTER LOGIN")
    print(f"  {final_url}")
    success = "login" not in final_url.lower()
    print(f"  Auth success (heuristic): {success}")

    _section("SESSION COOKIES")
    for c in cookies:
        print(f"  {c['name']}={c['value'][:12]}…  (domain={c['domain']})")

    _section("JSON XHR / FETCH RESPONSES")
    if captured_xhr:
        for entry in captured_xhr:
            print(f"\n  URL:    {entry['url']}")
            print(f"  Status: {entry['status']}")
            print("  Body (first 2000 chars):")
            print(f"    {json.dumps(entry['body'])[:2000]}")
    else:
        print("  No JSON responses matched the hint list.")
        print(f"  Hints searched: {JSON_HINTS}")

    _section("DONE")
    print("  Copy the URL and JSON body above into api.py / const.py.")
    sys.stdout = sys.__stdout__
    tee.close()
    print(f"Output saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    asyncio.run(main())
