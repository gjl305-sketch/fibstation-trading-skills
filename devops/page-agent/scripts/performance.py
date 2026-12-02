#!/usr/bin/env python3
"""
Performance Metrics - Collect and analyze page performance metrics.
Supports Core Web Vitals, resource timing, navigation timing, and custom metrics.
"""

import asyncio
import json
import sys
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path

from scripts.page_navigator import PageNavigator, BackendType


class MetricType(Enum):
    NAVIGATION = "navigation"
    RESOURCE = "resource"
    PAINT = "paint"
    LAYOUT_SHIFT = "layout_shift"
    FIRST_INPUT = "first_input"
    LARGEST_CONTENTFUL_PAINT = "largest_contentful_paint"
    CUSTOM = "custom"


@dataclass
class PerformanceMetric:
    name: str
    value: float
    unit: str  # ms, bytes, count
    metric_type: MetricType
    description: str = ""


@dataclass
class PerformanceResult:
    url: str
    success: bool
    metrics: List[PerformanceMetric]
    summary: Dict[str, Any]
    error: Optional[str] = None


class PerformanceMonitor:
    """Collect and analyze page performance metrics."""
    
    def __init__(self, navigator: PageNavigator):
        self.navigator = navigator
        
    async def collect_metrics(self, url: str, wait_for_load: bool = True, 
                              custom_scripts: Optional[List[str]] = None) -> PerformanceResult:
        """Collect performance metrics for a URL."""
        # Navigate to URL
        nav_result = await self.navigator.navigate(url)
        if not nav_result.success:
            return PerformanceResult(
                url=url,
                success=False,
                metrics=[],
                summary={},
                error=f"Navigation failed: {nav_result.error}"
            )
            
        # Wait for page to fully load
        if wait_for_load:
            await asyncio.sleep(3.0)
            
        # Collect metrics
        metrics = []
        
        # Navigation Timing
        nav_metrics = await self._get_navigation_timing()
        metrics.extend(nav_metrics)
        
        # Resource Timing
        resource_metrics = await self._get_resource_timing()
        metrics.extend(resource_metrics)
        
        # Paint Timing
        paint_metrics = await self._get_paint_timing()
        metrics.extend(paint_metrics)
        
        # Core Web Vitals
        cwv_metrics = await self._get_core_web_vitals()
        metrics.extend(cwv_metrics)
        
        # Custom metrics
        if custom_scripts:
            custom_metrics = await self._run_custom_scripts(custom_scripts)
            metrics.extend(custom_metrics)
            
        # Generate summary
        summary = self._generate_summary(metrics)
        
        return PerformanceResult(
            url=url,
            success=True,
            metrics=metrics,
            summary=summary
        )
        
    async def _get_navigation_timing(self) -> List[PerformanceMetric]:
        """Get Navigation Timing API metrics."""
        script = """
        () => {
            const timing = performance.timing;
            const nav = performance.navigation;
            return {
                // Page load timing
                dns_lookup: timing.domainLookupEnd - timing.domainLookupStart,
                tcp_connection: timing.connectEnd - timing.connectStart,
                tls_handshake: timing.secureConnectionStart > 0 ? timing.connectEnd - timing.secureConnectionStart : 0,
                request_response: timing.responseEnd - timing.requestStart,
                dom_loading: timing.domLoading - timing.navigationStart,
                dom_interactive: timing.domInteractive - timing.navigationStart,
                dom_complete: timing.domComplete - timing.navigationStart,
                load_event: timing.loadEventEnd - timing.loadEventStart,
                // Total page load
                page_load: timing.loadEventEnd - timing.navigationStart,
                // Navigation type
                nav_type: nav.type,
                redirect_count: nav.redirectCount
            };
        }
        """
        result = await self.navigator.evaluate(script)
        if not result:
            return []
            
        metrics = []
        for name, value in result.items():
            if isinstance(value, (int, float)) and value > 0:
                unit = "ms" if name != "nav_type" and name != "redirect_count" else "count"
                metrics.append(PerformanceMetric(
                    name=f"navigation.{name}",
                    value=float(value),
                    unit=unit,
                    metric_type=MetricType.NAVIGATION,
                    description=f"Navigation timing: {name}"
                ))
        return metrics
        
    async def _get_resource_timing(self) -> List[PerformanceMetric]:
        """Get Resource Timing API metrics."""
        script = """
        () => {
            const resources = performance.getEntriesByType('resource');
            const stats = {
                total_resources: resources.length,
                total_transfer_size: 0,
                total_encoded_size: 0,
                total_duration: 0,
                by_type: {},
                slowest: [],
                largest: []
            };
            
            resources.forEach(r => {
                stats.total_transfer_size += r.transferSize || 0;
                stats.total_encoded_size += r.encodedBodySize || 0;
                stats.total_duration += r.duration || 0;
                
                const type = r.initiatorType || 'other';
                if (!stats.by_type[type]) {
                    stats.by_type[type] = { count: 0, total_size: 0, total_duration: 0 };
                }
                stats.by_type[type].count++;
                stats.by_type[type].total_size += r.transferSize || 0;
                stats.by_type[type].total_duration += r.duration || 0;
                
                // Track slowest
                stats.slowest.push({ name: r.name, duration: r.duration, type: type });
                // Track largest
                stats.largest.push({ name: r.name, size: r.transferSize || 0, type: type });
            });
            
            // Sort and take top 10
            stats.slowest.sort((a, b) => b.duration - a.duration);
            stats.slowest = stats.slowest.slice(0, 10);
            
            stats.largest.sort((a, b) => b.size - a.size);
            stats.largest = stats.largest.slice(0, 10);
            
            return stats;
        }
        """
        result = await self.navigator.evaluate(script)
        if not result:
            return []
            
        metrics = [
            PerformanceMetric("resource.total_count", result["total_resources"], "count", MetricType.RESOURCE),
            PerformanceMetric("resource.total_transfer_size", result["total_transfer_size"], "bytes", MetricType.RESOURCE),
            PerformanceMetric("resource.total_encoded_size", result["total_encoded_size"], "bytes", MetricType.RESOURCE),
            PerformanceMetric("resource.avg_duration", result["total_duration"] / max(result["total_resources"], 1), "ms", MetricType.RESOURCE),
        ]
        
        # Add by-type metrics
        for rtype, stats in result["by_type"].items():
            metrics.append(PerformanceMetric(
                f"resource.type.{rtype}.count", stats["count"], "count", MetricType.RESOURCE
            ))
            metrics.append(PerformanceMetric(
                f"resource.type.{rtype}.total_size", stats["total_size"], "bytes", MetricType.RESOURCE
            ))
            metrics.append(PerformanceMetric(
                f"resource.type.{rtype}.avg_duration", 
                stats["total_duration"] / max(stats["count"], 1), "ms", MetricType.RESOURCE
            ))
            
        return metrics
        
    async def _get_paint_timing(self) -> List[PerformanceMetric]:
        """Get Paint Timing API metrics."""
        script = """
        () => {
            const paint = performance.getEntriesByType('paint');
            const result = {};
            paint.forEach(p => {
                result[p.name.replace('-', '_')] = p.startTime;
            });
            return result;
        }
        """
        result = await self.navigator.evaluate(script)
        if not result:
            return []
            
        metrics = []
        for name, value in result.items():
            metrics.append(PerformanceMetric(
                name=f"paint.{name}",
                value=float(value),
                unit="ms",
                metric_type=MetricType.PAINT,
                description=f"Paint timing: {name}"
            ))
        return metrics
        
    async def _get_core_web_vitals(self) -> List[PerformanceMetric]:
        """Get Core Web Vitals (LCP, FID, CLS)."""
        script = """
        () => {
            return new Promise((resolve) => {
                const vitals = {};
                
                // LCP
                try {
                    const lcpEntries = performance.getEntriesByType('largest-contentful-paint');
                    if (lcpEntries.length > 0) {
                        const lastEntry = lcpEntries[lcpEntries.length - 1];
                        vitals.lcp = lastEntry.startTime;
                        vitals.lcp_element = lastEntry.element ? lastEntry.element.tagName : 'unknown';
                        vitals.lcp_url = lastEntry.url;
                    }
                } catch (e) {}
                
                // FID - need to measure from first input
                try {
                    const fidEntries = performance.getEntriesByType('first-input');
                    if (fidEntries.length > 0) {
                        const firstInput = fidEntries[0];
                        vitals.fid = firstInput.processingStart - firstInput.startTime;
                        vitals.fid_target = firstInput.target ? firstInput.target.tagName : 'unknown';
                    }
                } catch (e) {}
                
                // CLS
                try {
                    let clsValue = 0;
                    let clsEntries = [];
                    const observer = new PerformanceObserver((list) => {
                        for (const entry of list.getEntries()) {
                            if (!entry.hadRecentInput) {
                                clsValue += entry.value;
                                clsEntries.push({
                                    value: entry.value,
                                    sources: entry.sources ? entry.sources.map(s => s.node ? s.node.tagName : 'unknown') : []
                                });
                            }
                        }
                    });
                    observer.observe({ type: 'layout-shift', buffered: true });
                    // Give it a moment to collect
                    setTimeout(() => {
                        vitals.cls = clsValue;
                        vitals.cls_entries = clsEntries.length;
                        vitals.cls_details = clsEntries.slice(-5);
                        resolve(vitals);
                    }, 100);
                } catch (e) {
                    resolve(vitals);
                }
            });
        }
        """
        # Note: This script is more complex for CWV. Let's use a simpler approach.
        simple_script = """
        () => {
            const result = {};
            // LCP
            const lcpEntries = performance.getEntriesByType('largest-contentful-paint');
            if (lcpEntries.length > 0) {
                result.lcp = lcpEntries[lcpEntries.length - 1].startTime;
            }
            // FID (if available)
            const fidEntries = performance.getEntriesByType('first-input');
            if (fidEntries.length > 0) {
                result.fid = fidEntries[0].processingStart - fidEntries[0].startTime;
            }
            // CLS (buffered)
            const clsEntries = performance.getEntriesByType('layout-shift');
            let cls = 0;
            clsEntries.forEach(e => { if (!e.hadRecentInput) cls += e.value; });
            result.cls = cls;
            return result;
        }
        """
        result = await self.navigator.evaluate(simple_script)
        if not result:
            return []
            
        metrics = []
        cwv_mapping = {
            "lcp": (MetricType.LARGEST_CONTENTFUL_PAINT, "Largest Contentful Paint"),
            "fid": (MetricType.FIRST_INPUT, "First Input Delay"),
            "cls": (MetricType.LAYOUT_SHIFT, "Cumulative Layout Shift")
        }
        
        for name, (mtype, desc) in cwv_mapping.items():
            if name in result and result[name] is not None:
                unit = "ms" if name in ["lcp", "fid"] else "score"
                metrics.append(PerformanceMetric(
                    name=f"cwv.{name}",
                    value=float(result[name]),
                    unit=unit,
                    metric_type=mtype,
                    description=f"Core Web Vital: {desc}"
                ))
        return metrics
        
    async def _run_custom_scripts(self, scripts: List[str]) -> List[PerformanceMetric]:
        """Run custom JavaScript and extract numeric metrics."""
        metrics = []
        for i, script in enumerate(scripts):
            try:
                result = await self.navigator.evaluate(script)
                if isinstance(result, (int, float)):
                    metrics.append(PerformanceMetric(
                        name=f"custom.script_{i}",
                        value=float(result),
                        unit="value",
                        metric_type=MetricType.CUSTOM
                    ))
                elif isinstance(result, dict):
                    for k, v in result.items():
                        if isinstance(v, (int, float)):
                            metrics.append(PerformanceMetric(
                                name=f"custom.script_{i}.{k}",
                                value=float(v),
                                unit="value",
                                metric_type=MetricType.CUSTOM
                            ))
            except Exception:
                continue
        return metrics
        
    def _generate_summary(self, metrics: List[PerformanceMetric]) -> Dict[str, Any]:
        """Generate a summary from metrics."""
        summary = {
            "total_metrics": len(metrics),
            "by_type": {},
            "key_metrics": {}
        }
        
        for m in metrics:
            if m.metric_type.value not in summary["by_type"]:
                summary["by_type"][m.metric_type.value] = 0
            summary["by_type"][m.metric_type.value] += 1
            
            # Track key metrics
            if "navigation.page_load" in m.name:
                summary["key_metrics"]["page_load_ms"] = m.value
            elif "cwv.lcp" in m.name:
                summary["key_metrics"]["lcp_ms"] = m.value
            elif "cwv.fid" in m.name:
                summary["key_metrics"]["fid_ms"] = m.value
            elif "cwv.cls" in m.name:
                summary["key_metrics"]["cls_score"] = m.value
            elif "paint.first_contentful_paint" in m.name:
                summary["key_metrics"]["fcp_ms"] = m.value
            elif "resource.total_transfer_size" in m.name:
                summary["key_metrics"]["total_transfer_bytes"] = m.value
                
        return summary


async def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Performance Metrics Collector')
    parser.add_argument('--url', required=True, help='URL to analyze')
    parser.add_argument('--output', help='Output file (JSON)')
    parser.add_argument('--backend', choices=['playwright', 'selenium'], default='playwright')
    parser.add_argument('--headless', action='store_true', default=True)
    parser.add_argument('--wait', action='store_true', default=True, help='Wait for full load')
    parser.add_argument('--custom-script', action='append', help='Custom JS to run (can repeat)')
    
    args = parser.parse_args()
    
    backend = BackendType.PLAYWRIGHT if args.backend == 'playwright' else BackendType.SELENIUM
    
    async with PageNavigator(backend=backend, headless=args.headless) as nav:
        monitor = PerformanceMonitor(nav)
        result = await monitor.collect_metrics(args.url, wait_for_load=args.wait, custom_scripts=args.custom_script)
        
        output = asdict(result)
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(output, f, indent=2)
            print(f"Results saved to {args.output}")
        else:
            print(json.dumps(output, indent=2))


if __name__ == '__main__':
    asyncio.run(main())