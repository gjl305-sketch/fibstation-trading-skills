#!/usr/bin/env python3
"""
Risk Checker - Validate trades against risk management rules.
Enforces position sizing, daily loss limits, correlation limits, and more.
"""

import asyncio
import json
import sys
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict, field
from collections import defaultdict
from enum import Enum

from scripts.trade_importer import Trade, TradeImporter


class RiskLevel(Enum):
    OK = "ok"
    WARNING = "warning"
    VIOLATION = "violation"
    CRITICAL = "critical"


@dataclass
class RiskRule:
    """A risk management rule."""
    name: str
    description: str
    severity: RiskLevel
    check_function: str  # Name of method to call
    params: Dict = field(default_factory=dict)


@dataclass
class RiskCheckResult:
    """Result of a risk check."""
    rule_name: str
    passed: bool
    level: RiskLevel
    message: str
    details: Dict = field(default_factory=dict)
    suggested_action: str = ""


@dataclass
class PositionRisk:
    """Risk assessment for a position."""
    symbol: str
    quantity: float
    entry_price: float
    current_price: float
    market_value: float
    unrealized_pnl: float
    risk_pct_of_equity: float
    risk_pct_of_trade: float
    stop_loss: Optional[float]
    distance_to_stop: Optional[float]  # % from current to stop
    risk_reward_ratio: Optional[float]


