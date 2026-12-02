# learned_patterns.json Schema Reference

**File**: `scripts/learned_patterns.json`
**Writers**: `ruflo-pattern-learner.py`, `scanner-auto-optimizer.py`
**Readers**: `ruflo-pattern-learner.py` (pattern extraction), `scanner-performance.py` (display)

## Two Entry Types in `patterns[]`

### Type 1: Pattern Entry (from `ruflo-pattern-learner.py`)
```json
{
  "type": "hold_time | scale_out | anti_pattern | day_of_week",
  "condition": "Hold <5min | Wednesday | Stop-loss hit | Scale-out at +3%+",
  "confidence": 0.0-1.0,
  "description": "Human-readable pattern description",
  "action": "Optional recommendation",
  "discovered_at": "ISO timestamp",
  "trade_count": 28
}
```

**Known `type` values**:
- `hold_time` — hold duration vs P&L correlation
- `scale_out` — scale-out trade performance
- `anti_pattern` — losing patterns to avoid
- `day_of_week` — day-of-week win rate analysis

### Type 2: Optimization Snapshot (from `scanner-auto-optimizer.py`)
```json
{
  "date": "YYYY-MM-DD",
  "win_rate": 21.6,
  "total_trades": 51,
  "total_pnl": -650.19,
  "optimization_score": 45,
  "best_scanner": "stock-gapper-trader",
  "parameter_suggestions": {
    "min_price_movement": {"from": 5, "to": 7, "changed": true},
    "min_volume_ratio": {"from": 3, "to": 4, "changed": true},
    "max_float_millions": {"from": 10, "to": 10, "changed": false},
    "min_dollar_volume_k": {"from": 500, "to": 1000, "changed": true},
    "max_spread_pct": {"from": 1.5, "to": 0.5, "changed": true}
  }
}
```

**Note**: Optimization snapshots have NO `type` field. This is the root cause of the `KeyError: 'type'` bug.

## Top-Level Structure
```json
{
  "patterns": [...],           // Mixed array of Type 1 + Type 2
  "last_updated": "YYYY-MM-DD HH:MM:SS",
  "total_trades": 342
}
```

## Critical Rule

**Any script iterating `patterns[]` MUST use `p.get("type", "")` instead of `p["type"]`** to avoid crashing on optimization snapshot entries.

## Related Data Files

| File | Writer | Purpose |
|------|--------|---------|
| `trade_outcomes.json` | `trade-outcome-tracker.py` | All matched round-trip trades with P&L |
| `scanner_log.json` | `stock-gapper-trader.py` | Scanner attribution per symbol per day |
| `learned_patterns.json` | Pattern learner + optimizer | Combined patterns + optimization snapshots |
