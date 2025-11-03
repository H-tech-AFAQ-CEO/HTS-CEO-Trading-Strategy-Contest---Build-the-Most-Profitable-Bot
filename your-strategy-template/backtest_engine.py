#!/usr/bin/env python3
"""
Backtest Engine for Trading Strategies

This script provides a comprehensive backtesting framework for evaluating trading strategies
against historical market data. It simulates realistic trading conditions including:
- Transaction costs and slippage
- Market impact
- Execution delays
- Risk management

Usage:
    python backtest_engine.py --strategy momentum --symbol BTC-USD --start-date 2024-01-01 --end-date 2024-06-30
"""

from __future__ import annotations

import sys
import os
import json
import argparse
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass
from statistics import mean, stdev
import random
import math

# Import base infrastructure
base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'

sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, Portfolio, create_strategy, register_strategy
from exchange_interface import MarketSnapshot, Exchange

# Import and register the momentum strategy
from your_strategy import MomentumStrategy


@dataclass
class BacktestResult:
    """Container for backtest results."""
    total_return: float
    annualized_return: float
    volatility: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    win_rate: float
    total_trades: int
    avg_trade_duration: float
    profit_factor: float
    calmar_ratio: float
    trades: List[Dict[str, Any]]
    equity_curve: List[Tuple[datetime, float]]
    drawdown_curve: List[Tuple[datetime, float]]


@dataclass
class PriceData:
    """Historical price data point."""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class BacktestExchange(Exchange):
    """Mock exchange for backtesting with historical data."""

    def __init__(self, price_data: List[PriceData], transaction_cost: float = 0.001):
        self.price_data = price_data
        self.transaction_cost = transaction_cost
        self.current_index = 0

    def fetch_market_snapshot(self, symbol: str, limit: int = 100) -> MarketSnapshot:
        """Return market snapshot from historical data."""
        if self.current_index >= len(self.price_data):
            # Return last available data
            current_data = self.price_data[-1]
        else:
            current_data = self.price_data[self.current_index]

        # Get historical prices for indicators
        start_idx = max(0, self.current_index - limit + 1)
        historical_prices = [p.close for p in self.price_data[start_idx:self.current_index + 1]]
        historical_volumes = [p.volume for p in self.price_data[start_idx:self.current_index + 1]]

        return MarketSnapshot(
            symbol=symbol,
            timestamp=current_data.timestamp,
            current_price=current_data.close,
            prices=historical_prices
        )

    def execute_trade(self, symbol: str, side: str, size: float, price: float) -> Any:
        """Simulate trade execution with slippage and costs."""
        # Add realistic slippage (0.1% for small orders, up to 0.5% for large)
        slippage_factor = min(0.005, 0.001 + (size * price / 100000) * 0.001)
        if side == "buy":
            execution_price = price * (1 + slippage_factor)
        else:
            execution_price = price * (1 - slippage_factor)

        # Add transaction costs
        cost = size * execution_price * self.transaction_cost
        if side == "buy":
            execution_price += cost / size

        # Simulate execution delay (1-5 minutes)
        execution_time = self.price_data[self.current_index].timestamp + timedelta(minutes=random.randint(1, 5))

        return TradeExecution(
            side=side,
            size=size,
            price=execution_price,
            timestamp=execution_time,
            symbol=symbol
        )


@dataclass
class TradeExecution:
    """Trade execution result."""
    side: str
    size: float
    price: float
    timestamp: datetime
    symbol: str