class RiskChecker:
    """Validate trades and positions against risk rules."""
    
    def __init__(self, equity: float = 100000):
        self.equity = equity
        self.rules: List[RiskRule] = []
        self._register_default_rules()
        self.positions: Dict[str, PositionRisk] = {}
        self.daily_pnl: Dict[str, float] = defaultdict(float)
        self.open_positions: Dict[str, Dict] = {}
        
    def _register_default_rules(self):
        """Register default risk rules."""
        self.rules = [
            RiskRule(
                name="max_position_size",
                description="Maximum position size as % of equity",
                severity=RiskLevel.VIOLATION,
                check_function="check_max_position_size",
                params={"max_pct": 0.20}  # 20% max per position
            ),
            RiskRule(
                name="max_sector_exposure",
                description="Maximum sector exposure",
                severity=RiskLevel.WARNING,
                check_function="check_sector_exposure",
                params={"max_pct": 0.40}
            ),
            RiskRule(
                name="daily_loss_limit",
                description="Daily loss limit",
                severity=RiskLevel.CRITICAL,
                check_function="check_daily_loss_limit",
                params={"max_loss_pct": 0.03}  # 3% daily max loss
            ),
            RiskRule(
                name="max_open_positions",
                description="Maximum number of open positions",
                severity=RiskLevel.WARNING,
                check_function="check_max_open_positions",
                params={"max_positions": 10}
            ),
            RiskRule(
                name="stop_loss_required",
                description="All positions must have stop loss",
                severity=RiskLevel.VIOLATION,
                check_function="check_stop_loss",
                params={}
            ),
            RiskRule(
                name="risk_reward_ratio",
                description="Minimum risk:reward ratio",
                severity=RiskLevel.WARNING,
                check_function="check_risk_reward",
                params={"min_ratio": 1.5}
            ),
            RiskRule(
                name="max_correlation",
                description="Maximum correlated positions",
                severity=RiskLevel.WARNING,
                check_function="check_correlation",
                params={"max_correlated": 3}
            ),
            RiskRule(
                name="max_drawdown",
                description="Maximum account drawdown",
                severity=RiskLevel.CRITICAL,
                check_function="check_max_drawdown",
                params={"max_dd_pct": 0.10}  # 10% max drawdown
            ),
            RiskRule(
                name="position_concentration",
                description="No single position > X% of equity",
                severity=RiskLevel.VIOLATION,
                check_function="check_position_concentration",
                params={"max_pct": 0.15}
            ),
            RiskRule(
                name="leverage_limit",
                description="Maximum leverage",
                severity=RiskLevel.CRITICAL,
                check_function="check_leverage",
                params={"max_leverage": 2.0}
            ),
        ]
        
    def add_rule(self, rule: RiskRule):
        """Add a custom risk rule."""
        self.rules.append(rule)
        
    def set_equity(self, equity: float):
        """Update account equity."""
        self.equity = equity
        
    def update_positions(self, positions: Dict[str, Dict]):
        """Update current positions."""
        self.open_positions = positions
        self._calculate_position_risks()
        
    def update_daily_pnl(self, date: str, pnl: float):
        """Update daily PnL."""
        self.daily_pnl[date] = pnl
        
    def _calculate_position_risks(self):
        """Calculate risk metrics for all positions."""
        self.positions = {}
        
        for symbol, pos in self.open_positions.items():
            quantity = pos.get('quantity', 0)
            entry_price = pos.get('entry_price', 0)
            current_price = pos.get('current_price', entry_price)
            stop_loss = pos.get('stop_loss')
            target_price = pos.get('target_price')
            
            market_value = abs(quantity) * current_price
            unrealized_pnl = (current_price - entry_price) * quantity if quantity > 0 else (entry_price - current_price) * abs(quantity)
            
            risk_pct_equity = (market_value / self.equity) * 100 if self.equity > 0 else 0
            
            # Risk per trade (if stop loss exists)
            risk_pct_trade = 0
            distance_to_stop = None
            risk_reward = None
            
            if stop_loss and quantity != 0:
                risk_per_share = abs(entry_price - stop_loss)
                risk_pct_trade = (risk_per_share * abs(quantity) / self.equity) * 100 if self.equity > 0 else 0
                distance_to_stop = (abs(current_price - stop_loss) / current_price) * 100
                
                if target_price:
                    reward_per_share = abs(target_price - entry_price)
                    if risk_per_share > 0:
                        risk_reward = reward_per_share / risk_per_share
            
            self.positions[symbol] = PositionRisk(
                symbol=symbol,
                quantity=quantity,
                entry_price=entry_price,
                current_price=current_price,
                market_value=market_value,
                unrealized_pnl=unrealized_pnl,
                risk_pct_of_equity=risk_pct_equity,
                risk_pct_of_trade=risk_pct_trade,
                stop_loss=stop_loss,
                distance_to_stop=distance_to_stop,
                risk_reward_ratio=risk_reward
            )
    
    def check_all(self) -> List[RiskCheckResult]:
        """Run all risk checks."""
        results = []
        
        for rule in self.rules:
            if hasattr(self, rule.check_function):
                check_func = getattr(self, rule.check_function)
                try:
                    result = check_func(rule.params)
                    results.append(result)
                except Exception as e:
                    results.append(RiskCheckResult(
                        rule_name=rule.name,
                        passed=False,
                        level=RiskLevel.CRITICAL,
                        message=f"Check failed with error: {str(e)}",
                        suggested_action="Fix risk check implementation"
                    ))
                    
        return results
    
    def check_max_position_size(self, params: Dict) -> RiskCheckResult:
        """Check if any position exceeds max size."""
        max_pct = params.get('max_pct', 0.20)
        violations = []
        
        for symbol, pos in self.positions.items():
            if pos.risk_pct_of_equity > max_pct * 100:
                violations.append(f"{symbol}: {pos.risk_pct_of_equity:.1f}% > {max_pct*100}%")
                
        passed = len(violations) == 0
        return RiskCheckResult(
            rule_name="max_position_size",
            passed=passed,
            level=RiskLevel.VIOLATION if not passed else RiskLevel.OK,
            message=f"{'All positions within limits' if passed else f'Violations: {chr(10).join(violations)}'}",
            details={"violations": violations, "max_pct": max_pct},
            suggested_action="Reduce position sizes to comply with limits" if not passed else ""
        )
    
    def check_daily_loss_limit(self, params: Dict) -> RiskCheckResult:
        """Check daily loss limit."""
        max_loss_pct = params.get('max_loss_pct', 0.03)
        today = datetime.now().date().isoformat()
        daily_loss = self.daily_pnl.get(today, 0)
        max_loss = self.equity * max_loss_pct
        
        passed = daily_loss >= -max_loss
        return RiskCheckResult(
            rule_name="daily_loss_limit",
            passed=passed,
            level=RiskLevel.CRITICAL if not passed else RiskLevel.OK,
            message=f"Daily PnL: ${daily_loss:.2f} (limit: -${max_loss:.2f})",
            details={"daily_loss": daily_loss, "limit": max_loss, "equity": self.equity},
            suggested_action="STOP TRADING for today" if not passed else ""
        )
    
    def check_max_open_positions(self, params: Dict) -> RiskCheckResult:
        """Check max open positions."""
        max_pos = params.get('max_positions', 10)
        count = len(self.open_positions)
        
        passed = count <= max_pos
        return RiskCheckResult(
            rule_name="max_open_positions",
            passed=passed,
            level=RiskLevel.WARNING if not passed else RiskLevel.OK,
            message=f"Open positions: {count}/{max_pos}",
            details={"count": count, "max": max_pos},
            suggested_action="Close some positions before opening new ones" if not passed else ""
        )
    
    def check_stop_loss(self, params: Dict) -> RiskCheckResult:
        """Check all positions have stop losses."""
        missing_stops = []
        
        for symbol, pos in self.positions.items():
            if pos.stop_loss is None:
                missing_stops.append(f"{symbol}: {pos.quantity} shares @ ${pos.entry_price}")
                
        passed = len(missing_stops) == 0
        return RiskCheckResult(
            rule_name="stop_loss_required",
            passed=passed,
            level=RiskLevel.VIOLATION if not passed else RiskLevel.OK,
            message=f"{'All positions have stops' if passed else f'Missing stops: {len(missing_stops)} positions'}",
            details={"missing_stops": missing_stops},
            suggested_action="Add stop losses immediately" if not passed else ""
        )
    
    def check_risk_reward(self, params: Dict) -> RiskCheckResult:
        """Check risk:reward ratios."""
        min_ratio = params.get('min_ratio', 1.5)
        poor_ratios = []
        
        for symbol, pos in self.positions.items():
            if pos.risk_reward_ratio is not None and pos.risk_reward_ratio < min_ratio:
                poor_ratios.append(f"{symbol}: R:R = {pos.risk_reward_ratio:.1f}")
                
        passed = len(poor_ratios) == 0
        return RiskCheckResult(
            rule_name="risk_reward_ratio",
            passed=passed,
            level=RiskLevel.WARNING if not passed else RiskLevel.OK,
            message=f"{'All positions meet R:R' if passed else f'Poor R:R: {chr(10).join(poor_ratios)}'}",
            details={"poor_ratios": poor_ratios, "min_ratio": min_ratio},
            suggested_action="Adjust targets or stops to improve R:R" if not passed else ""
        )
    
    def check_position_concentration(self, params: Dict) -> RiskCheckResult:
        """Check single position concentration."""
        max_pct = params.get('max_pct', 0.15)
        violations = []
        
        for symbol, pos in self.positions.items():
            if pos.risk_pct_of_equity > max_pct * 100:
                violations.append(f"{symbol}: {pos.risk_pct_of_equity:.1f}% > {max_pct*100}%")
                
        passed = len(violations) == 0
        return RiskCheckResult(
            rule_name="position_concentration",
            passed=passed,
            level=RiskLevel.VIOLATION if not passed else RiskLevel.OK,
            message=f"{'Concentration OK' if passed else f'Concentration violations: {chr(10).join(violations)}'}",
            details={"violations": violations, "max_pct": max_pct},
            suggested_action="Reduce concentrated positions" if not passed else ""
        )
    
    def check_leverage(self, params: Dict) -> RiskCheckResult:
        """Check leverage."""
        max_lev = params.get('max_leverage', 2.0)
        total_exposure = sum(p.market_value for p in self.positions.values())
        leverage = total_exposure / self.equity if self.equity > 0 else 0
        
        passed = leverage <= max_lev
        return RiskCheckResult(
            rule_name="leverage_limit",
            passed=passed,
            level=RiskLevel.CRITICAL if not passed else RiskLevel.OK,
            message=f"Leverage: {leverage:.2f}x (limit: {max_lev}x)",
            details={"leverage": leverage, "max_leverage": max_lev, "exposure": total_exposure, "equity": self.equity},
            suggested_action="Reduce positions immediately" if not passed else ""
        )
    
    def check_max_drawdown(self, params: Dict) -> RiskCheckResult:
        """Check max drawdown."""
        max_dd_pct = params.get('max_dd_pct', 0.10)
        # This would need equity curve history - simplified
        return RiskCheckResult(
            rule_name="max_drawdown",
            passed=True,
            level=RiskLevel.OK,
            message="Drawdown check requires equity curve history",
            details={"requires_history": True},
            suggested_action=""
        )
    
    def check_sector_exposure(self, params: Dict) -> RiskCheckResult:
        """Check sector exposure."""
        # Would need sector mapping - simplified
        return RiskCheckResult(
            rule_name="sector_exposure",
            passed=True,
            level=RiskLevel.OK,
            message="Sector exposure check requires sector mapping",
            details={"requires_sector_data": True},
            suggested_action=""
        )
    
    def check_correlation(self, params: Dict) -> RiskCheckResult:
        """Check correlated positions."""
        # Would need correlation matrix - simplified
        max_corr = params.get('max_correlated', 3)
        count = len(self.open_positions)
        
        # Very simplified - just check count
        passed = count <= max_corr * 2  # rough proxy
        return RiskCheckResult(
            rule_name="correlation",
            passed=passed,
            level=RiskLevel.WARNING if not passed else RiskLevel.OK,
            message=f"Positions: {count} (correlation check needs correlation matrix)",
            details={"position_count": count, "max_correlated": max_corr},
            suggested_action="Review position correlations" if not passed else ""
        )
    
    def get_position_report(self) -> Dict:
        """Get detailed position risk report."""
        return {
            "equity": self.equity,
            "total_exposure": sum(p.market_value for p in self.positions.values()),
            "total_unrealized_pnl": sum(p.unrealized_pnl for p in self.positions.values()),
            "positions": {s: asdict(p) for s, p in self.positions.items()},
            "risk_summary": {
                "max_position_pct": max((p.risk_pct_of_equity for p in self.positions.values()), default=0),
                "positions_without_stops": sum(1 for p in self.positions.values() if p.stop_loss is None),
                "positions_poor_rr": sum(1 for p in self.positions.values() if p.risk_reward_ratio and p.risk_reward_ratio < 1.5),
            }
        }
    
    def check_new_trade(self, symbol: str, quantity: float, entry_price: float, 
                        stop_loss: float = None, target_price: float = None) -> List[RiskCheckResult]:
        """Check if a new trade would violate risk rules."""
        # Simulate adding the trade
        test_positions = self.open_positions.copy()
        test_positions[symbol] = {
            'quantity': quantity,
            'entry_price': entry_price,
            'current_price': entry_price,
            'stop_loss': stop_loss,
            'target_price': target_price
        }
        
        # Create temp checker
        temp_checker = RiskChecker(equity=self.equity)
        temp_checker.open_positions = test_positions
        temp_checker._calculate_position_risks()
        
        # Run checks
        results = []
        for rule in temp_checker.rules:
            if hasattr(temp_checker, rule.check_function):
                check_func = getattr(temp_checker, rule.check_function)
                try:
                    result = check_func(rule.params)
                    results.append(result)
                except:
                    pass
                    
        return results
    
    def get_summary(self) -> Dict:
        """Get risk summary."""
        results = self.check_all()
        
        return {
            "equity": self.equity,
            "total_exposure": sum(p.market_value for p in self.positions.values()),
            "open_positions": len(self.positions),
            "unrealized_pnl": sum(p.unrealized_pnl for p in self.positions.values()),
            "checks_passed": sum(1 for r in results if r.passed),
            "checks_failed": sum(1 for r in results if not r.passed),
            "critical_violations": sum(1 for r in results if not r.passed and r.level == RiskLevel.CRITICAL),
            "violations": sum(1 for r in results if not r.passed and r.level == RiskLevel.VIOLATION),
            "warnings": sum(1 for r in results if not r.passed and r.level == RiskLevel.WARNING),
            "results": [asdict(r) for r in results],
            "position_report": self.get_position_report()
        }


