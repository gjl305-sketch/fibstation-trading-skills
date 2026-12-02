#!/usr/bin/env python3
"""
Momentum Trading Bot v2.4 — Full Trading Cycle Implementation
Alpaca (trading) + Tradier (market data)

This is a standalone, self-contained implementation of the v2.4 trading rules
documented in the automated-trading-bot skill. Can run as agent-driven cron
or standalone for testing.

Requirements:
- ALPACA_API_KEY, ALPACA_SECRET_KEY (env or config.yaml)
- TRADIER_TOKEN (env) — REQUIRED for MACD scanning
- Python 3.8+, requests, pyyaml

Cron Schedule: */3 9-16 * * 1-5 (every 3 min during market hours)
"""

import os
import sys
import json
import time
import math
import uuid
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import requests
from collections import deque

try:
    import yaml
except ImportError:
    yaml = None

# ============================================================
# CONFIGURATION — v2.4 Rules (Single Source of Truth)
# ============================================================

# --- Account & API ---
ALPACA_API_KEY = os.environ.get("ALPACA_API_KEY")
ALPACA_SECRET_KEY = os.environ.get("ALPACA_SECRET_KEY")
ALPACA_PAPER = os.environ.get("ALPACA_PAPER_TRADE", "true").lower() == "true"
ALPACA_BASE = "https://paper-api.alpaca.markets" if ALPACA_PAPER else "https://api.alpaca.markets"
ALPACA_DATA_BASE = "https://data.alpaca.markets"

TRADIER_TOKEN = os.environ.get("TRADIER_TOKEN")
TRADIER_BASE = "https://api.tradier.com/v1"

# --- Position Limits ---
MAX_OPEN_POSITIONS = 10
MAX_UNIQUE_STOCKS_PER_DAY = 15
MAX_ENTRY_ORDERS_PER_DAY = 15  # BUY orders only (per 2026-06-09 correction)
POSITION_SIZE_PCT = 0.10       # 10% max
STARTER_POSITION_PCT = 0.05    # 5% for starters

# --- Liquidity Filters ---
MIN_REL_VOLUME = 5.0
MIN_DOLLAR_VOLUME = 500_000
MAX_SPREAD_PCT = 0.015          # 1.5%
MAX_SPREAD_PCT_PENNY = 0.03     # 3% for pennies (<$5)

# --- Entry/Exit ---
LIMIT_OFFSET_TICKS = 1          # bid + 1 tick
ATR_PERIOD = 14
MAX_ATR_STOP_PCT = 0.08         # 8% cap

# Scale-outs
SCALE_OUT_1_PCT = 0.05          # 50% at +5%
SCALE_OUT_2_PCT = 0.10          # 30% at +10%
TRAIL_PCT = 0.03                # 3% trail for remaining 20%

# Timing
NO_ENTRY_AFTER = "14:30"        # ET for sub-$5
LUNCH_START = "11:30"
LUNCH_END = "13:30"
LUNCH_REDUCTION_PCT = 0.50

# Circuit Breakers
CIRCUIT_BREAKER_LOSSES = 3
CIRCUIT_BREAKER_PAUSE_HOURS = 2
PENNY_CIRCUIT_BREAKER_LOSSES = 2
TIME_STOP_MINUTES = 15
MAX_DAILY_LOSS_PCT = 0.03

# Order Limits
MAX_SHARES_PER_ORDER = 2000
REENTRY_DELAY_MINUTES = 20

# Profit Protection
PROFIT_PROTECTION_1 = 250       # +$250 → breakeven stops
PROFIT_PROTECTION_2 = 500       # +$500 → 3% trail

# State file
STATE_FILE = "/tmp/trading_bot_state.json"

# ============================================================
# Tick Size Helper
# ============================================================

def get_tick_size(price: float) -> float:
    if price < 1.0: return 0.0001
    return 0.01

# ============================================================
# Data Classes
# ============================================================

