---
name: browse-sh-yahoofinance-find-top-performing-stocks
description: Find top stocks via Yahoo Finance browse.sh skill.
version: 1.0.0
author: browse-sh
license: MIT
source: https://github.com/browse-sh/yahoofinance.com
tags: [finance, stocks, yahoo-finance, top-performers, market-data]
---

# Yahoo Finance - Find Top Performing Stocks

This skill provides the ability to find top performing stocks from Yahoo Finance using the browse.sh methodology.

## Usage

```bash
# The skill provides a function to fetch top performing stocks
# from Yahoo Finance's top performers page
```

## Function: find_top_performing_stocks

Fetches the current top performing stocks from Yahoo Finance.

### Parameters
- `limit` (optional): Number of top performers to return (default: 10)
- `period` (optional): Time period - "day", "week", "month", "year" (default: "day")

### Returns
Array of stock objects with:
- symbol
- name
- price
- change
- change_percent
- volume
- market_cap

## Example

```python
from skills.finance.browse_sh_yahoofinance_find_top_performing_stocks import find_top_performing_stocks

top_stocks = find_top_performing_stocks(limit=10, period="day")
for stock in top_stocks:
    print(f"{stock['symbol']}: {stock['change_percent']}%")
```