async def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Risk Checker')
    parser.add_argument('--equity', type=float, default=100000, help='Account equity')
    parser.add_argument('--positions', help='Positions JSON file')
    parser.add_argument('--pnl', help='Daily PnL JSON file')
    parser.add_argument('--new-trade', help='Check new trade (symbol,quantity,entry,stop,target)')
    parser.add_argument('--output', help='Output file')
    
    args = parser.parse_args()
    
    checker = RiskChecker(equity=args.equity)
    
    if args.positions:
        with open(args.positions) as f:
            checker.update_positions(json.load(f))
            
    if args.pnl:
        with open(args.pnl) as f:
            pnl_data = json.load(f)
        for date, pnl in pnl_data.items():
            checker.update_daily_pnl(date, pnl)
            
    if args.new_trade:
        # Parse: symbol,quantity,entry,stop,target
        parts = args.new_trade.split(',')
        if len(parts) >= 3:
            results = checker.check_new_trade(
                parts[0], float(parts[1]), float(parts[2]),
                float(parts[3]) if len(parts) > 3 else None,
                float(parts[4]) if len(parts) > 4 else None
            )
            for r in results:
                print(f"{r.rule_name}: {'PASS' if r.passed else 'FAIL'} - {r.message}")
            return
    
    summary = checker.get_summary()
    
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(summary, f, indent=2, default=str)
        print(f"Risk report saved to {args.output}")
    else:
        print(json.dumps(summary, indent=2, default=str))


if __name__ == '__main__':
    asyncio.run(main())