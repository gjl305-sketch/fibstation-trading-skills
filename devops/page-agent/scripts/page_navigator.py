#!/usr/bin/env python3
"""
Page Navigator - Handles page navigation and interaction.
Supports Playwright and Selenium backends.
"""

import asyncio
import json
import sys
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum


class BackendType(Enum):
    PLAYWRIGHT = "playwright"
    SELENIUM = "selenium"


@dataclass
class NavigationResult:
    success: bool
    url: str
    title: str
    status_code: Optional[int] = None
    error: Optional[str] = None
    load_time_ms: Optional[float] = None


@dataclass
class ElementInfo:
    selector: str
    tag_name: str
    text: str
    attributes: Dict[str, str]
    is_visible: bool
    is_enabled: bool
    bounding_box: Optional[Dict[str, float]] = None


class PageNavigator:
    """Handles page navigation and interaction with multiple backend support."""
    
    def __init__(self, backend: BackendType = BackendType.PLAYWRIGHT, headless: bool = True):
        self.backend = backend
        self.headless = headless
        self._browser = None
        self._page = None
        self._driver = None
        
    async def __aenter__(self):
        await self.start()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
        
    async def start(self):
        """Initialize the browser/driver."""
        if self.backend == BackendType.PLAYWRIGHT:
            await self._start_playwright()
        elif self.backend == BackendType.SELENIUM:
            await self._start_selenium()
            
    async def _start_playwright(self):
        """Start Playwright browser."""
        try:
            from playwright.async_api import async_playwright
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(headless=self.headless)
            self._context = await self._browser.new_context(
                viewport={'width': 1280, 'height': 720},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            self._page = await self._context.new_page()
        except ImportError:
            raise RuntimeError("Playwright not installed. Run: pip install playwright && playwright install")
            
    async def _start_selenium(self):
        """Start Selenium WebDriver."""
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.chrome.service import Service
            from webdriver_manager.chrome import ChromeDriverManager
            
            options = Options()
            if self.headless:
                options.add_argument('--headless')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--window-size=1280,720')
            
            self._driver = webdriver.Chrome(
                service=Service(ChromeDriverManager().install()),
                options=options
            )
        except ImportError:
            raise RuntimeError("Selenium not installed. Run: pip install selenium webdriver-manager")
            
    async def navigate(self, url: str, wait_until: str = "networkidle", timeout: int = 30000) -> NavigationResult:
        """Navigate to a URL."""
        import time
        start_time = time.time()
        
        try:
            if self.backend == BackendType.PLAYWRIGHT:
                response = await self._page.goto(url, wait_until=wait_until, timeout=timeout)
                status = response.status if response else None
                title = await self._page.title()
            else:
                self._driver.get(url)
                # Wait for page load
                from selenium.webdriver.support.ui import WebDriverWait
                from selenium.webdriver.support import expected_conditions as EC
                from selenium.webdriver.common.by import By
                WebDriverWait(self._driver, timeout/1000).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )
                status = None
                title = self._driver.title
                
            load_time = (time.time() - start_time) * 1000
            return NavigationResult(
                success=True,
                url=url,
                title=title,
                status_code=status,
                load_time_ms=load_time
            )
        except Exception as e:
            load_time = (time.time() - start_time) * 1000
            return NavigationResult(
                success=False,
                url=url,
                title="",
                error=str(e),
                load_time_ms=load_time
            )
            
    async def click(self, selector: str, timeout: int = 10000) -> bool:
        """Click an element."""
        try:
            if self.backend == BackendType.PLAYWRIGHT:
                await self._page.click(selector, timeout=timeout)
            else:
                from selenium.webdriver.support.ui import WebDriverWait
                from selenium.webdriver.support import expected_conditions as EC
                from selenium.webdriver.common.by import By
                element = WebDriverWait(self._driver, timeout/1000).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                element.click()
            return True
        except Exception:
            return False
            
    async def fill(self, selector: str, value: str, timeout: int = 10000) -> bool:
        """Fill an input field."""
        try:
            if self.backend == BackendType.PLAYWRIGHT:
                await self._page.fill(selector, value, timeout=timeout)
            else:
                from selenium.webdriver.support.ui import WebDriverWait
                from selenium.webdriver.support import expected_conditions as EC
                from selenium.webdriver.common.by import By
                element = WebDriverWait(self._driver, timeout/1000).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                )
                element.clear()
                element.send_keys(value)
            return True
        except Exception:
            return False
            
    async def get_text(self, selector: str, timeout: int = 10000) -> Optional[str]:
        """Get text content of an element."""
        try:
            if self.backend == BackendType.PLAYWRIGHT:
                return await self._page.text_content(selector, timeout=timeout)
            else:
                from selenium.webdriver.support.ui import WebDriverWait
                from selenium.webdriver.support import expected_conditions as EC
                from selenium.webdriver.common.by import By
                element = WebDriverWait(self._driver, timeout/1000).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                )
                return element.text
        except Exception:
            return None
            
    async def get_attribute(self, selector: str, attribute: str, timeout: int = 10000) -> Optional[str]:
        """Get attribute value of an element."""
        try:
            if self.backend == BackendType.PLAYWRIGHT:
                return await self._page.get_attribute(selector, attribute, timeout=timeout)
            else:
                from selenium.webdriver.support.ui import WebDriverWait
                from selenium.webdriver.support import expected_conditions as EC
                from selenium.webdriver.common.by import By
                element = WebDriverWait(self._driver, timeout/1000).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                )
                return element.get_attribute(attribute)
        except Exception:
            return None
            
    async def wait_for_selector(self, selector: str, timeout: int = 10000, state: str = "visible") -> bool:
        """Wait for an element to appear."""
        try:
            if self.backend == BackendType.PLAYWRIGHT:
                await self._page.wait_for_selector(selector, timeout=timeout, state=state)
            else:
                from selenium.webdriver.support.ui import WebDriverWait
                from selenium.webdriver.support import expected_conditions as EC
                from selenium.webdriver.common.by import By
                if state == "visible":
                    WebDriverWait(self._driver, timeout/1000).until(
                        EC.visibility_of_element_located((By.CSS_SELECTOR, selector))
                    )
                else:
                    WebDriverWait(self._driver, timeout/1000).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
            return True
        except Exception:
            return False
            
    async def evaluate(self, script: str) -> Any:
        """Execute JavaScript in the page context."""
        try:
            if self.backend == BackendType.PLAYWRIGHT:
                return await self._page.evaluate(script)
            else:
                return self._driver.execute_script(script)
        except Exception:
            return None
            
    async def screenshot(self, path: str, full_page: bool = False) -> bool:
        """Take a screenshot."""
        try:
            if self.backend == BackendType.PLAYWRIGHT:
                await self._page.screenshot(path=path, full_page=full_page)
            else:
                self._driver.save_screenshot(path)
            return True
        except Exception:
            return False
            
    async def get_cookies(self) -> List[Dict]:
        """Get all cookies."""
        try:
            if self.backend == BackendType.PLAYWRIGHT:
                return await self._context.cookies()
            else:
                return self._driver.get_cookies()
        except Exception:
            return []
            
    async def set_cookies(self, cookies: List[Dict]) -> bool:
        """Set cookies."""
        try:
            if self.backend == BackendType.PLAYWRIGHT:
                await self._context.add_cookies(cookies)
            else:
                for cookie in cookies:
                    self._driver.add_cookie(cookie)
            return True
        except Exception:
            return False
            
    async def close(self):
        """Close browser/driver."""
        try:
            if self.backend == BackendType.PLAYWRIGHT:
                if self._browser:
                    await self._browser.close()
                if self._playwright:
                    await self._playwright.stop()
            else:
                if self._driver:
                    self._driver.quit()
        except Exception:
            pass


