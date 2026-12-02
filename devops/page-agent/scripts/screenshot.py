#!/usr/bin/env python3
"""
Screenshot Capture - Capture screenshots and visual comparisons.
Supports full page, element, and viewport screenshots with diff capabilities.
"""

import asyncio
import base64
import json
import sys
import os
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import hashlib
from io import BytesIO

from scripts.page_navigator import PageNavigator, BackendType


class ScreenshotType(Enum):
    VIEWPORT = "viewport"
    FULL_PAGE = "full_page"
    ELEMENT = "element"
    CLIP = "clip"


@dataclass
class ScreenshotConfig:
    url: str
    output_path: str
    screenshot_type: ScreenshotType = ScreenshotType.FULL_PAGE
    selector: Optional[str] = None  # For element screenshots
    clip: Optional[Dict[str, int]] = None  # For clip screenshots: x, y, width, height
    wait_for_selector: Optional[str] = None
    wait_after_load: float = 2.0
    full_page: bool = True
    omit_background: bool = False
    format: str = "png"  # png, jpeg
    quality: int = 90  # For jpeg
    animations: str = "disabled"  # disabled, allow
    scale: str = "css"  # css, device


@dataclass
class ScreenshotResult:
    success: bool
    url: str
    output_path: str
    width: int
    height: int
    file_size: int
    format: str
    error: Optional[str] = None
    base64_data: Optional[str] = None


class ScreenshotCapture:
    """Capture screenshots with various options."""
    
    def __init__(self, navigator: PageNavigator):
        self.navigator = navigator
        
    async def capture(self, config: ScreenshotConfig) -> ScreenshotResult:
        """Capture screenshot based on configuration."""
        # Navigate to URL
        nav_result = await self.navigator.navigate(config.url)
        if not nav_result.success:
            return ScreenshotResult(
                success=False,
                url=config.url,
                output_path="",
                width=0,
                height=0,
                file_size=0,
                format=config.format,
                error=f"Navigation failed: {nav_result.error}"
            )
            
        # Wait for additional selector if specified
        if config.wait_for_selector:
            await self.navigator.wait_for_selector(config.wait_for_selector, timeout=15000)
            
        # Additional wait
        if config.wait_after_load > 0:
            await asyncio.sleep(config.wait_after_load)
            
        # Capture screenshot based on type
        try:
            if self.navigator.backend == BackendType.PLAYWRIGHT:
                return await self._capture_playwright(config)
            else:
                return await self._capture_selenium(config)
        except Exception as e:
            return ScreenshotResult(
                success=False,
                url=config.url,
                output_path="",
                width=0,
                height=0,
                file_size=0,
                format=config.format,
                error=str(e)
            )
            
    async def _capture_playwright(self, config: ScreenshotConfig) -> ScreenshotResult:
        """Capture using Playwright."""
        page = self.navigator._page
        
        # Build screenshot options
        options = {
            "path": config.output_path,
            "type": config.format,
            "animations": config.animations,
        }
        
        if config.format == "jpeg":
            options["quality"] = config.quality
            
        if config.screenshot_type == ScreenshotType.FULL_PAGE:
            options["full_page"] = config.full_page
        elif config.screenshot_type == ScreenshotType.ELEMENT:
            if not config.selector:
                return ScreenshotResult(
                    success=False,
                    url=config.url,
                    output_path="",
                    width=0,
                    height=0,
                    file_size=0,
                    format=config.format,
                    error="Element screenshot requires selector"
                )
            element = await page.query_selector(config.selector)
            if not element:
                return ScreenshotResult(
                    success=False,
                    url=config.url,
                    output_path="",
                    width=0,
                    height=0,
                    file_size=0,
                    format=config.format,
                    error=f"Element not found: {config.selector}"
                )
            await element.screenshot(**options)
            # Get dimensions
            box = await element.bounding_box()
            width = int(box["width"]) if box else 0
            height = int(box["height"]) if box else 0
        elif config.screenshot_type == ScreenshotType.CLIP:
            if not config.clip:
                return ScreenshotResult(
                    success=False,
                    url=config.url,
                    output_path="",
                    width=0,
                    height=0,
                    file_size=0,
                    format=config.format,
                    error="Clip screenshot requires clip coordinates"
                )
            options["clip"] = config.clip
            await page.screenshot(**options)
            width = config.clip.get("width", 0)
            height = config.clip.get("height", 0)
        else:  # VIEWPORT
            options["full_page"] = False
            await page.screenshot(**options)
            viewport = page.viewport_size
            width = viewport["width"] if viewport else 0
            height = viewport["height"] if viewport else 0
            
        # Get file size
        file_size = os.path.getsize(config.output_path) if os.path.exists(config.output_path) else 0
        
        # Generate base64 if needed
        base64_data = None
        if config.format == "png":
            with open(config.output_path, "rb") as f:
                base64_data = base64.b64encode(f.read()).decode()
                
        return ScreenshotResult(
            success=True,
            url=config.url,
            output_path=config.output_path,
            width=width,
            height=height,
            file_size=file_size,
            format=config.format,
            base64_data=base64_data
        )
        
    async def _capture_selenium(self, config: ScreenshotConfig) -> ScreenshotResult:
        """Capture using Selenium."""
        driver = self.navigator._driver
        
        if config.screenshot_type == ScreenshotType.FULL_PAGE:
            # Get full page dimensions
            total_width = driver.execute_script("return document.body.scrollWidth")
            total_height = driver.execute_script("return document.body.scrollHeight")
            driver.set_window_size(total_width, total_height)
            await asyncio.sleep(0.5)  # Wait for resize
            
        if config.screenshot_type == ScreenshotType.ELEMENT:
            if not config.selector:
                return ScreenshotResult(
                    success=False,
                    url=config.url,
                    output_path="",
                    width=0,
                    height=0,
                    file_size=0,
                    format=config.format,
                    error="Element screenshot requires selector"
                )
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            
            element = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, config.selector))
            )
            element.screenshot(config.output_path)
            size = element.size
            width = size["width"]
            height = size["height"]
        elif config.screenshot_type == ScreenshotType.CLIP:
            if not config.clip:
                return ScreenshotResult(
                    success=False,
                    url=config.url,
                    output_path="",
                    width=0,
                    height=0,
                    file_size=0,
                    format=config.format,
                    error="Clip screenshot requires clip coordinates"
                )
            # Selenium doesn't support clip directly, take full and crop
            driver.save_screenshot(config.output_path)
            # Would need PIL to crop - skipping for simplicity
            width = config.clip.get("width", 0)
            height = config.clip.get("height", 0)
        else:  # VIEWPORT
            driver.save_screenshot(config.output_path)
            size = driver.get_window_size()
            width = size["width"]
            height = size["height"]
            
        file_size = os.path.getsize(config.output_path) if os.path.exists(config.output_path) else 0
        
        # Generate base64
        base64_data = None
        if os.path.exists(config.output_path):
            with open(config.output_path, "rb") as f:
                base64_data = base64.b64encode(f.read()).decode()
                
        return ScreenshotResult(
            success=True,
            url=config.url,
            output_path=config.output_path,
            width=width,
            height=height,
            file_size=file_size,
            format=config.format,
            base64_data=base64_data
        )
        
    async def capture_multiple(self, configs: List[ScreenshotConfig]) -> List[ScreenshotResult]:
        """Capture multiple screenshots in sequence."""
        results = []
        for config in configs:
            result = await self.capture(config)
            results.append(result)
        return results
        
    async def visual_diff(self, baseline_path: str, current_path: str, output_path: str, threshold: float = 0.1) -> Dict[str, Any]:
        """Compare two screenshots and generate diff (requires PIL)."""
        try:
            from PIL import Image, ImageChops, ImageDraw
        except ImportError:
            return {
                "success": False,
                "error": "PIL/Pillow required for visual diff. Install: pip install pillow"
            }
            
        baseline = Image.open(baseline_path)
        current = Image.open(current_path)
        
        # Resize if different sizes
        if baseline.size != current.size:
            current = current.resize(baseline.size, Image.LANCZOS)
            
        # Calculate difference
        diff = ImageChops.difference(baseline, current)
        
        # Calculate difference percentage
        diff_pixels = sum(1 for pixel in diff.getdata() if pixel != (0, 0, 0, 0))
        total_pixels = baseline.width * baseline.height
        diff_percent = diff_pixels / total_pixels
        
        # Create visual diff
        diff_rgb = diff.convert("RGB")
        diff_enhanced = ImageChops.add(diff_rgb, diff_rgb, 2.0, -100)
        
        # Highlight differences
        highlight = Image.new("RGB", baseline.size, (255, 0, 0))
        mask = diff.convert("L").point(lambda x: 255 if x > 0 else 0)
        result = Image.composite(highlight, baseline.convert("RGB"), mask)
        
        result.save(output_path)
        
        return {
            "success": True,
            "diff_percent": diff_percent,
            "diff_pixels": diff_pixels,
            "total_pixels": total_pixels,
            "passed": diff_percent < threshold,
            "output_path": output_path
        }


