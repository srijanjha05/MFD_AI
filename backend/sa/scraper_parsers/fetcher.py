"""
SmartFetcher — three-method fetching layer for scraper sources.

Order:
1. requests: fastest, works for simple server-rendered HTML.
2. selenium: undetected Chrome for pages that block plain HTTP.
3. playwright: Chromium + stealth for JavaScript-heavy pages.

Each fetch returns HTML, the method that succeeded, and page load timing.
"""

import random
import time
import os
import re
import subprocess

import certifi
import requests
from fake_useragent import UserAgent

ua = UserAgent()
os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())

BLOCK_SIGNALS = [
    "unusual traffic",
    "verify you are human",
    "captcha",
    "cf-challenge",
    "cf_clearance",
    "access denied",
    "403 forbidden",
    "enable javascript and cookies to continue",
    "before you continue to google",
    "our systems have detected unusual traffic",
    "please complete the security check",
    "sign in to continue",
    "log in to continue",
    "please log in",
    "you have been blocked",
    "too many requests",
    "whoa there, pardner",
]

REQUESTS_FRIENDLY = {"reddit", "g2", "capterra"}
JS_HEAVY = {"quora", "new_reddit"}


def _is_real_content(html: str, min_length: int = 800) -> bool:
    if not html or len(html) < min_length:
        return False
    html_lower = html.lower()
    return not any(signal in html_lower for signal in BLOCK_SIGNALS)


class SmartFetcher:
    """
    Fetches pages with escalating methods and reuses browser instances across
    a scrape run. Call close() when the run is done.
    """

    def __init__(self):
        self._selenium_driver = None
        self._playwright = None
        self._playwright_browser = None

    def _headers(self) -> dict:
        return {
            "User-Agent": ua.random,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-IN,en;q=0.9",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }

    def _method_order(self, source_type: str) -> list[str]:
        if source_type in JS_HEAVY:
            return ["playwright", "selenium", "requests"]
        if source_type == "google":
            return ["selenium", "playwright", "requests"]
        if source_type in REQUESTS_FRIENDLY:
            return ["requests", "selenium", "playwright"]
        return ["requests", "selenium", "playwright"]

    def fetch(self, url: str, source_type: str = "generic",
              wait_for: str = "body", extra_wait: float = 1.5) -> dict:
        start = time.time()
        errors = []

        for method in self._method_order(source_type):
            method_start = time.time()
            try:
                html = getattr(self, f"_fetch_{method}")(
                    url,
                    wait_for=wait_for,
                    extra_wait=extra_wait,
                )
                load_time_ms = int((time.time() - method_start) * 1000)
                if _is_real_content(html):
                    print(f"[SmartFetcher] ✓ {source_type}/{method}: "
                          f"{len(html):,} chars in {load_time_ms}ms")
                    return {
                        "html": html,
                        "method": method,
                        "load_time_ms": load_time_ms,
                        "errors": errors,
                    }
                errors.append(f"{method}: blocked_or_empty")
                print(f"[SmartFetcher] ✗ {source_type}/{method}: blocked/empty")
            except Exception as e:
                errors.append(f"{method}: {e}")
                print(f"[SmartFetcher] ✗ {source_type}/{method}: {e}")

        return {
            "html": None,
            "method": "failed",
            "load_time_ms": int((time.time() - start) * 1000),
            "errors": errors,
        }

    def _fetch_requests(self, url: str, **_kwargs) -> str | None:
        resp = requests.get(
            url,
            headers=self._headers(),
            timeout=18,
            allow_redirects=True,
        )
        if resp.status_code in (401, 403, 429):
            return None
        if resp.status_code >= 400:
            return None
        return resp.text

    def _get_selenium_driver(self):
        if self._selenium_driver is not None:
            try:
                _ = self._selenium_driver.current_url
                return self._selenium_driver
            except Exception:
                self._selenium_driver = None

        import undetected_chromedriver as uc

        options = uc.ChromeOptions()
        options.page_load_strategy = "eager"
        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument(f"--user-agent={ua.random}")
        options.add_argument("--lang=en-IN")
        options.add_argument("--accept-lang=en-IN,en")
        options.add_argument("--blink-settings=imagesEnabled=false")

        driver = uc.Chrome(
            options=options,
            use_subprocess=True,
            version_main=self._chrome_major_version(),
        )
        driver.set_page_load_timeout(25)
        driver.implicitly_wait(2)
        self._selenium_driver = driver
        return driver

    def _chrome_major_version(self) -> int | None:
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "google-chrome",
            "chromium",
        ]
        for candidate in candidates:
            try:
                output = subprocess.check_output(
                    [candidate, "--version"],
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=3,
                )
                match = re.search(r"(\d+)\.", output)
                if match:
                    return int(match.group(1))
            except Exception:
                continue
        return None

    def _fetch_selenium(self, url: str, wait_for: str = "body",
                        extra_wait: float = 1.5) -> str | None:
        driver = self._get_selenium_driver()
        driver.get(url)

        from selenium.webdriver.common.by import By
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.support.ui import WebDriverWait

        try:
            WebDriverWait(driver, 12).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, wait_for))
            )
        except Exception:
            pass

        if extra_wait > 0:
            time.sleep(extra_wait)
        driver.execute_script(
            "window.scrollTo(0, Math.floor(document.body.scrollHeight * 0.5));"
        )
        time.sleep(random.uniform(0.4, 0.9))
        return driver.page_source

    def _get_playwright_browser(self):
        if self._playwright_browser is not None:
            return self._playwright_browser

        from playwright.sync_api import sync_playwright

        self._playwright = sync_playwright().start()
        self._playwright_browser = self._playwright.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        return self._playwright_browser

    def _fetch_playwright(self, url: str, wait_for: str = "body",
                          extra_wait: float = 1.5) -> str | None:
        from playwright_stealth import stealth_sync

        browser = self._get_playwright_browser()
        context = browser.new_context(
            user_agent=ua.random,
            locale="en-IN",
            viewport={"width": 1920, "height": 1080},
        )
        page = context.new_page()
        stealth_sync(page)
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=25000)
            try:
                page.wait_for_selector(wait_for, timeout=12000)
            except Exception:
                pass
            if extra_wait > 0:
                page.wait_for_timeout(int(extra_wait * 1000))
            page.mouse.wheel(0, 900)
            page.wait_for_timeout(random.randint(400, 900))
            return page.content()
        finally:
            context.close()

    def close(self):
        if self._selenium_driver is not None:
            try:
                self._selenium_driver.quit()
            except Exception:
                pass
            self._selenium_driver = None

        if self._playwright_browser is not None:
            try:
                self._playwright_browser.close()
            except Exception:
                pass
            self._playwright_browser = None

        if self._playwright is not None:
            try:
                self._playwright.stop()
            except Exception:
                pass
            self._playwright = None


SeleniumFetcher = SmartFetcher
