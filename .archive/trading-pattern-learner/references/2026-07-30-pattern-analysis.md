# Pattern Analysis — 2026-07-30 Cron Run

## Execution Summary
- **Script**: `scripts/pattern_learner.py` ran successfully (exit 0)
- **Input**: `scripts/logs/decision_log.jsonl` (1,268,305 bytes, 4,869 lines)
- **Offset**: 1,268,305 (fully caught up — file size matches offset)
- **Output**: `logs/learned_patterns.jsonl` (31 patterns, no new entries this run)
- **Cron job**: `57a3482e18fd` (every 15 min, 288 completions, last ok 2026-07-30 20:28 CT)

## Symbol Patterns (23 symbols)

| Symbol | Win Rate | Avg P&L | Enters | Exits | Wins | Losses | Conf | Notes |
|--------|----------|---------|--------|-------|------|--------|------|-------|
| STAK | 0% | 0% | 2 | 0 | 0 | 0 | 0.40 | 0 exits |
| LVWR | 0% | -2.4% | 10 | 1 | 0 | 1 | 0.80 | 1 loss |
| WLDS | 0% | 0% | 2 | 0 | 0 | 0 | 0.40 | 0 exits |
| BIOT | 0% | 0% | 2 | 0 | 0 | 0 | 0.40 | 0 exits |
| **FIEE** | **0%** | **-20.06%** | **11** | **7** | **0** | **7** | **0.85** | **TOXIC — 7 losses, 0 wins** |
| ENTX | 50% | -1.71% | 8 | 2 | 1 | 1 | 0.70 | 1W/1L |
| BIYA | 0% | 0% | 13 | 0 | 0 | 0 | 0.95 | 0 exits |
| **DFNS** | **100%** | **+66.58%** | **11** | **1** | **1** | **0** | **0.85** | 1 win |
| **STKH** | **100%** | **+30.26%** | **15** | **91** | **91** | **0** | **0.95** | **91 exits all wins** |
| EGG | 0% | 0% | 37 | 0 | 0 | 0 | 0.95 | 0 exits |
| NCRA | 0% | 0% | 14 | 0 | 0 | 0 | 0.95 | 0 exits |
| SPRC | 0% | 0% | 15 | 0 | 0 | 0 | 0.95 | 0 exits |
| GSUN | 100% | 43.81% | 6 | 1 | 1 | 0 | 0.60 | 1 win |
| AMIX | 0% | 0% | 279 | 0 | 0 | 0 | 0.95 | **279 enters, 0 exits** |
| NUWE | 0% | 0% | 134 | 0 | 0 | 0 | 0.95 | 0 exits |
| YAAS | 0% | 0% | 4 | 0 | 0 | 0 | 0.50 | 0 exits |
| CYCU | 0% | 0% | 169 | 0 | 0 | 0 | 0.95 | 0 exits |
| GCTK | 0% | 0% | 69 | 0 | 0 | 0 | 0.95 | 0 exits |
| PN | 0% | 0% | 8 | 0 | 0 | 0 | 0.70 | 0 exits |
| STAK (dup) | 0% | 0% | 2 | 0 | 0 | 0 | 0.40 | 0 exits |

## Action Distribution (4,869 total)
| Action | Count | % |
|--------|-------|---|
| scan | 1,625 | 33.4% |
| skip | 987 | 20.3% |
| enter | 821 | 16.9% |
| reconcile | 798 | 16.4% |
| alert | 520 | 10.7% |
| exit | 99 | 2.0% |
| stop | 11 | 0.2% |
| fill | 8 | 0.2% |

## Top Reasoning Keywords
1. `gap` — 821
2. `volume` — 592
3. `momentum` — 307
4. `breakout` — 185
4. `float` — 149
5. `catalyst` — 89
6. `reversal` — 67
7. `pullback` — 45

## Day of Week Activity
- Thursday: 2,230
- Wednesday: 1,678
- Tuesday: 849
- Monday: 97
- Saturday: 15

## Stop Analysis
- Stops hit: 11
- Targets hit: 0
- Scales executed: 0
- **Stop rate: 100%** (11/11)

## Critical Anomalies

### 1. 100% Stop Rate vs Strategy
- **Strategy expects**: 5% limit stops, 30% hard targets, 50% scale at +8-10%
- **Actual**: 11 stops, 0 targets, 0 scales
- **Implication**: Exits not being logged, or stops triggering before targets

### 2. FIEE Toxic Symbol
- 11 enters, 7 exits (all stops), 0 wins
- Avg loss: -20.06%
- Confidence: 0.85 (high)
- **Recommendation**: Add to blacklist / reduce position size

### 3. Duplicate Symbol Mapping
- `AMIX` (279 enters) vs `US.AMIX` (2 enters, -15.49% avg)
- `CYCU` (169) vs `US.CYCU` (1)
- `SPRC` (15) vs `US.SPRC` (1, -17.04%)
- `GSUN` (6) vs `US.GSUN` (1)
- `NCRA` (14) vs `US.NCRA` (3, 2 exits)
- **Root cause**: Symbol normalization missing between scanner (TradingView) and execution (Alpaca/Moomoo)

### 4. 13 Symbols with 0 Exits (Open Position Accumulation)
| Symbol | Enters | Exits | Status |
|--------|--------|-------|--------|
| AMIX | 279 | 0 | **MASSIVE** |
| NUWE | 134 | 0 | |
| CYCU | 169 | 0 | |
| GCTK | 69 | 0 | |
| EGG | 37 | 0 | |
| NCRA | 14 | 0 | |
| SPRC | 15 | 0 | |
| BIYA | 13 | 0 | |
| FIEE | 11 | 7 | 7 stops only |
| DFNS | 11 | 1 | 1 win |
| LVWR | 10 | 1 | 1 loss |
| ENTX | 8 | 2 | 1W/1L |
| STAK | 2 | 0 | |

**Total**: 772 enters with 0 or near-0 exits = position tracking broken

### 5. Cross-Profile Data Gap
- `profiles/hermes-trading/scripts/logs/decision_log.jsonl` = 736 bytes, 4 scan-only lines
- Pattern learner only reads default profile's decision log
- Hermes-trading profile decisions invisible to learner

## Recommended Fixes

1. **Fix exit logging** in all trading scripts (`ruthless-momentum-scalper.py`, `moomoo-ruthless-scalper.py`): log `exit`/`stop`/`scale`/`eject` with `pnl_pct` when positions close
2. **Normalize symbols** at ingestion: strip `US.` prefix, unify `AMIX`/`US.AMIX`
3. **Blacklist FIEE** in scanner filter (confidence 0.85, 0/7 wins)
4. **Extend pattern learner** to consume hermes-trading profile's decision log
5. **Add position reconciliation** cron to close orphaned open positions in logs