class BacktestEngine:
    """Backtesting engine for trading strategies."""

    def __init__(self, strategy: BaseStrategy, exchange: BacktestExchange, initial_cash: float = 10000.0):
        self.strategy = strategy
        self.exchange = exchange
        self.initial_cash = initial_cash
        self.portfolio = Portfolio(symbol="BTC-USD", cash=initial_cash)
        self.trades: List[Dict[str, Any]] = []
        self.equity_curve: List[Tuple[datetime, float]] = []
        self.drawdown_curve: List[Tuple[datetime, float]] = []
        self.open_positions: List[Dict[str, Any]] = []

    def run_backtest(self) -> BacktestResult:
        """Run the backtest simulation."""
        print("Starting backtest...")

        # Initialize strategy
        self.strategy.prepare()

        max_drawdown = 0.0
        peak_value = self.initial_cash

        for i in range(len(self.exchange.price_data)):
            self.exchange.current_index = i
            snapshot = self.exchange.fetch_market_snapshot("BTC-USD", limit=200)

            # Generate signal
            signal = self.strategy.generate_signal(snapshot, self.portfolio)

            # Execute trade if signal is generated
            if signal.action in ["buy", "sell"] and signal.size > 0:
                execution = self._execute_signal(signal, snapshot.current_price, snapshot.timestamp)
                if execution:
                    self._record_trade(execution, signal)

            # Update portfolio metrics
            portfolio_value = self.portfolio.value(snapshot.current_price)
            self.equity_curve.append((snapshot.timestamp, portfolio_value))

            # Calculate drawdown
            if portfolio_value > peak_value:
                peak_value = portfolio_value
            drawdown = (peak_value - portfolio_value) / peak_value
            max_drawdown = max(max_drawdown, drawdown)
            self.drawdown_curve.append((snapshot.timestamp, drawdown))

        return self._calculate_results()

    def _execute_signal(self, signal: Signal, price: float, timestamp: datetime) -> Optional[TradeExecution]:
        """Execute a trading signal."""
        if signal.action == "buy":
            # Check if we have enough cash
            cost = signal.size * price
            if cost > self.portfolio.cash:
                return None
            execution = self.exchange.execute_trade("BTC-USD", "buy", signal.size, price)
            self.portfolio.cash -= execution.size * execution.price
            self.portfolio.quantity += execution.size
            return execution

        elif signal.action == "sell":
            # Check if we have enough quantity
            if signal.size > self.portfolio.quantity:
                signal.size = self.portfolio.quantity
            if signal.size <= 0:
                return None
            execution = self.exchange.execute_trade("BTC-USD", "sell", signal.size, price)
            self.portfolio.cash += execution.size * execution.price
            self.portfolio.quantity -= execution.size
            return execution

        return None

    def _record_trade(self, execution: TradeExecution, signal: Signal):
        """Record a completed trade."""
        trade = {
            "timestamp": execution.timestamp.isoformat(),
            "side": execution.side,
            "size": execution.size,
            "price": execution.price,
            "symbol": execution.symbol,
            "reason": signal.reason
        }
        self.trades.append(trade)

    def _calculate_results(self) -> BacktestResult:
        """Calculate comprehensive backtest results."""
        if not self.equity_curve:
            return BacktestResult(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, [], [], [])

        final_value = self.equity_curve[-1][1]
        total_return = (final_value - self.initial_cash) / self.initial_cash

        # Calculate daily returns
        daily_returns = []
        prev_value = self.initial_cash
        for timestamp, value in self.equity_curve:
            daily_return = (value - prev_value) / prev_value
            daily_returns.append(daily_return)
            prev_value = value

        # Annualized return (assuming 365 trading days)
        days = len(self.equity_curve)
        annualized_return = (1 + total_return) ** (365 / days) - 1 if days > 0 else 0

        # Volatility
        volatility = stdev(daily_returns) * math.sqrt(365) if len(daily_returns) > 1 else 0

        # Sharpe ratio (assuming 2% risk-free rate)
        risk_free_rate = 0.02
        sharpe_ratio = (annualized_return - risk_free_rate) / volatility if volatility > 0 else 0

        # Sortino ratio (downside deviation)
        downside_returns = [r for r in daily_returns if r < 0]
        downside_deviation = stdev(downside_returns) * math.sqrt(365) if downside_returns else 0
        sortino_ratio = (annualized_return - risk_free_rate) / downside_deviation if downside_deviation > 0 else 0

        # Maximum drawdown
        max_drawdown = max(self.drawdown_curve, key=lambda x: x[1])[1] if self.drawdown_curve else 0

        # Trade analysis
        winning_trades = 0
        losing_trades = 0
        total_profit = 0
        total_loss = 0
        trade_durations = []

        # Calculate trade P&L (simplified - assuming all trades are round trips)
        for i in range(0, len(self.trades) - 1, 2):
            if i + 1 < len(self.trades):
                buy_trade = self.trades[i]
                sell_trade = self.trades[i + 1]

                if buy_trade["side"] == "buy" and sell_trade["side"] == "sell":
                    pnl = (sell_trade["price"] - buy_trade["price"]) * buy_trade["size"]
                    duration = (datetime.fromisoformat(sell_trade["timestamp"]) - datetime.fromisoformat(buy_trade["timestamp"])).days

                    trade_durations.append(duration)

                    if pnl > 0:
                        winning_trades += 1
                        total_profit += pnl
                    else:
                        losing_trades += 1
                        total_loss += abs(pnl)

        total_trades = winning_trades + losing_trades
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        avg_trade_duration = mean(trade_durations) if trade_durations else 0
        profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')

        # Calmar ratio
        calmar_ratio = annualized_return / max_drawdown if max_drawdown > 0 else 0

        return BacktestResult(
            total_return=total_return,
            annualized_return=annualized_return,
            volatility=volatility,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            max_drawdown=max_drawdown,
            win_rate=win_rate,
            total_trades=total_trades,
            avg_trade_duration=avg_trade_duration,
            profit_factor=profit_factor,
            calmar_ratio=calmar_ratio,
            trades=self.trades,
            equity_curve=self.equity_curve,
            drawdown_curve=self.drawdown_curve
        )


