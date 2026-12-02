#!/usr/bin/env python3
"""
Trade Importer - Import trades from various broker APIs.
Supports Alpaca, Moomoo, Tradier, and generic CSV/JSON formats.
"""

import asyncio
import json
import csv
import sys
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict, field
from enum import Enum
from pathlib import Path
import hashlib


class BrokerType(Enum):
    ALPACA = "alpaca"
    MOOMOO = "moomoo"
    TRADIER = "tradier"
    CSV = "csv"
    JSON = "json"
    GENERIC = "generic"


@dataclass
class Trade:
    """Standardized trade representation."""
    trade_id: str
    broker: str
    symbol: str
    asset_class: str  # equity, crypto, option, future
    side: str  # buy, sell
    quantity: float
    entry_time: datetime
    entry_price: float
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    pnl: Optional[float] = None
    pnl_pct: Optional[float] = None
    fees: float = 0.0
    slippage: float = 0.0
    strategy: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    notes: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        # Convert datetime to ISO string
        d['entry_time'] = self.entry_time.isoformat() if self.entry_time else None
        d['exit_time'] = self.exit_time.isoformat() if self.exit_time else None
        return d
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Trade':
        # Convert ISO strings back to datetime
        if isinstance(data.get('entry_time'), str):
            data['entry_time'] = datetime.fromisoformat(data['entry_time'].replace('Z', '+00:00'))
        if isinstance(data.get('exit_time'), str) and data['exit_time']:
            data['exit_time'] = datetime.fromisoformat(data['exit_time'].replace('Z', '+00:00'))
        return cls(**data)
    
    def calculate_pnl(self) -> float:
        """Calculate PnL if not already set."""
        if self.pnl is not None:
            return self.pnl
        
        if self.exit_price is None or self.exit_time is None:
            return 0.0
            
        if self.side == 'buy':
            pnl = (self.exit_price - self.entry_price) * self.quantity
        else:
            pnl = (self.entry_price - self.exit_price) * self.quantity
            
        return pnl - self.fees - self.slippage