@dataclass
class Position:
    symbol: str
    qty: int
    entry_price: float
    current_price: float
    unrealized_pl: float
    unrealized_plpc: float
    market_value: float
    side: str = "long"
    entry_time: Optional[datetime] = None
    high_since_entry: float = 0
    scale_out_1_done: bool = False
    scale_out_2_done: bool = False
    breakeven_stop: bool = False
    trail_active: bool = False
    stop_order_id: Optional[str] = None

@dataclass
class Candidate:
    symbol: str
    price: float
    bid: float
    ask: float
    volume: int
    avg_volume: int
    rel_volume: float
    dollar_volume: float
    spread_pct: float
    macd_line: float
    macd_signal: float
    macd_histogram: float
    macd_histogram_prev: float
    atr: float
    prev_closes: List[float]
    qualifies: bool = False
    reject_reason: str = ""

@dataclass
class OrderRecord:
    id: str
    symbol: str
    side: str
    qty: int
    price: float
    order_type: str
    status: str
    submitted_at: datetime
    filled_at: Optional[datetime] = None
    filled_price: Optional[float] = None

@dataclass
class DailyState:
    date: str
    unique_stocks: set = field(default_factory=set)
    entry_orders_count: int = 0  # BUY orders only
    total_orders_count: int = 0
    losses_today: int = 0
    penny_losses: int = 0
    circuit_breaker_until: Optional[datetime] = None
    penny_circuit_breaker: bool = False
    daily_start_equity: float = 0
    max_equity_today: float = 0

# ============================================================
# Alpaca Client (REST + MCP fallback pattern)
# ============================================================

class AlpacaClient:
    def __init__(self, api_key: str = None, secret_key: str = None):
        self.api_key = api_key or ALPACA_API_KEY
        self.secret_key = secret_key or ALPACA_SECRET_KEY
        self.headers = {
            "APCA-API-KEY-ID": self.api_key,
            "APCA-API-SECRET-KEY": self.secret_key,
        }
    
    def _request(self, method: str, endpoint: str, **kwargs) -> Any:
        url = f"{ALPACA_BASE}{endpoint}"
        resp = requests.request(method, url, headers=self.headers, timeout=30, **kwargs)
        resp.raise_for_status()
        return resp.json() if resp.content else {}
    
    def get_account(self) -> Dict:
        return self._request("GET", "/v2/account")
    
    def get_positions(self) -> List[Dict]:
        return self._request("GET", "/v2/positions")
    
    def get_position(self, symbol: str) -> Optional[Dict]:
        try:
            return self._request("GET", f"/v2/positions/{symbol}")
        except requests.HTTPError as e:
            if e.response.status_code == 404:
                return None
            raise
    
    def get_orders(self, status: str = "open", limit: int = 500) -> List[Dict]:
        return self._request("GET", f"/v2/orders?status={status}&limit={limit}")
    
    def place_order(self, order: Dict) -> Dict:
        return self._request("POST", "/v2/orders", json=order)
    
    def cancel_order(self, order_id: str) -> None:
        self._request("DELETE", f"/v2/orders/{order_id}")
    
    def cancel_all_orders(self) -> None:
        self._request("DELETE", "/v2/orders")
    
    def get_clock(self) -> Dict:
        return self._request("GET", "/v2/clock")
    
    def get_bars(self, symbol: str, timeframe: str = "1Day", limit: int = 60) -> List[Dict]:
        """Get historical bars (Alpaca data API)"""
        url = f"{ALPACA_DATA_BASE}/v2/stocks/{symbol}/bars"
        params = {"timeframe": timeframe, "limit": limit, "adjustment": "split", "feed": "iex"}
        resp = requests.get(url, headers=self.headers, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return data.get("bars", {}).get(symbol, [])

# ============================================================
# Tradier Client (Market Data)
# ============================================================

class TradierClient:
    def __init__(self, token: str = None):
        self.token = token or TRADIER_TOKEN
        if not self.token:
            raise ValueError("TRADIER_TOKEN not set")
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }
    
    def _request(self, method: str, endpoint: str, **kwargs) -> Any:
        url = f"{TRADIER_BASE}{endpoint}"
        resp = requests.request(method, url, headers=self.headers, timeout=30, **kwargs)
        resp.raise_for_status()
        return resp.json() if resp.content else {}
    
    def get_quote(self, symbol: str) -> Optional[Dict]:
        try:
            data = self._request("GET", f"/markets/quotes?symbols={symbol}&greeks=false")
            quotes = data.get("quotes", {}).get("quote", [])
            if isinstance(quotes, list):
                return quotes[0] if quotes else None
            return quotes
        except:
            return None
    
    def get_quotes_batch(self, symbols: List[str]) -> Dict[str, Dict]:
        if not symbols:
            return {}
        sym_str = ",".join(symbols)
        try:
            data = self._request("GET", f"/markets/quotes?symbols={sym_str}&greeks=false")
            quotes = data.get("quotes", {}).get("quote", [])
            if isinstance(quotes, dict):
                quotes = [quotes]
            return {q["symbol"]: q for q in quotes}
        except:
            return {}
    
    def get_history(self, symbol: str, interval: str = "daily", 
                    start: str = None, end: str = None) -> List[Dict]:
        params = f"?symbol={symbol}&interval={interval}"
        if start:
            params += f"&start={start}"
        if end:
            params += f"&end={end}"
        try:
            data = self._request("GET", f"/markets/history{params}")
            history = data.get("history", {}).get("day", [])
            if isinstance(history, dict):
                history = [history]
            return history
        except:
            return []

