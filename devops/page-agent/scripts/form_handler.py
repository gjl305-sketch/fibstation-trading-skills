#!/usr/bin/env python3
"""
Form Handler - Automated form filling and submission.
Supports complex forms with validation, file uploads, and multi-step flows.
"""

import asyncio
import json
import sys
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict, field
from enum import Enum

from scripts.page_navigator import PageNavigator, BackendType


class InputType(Enum):
    TEXT = "text"
    PASSWORD = "password"
    EMAIL = "email"
    NUMBER = "number"
    TEL = "tel"
    URL = "url"
    SEARCH = "search"
    HIDDEN = "hidden"
    TEXTAREA = "textarea"
    SELECT = "select"
    CHECKBOX = "checkbox"
    RADIO = "radio"
    FILE = "file"
    DATE = "date"
    DATETIME = "datetime-local"
    MONTH = "month"
    WEEK = "week"
    TIME = "time"
    COLOR = "color"
    RANGE = "range"
    SUBMIT = "submit"
    BUTTON = "button"
    IMAGE = "image"
    RESET = "reset"


@dataclass
class FormField:
    name: str
    selector: str
    value: Any
    input_type: InputType = InputType.TEXT
    required: bool = False
    wait_before: float = 0  # seconds
    wait_after: float = 0
    validate_selector: Optional[str] = None  # Selector for validation error
    
    
@dataclass
class FormStep:
    """A step in a multi-step form."""
    name: str
    fields: List[FormField]
    submit_selector: Optional[str] = None
    next_step_selector: Optional[str] = None
    wait_after_submit: float = 2.0
    validate_success_selector: Optional[str] = None
    validate_error_selector: Optional[str] = None
    
    
@dataclass
class FormConfig:
    """Configuration for a form."""
    url: str
    steps: List[FormStep]
    initial_wait: float = 2.0
    form_selector: str = "form"
    
    
@dataclass
class FormResult:
    success: bool
    url: str
    step_results: List[Dict[str, Any]]
    final_url: str
    errors: List[str]
    submitted_data: Dict[str, Any]


