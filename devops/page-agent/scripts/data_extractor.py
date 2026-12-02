#!/usr/bin/env python3
"""
Data Extractor - Extract structured data from web pages.
Supports CSS selectors, XPath, and regex patterns.
"""

import asyncio
import json
import re
import sys
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum

from scripts.page_navigator import PageNavigator, BackendType


class ExtractionMethod(Enum):
    CSS = "css"
    XPATH = "xpath"
    REGEX = "regex"
    JSON_LD = "json-ld"
    MICRODATA = "microdata"
    OPENGRAF = "opengraph"


@dataclass
class ExtractionRule:
    name: str
    method: ExtractionMethod
    selector: str
    attribute: Optional[str] = None  # None = text content
    multiple: bool = False
    transform: Optional[str] = None  # Python expression to transform result


@dataclass
class ExtractionResult:
    success: bool
    url: str
    data: Dict[str, Any]
    errors: List[str]


class DataExtractor:
    """Extract structured data from web pages using configurable rules."""
    
    def __init__(self, navigator: PageNavigator):
        self.navigator = navigator
        self.rules: List[ExtractionRule] = []
        
    def add_rule(self, rule: ExtractionRule):
        """Add an extraction rule."""
        self.rules.append(rule)
        
    def add_rules(self, rules: List[ExtractionRule]):
        """Add multiple extraction rules."""
        self.rules.extend(rules)
        
    def clear_rules(self):
        """Clear all extraction rules."""
        self.rules.clear()
        
    async def extract(self, url: str, rules: Optional[List[ExtractionRule]] = None) -> ExtractionResult:
        """Extract data from a URL using provided or configured rules."""
        active_rules = rules if rules is not None else self.rules
        errors = []
        data = {}
        
        # Navigate to page
        nav_result = await self.navigator.navigate(url)
        if not nav_result.success:
            return ExtractionResult(
                success=False,
                url=url,
                data={},
                errors=[f"Navigation failed: {nav_result.error}"]
            )
            
        # Apply each rule
        for rule in active_rules:
            try:
                value = await self._apply_rule(rule)
                if rule.multiple:
                    if isinstance(value, list):
                        data[rule.name] = value
                    else:
                        data[rule.name] = [value] if value is not None else []
                else:
                    data[rule.name] = value
            except Exception as e:
                errors.append(f"Rule '{rule.name}': {str(e)}")
                data[rule.name] = None
                
        return ExtractionResult(
            success=len(errors) == 0,
            url=url,
            data=data,
            errors=errors
        )
        
    async def _apply_rule(self, rule: ExtractionRule) -> Any:
        """Apply a single extraction rule."""
        if rule.method == ExtractionMethod.CSS:
            return await self._extract_css(rule)
        elif rule.method == ExtractionMethod.XPATH:
            return await self._extract_xpath(rule)
        elif rule.method == ExtractionMethod.REGEX:
            return await self._extract_regex(rule)
        elif rule.method == ExtractionMethod.JSON_LD:
            return await self._extract_json_ld(rule)
        elif rule.method == ExtractionMethod.MICRODATA:
            return await self._extract_microdata(rule)
        elif rule.method == ExtractionMethod.OPENGRAF:
            return await self._extract_opengraph(rule)
        else:
            raise ValueError(f"Unknown extraction method: {rule.method}")
            
    async def _extract_css(self, rule: ExtractionRule) -> Any:
        """Extract using CSS selector."""
        if rule.multiple:
            elements = await self._get_elements(rule.selector)
            results = []
            for el in elements:
                if rule.attribute:
                    val = await el.get_attribute(rule.attribute)
                else:
                    val = await el.text_content()
                if val and rule.transform:
                    val = self._transform(val, rule.transform)
                results.append(val)
            return results
        else:
            if rule.attribute:
                return await self.navigator.get_attribute(rule.selector, rule.attribute)
            else:
                return await self.navigator.get_text(rule.selector)
                
    async def _extract_xpath(self, rule: ExtractionRule) -> Any:
        """Extract using XPath (Selenium only)."""
        if self.navigator.backend != BackendType.SELENIUM:
            raise RuntimeError("XPath extraction requires Selenium backend")
            
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        
        if rule.multiple:
            elements = WebDriverWait(self.navigator._driver, 10).until(
                EC.presence_of_all_elements_located((By.XPATH, rule.selector))
            )
            results = []
            for el in elements:
                if rule.attribute:
                    val = el.get_attribute(rule.attribute)
                else:
                    val = el.text
                if val and rule.transform:
                    val = self._transform(val, rule.transform)
                results.append(val)
            return results
        else:
            element = WebDriverWait(self.navigator._driver, 10).until(
                EC.presence_of_element_located((By.XPATH, rule.selector))
            )
            if rule.attribute:
                return element.get_attribute(rule.attribute)
            else:
                return element.text
                
    async def _extract_regex(self, rule: ExtractionRule) -> Any:
        """Extract using regex on page content."""
        # Get full page HTML
        html = await self.navigator.evaluate("document.documentElement.outerHTML")
        if not html:
            return [] if rule.multiple else None
            
        matches = re.findall(rule.selector, html, re.DOTALL)
        if rule.transform:
            matches = [self._transform(m, rule.transform) for m in matches]
        return matches if rule.multiple else (matches[0] if matches else None)
        
    async def _extract_json_ld(self, rule: ExtractionRule) -> Any:
        """Extract JSON-LD structured data."""
        script = """
        const scripts = document.querySelectorAll('script[type="application/ld+json"]');
        const data = [];
        scripts.forEach(s => {
            try {
                data.push(JSON.parse(s.textContent));
            } catch (e) {}
        });
        return data;
        """
        json_ld_data = await self.navigator.evaluate(script)
        if not json_ld_data:
            return [] if rule.multiple else None
            
        if rule.selector:
            # Filter by @type or property
            filtered = [d for d in json_ld_data if self._matches_json_ld(d, rule.selector)]
            return filtered if rule.multiple else (filtered[0] if filtered else None)
        return json_ld_data if rule.multiple else (json_ld_data[0] if json_ld_data else None)
        
    def _matches_json_ld(self, data: Any, selector: str) -> bool:
        """Check if JSON-LD object matches selector."""
        if isinstance(data, dict):
            if data.get('@type') == selector:
                return True
            if selector in data:
                return True
            for v in data.values():
                if self._matches_json_ld(v, selector):
                    return True
        elif isinstance(data, list):
            for item in data:
                if self._matches_json_ld(item, selector):
                    return True
        return False
        
    async def _extract_microdata(self, rule: ExtractionRule) -> Any:
        """Extract microdata."""
        script = """
        const items = document.querySelectorAll('[itemscope]');
        const data = [];
        items.forEach(item => {
            const props = {};
            const propElements = item.querySelectorAll('[itemprop]');
            propElements.forEach(p => {
                props[p.getAttribute('itemprop')] = p.getAttribute('content') || p.textContent;
            });
            data.push({
                type: item.getAttribute('itemtype'),
                properties: props
            });
        });
        return data;
        """
        microdata = await self.navigator.evaluate(script)
        if not microdata:
            return [] if rule.multiple else None
            
        if rule.selector:
            filtered = [d for d in microdata if d.get('type', '').endswith(rule.selector)]
            return filtered if rule.multiple else (filtered[0] if filtered else None)
        return microdata if rule.multiple else (microdata[0] if microdata else None)
        
    async def _extract_opengraph(self, rule: ExtractionRule) -> Any:
        """Extract Open Graph metadata."""
        script = """
        const metas = document.querySelectorAll('meta[property^="og:"]');
        const data = {};
        metas.forEach(m => {
            const prop = m.getAttribute('property');
            data[prop] = m.getAttribute('content');
        });
        return data;
        """
        og_data = await self.navigator.evaluate(script)
        if not og_data:
            return {} if rule.multiple else None
            
        if rule.selector and rule.selector in og_data:
            return og_data[rule.selector]
        return og_data if rule.multiple else None
        
    async def _get_elements(self, selector: str):
        """Get multiple elements (Playwright)."""
        if self.navigator.backend == BackendType.PLAYWRIGHT:
            return await self.navigator._page.query_selector_all(selector)
        return []
        
    def _transform(self, value: str, transform: str) -> Any:
        """Apply transformation expression."""
        try:
            # Safe evaluation of transform expression
            # Only allow basic operations
            local_vars = {'value': value, 're': __import__('re')}
            return eval(transform, {"__builtins__": {}}, local_vars)
        except Exception:
            return value


