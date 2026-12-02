# Browser Fallback: Interactive Testing via CDP

When browser_* tools fail on a JS SPA, use local Chrome headless + CDP for FULL interactive testing (navigation, clicks, keyboard, screenshots, console errors).

## Launch Chrome Headless (background process)
Windows: "C:\Program Files\Google\Chrome\Application\chrome.exe" --no-sandbox --headless --disable-gpu --remote-debugging-port=19230 --user-data-dir=/tmp/chrome-qa-fresh --disable-dev-shm-usage "about:blank"

## Verify: curl -s http://127.0.0.1:19230/json/version
Get page WS URL from: curl -s http://127.0.0.1:19230/json/list

## Write Python script to a file (NOT inline -- escaping issues with JS in Python strings)
Use write_file to create a .py file, then python3 it.

## Key operations via CDP websocket:
- Navigate: Page.navigate + asyncio.sleep(4) for React render
- Click by text: Runtime.evaluate with querySelectorAll loop
- Type (REACT-SAFE): Input.dispatchKeyEvent keyDown->char->keyUp per character
- Get text: Runtime.evaluate innerText on #root
- Screenshot: Page.captureScreenshot -> base64 decode -> file
- Console errors: Console.enable + Runtime.enable, collect messages during navigation

## CRITICAL: React Synthetic Events
dispatchEvent does NOT trigger React onChange. Always use Input.dispatchKeyEvent for typing.
Verified: dispatchEvent leaves button disabled in React 18.3.1; dispatchKeyEvent works.

## Static analysis (curl) finds: routes, hardcoded data, headers.
## CDP interactive finds: all of the above PLUS navigation, clicks, forms, screenshots, console errors.

## Example: 2026-05-31 hermes-trading.gjl305.workers.dev -- Browserbase crashed, used local Chrome CDP instead. Full interactive testing of all 6 pages, 4 filter filters, chat. Found network error on /markets page.