class FormHandler:
    """Handles automated form filling and submission."""
    
    def __init__(self, navigator: PageNavigator):
        self.navigator = navigator
        self.config: Optional[FormConfig] = None
        
    def set_config(self, config: FormConfig):
        """Set form configuration."""
        self.config = config
        
    async def fill_and_submit(self, config: Optional[FormConfig] = None) -> FormResult:
        """Fill and submit a form based on configuration."""
        if config:
            self.config = config
            
        if not self.config:
            return FormResult(
                success=False,
                url="",
                step_results=[],
                final_url="",
                errors=["No form configuration provided"],
                submitted_data={}
            )
            
        errors = []
        step_results = []
        submitted_data = {}
        
        # Navigate to form URL
        nav_result = await self.navigator.navigate(self.config.url)
        if not nav_result.success:
            return FormResult(
                success=False,
                url=self.config.url,
                step_results=[],
                final_url=self.config.url,
                errors=[f"Navigation failed: {nav_result.error}"],
                submitted_data={}
            )
            
        # Wait for initial load
        await asyncio.sleep(self.config.initial_wait)
        
        # Process each step
        for i, step in enumerate(self.config.steps):
            step_result = await self._process_step(step, i)
            step_results.append(step_result)
            submitted_data.update(step_result.get("data", {}))
            errors.extend(step_result.get("errors", []))
            
            # Check if step failed
            if not step_result.get("success", False):
                break
                
        # Get final URL
        final_url = ""
        if self.navigator.backend == BackendType.PLAYWRIGHT:
            final_url = self.navigator._page.url
        else:
            final_url = self.navigator._driver.current_url
            
        return FormResult(
            success=len(errors) == 0,
            url=self.config.url,
            step_results=step_results,
            final_url=final_url,
            errors=errors,
            submitted_data=submitted_data
        )
        
    async def _process_step(self, step: FormStep, step_index: int) -> Dict[str, Any]:
        """Process a single form step."""
        errors = []
        data = {}
        
        # Wait for form to be ready
        await self.navigator.wait_for_selector(self.config.form_selector, timeout=10000)
        
        # Fill each field
        for field in step.fields:
            field_result = await self._fill_field(field)
            data[field.name] = field_result.get("value")
            if not field_result.get("success", False):
                errors.append(f"Field '{field.name}': {field_result.get('error', 'Unknown error')}")
                
        # Submit if submit selector provided
        if step.submit_selector:
            submit_success = await self.navigator.click(step.submit_selector)
            if not submit_success:
                errors.append(f"Failed to click submit: {step.submit_selector}")
            else:
                await asyncio.sleep(step.wait_after_submit)
                
        # Check for validation errors
        if step.validate_error_selector:
            error_text = await self.navigator.get_text(step.validate_error_selector)
            if error_text:
                errors.append(f"Validation error: {error_text}")
                
        # Check for success
        success_indicator = False
        if step.validate_success_selector:
            success_text = await self.navigator.get_text(step.validate_success_selector)
            success_indicator = success_text is not None
            
        # Click next step if multi-step
        if step.next_step_selector and not errors:
            next_success = await self.navigator.click(step.next_step_selector)
            if not next_success:
                errors.append(f"Failed to click next step: {step.next_step_selector}")
            else:
                await asyncio.sleep(1.0)
                
        return {
            "step": step.name,
            "index": step_index,
            "success": len(errors) == 0,
            "data": data,
            "errors": errors,
            "success_indicator": success_indicator
        }
        
    async def _fill_field(self, field: FormField) -> Dict[str, Any]:
        """Fill a single form field."""
        # Wait before filling
        if field.wait_before > 0:
            await asyncio.sleep(field.wait_before)
            
        # Wait for field to be present
        field_ready = await self.navigator.wait_for_selector(field.selector, timeout=10000)
        if not field_ready:
            return {
                "success": False,
                "value": None,
                "error": f"Field not found: {field.selector}"
            }
            
        # Fill based on input type
        success = False
        try:
            if field.input_type in [InputType.SELECT]:
                success = await self._select_option(field.selector, field.value)
            elif field.input_type in [InputType.CHECKBOX, InputType.RADIO]:
                success = await self._set_checkbox_radio(field.selector, field.value, field.input_type)
            elif field.input_type == InputType.FILE:
                success = await self._upload_file(field.selector, field.value)
            elif field.input_type == InputType.TEXTAREA:
                success = await self.navigator.fill(field.selector, str(field.value))
            else:
                # Default text input
                success = await self.navigator.fill(field.selector, str(field.value))
        except Exception as e:
            return {
                "success": False,
                "value": field.value,
                "error": str(e)
            }
            
        # Wait after filling
        if field.wait_after > 0:
            await asyncio.sleep(field.wait_after)
            
        # Validate if selector provided
        if success and field.validate_selector:
            error_text = await self.navigator.get_text(field.validate_selector)
            if error_text:
                return {
                    "success": False,
                    "value": field.value,
                    "error": f"Validation error: {error_text}"
                }
                
        return {
            "success": success,
            "value": field.value,
            "error": None if success else "Fill failed"
        }
        
    async def _select_option(self, selector: str, value: Union[str, List[str]]) -> bool:
        """Select option(s) from a dropdown."""
        try:
            if self.navigator.backend == BackendType.PLAYWRIGHT:
                if isinstance(value, list):
                    await self.navigator._page.select_option(selector, value)
                else:
                    await self.navigator._page.select_option(selector, value)
            else:
                from selenium.webdriver.support.ui import Select
                from selenium.webdriver.common.by import By
                from selenium.webdriver.support.ui import WebDriverWait
                from selenium.webdriver.support import expected_conditions as EC
                
                element = WebDriverWait(self.navigator._driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                )
                select = Select(element)
                if isinstance(value, list):
                    for v in value:
                        select.select_by_visible_text(v)
                else:
                    select.select_by_visible_text(value)
            return True
        except Exception:
            return False
            
    async def _set_checkbox_radio(self, selector: str, value: bool, input_type: InputType) -> bool:
        """Set checkbox or radio button."""
        try:
            if self.navigator.backend == BackendType.PLAYWRIGHT:
                element = await self.navigator._page.query_selector(selector)
                if element:
                    is_checked = await element.is_checked()
                    if is_checked != value:
                        await element.click()
            else:
                from selenium.webdriver.common.by import By
                from selenium.webdriver.support.ui import WebDriverWait
                from selenium.webdriver.support import expected_conditions as EC
                
                element = WebDriverWait(self.navigator._driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                )
                is_selected = element.is_selected()
                if is_selected != value:
                    element.click()
            return True
        except Exception:
            return False
            
    async def _upload_file(self, selector: str, file_path: Union[str, List[str]]) -> bool:
        """Upload file(s)."""
        try:
            if isinstance(file_path, str):
                file_path = [file_path]
                
            if self.navigator.backend == BackendType.PLAYWRIGHT:
                await self.navigator._page.set_input_files(selector, file_path)
            else:
                from selenium.webdriver.common.by import By
                from selenium.webdriver.support.ui import WebDriverWait
                from selenium.webdriver.support import expected_conditions as EC
                
                element = WebDriverWait(self.navigator._driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                )
                # For multiple files, join with newline
                element.send_keys("\n".join(file_path))
            return True
        except Exception:
            return False


