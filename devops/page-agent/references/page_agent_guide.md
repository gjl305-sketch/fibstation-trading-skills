# Page Agent - Reference Guide

## Overview
The Page Agent skill provides a comprehensive framework for web automation, page interaction, data extraction, screenshot capture, and performance monitoring.

## Architecture

### Core Components

1. **PageNavigator** (`scripts/page_navigator.py`) - Core navigation and interaction
   - Supports Playwright and Selenium backends
   - Async/await interface
   - Context manager for resource cleanup

2. **DataExtractor** (`scripts/data_extractor.py`) - Structured data extraction
   - CSS, XPath, Regex, JSON-LD, Microdata, OpenGraph support
   - Predefined rule sets for common page types
   - Transformation pipelines

3. **FormHandler** (`scripts/form_handler.py`) - Form automation
   - Multi-step form support
   - Field validation
   - File upload handling

4. **ScreenshotCapture** (`scripts/screenshot.py`) - Screenshot capture
   - Multiple capture modes (viewport, full page, element, clip)
   - Visual diff comparison
   - Base64 encoding support

5. **PerformanceMonitor** (`scripts/performance.py`) - Performance metrics
   - Navigation Timing API
   - Resource Timing API
   - Paint Timing API
   - Core Web Vitals (LCP, FID, CLS)
   - Custom metrics

## Installation

```bash
# Playwright (recommended)
pip install playwright
playwright install

# Selenium (alternative)
pip install selenium webdriver-manager
```

## Usage Examples

### Basic Navigation
```python
from scripts.page_navigator import PageNavigator, BackendType

async with PageNavigator(backend=BackendType.PLAYWRIGHT) as nav:
    result = await nav.navigate("https://example.com")
    print(f"Title: {result.title}")
    print(f"Load time: {result.load_time_ms}ms")
```

### Data Extraction
```python
from scripts.data_extractor import DataExtractor, ExtractionRule, ExtractionMethod

async with PageNavigator() as nav:
    extractor = DataExtractor(nav)
    extractor.add_rules([
        ExtractionRule("title", ExtractionMethod.CSS, "h1"),
        ExtractionRule("price", ExtractionMethod.CSS, ".price"),
        ExtractionRule("images", ExtractionMethod.CSS, "img", attribute="src", multiple=True),
    ])
    result = await extractor.extract("https://example.com/product")
    print(result.data)
```

### Screenshot Capture
```python
from scripts.screenshot import ScreenshotCapture, ScreenshotConfig, ScreenshotType

async with PageNavigator() as nav:
    capture = ScreenshotCapture(nav)
    config = ScreenshotConfig(
        url="https://example.com",
        output_path="screenshot.png",
        screenshot_type=ScreenshotType.FULL_PAGE
    )
    result = await capture.capture(config)
```

### Performance Monitoring
```python
from scripts.performance import PerformanceMonitor

async with PageNavigator() as nav:
    monitor = PerformanceMonitor(nav)
    result = await monitor.collect_metrics("https://example.com")
    print(f"LCP: {result.summary['key_metrics'].get('lcp_ms')}ms")
    print(f"CLS: {result.summary['key_metrics'].get('cls_score')}")
```

### Form Automation
```python
from scripts.form_handler import FormHandler, FormConfig, FormStep, FormField, InputType

config = FormConfig(
    url="https://example.com/login",
    steps=[
        FormStep(
            name="login",
            fields=[
                FormField("username", "#username", "myuser", InputType.TEXT),
                FormField("password", "#password", "mypass", InputType.PASSWORD),
            ],
            submit_selector="button[type=submit]",
            validate_success_selector=".dashboard"
        )
    ]
)

async with PageNavigator() as nav:
    handler = FormHandler(nav)
    result = await handler.fill_and_submit(config)
```

## Predefined Rule Sets (DataExtractor)

- `generic_article` - Article/blog extraction
- `product` - E-commerce product pages
- `listing` - List/search results
- `json_ld_schema` - All JSON-LD structured data
- `opengraph` - Open Graph metadata

## Backend Comparison

| Feature | Playwright | Selenium |
|---------|-----------|----------|
| Speed | Faster | Slower |
| Modern web | Excellent | Good |
| Shadow DOM | Native | Limited |
| Network interception | Native | Via CDP |
| Mobile emulation | Native | Via CDP |
| Browser support | Chromium, Firefox, WebKit | Chrome, Firefox, Edge, Safari |
| Async support | Native | Thread-based |

## Common Patterns

### Wait Strategies
```python
# Wait for element
await nav.wait_for_selector(".content", timeout=10000)

# Wait for network idle
await nav.navigate(url, wait_until="networkidle")

# Custom wait
await nav.wait_for_function("() => document.readyState === 'complete'")
```

### JavaScript Evaluation
```python
# Simple evaluation
result = await nav.evaluate("() => document.title")

# With arguments
result = await nav.evaluate("(selector) => document.querySelector(selector).textContent", ".title")
```

### Error Handling
```python
try:
    result = await nav.navigate(url)
    if not result.success:
        print(f"Failed: {result.error}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

## Integration with Hermes

The skill is designed to work within the Hermes Agent framework:
- Load via `skill_manage` or `skill_view`
- Scripts are executable via CLI
- JSON output for programmatic use
- Compatible with Hermes cron jobs and agents

## Troubleshooting

### Playwright Issues
```bash
# Reinstall browsers
playwright install --force

# Check dependencies
playwright install-deps
```

### Selenium Issues
```bash
# Update driver
webdriver-manager clean
pip install --upgrade webdriver-manager
```

### Common Errors
- **Target page/frame closed**: Page navigated during operation - add waits
- **Element not found**: Selector changed - use more robust selectors
- **Timeout**: Increase timeout or check network conditions
- **Headless detection**: Some sites block headless - use `headless=False` for debugging

## Extending the Skill

### Adding New Extraction Methods
1. Add method to `ExtractionMethod` enum
2. Implement `_extract_{method}` in `DataExtractor`
3. Add to `_apply_rule` dispatcher

### Adding New Metrics
1. Add metric type to `MetricType` enum
2. Implement collection in `PerformanceMonitor`
3. Add to summary generation

### Custom Backend
1. Implement `PageNavigator` interface
2. Register in `BackendType` enum
3. Add to navigator factory