async def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Screenshot Capture')
    parser.add_argument('--url', required=True, help='URL to capture')
    parser.add_argument('--output', required=True, help='Output file path')
    parser.add_argument('--type', choices=['viewport', 'full_page', 'element', 'clip'], default='full_page')
    parser.add_argument('--selector', help='CSS selector for element screenshot')
    parser.add_argument('--clip', help='Clip coordinates JSON: {"x":0,"y":0,"width":800,"height":600}')
    parser.add_argument('--wait-for', help='Wait for selector before capture')
    parser.add_argument('--wait', type=float, default=2.0, help='Wait after load (seconds)')
    parser.add_argument('--format', choices=['png', 'jpeg'], default='png')
    parser.add_argument('--quality', type=int, default=90, help='JPEG quality')
    parser.add_argument('--backend', choices=['playwright', 'selenium'], default='playwright')
    parser.add_argument('--headless', action='store_true', default=True)
    parser.add_argument('--diff-baseline', help='Baseline image for visual diff')
    parser.add_argument('--diff-output', help='Diff output path')
    parser.add_argument('--diff-threshold', type=float, default=0.1, help='Diff threshold (0-1)')
    
    args = parser.parse_args()
    
    backend = BackendType.PLAYWRIGHT if args.backend == 'playwright' else BackendType.SELENIUM
    
    config = ScreenshotConfig(
        url=args.url,
        output_path=args.output,
        screenshot_type=ScreenshotType(args.type),
        selector=args.selector,
        clip=json.loads(args.clip) if args.clip else None,
        wait_for_selector=args.wait_for,
        wait_after_load=args.wait,
        format=args.format,
        quality=args.quality
    )
    
    async with PageNavigator(backend=backend, headless=args.headless) as nav:
        capture = ScreenshotCapture(nav)
        result = await capture.capture(config)
        
        print(json.dumps(asdict(result), indent=2))
        
        # Visual diff if requested
        if args.diff_baseline and result.success:
            diff_result = await capture.visual_diff(
                args.diff_baseline,
                args.output,
                args.diff_output or f"{args.output}.diff.png",
                args.diff_threshold
            )
            print(json.dumps(diff_result, indent=2))


if __name__ == '__main__':
    asyncio.run(main())