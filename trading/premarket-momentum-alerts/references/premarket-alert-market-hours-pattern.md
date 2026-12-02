# Premarket-Alert Silent During Market Hours Pattern

## Observed Behavior
When `premarket-alert.py` is executed outside its designated 4-10 AM ET window, it returns **no output** — even when quality setups exist in the broader market.

## Session Example: 2026-06-23 1:22 PM ET

### Premarket Script Response
```
$ python premarket-alert.py
(no output)
```
Script returns empty because current time (1:22 PM ET) fails the window check:
- Premarket: 4 AM - 9:30 AM ET
- Early market: 9:30 AM - 10 AM ET

### Market Hour Alternative Response
```
$ python top-gainers-realtime.py --min-change 10 --min-volume 100000

🚀 TOP 5 GAINERS — 📈 AFTERNOON
⏰ 01:22 PM ET | Tuesday

⭐ 1. NASDAQ:ATLN  +141.0%  $1.06  Vol: 308.3M  MCap: $34M  Float:24.4M
⭐ 2. NASDAQ:FCUV  +118.2%  $4.74  Vol: 68.0M  MCap: $1M   Float:1.7M
⭐ 3. NASDAQ:CIIT  +58.2%   $0.78  Vol: 138.8M Vol: $6M   Float:1.3M
⭐ 4. NASDAQ:HSCS  +53.1%   $2.71  Vol: 126.7M MCap: $9M   Float:3.1M
⭐ 5. NASDAQ:RDGT  +38.6%   $1.90  Vol: 88.3M  MCap: $2M   Float:884K
```

### Quality Setup Scores (using premarket scoring)
| Symbol | Price | Float | Volume | Score | Notes |
|--------|-------|-------|--------|-------|-------|
| FCUV | $4.74 | 1.7M | 68M | 60 | MICRO FLOAT + MASSIVE VOL + HUGE MOVE |
| CIIT | $0.78 | 1.3M | 138M | 60 | MICRO FLOAT + MASSIVE VOL + HUGE MOVE |
| HSCS | $2.71 | 3.1M | 126M | 55 | MICRO FLOAT + MASSIVE VOL + STRONG MOVE |
| RDGT | $1.90 | 884K | 88M | 50 | MICRO FLOAT + HIGH VOL + STRONG MOVE |
| GITS | $2.12 | 2.2M | 36M | 50 | ULTRA LOW + HIGH VOL + STRONG MOVE |

## Resolution
When `premarket-alert.py` is silent due to time-of-day, run `top-gainers-realtime.py` with stricter filters to identify quality setups during market hours. The scoring methodology remains identical.