class TradeImporter:
    """Import trades from various sources."""
    
    def __init__(self):
        self.trades: List[Trade] = []
        self.seen_ids: set = set()
        
    def import_alpaca(self, activities: List[Dict], account_id: str = "") -> List[Trade]:
        """Import trades from Alpaca activities."""
        trades = []
        
        # Group activities by order_id to pair fills
        orders = {}
        for activity in activities:
            if activity.get('activity_type') == 'FILL':
                order_id = activity.get('order_id', '')
                if order_id not in orders:
                    orders[order_id] = {'buys': [], 'sells': []}
                
                fill = {
                    'symbol': activity.get('symbol', ''),
                    'qty': float(activity.get('qty', 0)),
                    'price': float(activity.get('price', 0)),
                    'side': activity.get('side', '').lower(),
                    'time': activity.get('transaction_time', ''),
                    'order_id': order_id,
                    'fees': float(activity.get('fees', 0)),
                }
                
                if fill['side'] == 'buy':
                    orders[order_id]['buys'].append(fill)
                else:
                    orders[order_id]['sells'].append(fill)
        
        # Pair buys and sells for round trips
        for order_id, data in orders.items():
            buys = data['buys']
            sells = data['sells']
            
            # Simple FIFO matching
            for buy in buys:
                remaining_qty = buy['qty']
                for sell in sells:
                    if sell['qty'] <= 0:
                        continue
                    matched_qty = min(remaining_qty, sell['qty'])
                    
                    trade = Trade(
                        trade_id=f"alpaca:{buy['symbol']}:{order_id}:{hashlib.md5(f'{buy}{sell}'.encode()).hexdigest()[:8]}",
                        broker="alpaca",
                        symbol=buy['symbol'],
                        asset_class="equity" if '/' not in buy['symbol'] else "crypto",
                        side="long",
                        quantity=matched_qty,
                        entry_time=datetime.fromisoformat(buy['time'].replace('Z', '+00:00')),
                        entry_price=buy['price'],
                        exit_time=datetime.fromisoformat(sell['time'].replace('Z', '+00:00')),
                        exit_price=sell['price'],
                        fees=buy.get('fees', 0) + sell.get('fees', 0),
                    )
                    trade.pnl = trade.calculate_pnl()
                    trade.pnl_pct = (trade.pnl / (trade.entry_price * trade.quantity)) * 100 if trade.entry_price > 0 else 0
                    trades.append(trade)
                    
                    remaining_qty -= matched_qty
                    sell['qty'] -= matched_qty
                    if remaining_qty <= 0:
                        break
                        
        self._add_trades(trades)
        return trades
    
    def import_moomoo(self, order_updates: List[Dict]) -> List[Trade]:
        """Import trades from Moomoo order updates."""
        trades = []
        
        # Group by order_id
        orders = {}
        for update in order_updates:
            if update.get('status') == 'filled':
                order_id = update.get('order_id', '')
                if order_id not in orders:
                    orders[order_id] = {'buys': [], 'sells': []}
                
                fill = {
                    'symbol': update.get('symbol', '').replace('US.', ''),
                    'qty': float(update.get('filled_qty', 0)),
                    'price': float(update.get('filled_avg_price', 0)),
                    'side': update.get('side', '').lower(),
                    'time': update.get('filled_time', ''),
                    'order_id': order_id,
                }
                
                if fill['side'] == 'buy':
                    orders[order_id]['buys'].append(fill)
                else:
                    orders[order_id]['sells'].append(fill)
        
        # Pair buys and sells
        for order_id, data in orders.items():
            for buy in data['buys']:
                for sell in data['sells']:
                    if sell['qty'] <= 0:
                        continue
                    matched_qty = min(buy['qty'], sell['qty'])
                    
                    trade = Trade(
                        trade_id=f"moomoo:{buy['symbol']}:{order_id}:{hashlib.md5(f'{buy}{sell}'.encode()).hexdigest()[:8]}",
                        broker="moomoo",
                        symbol=buy['symbol'],
                        asset_class="equity",
                        side="long",
                        quantity=matched_qty,
                        entry_time=datetime.fromisoformat(buy['time'].replace('Z', '+00:00')),
                        entry_price=buy['price'],
                        exit_time=datetime.fromisoformat(sell['time'].replace('Z', '+00:00')),
                        exit_price=sell['price'],
                    )
                    trade.pnl = trade.calculate_pnl()
                    trade.pnl_pct = (trade.pnl / (trade.entry_price * trade.quantity)) * 100 if trade.entry_price > 0 else 0
                    trades.append(trade)
                    
                    buy['qty'] -= matched_qty
                    sell['qty'] -= matched_qty
                    if buy['qty'] <= 0:
                        break
                        
        self._add_trades(trades)
        return trades
    
    def import_tradier(self, orders: List[Dict]) -> List[Trade]:
        """Import trades from Tradier orders."""
        trades = []
        
        for order in orders:
            if order.get('status') == 'filled':
                # Tradier typically has one order per trade
                symbol = order.get('symbol', '')
                qty = float(order.get('quantity', 0))
                side = order.get('side', '').lower()
                price = float(order.get('avg_fill_price', 0))
                time = order.get('fill_time', '')
                
                trade = Trade(
                    trade_id=f"tradier:{symbol}:{order.get('id', '')}",
                    broker="tradier",
                    symbol=symbol,
                    asset_class="equity",
                    side="long" if side == 'buy' else "short",
                    quantity=qty,
                    entry_time=datetime.fromisoformat(time.replace('Z', '+00:00')),
                    entry_price=price,
                    # For open positions, no exit yet
                    exit_time=None,
                    exit_price=None,
                )
                trades.append(trade)
                
        self._add_trades(trades)
        return trades
    
    def import_csv(self, file_path: str, mapping: Dict[str, str] = None) -> List[Trade]:
        """Import trades from CSV file."""
        trades = []
        
        default_mapping = {
            'trade_id': 'trade_id',
            'broker': 'broker',
            'symbol': 'symbol',
            'asset_class': 'asset_class',
            'side': 'side',
            'quantity': 'quantity',
            'entry_time': 'entry_time',
            'entry_price': 'entry_price',
            'exit_time': 'exit_time',
            'exit_price': 'exit_price',
            'pnl': 'pnl',
            'fees': 'fees',
            'strategy': 'strategy',
            'tags': 'tags',
            'notes': 'notes',
        }
        
        mapping = mapping or default_mapping
        
        with open(file_path, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                trade_data = {}
                for field, csv_col in mapping.items():
                    if csv_col in row:
                        trade_data[field] = row[csv_col]
                
                # Parse required fields
                try:
                    trade = Trade(
                        trade_id=trade_data.get('trade_id', f"csv:{hashlib.md5(str(row).encode()).hexdigest()[:8]}"),
                        broker=trade_data.get('broker', 'unknown'),
                        symbol=trade_data.get('symbol', ''),
                        asset_class=trade_data.get('asset_class', 'equity'),
                        side=trade_data.get('side', 'long'),
                        quantity=float(trade_data.get('quantity', 0)),
                        entry_time=datetime.fromisoformat(trade_data['entry_time'].replace('Z', '+00:00')),
                        entry_price=float(trade_data.get('entry_price', 0)),
                        exit_time=datetime.fromisoformat(trade_data['exit_time'].replace('Z', '+00:00')) if trade_data.get('exit_time') else None,
                        exit_price=float(trade_data['exit_price']) if trade_data.get('exit_price') else None,
                        fees=float(trade_data.get('fees', 0)),
                        strategy=trade_data.get('strategy', ''),
                        tags=trade_data.get('tags', '').split(';') if trade_data.get('tags') else [],
                        notes=trade_data.get('notes', ''),
                    )
                    if trade.exit_price:
                        trade.pnl = trade.calculate_pnl()
                        trade.pnl_pct = (trade.pnl / (trade.entry_price * trade.quantity)) * 100 if trade.entry_price > 0 else 0
                    trades.append(trade)
                except Exception as e:
                    print(f"Error parsing row: {e}")
                    continue
                    
        self._add_trades(trades)
        return trades
    
    def import_json(self, file_path: str) -> List[Trade]:
        """Import trades from JSON file."""
        with open(file_path, 'r') as f:
            data = json.load(f)
            
        trades = []
        items = data if isinstance(data, list) else data.get('trades', [])
        
        for item in items:
            try:
                trade = Trade.from_dict(item)
                trades.append(trade)
            except Exception as e:
                print(f"Error parsing trade: {e}")
                continue
                
        self._add_trades(trades)
        return trades
    
    def _add_trades(self, trades: List[Trade]):
        """Add trades, avoiding duplicates."""
        for trade in trades:
            if trade.trade_id not in self.seen_ids:
                self.trades.append(trade)
                self.seen_ids.add(trade.trade_id)
    
    def get_all_trades(self) -> List[Trade]:
        """Get all imported trades."""
        return self.trades
    
    def export_json(self, file_path: str):
        """Export trades to JSON."""
        data = {
            'exported_at': datetime.now(timezone.utc).isoformat(),
            'count': len(self.trades),
            'trades': [t.to_dict() for t in self.trades]
        }
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    def export_csv(self, file_path: str):
        """Export trades to CSV."""
        if not self.trades:
            return
            
        fieldnames = [
            'trade_id', 'broker', 'symbol', 'asset_class', 'side', 'quantity',
            'entry_time', 'entry_price', 'exit_time', 'exit_price',
            'pnl', 'pnl_pct', 'fees', 'strategy', 'tags', 'notes'
        ]
        
        with open(file_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for trade in self.trades:
                row = trade.to_dict()
                row['tags'] = ';'.join(trade.tags)
                writer.writerow(row)
    
    def get_stats(self) -> Dict:
        """Get import statistics."""
        return {
            'total_trades': len(self.trades),
            'by_broker': {},
            'by_symbol': {},
            'date_range': {
                'earliest': min((t.entry_time for t in self.trades), default=None),
                'latest': max((t.entry_time for t in self.trades), default=None),
            }
        }


async def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Trade Importer')
    parser.add_argument('--source', choices=['alpaca', 'moomoo', 'tradier', 'csv', 'json'], required=True)
    parser.add_argument('--input', required=True, help='Input file or data')
    parser.add_argument('--output', help='Output file (JSON/CSV)')
    parser.add_argument('--format', choices=['json', 'csv'], default='json')
    
    args = parser.parse_args()
    
    importer = TradeImporter()
    
    if args.source == 'alpaca':
        with open(args.input) as f:
            data = json.load(f)
        activities = data if isinstance(data, list) else data.get('activities', [])
        importer.import_alpaca(activities)
    elif args.source == 'moomoo':
        with open(args.input) as f:
            data = json.load(f)
        updates = data if isinstance(data, list) else data.get('order_updates', [])
        importer.import_moomoo(updates)
    elif args.source == 'tradier':
        with open(args.input) as f:
            data = json.load(f)
        orders = data if isinstance(data, list) else data.get('orders', [])
        importer.import_tradier(orders)
    elif args.source == 'csv':
        importer.import_csv(args.input)
    elif args.source == 'json':
        importer.import_json(args.input)
    
    if args.output:
        if args.format == 'json':
            importer.export_json(args.output)
        else:
            importer.export_csv(args.output)
    
    stats = importer.get_stats()
    print(json.dumps(stats, indent=2, default=str))


if __name__ == '__main__':
    asyncio.run(main())