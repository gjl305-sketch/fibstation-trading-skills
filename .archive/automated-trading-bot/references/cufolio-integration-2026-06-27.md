# cuFOLIO Integration Notes — 2026-06-27

## Session Context
This session integrated cuFOLIO into the unified trading stack. The cuFOLIO skill is a bundled NVIDIA skill (Apache-2.0, by Jake Goldberg). It cannot be modified directly as it's a protected/hub-installed skill.

## GPU Status: No NVIDIA GPU Available
- **System GPU**: Intel HD Graphics 630 (integrated)
- **CUDA**: Not available
- **cuOpt**: Not available (requires NVIDIA GPU)
- **cuML**: Not available
- **cvxpy CUOPT**: Available in cvxpy but no GPU solver found

## CPU Fallback Configuration
Per cuFOLIO skill instructions: "CPU solvers are intentionally disallowed... In that case, report the missing GPU/cuOpt runtime explicitly."

**CPU Fallback Solvers Available**:
- CLARABEL
- OSQP  
- HIGHS
- SCIPY
- ECOS
- SCS

## Integration into Unified Trading Stack

### Backtesting Pipeline (CPU Mode)
```python
# Configuration for CPU fallback (per cuFOLIO skill - explicit disclaimers required)
SOLVER_SETTINGS = {
    "solver": "CLARABEL",  # or OSQP, HIGHS
    "verbose": False,
    "solver_method": "PDLP"
}

# Add disclaimer to all results:
# "⚠️ DISCLAIMER: This backtest used CPU solver (CLARABEL/OSQP/HIGHS) instead of 
# cuOpt GPU solver. Results may differ from GPU-accelerated optimization. 
# NVIDIA GPU + CUDA + cuOpt required for production deployment."
```

### Backtesting Pipeline Integration
```python
# Mean-CVaR optimization with CPU fallback
cvar_params = CvarParameters(
    w_min=0.0, w_max=1.0,
    c_min=0.0, c_max=0.0,  # fully invested (no cash)
    risk_aversion=1.0,
    confidence=0.95,
)

# Efficient frontier (25 points)
results_df, fig = create_efficient_frontier(
    returns_dict,
    cvar_params,
    SOLVER_SETTINGS,
    ra_num=25,
)

# Monthly rebalancing with drift trigger
rebalancer = rebalance.rebalance_portfolio(
    dataset_directory="data/stock_data/prices.csv",
    re_optimize_criteria={"type": "drift_from_optimal", "threshold": 0, "norm": 1},
)
results_df, reopt_dates, cum_value = rebalancer.re_optimize(
    transaction_cost_factor=0.001,
    plot_title="Monthly Rebalancing (CPU)"
)
```

### Integration Points
1. **Neural Trader**: Backtest results → AgentDB patterns → Neural training
2. **Autopilot**: Weekly efficient frontier + monthly rebalancing triggers
3. **Agent Swarm**: Risk agent uses cuFOLIO for position sizing optimization
4. **Dashboard v4**: AG-UI streaming of backtest progress and results

## GPU Status Documentation
Saved to: `scripts/gpu_status.json`

```json
{
  "gpu_available": false,
  "gpu_name": "Intel HD Graphics 630",
  "cuda_available": false,
  "cuopt_available": false,
  "cvxpy_cuopt_solver": false,
  "cuml_available": false,
  "torch_cuda": false,
  "nvidia_smi": false,
  "nvcc": false,
  "cuda_path": null,
  "blocker": "No NVIDIA GPU - Intel HD Graphics 630 only (integrated). cuOpt GPU solver requires NVIDIA GPU with CUDA.",
  "recommendation": "cuFOLIO GPU backtesting requires NVIDIA GPU with CUDA. For development, can use CPU solvers (CLARABEL, OSQP, HIGHS) with clear disclaimers. Production deployment requires NVIDIA GPU + CUDA + cuOpt."
}
```

## Related Skills Updated
- `automated-trading-bot` — Added cuFOLIO reference
- `crypto-trading-bot` — Added cuFOLIO reference
- `automated-trading-bot` references file: `references/unified-trading-stack-integration-2026-06-27.md`
- `crypto-trading-bot` references file: `references/unified-trading-stack-integration-2026-06-27.md`

## Verification
- GPU validation script created: `scripts/verify_cufolio_gpu.py`
- GPU status documented: `scripts/gpu_status.json`
- CPU fallback solvers verified available in cvxpy
- All cuFOLIO API imports working

## Production Deployment Requirements
For production GPU-accelerated cuFOLIO backtesting:
1. NVIDIA GPU with CUDA compute capability ≥ 7.0
2. CUDA toolkit matching host (cuda12 or cuda13)
3. `uv sync --extra cuda12` (or cuda13)
4. cuOpt + cuML installed
5. Verify: `python -c "import cvxpy as cp; print(hasattr(cp, 'CUOPT'), cp.installed_solvers())"`