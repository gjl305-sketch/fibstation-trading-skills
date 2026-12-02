#!/usr/bin/env python3
"""
Sunday overnight premarket scanner helper.

Inputs (expected in the working directory):
  overnight_snapshots.json   -- output from mcp_alpaca_get_stock_snapshot(feed="overnight", symbols="...")
  tv_sunday_response.json    -- output from TradingView america/scan screener (optional, used for relative_volume_10d_calc)

Outputs:
  sunday_candidates.json      -- scored candidates, sorted by total score
  sunday_premarket_alert.txt  -- human-readable alert block ready to paste into cron response

Usage:
  python sunday-premarket-scan.py [--tv tv_sunday_response.json] [--snapshots overnight_snapshots.json]
"""

import argparse
import json
import math
from pathlib import Path

try:
    import yfinance as yf
except ImportError as exc:
    raise SystemExit(
        "yfinance is required. Install with: python -m pip install yfinance --upgrade"
    ) from exc


def load_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_snapshots(data):
    """Extract symbol -> {price, prev_close, volume, prev_volume, high, low} from Alpaca snapshot response."""
    out = {}
    for sym, snapshot in data.items():
        db = snapshot.get("dailyBar") or snapshot.get("daily_bar", {})
        pdb = snapshot.get("prevDailyBar") or snapshot.get("prev_daily_bar", {})
        lt = snapshot.get("latestTrade") or snapshot.get("latest_trade", {})
        if not db or not pdb:
            continue
        price = lt.get("p") or db.get("c")
        out[sym] = {
            "price": float(price) if price else None,
            "prev_close": float(pdb.get("c")),
            "volume": int(db.get("v", 0)),
            "prev_volume": int(pdb.get("v", 0)),
            "high": float(db.get("h", 0)),
            "low": float(db.get("l", 0)),
        }
    return out


def parse_tv_screener(data):
    """Extract symbol -> relative_volume_10d_calc from TradingView screener response."""
    out = {}
    # Index positions for the columns we asked for
    col_names = data.get("columns", ["name", "close", "change", "change_abs",
                                      "market_cap_basic", "volume", "description",
                                      "volume_20d_avg", "RSI", "relative_volume_10d_calc"])
    try:
        rv_idx = col_names.index("relative_volume_10d_calc")
        name_idx = col_names.index("name")
    except ValueError:
        return out

    for item in data.get("data", []):
        d = item.get("d", [])
        if len(d) <= max(rv_idx, name_idx):
            continue
        symbol = d[name_idx]
        rv = d[rv_idx]
        if rv is not None:
            out[symbol] = float(rv)
    return out


def fetch_float(sym):
    try:
        info = yf.Ticker(sym).info
        float_shares = info.get("floatShares") or info.get("sharesOutstanding") or 0
        return float(float_shares) / 1_000_000 if float_shares else 0.0
    except Exception:
        return 0.0


def score(sym, snap, rel_vol, float_m):
    if snap["price"] is None or snap["prev_close"] <= 0:
        return None

    gap = (snap["price"] - snap["prev_close"]) / snap["prev_close"] * 100

    # Prefer TradingView relative volume when available; otherwise fall back to
    # the Alpaca prior-day ratio. Sunday night snapshots often lack a live TV
    # relative-volume figure, but the prior-day ratio still identifies spikes.
    prior_day_vr = 0.0
    if snap.get("prev_volume", 0) > 0:
        prior_day_vr = snap["volume"] / snap["prev_volume"]

    rv = rel_vol if rel_vol > 0 else prior_day_vr

    # Volume score
    if rv > 100:
        vol_score = 30
    elif rv > 50:
        vol_score = 25
    elif rv > 10:
        vol_score = 20
    elif rv > 5:
        vol_score = 15
    elif rv > 2:
        vol_score = 10
    elif rv > 1:
        vol_score = 5
    else:
        vol_score = 0

    # Momentum score
    if gap > 100:
        mom_score = 25
    elif gap > 50:
        mom_score = 20
    elif gap > 20:
        mom_score = 15
    elif gap > 10:
        mom_score = 10
    else:
        mom_score = 0

    # Float score (low-float bonus)
    if 0 < float_m < 1:
        float_score = 15
    elif 0 < float_m < 3:
        float_score = 10
    elif 0 < float_m < 10:
        float_score = 5
    else:
        float_score = 0

    # Range tightness
    rng = (snap["high"] - snap["low"]) / snap["price"] * 100 if snap["price"] else 999
    if rng < 30:
        range_score = 10
    elif rng < 50:
        range_score = 7
    else:
        range_score = 3

    total = vol_score + mom_score + float_score + range_score
    return {
        "symbol": sym,
        "price": snap["price"],
        "prev_close": snap["prev_close"],
        "gap_pct": gap,
        "volume": snap["volume"],
        "rel_vol": rv,
        "float_m": float_m,
        "range_pct": rng,
        "vol_score": vol_score,
        "mom_score": mom_score,
        "float_score": float_score,
        "range_score": range_score,
        "total": total,
    }


def build_text_alert(candidates, voice_path=None):
    lines = ["🌙 Sunday 8 PM ET premarket scan — early movers detected.", ""]
    alertable = [c for c in candidates if c["total"] >= 50]
    if not alertable:
        text = "🌙 Sunday 8 PM ET premarket scan — no quality setups detected (score ≥ 50). Watchlist is empty."
        if voice_path:
            text += f"\n\nMEDIA:{voice_path}"
        return text

    for i, c in enumerate(alertable, 1):
        lines.append(
            f"{i}. **{c['symbol']}** — ${c['price']:.2f} | gap **{c['gap_pct']:+.1f}%** | "
            f"float **{c['float_m']:.2f}M** | rel vol **{c['rel_vol']:.1f}x** | score {c['total']}"
        )

    low_float = [c["symbol"] for c in alertable if 0 < c["float_m"] < 3]
    if low_float:
        lines.extend(["", f"**Urgent low-float names:** {', '.join(low_float)}"])

    lines.extend([
        "",
        "⚠️ Catalyst may be unverified — verify manually before entry. "
        "Overnight Sunday quotes are thin; spreads can widen fast.",
        "",
        "Entry plan reminder: hard stop -3.5%, scale 50% at +8-10%, trail remainder.",
    ])

    if voice_path:
        lines.extend(["", f"MEDIA:{voice_path}"])

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Sunday overnight premarket scanner")
    parser.add_argument("--snapshots", default="overnight_snapshots.json")
    parser.add_argument("--tv", default="tv_sunday_response.json")
    parser.add_argument("--voice", default=None, help="Path to TTS MP3 to embed in alert")
    parser.add_argument("--min-score", type=int, default=50, help="Minimum score to include in alert")
    args = parser.parse_args()

    snapshots = parse_snapshots(load_json(args.snapshots))
    tv_data = load_json(args.tv) if Path(args.tv).exists() else {}
    rel_vols = parse_tv_screener(tv_data)

    results = []
    for sym, snap in snapshots.items():
        float_m = fetch_float(sym)
        rec = score(sym, snap, rel_vols.get(sym, 0.0), float_m)
        if rec and rec["total"] >= args.min_score:
            results.append(rec)

    results.sort(key=lambda x: x["total"], reverse=True)

    with open("sunday_candidates.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    alert_text = build_text_alert(results, voice_path=args.voice)
    with open("sunday_premarket_alert.txt", "w", encoding="utf-8") as f:
        f.write(alert_text)

    print(alert_text)
    print("\n---")
    print("Saved sunday_candidates.json and sunday_premarket_alert.txt")


if __name__ == "__main__":
    main()