async def main():
    """CLI entry point for testing."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Page Navigator')
    parser.add_argument('--url', required=True, help='URL to navigate to')
    parser.add_argument('--backend', choices=['playwright', 'selenium'], default='playwright')
    parser.add_argument('--headless', action='store_true', default=True)
    parser.add_argument('--wait', help='Wait for selector')
    parser.add_argument('--click', help='Click selector')
    parser.add_argument('--fill', nargs=2, metavar=('SELECTOR', 'VALUE'), help='Fill input')
    parser.add_argument('--text', help='Get text from selector')
    parser.add_argument('--screenshot', help='Save screenshot to path')
    parser.add_argument('--script', help='Execute JavaScript')
    
    args = parser.parse_args()
    
    backend = BackendType.PLAYWRIGHT if args.backend == 'playwright' else BackendType.SELENIUM
    
    async with PageNavigator(backend=backend, headless=args.headless) as nav:
        result = await nav.navigate(args.url)
        print(json.dumps(asdict(result), indent=2))
        
        if args.wait:
            await nav.wait_for_selector(args.wait)
            
        if args.click:
            success = await nav.click(args.click)
            print(f"Click: {'success' if success else 'failed'}")
            
        if args.fill:
            success = await nav.fill(args.fill[0], args.fill[1])
            print(f"Fill: {'success' if success else 'failed'}")
            
        if args.text:
            text = await nav.get_text(args.text)
            print(f"Text: {text}")
            
        if args.screenshot:
            success = await nav.screenshot(args.screenshot, full_page=True)
            print(f"Screenshot: {'saved' if success else 'failed'}")
            
        if args.script:
            result = await nav.evaluate(args.script)
            print(f"Script result: {result}")


if __name__ == '__main__':
    asyncio.run(main())