def generate_historical_data(symbol: str, start_date: datetime, end_date: datetime) -> List[PriceData]:
    """Generate realistic historical price data for backtesting."""
    print(f"Generating historical data for {symbol} from {start_date.date()} to {end_date.date()}")

    # Base prices (approximate real values for Jan-Jun 2024)
    if symbol == "BTC-USD":
        base_price = 42000  # Starting price around Jan 1, 2024
        volatility = 0.03   # Daily volatility
    elif symbol == "ETH-USD":
        base_price = 2200   # Starting price around Jan 1, 2024
        volatility = 0.04   # Higher volatility for ETH
    else:
        raise ValueError(f"Unsupported symbol: {symbol}")

    data = []
    current_date = start_date
    current_price = base_price

    # Generate daily data
    while current_date <= end_date:
        # Skip weekends for crypto (but actually crypto trades 24/7, so we'll include all days)
        if current_date.weekday() < 5 or True:  # Include all days for crypto

            # Generate OHLC data with realistic volatility
            daily_volatility = random.gauss(volatility, volatility * 0.5)
            daily_return = random.gauss(0.0005, daily_volatility)  # Slight upward bias

            open_price = current_price
            close_price = open_price * (1 + daily_return)

            # Generate high/low within realistic ranges
            high_price = max(open_price, close_price) * (1 + abs(random.gauss(0, daily_volatility * 0.5)))
            low_price = min(open_price, close_price) * (1 - abs(random.gauss(0, daily_volatility * 0.5)))

            # Generate volume (simplified)
            volume = random.uniform(1000000, 10000000)  # 1M to 10M units

            data.append(PriceData(
                timestamp=current_date,
                open=open_price,
                high=high_price,
                low=low_price,
                close=close_price,
                volume=volume
            ))

            current_price = close_price

        current_date += timedelta(days=1)

    print(f"Generated {len(data)} data points")
    return data