# Predefined rule sets for common sites
COMMON_RULES = {
    "generic_article": [
        ExtractionRule("title", ExtractionMethod.CSS, "h1, title"),
        ExtractionRule("author", ExtractionMethod.CSS, "[rel='author'], .author, .byline"),
        ExtractionRule("date", ExtractionMethod.CSS, "time[datetime], .date, .published"),
        ExtractionRule("content", ExtractionMethod.CSS, "article, .content, .post-body", multiple=True),
        ExtractionRule("tags", ExtractionMethod.CSS, ".tags a, .categories a", multiple=True),
    ],
    "product": [
        ExtractionRule("name", ExtractionMethod.CSS, "h1.product-title, .product-name, [itemprop='name']"),
        ExtractionRule("price", ExtractionMethod.CSS, "[itemprop='price'], .price, .product-price"),
        ExtractionRule("currency", ExtractionMethod.CSS, "[itemprop='priceCurrency']", attribute="content"),
        ExtractionRule("availability", ExtractionMethod.CSS, "[itemprop='availability']", attribute="href"),
        ExtractionRule("description", ExtractionMethod.CSS, "[itemprop='description'], .description"),
        ExtractionRule("images", ExtractionMethod.CSS, "[itemprop='image'], .product-image img", attribute="src", multiple=True),
        ExtractionRule("rating", ExtractionMethod.CSS, "[itemprop='ratingValue']", attribute="content"),
        ExtractionRule("review_count", ExtractionMethod.CSS, "[itemprop='reviewCount']", attribute="content"),
    ],
    "listing": [
        ExtractionRule("items", ExtractionMethod.CSS, ".listing-item, .product-card, .result-item", multiple=True),
    ],
    "json_ld_schema": [
        ExtractionRule("schema", ExtractionMethod.JSON_LD, ""),
    ],
    "opengraph": [
        ExtractionRule("og", ExtractionMethod.OPENGRAF, ""),
    ],
}