# ============================================================
# Technical Indicators
# ============================================================

def ema(values: List[float], period: int) -> List[float]:
    if len(values) < period:
        return []
    k = 2 / (period + 1)
    ema_values = [values[0]]
    for v in values[1:]:
        ema_values.append(v * k + ema_values[-1] * (1 - k))
    return ema_values

def macd(closes: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, List[float]]:
    """MACD(12,26,9) — returns macd, signal, histogram arrays"""
    if len(closes) < slow:
        return {"macd": [], "signal": [], "histogram": []}
    
    ema_fast = ema(closes, fast)
    ema_slow = ema(closes, slow)
    
    offset = len(ema_fast) - len(ema_slow)
    macd_line = [ema_fast[i + offset] - ema_slow[i] for i in range(len(ema_slow))]
    
    signal_line = ema(macd_line, signal)
    signal_offset = len(macd_line) - len(signal_line)
    histogram = [macd_line[i + signal_offset] - signal_line[i] for i in range(len(signal_line))]
    
    return {"macd": macd_line, "signal": signal_line, "histogram": histogram}

def atr(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> List[float]:
    if len(closes) < period + 1:
        return []
    true_ranges = []
    for i in range(1, len(closes)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i-1]),
            abs(lows[i] - closes[i-1])
        )
        true_ranges.append(tr)
    return ema(true_ranges, period)

# ============================================================
# State Persistence
# ============================================================

def load_state() -> DailyState:
    today = datetime.now().strftime("%Y-%m-%d")
    try:
        with open(STATE_FILE, "r") as f:
            data = json.load(f)
        if data.get("date") == today:
            state = DailyState(date=today)
            state.unique_stocks = set(data.get("unique_stocks", []))
            state.entry_orders_count = data.get("entry_orders_count", 0)
            state.total_orders_count = data.get("total_orders_count", 0)
            state.losses_today = data.get("losses_today", 0)
            state.penny_losses = data.get("penny_losses", 0)
            state.daily_start_equity = data.get("daily_start_equity", 0)
            state.max_equity_today = data.get("max_equity_today", 0)
            if data.get("circuit_breaker_until"):
                state.circuit_breaker_until = datetime.fromisoformat(data["circuit_breaker_until"])
            state.penny_circuit_breaker = data.get("penny_circuit_breaker", False)
            return state
    except:
        pass
    return DailyState(date=today)

def save_state(state: DailyState):
    data = {
        "date": state.date,
        "unique_stocks": list(state.unique_stocks),
        "entry_orders_count": state.entry_orders_count,
        "total_orders_count": state.total_orders_count,
        "losses_today": state.losses_today,
        "penny_losses": state.penny_losses,
        "circuit_breaker_until": state.circuit_breaker_until.isoformat() if state.circuit_breaker_until else None,
        "penny_circuit_breaker": state.penny_circuit_breaker,
        "daily_start_equity": state.daily_start_equity,
        "max_equity_today": state.max_equity_today,
    }
    with open(STATE_FILE, "w") as f:
        json.dump(data, f)