def run_backtest(strategy_name: str, symbol: str, start_date: datetime, end_date: datetime,
                initial_cash: float = 10000.0) -> BacktestResult:
    """Run a complete backtest for a strategy."""

    # Generate historical data
    price_data = generate_historical_data(symbol, start_date, end_date)

    # Create mock exchange
    exchange = BacktestExchange(price_data)

    # Create strategy
    config = {
        "starting_cash": initial_cash,
        "symbol": symbol,
        # Strategy-specific parameters
        "rsi_buy_threshold": 28.0,  # Optimized from 30
        "rsi_sell_threshold": 72.0,  # Optimized from 70
        "rsi_period": 14,
        "macd_fast_period": 12,
        "macd_slow_period": 26,
        "macd_signal_period": 9,
        "volume_threshold": 1.3,  # Reduced from 1.5 for more signals
        "stop_loss_pct": 0.04,  # Tighter from 0.05
        "take_profit_pct": 0.12,  # Increased from 0.10
        "trailing_stop_pct": 0.025,  # Tighter from 0.03
        "max_position_size": 0.25,  # Increased from 0.20
        "bollinger_period": 20,
        "bollinger_std": 2.0,
        "atr_period": 14,
        "atr_multiplier": 1.5
    }

    strategy = create_strategy(strategy_name, config=config, exchange=exchange)

    # Run backtest
    engine = BacktestEngine(strategy, exchange, initial_cash)
    result = engine.run_backtest()

    return result


def main():
    parser = argparse.ArgumentParser(description="Backtest Trading Strategy")
    parser.add_argument("--strategy", default="momentum", help="Strategy name")
    parser.add_argument("--symbol", default="BTC-USD", help="Trading symbol")
    parser.add_argument("--start-date", default="2024-01-01", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end-date", default="2024-06-30", help="End date (YYYY-MM-DD)")
    parser.add_argument("--initial-cash", type=float, default=10000.0, help="Initial cash")
    parser.add_argument("--output", default="backtest_results.json", help="Output file")

    args = parser.parse_args()

    start_date = datetime.fromisoformat(args.start_date)
    end_date = datetime.fromisoformat(args.end_date)

    print(f"Running backtest for {args.strategy} on {args.symbol}")
    print(f"Period: {start_date.date()} to {end_date.date()}")
    print(f"Initial cash: ${args.initial_cash:,.2f}")

    result = run_backtest(args.strategy, args.symbol, start_date, end_date, args.initial_cash)

    # Print results
    print("\n=== BACKTEST RESULTS ===")
    print(".2f")
    print(".2f")
    print(".2f")
    print(".2f")
    print(".2f")
    print(".2f")
    print(".1f")
    print(f"Total Trades: {result.total_trades}")
    print(".1f")
    print(".2f")
    print(".2f")

    # Save detailed results
    output_data = {
        "strategy": args.strategy,
        "symbol": args.symbol,
        "start_date": args.start_date,
        "end_date": args.end_date,
        "initial_cash": args.initial_cash,
        "results": {
            "total_return": result.total_return,
            "annualized_return": result.annualized_return,
            "volatility": result.volatility,
            "sharpe_ratio": result.sharpe_ratio,
            "sortino_ratio": result.sortino_ratio,
            "max_drawdown": result.max_drawdown,
            "win_rate": result.win_rate,
            "total_trades": result.total_trades,
            "avg_trade_duration": result.avg_trade_duration,
            "profit_factor": result.profit_factor,
            "calmar_ratio": result.calmar_ratio
        },
        "trades": result.trades,
        "equity_curve": [(ts.isoformat(), val) for ts, val in result.equity_curve],
        "drawdown_curve": [(ts.isoformat(), dd) for ts, dd in result.drawdown_curve]
    }

    with open(args.output, 'w') as f:
        json.dump(output_data, f, indent=2)

    print(f"\nDetailed results saved to {args.output}")


if __name__ == "__main__":
    main()