# Common form configurations
COMMON_FORMS = {
    "login": FormConfig(
        url="{url}",
        steps=[
            FormStep(
                name="credentials",
                fields=[
                    FormField("username", "input[type='email'], input[name='username'], input[name='email']", "{username}", InputType.EMAIL),
                    FormField("password", "input[type='password'], input[name='password']", "{password}", InputType.PASSWORD),
                ],
                submit_selector="button[type='submit'], input[type='submit'], .login-btn",
                validate_error_selector=".error, .alert-error, .invalid-feedback",
                validate_success_selector=".dashboard, .welcome, .user-menu"
            )
        ]
    ),
    "contact": FormConfig(
        url="{url}",
        steps=[
            FormStep(
                name="contact_info",
                fields=[
                    FormField("name", "input[name='name'], input[name='full_name']", "{name}"),
                    FormField("email", "input[name='email'], input[type='email']", "{email}", InputType.EMAIL),
                    FormField("subject", "input[name='subject'], select[name='subject']", "{subject}"),
                    FormField("message", "textarea[name='message'], textarea[name='body']", "{message}", InputType.TEXTAREA),
                ],
                submit_selector="button[type='submit'], input[type='submit'], .submit-btn",
                validate_error_selector=".error, .alert-danger",
                validate_success_selector=".success, .thank-you, .confirmation"
            )
        ]
    ),
    "search": FormConfig(
        url="{url}",
        steps=[
            FormStep(
                name="search",
                fields=[
                    FormField("query", "input[type='search'], input[name='q'], input[name='query'], .search-input", "{query}"),
                ],
                submit_selector="button[type='submit'], .search-btn, .search-submit",
                wait_after_submit=2.0
            )
        ]
    ),
}


async def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Form Handler')
    parser.add_argument('--url', required=True, help='Form URL')
    parser.add_argument('--form', choices=list(COMMON_FORMS.keys()), help='Predefined form type')
    parser.add_argument('--config', help='Path to JSON config file')
    parser.add_argument('--backend', choices=['playwright', 'selenium'], default='playwright')
    parser.add_argument('--headless', action='store_true', default=True)
    parser.add_argument('--output', help='Output file (JSON)')
    
    # Form field values
    parser.add_argument('--username', help='Username/email')
    parser.add_argument('--password', help='Password')
    parser.add_argument('--name', help='Full name')
    parser.add_argument('--email', help='Email address')
    parser.add_argument('--subject', help='Subject')
    parser.add_argument('--message', help='Message body')
    parser.add_argument('--query', help='Search query')
    
    args = parser.parse_args()
    
    backend = BackendType.PLAYWRIGHT if args.backend == 'playwright' else BackendType.SELENIUM
    
    # Load form config
    if args.config:
        with open(args.config) as f:
            config_data = json.load(f)
        config = FormConfig(**config_data)
    elif args.form and args.form in COMMON_FORMS:
        config = COMMON_FORMS[args.form]
        # Replace placeholders
        config.url = config.url.replace("{url}", args.url)
        for step in config.steps:
            for field in step.fields:
                if field.value == "{username}":
                    field.value = args.username or ""
                elif field.value == "{password}":
                    field.value = args.password or ""
                elif field.value == "{name}":
                    field.value = args.name or ""
                elif field.value == "{email}":
                    field.value = args.email or ""
                elif field.value == "{subject}":
                    field.value = args.subject or ""
                elif field.value == "{message}":
                    field.value = args.message or ""
                elif field.value == "{query}":
                    field.value = args.query or ""
    else:
        print("Error: Must specify --form or --config")
        sys.exit(1)
        
    async with PageNavigator(backend=backend, headless=args.headless) as nav:
        handler = FormHandler(nav)
        result = await handler.fill_and_submit(config)
        
        output = asdict(result)
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(output, f, indent=2)
            print(f"Results saved to {args.output}")
        else:
            print(json.dumps(output, indent=2))


if __name__ == '__main__':
    asyncio.run(main())