async def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Data Extractor')
    parser.add_argument('--url', required=True, help='URL to extract from')
    parser.add_argument('--rules', help='Predefined rule set name')
    parser.add_argument('--custom-rules', help='Path to JSON file with custom rules')
    parser.add_argument('--backend', choices=['playwright', 'selenium'], default='playwright')
    parser.add_argument('--headless', action='store_true', default=True)
    parser.add_argument('--output', help='Output file (JSON)')
    
    args = parser.parse_args()
    
    backend = BackendType.PLAYWRIGHT if args.backend == 'playwright' else BackendType.SELENIUM
    
    # Load rules
    rules = []
    if args.rules and args.rules in COMMON_RULES:
        rules = COMMON_RULES[args.rules]
    elif args.custom_rules:
        with open(args.custom_rules) as f:
            rule_data = json.load(f)
        rules = [ExtractionRule(**r) for r in rule_data]
        
    async with PageNavigator(backend=backend, headless=args.headless) as nav:
        extractor = DataExtractor(nav)
        if rules:
            extractor.add_rules(rules)
        result = await extractor.extract(args.url)
        
        output = asdict(result)
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(output, f, indent=2)
            print(f"Results saved to {args.output}")
        else:
            print(json.dumps(output, indent=2))


if __name__ == '__main__':
    asyncio.run(main())