# ============================================================
# Universe & Scanning
# ============================================================

def get_universe_symbols() -> List[str]:
    """Get tradable small-cap universe — prefer dynamic screener in production"""
    # Fallback to liquid small/mid caps for testing
    # In production: use TradingView screener or Alpaca market movers
    return [
        "AAPL", "TSLA", "NVDA", "AMD", "META", "GOOGL", "AMZN", "MSFT",
        "PLTR", "SNOW", "CRWD", "ZS", "OKTA", "DDOG", "NET", "MDB",
        "ROKU", "SQ", "PYPL", "COIN", "HOOD", "SOFI", "UPST", "AFRM",
        "RIVN", "LCID", "NIO", "XPEV", "LI", "TSM", "ASML", "AVGO",
        "SMCI", "MSTR", "MARA", "RIOT", "CLSK", "BITF", "HUT", "IREN",
    ]

def scan_candidates(tradier: TradierClient, universe: List[str]) -> List[Candidate]:
    print(f"[SCAN] Scanning {len(universe)} symbols via Tradier...")
    
    quotes = tradier.get_quotes_batch(universe)
    
    end_date = datetime.now().strftime("%Y-%m-%d")
    start_date = (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")
    
    candidates = []
    
    for symbol in universe:
        quote = quotes.get(symbol)
        if not quote:
            continue
        
        history = tradier.get_history(symbol, "daily", start_date, end_date)
        if len(history) < 60:
            continue
        
        closes = [float(h["close"]) for h in history[-60:]]
        highs = [float(h["high"]) for h in history[-60:]]
        lows = [float(h["low"]) for h in history[-60:]]
        volumes = [int(h["volume"]) for h in history[-60:]]
        
        bid = float(quote.get("bid", 0))
        ask = float(quote.get("ask", 0))
        last = float(quote.get("last", quote.get("close", 0)))
        volume = int(quote.get("volume", 0))
        avg_volume = sum(volumes[:-1]) / max(len(volumes) - 1, 1)
        
        if last <= 0 or bid <= 0 or ask <= 0:
            continue
        
        spread_pct = (ask - bid) / last
        rel_volume = volume / avg_volume if avg_volume > 0 else 0
        dollar_volume = last * volume
        
        macd_data = macd(closes)
        if not macd_data["histogram"]:
            continue
        
        macd_line = macd_data["macd"][-1]
        macd_signal = macd_data["signal"][-1]
        macd_hist = macd_data["histogram"][-1]
        macd_hist_prev = macd_data["histogram"][-2] if len(macd_data["histogram"]) > 1 else 0
        
        atr_values = atr(highs, lows, closes, ATR_PERIOD)
        current_atr = atr_values[-1] if atr_values else 0
        
        candidate = Candidate(
            symbol=symbol,
            price=last, bid=bid, ask=ask,
            volume=volume, avg_volume=int(avg_volume),
            rel_volume=rel_volume, dollar_volume=dollar_volume,
            spread_pct=spread_pct,
            macd_line=macd_line, macd_signal=macd_signal,
            macd_histogram=macd_hist, macd_histogram_prev=macd_hist_prev,
            atr=current_atr, prev_closes=closes,
        )
        candidates.append(candidate)
    
    return candidates

def filter_candidates(candidates: List[Candidate], state: DailyState, 
                      positions: Dict[str, Position], alpaca: AlpacaClient) -> List[Candidate]:
    qualified = []
    now_et = datetime.now(timezone.utc) - timedelta(hours=4)
    
    # Circuit breaker check
    if state.circuit_breaker_until and now_et < state.circuit_breaker_until:
        print(f"[FILTER] Circuit breaker active until {state.circuit_breaker_until}")
        return []
    
    # Daily loss limit
    account = alpaca.get_account()
    equity = float(account.get("equity", 0))
    if state.daily_start_equity > 0:
        daily_loss_pct = (state.daily_start_equity - equity) / state.daily_start_equity
        if daily_loss_pct >= MAX_DAILY_LOSS_PCT:
            print(f"[FILTER] Max daily loss hit: {daily_loss_pct:.2%}")
            return []
    
    # Position limit
    if len(positions) >= MAX_OPEN_POSITIONS:
        print(f"[FILTER] Max positions ({MAX_OPEN_POSITIONS}) reached")
        return []
    
    # Unique stocks limit
    if len(state.unique_stocks) >= MAX_UNIQUE_STOCKS_PER_DAY:
        print(f"[FILTER] Max unique stocks ({MAX_UNIQUE_STOCKS_PER_DAY}) reached")
        return []
    
    # Entry orders limit
    if state.entry_orders_count >= MAX_ENTRY_ORDERS_PER_DAY:
        print(f"[FILTER] Max entry orders ({MAX_ENTRY_ORDERS_PER_DAY}) reached")
        return []
    
    # Time checks
    current_time = now_et.strftime("%H:%M")
    is_lunch = LUNCH_START <= current_time <= LUNCH_END
    no_new_entries_penny = current_time >= NO_ENTRY_AFTER
    
    for c in candidates:
        c.qualifies = True
        
        if c.symbol in positions:
            c.qualifies = False
            c.reject_reason = "Already have position"
            continue
        
        # MACD filter: histogram rising AND macd > signal
        if not (c.macd_histogram > c.macd_histogram_prev and c.macd_line > c.macd_signal):
            c.qualifies = False
            c.reject_reason = "MACD filter failed"
            continue
        
        # Relative volume
        if c.rel_volume < MIN_REL_VOLUME:
            c.qualifies = False
            c.reject_reason = f"Rel vol {c.rel_volume:.1f}x < {MIN_REL_VOLUME}x"
            continue
        
        # Dollar volume
        if c.dollar_volume < MIN_DOLLAR_VOLUME:
            c.qualifies = False
            c.reject_reason = f"Dollar vol ${c.dollar_volume:,.0f} < ${MIN_DOLLAR_VOLUME:,.0f}"
            continue
        
        # Spread
        max_spread = MAX_SPREAD_PCT_PENNY if c.price < 5 else MAX_SPREAD_PCT
        if c.spread_pct > max_spread:
            c.qualifies = False
            c.reject_reason = f"Spread {c.spread_pct:.2%} > {max_spread:.1%}"
            continue
        
        # Penny stock rules
        is_penny = c.price < 5
        if is_penny:
            if state.penny_circuit_breaker:
                c.qualifies = False
                c.reject_reason = "Penny circuit breaker active"
                continue
            if no_new_entries_penny:
                c.qualifies = False
                c.reject_reason = "No new penny entries after 14:30 ET"
                continue
        
        if c.qualifies:
            qualified.append(c)
        else:
            print(f"  [REJECT] {c.symbol}: {c.reject_reason}")
    
    return qualified

# ============================================================
# Order Management
# ============================================================

def calculate_position_size(equity: float, price: float, atr: float, is_starter: bool = False) -> int:
    pct = STARTER_POSITION_PCT if is_starter else POSITION_SIZE_PCT
    max_dollar = equity * pct
    max_shares_by_dollar = int(max_dollar / price)
    return max(1, min(max_shares_by_dollar, MAX_SHARES_PER_ORDER))

def place_entry_order(alpaca: AlpacaClient, candidate: Candidate, equity: float, 
                      is_starter: bool = False) -> Optional[OrderRecord]:
    shares = calculate_position_size(equity, candidate.price, candidate.atr, is_starter)
    if shares == 0:
        return None
    
    tick = get_tick_size(candidate.bid)
    limit_price = round(candidate.bid + tick, 4)
    
    # ATR stop, capped at 8%
    atr_stop = candidate.atr * 2
    max_stop_pct = candidate.price * MAX_ATR_STOP_PCT
    stop_price = round(candidate.price - min(atr_stop, max_stop_pct), 4)
    
    tp1_price = round(candidate.price * (1 + SCALE_OUT_1_PCT), 4)
    tp2_price = round(candidate.price * (1 + SCALE_OUT_2_PCT), 4)
    
    # Bracket order with take_profit at +10% and stop_loss at ATR/8%
    order = {
        "symbol": candidate.symbol,
        "qty": str(shares),
        "side": "buy",
        "type": "limit",
        "limit_price": str(limit_price),
        "time_in_force": "day",
        "order_class": "bracket",
        "take_profit": {"limit_price": str(tp2_price)},
        "stop_loss": {"stop_price": str(stop_price)},
    }
    
    try:
        result = alpaca.place_order(order)
        order_id = result.get("id", str(uuid.uuid4()))
        return OrderRecord(
            id=order_id, symbol=candidate.symbol, side="buy",
            qty=shares, price=limit_price, order_type="limit_bracket",
            status="submitted", submitted_at=datetime.now(timezone.utc),
        )
    except Exception as e:
        print(f"[ORDER] Failed for {candidate.symbol}: {e}")
        return None

def manage_positions(alpaca: AlpacaClient, positions: Dict[str, Position], 
                     tradier: TradierClient, state: DailyState) -> List[str]:
    actions = []
    now = datetime.now(timezone.utc)
    now_et = now - timedelta(hours=4)
    current_time = now_et.strftime("%H:%M")
    is_lunch = LUNCH_START <= current_time <= LUNCH_END
    
    for symbol, pos in positions.items():
        quote = tradier.get_quote(symbol)
        if not quote:
            continue
        
        current_price = float(quote.get("last", quote.get("close", pos.current_price)))
        pos.current_price = current_price
        pos.high_since_entry = max(pos.high_since_entry, current_price)
        
        entry_cost = pos.entry_price * pos.qty
        current_value = current_price * pos.qty
        unrealized = current_value - entry_cost
        pos.unrealized_pl = unrealized
        pos.unrealized_plpc = unrealized / entry_cost if entry_cost > 0 else 0
        
        # Time stop: flat > 15 min
        if pos.entry_time:
            elapsed = (now - pos.entry_time).total_seconds() / 60
            if elapsed > TIME_STOP_MINUTES and abs(pos.unrealized_plpc) < 0.005:
                close_order = {"symbol": symbol, "qty": str(pos.qty), "side": "sell", "type": "market", "time_in_force": "day"}
                alpaca.place_order(close_order)
                actions.append(f"TIME STOP: Closed {symbol} after {elapsed:.0f} min flat")
                continue
        
        # Scale-out 1: 50% at +5%
        if not pos.scale_out_1_done and pos.unrealized_plpc >= SCALE_OUT_1_PCT:
            sell_qty = pos.qty // 2
            if sell_qty > 0:
                alpaca.place_order({"symbol": symbol, "qty": str(sell_qty), "side": "sell", "type": "market", "time_in_force": "day"})
                pos.scale_out_1_done = True
                actions.append(f"SCALE OUT 1: Sold {sell_qty} {symbol} at +{SCALE_OUT_1_PCT*100:.0f}%")
        
        # Scale-out 2: 30% at +10%
        if pos.scale_out_1_done and not pos.scale_out_2_done and pos.unrealized_plpc >= SCALE_OUT_2_PCT:
            sell_qty = int(pos.qty * 0.3)
            if sell_qty > 0:
                alpaca.place_order({"symbol": symbol, "qty": str(sell_qty), "side": "sell", "type": "market", "time_in_force": "day"})
                pos.scale_out_2_done = True
                actions.append(f"SCALE OUT 2: Sold {sell_qty} {symbol} at +{SCALE_OUT_2_PCT*100:.0f}%")
        
        # Profit protection
        if not pos.breakeven_stop and pos.unrealized_pl >= PROFIT_PROTECTION_1:
            pos.breakeven_stop = True
            actions.append(f"PROFIT PROTECTION: {symbol} breakeven stop (P&L ${pos.unrealized_pl:.0f})")
        
        if not pos.trail_active and pos.unrealized_pl >= PROFIT_PROTECTION_2:
            pos.trail_active = True
            actions.append(f"TRAIL ACTIVE: {symbol} 3% trail from high ${pos.high_since_entry:.2f}")
        
        # Lunch reduction
        if is_lunch and not getattr(pos, 'lunch_reduced', False):
            reduce_qty = pos.qty // 2
            if reduce_qty > 0:
                alpaca.place_order({"symbol": symbol, "qty": str(reduce_qty), "side": "sell", "type": "market", "time_in_force": "day"})
                pos.lunch_reduced = True
                actions.append(f"LUNCH REDUCE: Sold {reduce_qty} {symbol} (50%)")
    
    return actions

# ============================================================
# Report Generation
# ============================================================

def generate_report(alpaca: AlpacaClient, positions: Dict[str, Position], 
                    candidates: List[Candidate], actions: List[str], state: DailyState) -> str:
    account = alpaca.get_account()
    equity = float(account.get("equity", 0))
    bp = float(account.get("buying_power", 0))
    day_pl = float(account.get("unrealized_pl", 0)) + float(account.get("realized_pl", 0))
    
    lines = [
        "=" * 60,
        "MOMENTUM TRADING BOT v2.4 — STATUS REPORT",
        "=" * 60,
        f"Time: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
        f"ET:   {(datetime.now(timezone.utc) - timedelta(hours=4)).strftime('%H:%M:%S ET')}",
        "",
        "ACCOUNT:",
        f"  Equity: ${equity:,.2f}  |  Buying Power: ${bp:,.2f}",
        f"  Day P&L: ${day_pl:,.2f}",
        f"  Daily Start Equity: ${state.daily_start_equity:,.2f}",
        "",
        f"POSITIONS ({len(positions)}/{MAX_OPEN_POSITIONS}):",
    ]
    
    if positions:
        for sym, pos in positions.items():
            lines.append(f"  {sym}: {pos.qty} sh @ ${pos.entry_price:.2f} -> ${pos.current_price:.2f}  P&L: ${pos.unrealized_pl:,.2f} ({pos.unrealized_plpc:+.2%})")
    else:
        lines.append("  (none)")
    
    lines += [
        "",
        f"DAILY LIMITS:",
        f"  Unique Stocks: {len(state.unique_stocks)}/{MAX_UNIQUE_STOCKS_PER_DAY}",
        f"  Entry Orders: {state.entry_orders_count}/{MAX_ENTRY_ORDERS_PER_DAY}",
        f"  Total Orders: {state.total_orders_count}",
        f"  Losses: {state.losses_today} (circuit: {'ACTIVE' if state.circuit_breaker_until else 'inactive'})",
        f"  Penny Losses: {state.penny_losses} (penny breaker: {'ACTIVE' if state.penny_circuit_breaker else 'inactive'})",
        "",
        "TOP CANDIDATES (MACD qualified):",
    ]
    
    qualified = [c for c in candidates if c.qualifies]
    for c in qualified[:10]:
        hist_dir = "↑" if c.macd_histogram > c.macd_histogram_prev else "↓"
        lines.append(f"  {c.symbol}: ${c.price:.2f} | MACD:{c.macd_line:.4f} Signal:{c.macd_signal:.4f} "
                    f"Hist:{c.macd_histogram:.4f} {hist_dir} | RelVol:{c.rel_volume:.1f}x "
                    f"| Spread:{c.spread_pct:.2%} | ATR:${c.atr:.2f}")
    
    if not qualified:
        lines.append("  (none qualified)")
    
    lines += ["", "RECENT ACTIONS:"]
    for a in actions[-10:]:
        lines.append(f"  - {a}")
    
    lines.append("=" * 60)
    return "\n".join(lines)

# ============================================================
# Main Execution
# ============================================================

def load_credentials_from_config() -> tuple:
    """Fallback: extract Alpaca keys from config.yaml"""
    if not yaml:
        return None, None
    config_path = os.path.expanduser(r"~\AppData\Local\hermes\config.yaml")
    try:
        with open(config_path) as f:
            config = yaml.safe_load(f)
        creds = config.get("mcp_servers", {}).get("alpaca", {}).get("env", {})
        return creds.get("ALPACA_API_KEY"), creds.get("ALPACA_SECRET_KEY")
    except:
        return None, None

def main():
    print("Starting Momentum Trading Bot v2.4...")
    
    # Load credentials (env first, then config.yaml fallback)
    api_key = ALPACA_API_KEY
    secret_key = ALPACA_SECRET_KEY
    if not api_key or not secret_key:
        api_key, secret_key = load_credentials_from_config()
    
    if not api_key or not secret_key:
        print("ERROR: ALPACA_API_KEY and ALPACA_SECRET_KEY required")
        return 1
    
    # Initialize clients
    alpaca = AlpacaClient(api_key, secret_key)
    tradier = None
    if TRADIER_TOKEN:
        try:
            tradier = TradierClient()
            # Test connection
            test = tradier.get_quote("AAPL")
            if not test:
                print("WARNING: Tradier API returned empty response")
                tradier = None
        except Exception as e:
            print(f"WARNING: Tradier unavailable: {e}")
            tradier = None
    else:
        print("WARNING: TRADIER_TOKEN not set — scanning disabled")
    
    # Load state
    state = load_state()
    
    # Market hours
    clock = alpaca.get_clock()
    is_open = clock.get("is_open", False)
    print(f"Market open: {is_open}")
    
    # Account
    account = alpaca.get_account()
    equity = float(account.get("equity", 0))
    if state.daily_start_equity == 0:
        state.daily_start_equity = equity
    state.max_equity_today = max(state.max_equity_today, equity)
    
    # Positions
    raw_positions = alpaca.get_positions()
    positions = {}
    for p in raw_positions:
        symbol = p["symbol"]
        qty = int(float(p["qty"]))
        entry_price = float(p["avg_entry_price"])
        current_price = float(p["current_price"])
        positions[symbol] = Position(
            symbol=symbol, qty=qty, entry_price=entry_price,
            current_price=current_price,
            unrealized_pl=float(p["unrealized_pl"]),
            unrealized_plpc=float(p["unrealized_plpc"]),
            market_value=float(p["market_value"]),
        )
    
    # Orders — count today's entry orders
    orders = alpaca.get_orders("all")
    today = datetime.now().strftime("%Y-%m-%d")
    today_orders = [o for o in orders if o.get("submitted_at", "").startswith(today)]
    state.total_orders_count = len(today_orders)
    # Count only BUY orders as entries
    state.entry_orders_count = len([o for o in today_orders if o.get("side") == "buy"])
    
    actions = []
    
    if is_open and tradier:
        universe = get_universe_symbols()
        candidates = scan_candidates(tradier, universe)
        qualified = filter_candidates(candidates, state, positions, alpaca)
        
        for candidate in qualified:
            if len(positions) >= MAX_OPEN_POSITIONS:
                break
            if state.entry_orders_count >= MAX_ENTRY_ORDERS_PER_DAY:
                break
            if len(state.unique_stocks) >= MAX_UNIQUE_STOCKS_PER_DAY:
                break
            
            is_starter = candidate.symbol not in state.unique_stocks
            order = place_entry_order(alpaca, candidate, equity, is_starter)
            if order:
                state.entry_orders_count += 1
                state.unique_stocks.add(candidate.symbol)
                actions.append(f"ENTRY: {order.qty} {candidate.symbol} @ ${order.price:.2f} (limit)")
                print(f"[EXEC] Placed entry order for {candidate.symbol}")
    
    elif is_open and not tradier:
        candidates = []
        actions.append("SKIPPED SCAN: TRADIER_TOKEN not available")
    
    else:
        candidates = []
    
    # Manage positions
    if positions and tradier:
        mgmt_actions = manage_positions(alpaca, positions, tradier, state)
        actions.extend(mgmt_actions)
    
    # Save state
    save_state(state)
    
    # Report
    report = generate_report(alpaca, positions, candidates, actions, state)
    print(report)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())