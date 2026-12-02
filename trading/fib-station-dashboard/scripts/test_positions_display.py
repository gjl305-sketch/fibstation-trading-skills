"""Regression tests for the Holdings-panel display path (positions_all).

Run: python -m pytest -q scripts/tests/test_positions_display.py

Guards the display bugs fixed 2026-08-12:
  1. alpaca-1 holds crypto; AlpacaAdapter.positions() defaults to us_equity and
     keys on qty_available, so the all-crypto book rendered empty on the panel.
  2. MoomooAdapter.positions() drops can_sell_qty<=0 rows, and moomoo paper
     reports can_sell_qty=0 on real open positions — the panel went blank.

positions_all() is display-only and must NOT change the guardian-facing
positions() semantics (asset-class filter + qty_available sellable gate).
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.broker_adapters import AlpacaAdapter, MoomooAdapter  # noqa: E402


def _adapter(account="alpaca-1", payload=None):
    adapter = AlpacaAdapter.__new__(AlpacaAdapter)
    adapter.name = account
    adapter.key, adapter.secret = "k", "s"
    adapter.log_path = str(Path(__file__).parent / "_fake.jsonl")

    def fake_req(path, method="GET", data=None):
        assert path == "/v2/positions", f"unexpected path: {path}"
        return payload

    adapter._req = fake_req
    return adapter


def _has(symbol):
    return {
        "symbol": symbol,
        "avg_entry_price": "10.5",
        "current_price": "11.0",
        "qty": "0.5",
        "qty_available": "0",  # Alpaca returns qty_available as a STRING "0"
        "asset_class": "crypto",
    }


def test_positions_all_includes_crypto_fractional():
    payload = [_has("BTCUSD"), _has("ETHUSD")]
    out = _adapter(payload=payload).positions_all()
    assert [p.symbol for p in out] == ["BTCUSD", "ETHUSD"]


def test_positions_all_uses_total_qty_not_qty_available():
    adapter = _adapter(payload=[_has("BTCUSD")])
    out = adapter.positions_all()
    assert out[0].qty == 0.5  # total held, not the 0 qty_available string


def test_positions_all_skips_zero_qty_but_keeps_fractional():
    payload = [_has("BTCUSD"), dict(_has("DOT"), qty="0", qty_available="0")]
    out = _adapter(payload=payload).positions_all()
    assert [p.symbol for p in out] == ["BTCUSD"]


def test_guardian_positions_still_filters_equity_default():
    """positions() (the guardian's) must keep us_equity default + the gate."""
    adapter = _adapter(payload=[_has("BTCUSD")])  # crypto only
    assert adapter.positions() == []  # us_equity default skips crypto


class _FakeMoomooCtx:
    def __init__(self, rows):
        self._rows = rows

    def position_list_query(self, trd_env=None):
        if self._rows is None:
            return -1, {"error": "boom"}
        import pandas as pd
        return 0, pd.DataFrame(self._rows)


def _moomoo_adapter(rows):
    adapter = MoomooAdapter.__new__(MoomooAdapter)
    adapter.name = "moomoo"
    adapter.log_path = str(Path(__file__).parent / "_fake_moomoo.jsonl")
    adapter._m = type("M", (), {"RET_OK": 0})()
    adapter.env = None
    adapter.ctx = _FakeMoomooCtx(rows)
    return adapter


def test_moomoo_positions_all_includes_can_sell_zero_rows():
    rows = [{"code": "US.WXM", "qty": 6814.0, "can_sell_qty": 0.0,
             "cost_price": 6.16, "market_val": 35023.96}]
    out = _moomoo_adapter(rows).positions_all()
    assert [p.symbol for p in out] == ["US.WXM"]
    assert out[0].qty == 6814.0


def test_moomoo_positions_guardian_still_drops_zero_sellable():
    rows = [{"code": "US.WXM", "qty": 6814.0, "can_sell_qty": 0.0,
             "cost_price": 6.16, "market_val": 35023.96}]
    assert _moomoo_adapter(rows).positions() == []


def test_moomoo_positions_all_raises_on_query_error():
    with pytest.raises(RuntimeError):
        _moomoo_adapter(None).positions_all()
