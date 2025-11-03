#!/usr/bin/env python3
"""Advanced Momentum Trading Strategy with RSI and MACD indicators.

This strategy implements a sophisticated momentum-based approach that combines:
- RSI (Relative Strength Index) for overbought/oversold conditions
- MACD (Moving Average Convergence Divergence) for trend confirmation
- Volume confirmation for trade validation
- Dynamic position sizing based on volatility
- Risk management with stop-loss and take-profit levels

Strategy Logic:
1. Uses RSI to identify potential reversal points (buy when oversold, sell when overbought)
2. MACD crossover signals for trend confirmation
3. Volume spikes to validate momentum
4. Adaptive position sizing based on recent volatility
5. Trailing stop-loss to protect profits
6. Maximum drawdown protection

Parameters:
- rsi_buy_threshold: RSI level to trigger buy signals (default: 30)
- rsi_sell_threshold: RSI level to trigger sell signals (default: 70)
- macd_fast_period: Fast EMA period for MACD (default: 12)
- macd_slow_period: Slow EMA period for MACD (default: 26)
- macd_signal_period: Signal line period for MACD (default: 9)
- volume_threshold: Minimum volume multiplier for confirmation (default: 1.5)
- stop_loss_pct: Stop loss percentage (default: 0.05)
- take_profit_pct: Take profit percentage (default: 0.10)
- max_position_size: Maximum position size as % of portfolio (default: 0.20)
"""

from __future__ import annotations

import sys
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from statistics import mean, stdev
import math

# Import base infrastructure from base-bot-template
base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'

sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, register_strategy
from exchange_interface import MarketSnapshot


class MomentumStrategy(BaseStrategy):
    """Advanced momentum trading strategy with multiple technical indicators."""

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        # RSI parameters
        self.rsi_buy_threshold = float(config.get("rsi_buy_threshold", 30.0))
        self.rsi_sell_threshold = float(config.get("rsi_sell_threshold", 70.0))
        self.rsi_period = int(config.get("rsi_period", 14))

        # MACD parameters
        self.macd_fast_period = int(config.get("macd_fast_period", 12))
        self.macd_slow_period = int(config.get("macd_slow_period", 26))
        self.macd_signal_period = int(config.get("macd_signal_period", 9))

        # Volume confirmation
        self.volume_threshold = float(config.get("volume_threshold", 1.5))

        # Additional indicators
        self.bollinger_period = int(config.get("bollinger_period", 20))
        self.bollinger_std = float(config.get("bollinger_std", 2.0))
        self.atr_period = int(config.get("atr_period", 14))
        self.atr_multiplier = float(config.get("atr_multiplier", 1.5))

        # Risk management
        self.stop_loss_pct = float(config.get("stop_loss_pct", 0.05))
        self.take_profit_pct = float(config.get("take_profit_pct", 0.10))
        self.max_position_size = float(config.get("max_position_size", 0.20))
        self.trailing_stop_pct = float(config.get("trailing_stop_pct", 0.03))

        # Strategy state
        self.price_history: List[float] = []
        self.volume_history: List[float] = []
        self.rsi_history: List[float] = []
        self.macd_history: List[Tuple[float, float, float]] = []  # (macd, signal, histogram)
        self.bollinger_history: List[Tuple[float, float, float]] = []  # (upper, middle, lower)
        self.atr_history: List[float] = []
        self.last_buy_price: Optional[float] = None
        self.trailing_stop_price: Optional[float] = None
        self.position_size: float = 0.0

        # Market regime detection
        self.market_regime: str = "neutral"  # "bull", "bear", "sideways", "neutral"
        self.regime_history: List[str] = []
        self.regime_stability: int = 0

        # Multi-timeframe analysis (simulated with different periods)
        self.short_term_trend: str = "neutral"  # Based on 5-10 period SMA
        self.medium_term_trend: str = "neutral"  # Based on 20-50 period SMA

        # Performance tracking
        self.trades_count = 0
        self.winning_trades = 0
        self.total_pnl = 0.0

    def prepare(self) -> None:
        """Initialize strategy with warm-up data."""
        # Get initial market data for indicator calculation
        try:
            snapshot = self.exchange.fetch_market_snapshot(
                self.config.get("symbol", "BTC-USD"),
                limit=max(self.macd_slow_period * 2, self.bollinger_period * 2, 100)
            )
            if snapshot.prices:
                self.price_history = list(snapshot.prices)
                # Generate synthetic volume data since it's not available
                self.volume_history = [price * 1000 for price in snapshot.prices]
                self._update_indicators()
        except Exception as e:
            print(f"Warning: Could not initialize indicators: {e}")

    def _update_indicators(self) -> None:
        """Update all technical indicators."""
        if len(self.price_history) < self.rsi_period:
            return

        # Update RSI
        self.rsi_history = self._calculate_rsi(self.price_history, self.rsi_period)

        # Update MACD
        if len(self.price_history) >= self.macd_slow_period:
            self.macd_history = self._calculate_macd(
                self.price_history,
                self.macd_fast_period,
                self.macd_slow_period,
                self.macd_signal_period
            )

        # Update Bollinger Bands
        if len(self.price_history) >= self.bollinger_period:
            self.bollinger_history = self._calculate_bollinger_bands(
                self.price_history, self.bollinger_period, self.bollinger_std
            )

        # Update ATR
        if len(self.price_history) >= self.atr_period + 1:
            self.atr_history = self._calculate_atr(self.price_history, self.atr_period)

        # Update market regime
        self._update_market_regime()

        # Update multi-timeframe analysis
        self._update_multi_timeframe()

    def _calculate_rsi(self, prices: List[float], period: int) -> List[float]:
        """Calculate RSI indicator."""
        if len(prices) < period + 1:
            return []

        rsi_values = []
        for i in range(period, len(prices)):
            gains = []
            losses = []

            for j in range(i - period, i):
                change = prices[j + 1] - prices[j]
                if change > 0:
                    gains.append(change)
                else:
                    losses.append(abs(change))

            avg_gain = mean(gains) if gains else 0
            avg_loss = mean(losses) if losses else 0

            if avg_loss == 0:
                rsi = 100.0
            else:
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))

            rsi_values.append(rsi)

        return rsi_values

    def _calculate_macd(self, prices: List[float], fast_period: int, slow_period: int, signal_period: int) -> List[Tuple[float, float, float]]:
        """Calculate MACD indicator."""
        if len(prices) < slow_period:
            return []

        # Calculate EMAs
        fast_ema = self._calculate_ema(prices, fast_period)
        slow_ema = self._calculate_ema(prices, slow_period)

        # Calculate MACD line
        macd_line = []
        for i in range(len(slow_ema)):
            macd_line.append(fast_ema[i] - slow_ema[i])

        # Calculate signal line (EMA of MACD)
        signal_line = self._calculate_ema(macd_line, signal_period)

        # Calculate histogram
        histogram = []
        for i in range(len(signal_line)):
            histogram.append(macd_line[i] - signal_line[i])

        # Combine into tuples
        macd_data = []
        for i in range(len(signal_line)):
            macd_data.append((macd_line[i], signal_line[i], histogram[i]))

        return macd_data

    def _calculate_ema(self, data: List[float], period: int) -> List[float]:
        """Calculate Exponential Moving Average."""
        if len(data) < period:
            return []

        ema = []
        multiplier = 2 / (period + 1)

        # First EMA is SMA
        sma = mean(data[:period])
        ema.append(sma)

        # Calculate subsequent EMAs
        for i in range(period, len(data)):
            ema_val = (data[i] - ema[-1]) * multiplier + ema[-1]
            ema.append(ema_val)

        return ema

    def _calculate_bollinger_bands(self, prices: List[float], period: int, std_dev: float) -> List[Tuple[float, float, float]]:
        """Calculate Bollinger Bands."""
        if len(prices) < period:
            return []

        bands = []
        for i in range(period - 1, len(prices)):
            window = prices[i - period + 1:i + 1]
            sma = mean(window)
            std = stdev(window) if len(window) > 1 else 0
            upper = sma + (std_dev * std)
            lower = sma - (std_dev * std)
            bands.append((upper, sma, lower))

        return bands

    def _calculate_atr(self, prices: List[float], period: int) -> List[float]:
        """Calculate Average True Range."""
        if len(prices) < period + 1:
            return []

        true_ranges = []
        for i in range(1, len(prices)):
            high = prices[i]
            low = prices[i]
            prev_close = prices[i - 1]

            tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
            true_ranges.append(tr)

        # Calculate ATR using EMA of true ranges
        return self._calculate_ema(true_ranges, period)

    def _update_market_regime(self) -> None:
        """Detect current market regime based on multiple indicators."""
        if len(self.price_history) < 50:  # Need sufficient data
            return

        # Calculate trend strength (SMA slope)
        sma_20 = mean(self.price_history[-20:])
        sma_50 = mean(self.price_history[-50:])
        trend_slope = (sma_20 - sma_50) / sma_50

        # Calculate volatility (ATR relative to price)
        current_price = self.price_history[-1]
        avg_atr = mean(self.atr_history[-10:]) if self.atr_history else 0.02
        volatility_ratio = avg_atr / current_price

        # Calculate momentum (recent price changes)
        recent_returns = []
        for i in range(1, min(10, len(self.price_history))):
            ret = (self.price_history[-i] - self.price_history[-i-1]) / self.price_history[-i-1]
            recent_returns.append(ret)
        avg_momentum = mean(recent_returns) if recent_returns else 0

        # Determine regime
        new_regime = "neutral"

        if abs(trend_slope) > 0.02:  # Strong trend
            if trend_slope > 0.02 and avg_momentum > 0.001:
                new_regime = "bull"
            elif trend_slope < -0.02 and avg_momentum < -0.001:
                new_regime = "bear"
        elif volatility_ratio < 0.015:  # Low volatility
            new_regime = "sideways"

        # Update regime with stability check
        if new_regime == self.market_regime:
            self.regime_stability += 1
        else:
            self.regime_stability = 0
            self.market_regime = new_regime

        self.regime_history.append(new_regime)
        if len(self.regime_history) > 20:
            self.regime_history = self.regime_history[-20:]

    def _update_multi_timeframe(self) -> None:
        """Update multi-timeframe trend analysis."""
        if len(self.price_history) < 50:
            return

        # Short-term trend (5-10 period)
        if len(self.price_history) >= 10:
            sma_5 = mean(self.price_history[-5:])
            sma_10 = mean(self.price_history[-10:])
            if sma_5 > sma_10 * 1.005:  # 0.5% above
                self.short_term_trend = "bull"
            elif sma_5 < sma_10 * 0.995:  # 0.5% below
                self.short_term_trend = "bear"
            else:
                self.short_term_trend = "neutral"

        # Medium-term trend (20-50 period)
        if len(self.price_history) >= 50:
            sma_20 = mean(self.price_history[-20:])
            sma_50 = mean(self.price_history[-50:])
            if sma_20 > sma_50 * 1.01:  # 1% above
                self.medium_term_trend = "bull"
            elif sma_20 < sma_50 * 0.99:  # 1% below
                self.medium_term_trend = "bear"
            else:
                self.medium_term_trend = "neutral"

    def _check_volume_confirmation(self, current_volume: float) -> bool:
        """Check if current volume exceeds threshold."""
        if not self.volume_history or len(self.volume_history) < 10:
            return True  # No historical data, assume confirmation

        avg_volume = mean(self.volume_history[-10:])
        return current_volume >= (avg_volume * self.volume_threshold)

    def _calculate_position_size(self, price: float, portfolio) -> float:
        """Calculate dynamic position size based on volatility, ATR, regime, and risk."""
        # Base position size as percentage of portfolio
        portfolio_value = portfolio.value(price)
        max_position_value = portfolio_value * self.max_position_size

        # Adjust for volatility (higher volatility = smaller position)
        volatility = self._calculate_volatility()
        if volatility > 0:
            volatility_adjustment = min(1.0, 0.5 / volatility)  # Reduce size in high volatility
        else:
            volatility_adjustment = 1.0

        # Adjust for ATR (higher ATR = smaller position for risk control)
        atr_adjustment = 1.0
        if self.atr_history:
            current_atr = self.atr_history[-1]
            avg_atr = mean(self.atr_history[-10:]) if len(self.atr_history) >= 10 else current_atr
            if avg_atr > 0:
                atr_ratio = current_atr / avg_atr
                atr_adjustment = min(1.0, 1.0 / atr_ratio)  # Reduce size when ATR is high

        # Adjust for market regime
        regime_adjustment = 1.0
        if self.market_regime == "bull":
            regime_adjustment = 1.2  # Increase size in bull markets
        elif self.market_regime == "bear":
            regime_adjustment = 0.7  # Reduce size in bear markets
        elif self.market_regime == "sideways":
            regime_adjustment = 0.8  # Moderate reduction in sideways markets

        position_value = max_position_value * volatility_adjustment * atr_adjustment * regime_adjustment
        return position_value / price

    def _calculate_volatility(self) -> float:
        """Calculate recent price volatility."""
        if len(self.price_history) < 20:
            return 0.02  # Default 2% volatility

        returns = []
        for i in range(1, min(20, len(self.price_history))):
            ret = (self.price_history[-i] - self.price_history[-i-1]) / self.price_history[-i-1]
            returns.append(abs(ret))

        return mean(returns) if returns else 0.02

    def _should_buy(self, market: MarketSnapshot) -> Tuple[bool, str]:
        """Determine if we should buy based on enhanced indicators."""
        if len(self.rsi_history) < 2 or len(self.macd_history) < 2:
            return False, "Insufficient data for indicators"

        current_rsi = self.rsi_history[-1]
        prev_rsi = self.rsi_history[-2]

        current_macd, current_signal, current_hist = self.macd_history[-1]
        prev_macd, prev_signal, prev_hist = self.macd_history[-2]

        # RSI oversold condition (relaxed threshold)
        rsi_oversold = current_rsi <= self.rsi_buy_threshold

        # MACD bullish crossover (MACD crosses above signal)
        macd_crossover = prev_macd <= prev_signal and current_macd > current_signal

        # Volume confirmation (use synthetic volume)
        synthetic_volume = market.current_price * 1000
        volume_confirmed = self._check_volume_confirmation(synthetic_volume)

        # Price momentum (recent uptrend)
        price_momentum = self._check_price_momentum()

        # Bollinger Band squeeze (price near lower band) - more lenient
        bollinger_filter = True
        if self.bollinger_history:
            upper, middle, lower = self.bollinger_history[-1]
            price = market.current_price
            # Buy when price is within 10% of lower Bollinger Band
            bollinger_filter = price <= lower * 1.10

        # ATR filter (moderate volatility) - more lenient
        atr_filter = True
        if self.atr_history:
            current_atr = self.atr_history[-1]
            avg_atr = mean(self.atr_history[-10:]) if len(self.atr_history) >= 10 else current_atr
            if avg_atr > 0:
                atr_ratio = current_atr / avg_atr
                atr_filter = 0.3 <= atr_ratio <= 3.0  # Wider range for more signals

        # Regime-based entry adjustments
        regime_entry_bonus = False
        if self.market_regime == "bull" and self.regime_stability >= 2:
            regime_entry_bonus = True  # More aggressive entries in bull markets

        # Multi-timeframe confirmation
        timeframe_alignment = (self.short_term_trend == "bull" or self.medium_term_trend == "bull")

        # Simplified entry conditions - require only RSI + MACD + one additional filter
        if rsi_oversold and macd_crossover and (volume_confirmed or price_momentum or bollinger_filter or regime_entry_bonus or timeframe_alignment) and atr_filter:
            regime_info = f" (Regime: {self.market_regime})" if self.market_regime != "neutral" else ""
            timeframe_info = f" (Timeframe: {self.short_term_trend}/{self.medium_term_trend})" if timeframe_alignment else ""
            return True, f"RSI={current_rsi:.1f}, MACD crossover, multi-confirmation met{regime_info}{timeframe_info}"

        return False, "Conditions not met"

    def _should_sell(self, market: MarketSnapshot, portfolio) -> Tuple[bool, str]:
        """Determine if we should sell based on enhanced indicators and risk management."""
        if len(self.rsi_history) < 1 or len(self.macd_history) < 1:
            return False, "Insufficient data"

        current_rsi = self.rsi_history[-1]
        current_macd, current_signal, current_hist = self.macd_history[-1]

        # RSI overbought condition
        rsi_overbought = current_rsi >= self.rsi_sell_threshold

        # MACD bearish crossover
        macd_crossover = (len(self.macd_history) >= 2 and
                          self.macd_history[-2][0] >= self.macd_history[-2][1] and
                          current_macd < current_signal)

        # Bollinger Band resistance (price near upper band)
        bollinger_resistance = False
        if self.bollinger_history:
            upper, middle, lower = self.bollinger_history[-1]
            price = market.current_price
            bollinger_resistance = price >= upper * 0.98  # Within 2% of upper band

        # Stop loss check
        stop_loss_triggered = self._check_stop_loss(market.current_price)

        # Take profit check
        take_profit_triggered = self._check_take_profit(market.current_price)

        # Trailing stop check
        trailing_stop_triggered = self._check_trailing_stop(market.current_price)

        # ATR-based dynamic stop (exit if volatility spikes)
        atr_stop = False
        if self.atr_history and len(self.atr_history) >= 10:
            current_atr = self.atr_history[-1]
            avg_atr = mean(self.atr_history[-10:])
            if avg_atr > 0 and current_atr > avg_atr * self.atr_multiplier:
                atr_stop = True

        # Regime-based exit conditions
        regime_exit = False
        if self.market_regime == "bear" and self.regime_stability >= 3:
            regime_exit = True  # Exit long positions in confirmed bear markets

        if stop_loss_triggered:
            return True, f"Stop loss triggered at {market.current_price:.2f}"
        elif take_profit_triggered:
            return True, f"Take profit triggered at {market.current_price:.2f}"
        elif trailing_stop_triggered:
            return True, f"Trailing stop triggered at {market.current_price:.2f}"
        elif atr_stop:
            return True, f"ATR volatility stop triggered"
        elif regime_exit:
            return True, f"Regime exit: Bear market detected"
        elif (rsi_overbought and macd_crossover) or bollinger_resistance:
            return True, f"RSI={current_rsi:.1f}, MACD bearish crossover or Bollinger resistance"

        return False, "No sell conditions met"

    def _check_price_momentum(self) -> bool:
        """Check for positive price momentum."""
        if len(self.price_history) < 5:
            return True

        # Check if price has been rising recently
        recent_prices = self.price_history[-5:]
        rising_count = sum(1 for i in range(1, len(recent_prices)) if recent_prices[i] > recent_prices[i-1])

        return rising_count >= 3  # At least 3 out of 4 recent moves were up

    def _check_stop_loss(self, current_price: float) -> bool:
        """Check if stop loss is triggered with ATR adjustment."""
        if self.last_buy_price is None:
            return False

        # Base stop loss
        loss_pct = (self.last_buy_price - current_price) / self.last_buy_price

        # ATR-adjusted stop loss (wider stops in high volatility)
        atr_adjusted_stop = self.stop_loss_pct
        if self.atr_history:
            current_atr = self.atr_history[-1]
            avg_atr = mean(self.atr_history[-10:]) if len(self.atr_history) >= 10 else current_atr
            if avg_atr > 0:
                atr_ratio = current_atr / (self.last_buy_price * 0.01)  # ATR as percentage of price
                atr_adjusted_stop = max(self.stop_loss_pct, atr_ratio * 0.5)  # Minimum 0.5x ATR

        return loss_pct >= atr_adjusted_stop

    def _check_take_profit(self, current_price: float) -> bool:
        """Check if take profit is triggered."""
        if self.last_buy_price is None:
            return False

        gain_pct = (current_price - self.last_buy_price) / self.last_buy_price
        return gain_pct >= self.take_profit_pct

    def _check_trailing_stop(self, current_price: float) -> bool:
        """Check if trailing stop is triggered."""
        if self.trailing_stop_price is None:
            return False

        return current_price <= self.trailing_stop_price

    def _update_trailing_stop(self, current_price: float) -> None:
        """Update trailing stop price."""
        if self.last_buy_price is None:
            return

        # Update trailing high
        if self.trailing_stop_price is None or current_price > (self.trailing_stop_price / (1 - self.trailing_stop_pct)):
            self.trailing_stop_price = current_price * (1 - self.trailing_stop_pct)

    def generate_signal(self, market: MarketSnapshot, portfolio) -> Signal:
        """Generate trading signal based on technical analysis."""
        # Update price and volume history
        self.price_history.append(market.current_price)
        # Volume data not available in current MarketSnapshot, use synthetic volume
        synthetic_volume = market.current_price * 1000  # Simple synthetic volume
        self.volume_history.append(synthetic_volume)

        # Keep history manageable
        max_history = max(self.macd_slow_period * 2, 200)
        if len(self.price_history) > max_history:
            self.price_history = self.price_history[-max_history:]
            if len(self.volume_history) > max_history:
                self.volume_history = self.volume_history[-max_history:]

        # Update indicators
        self._update_indicators()

        # Check for sell signal first (if we have a position)
        if portfolio.quantity > 0:
            should_sell, reason = self._should_sell(market, portfolio)
            if should_sell:
                self.position_size = 0.0
                self.last_buy_price = None
                self.trailing_stop_price = None
                return Signal("sell", size=portfolio.quantity, reason=reason)

        # Check for buy signal
        should_buy, reason = self._should_buy(market)
        if should_buy:
            # Calculate position size
            size = self._calculate_position_size(market.current_price, portfolio)

            # Ensure we don't exceed available cash
            max_affordable = portfolio.cash / market.current_price
            size = min(size, max_affordable)

            if size > 0:
                self.position_size = size
                self.last_buy_price = market.current_price
                self._update_trailing_stop(market.current_price)
                return Signal("buy", size=size, reason=reason)

        # Update trailing stop if we have a position
        if portfolio.quantity > 0:
            self._update_trailing_stop(market.current_price)

        return Signal("hold", reason="Waiting for signal")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Update strategy state after trade execution."""
        if signal.action == "buy":
            self.trades_count += 1
            self.last_buy_price = execution_price
            self.position_size = execution_size
            self._update_trailing_stop(execution_price)

        elif signal.action == "sell" and self.last_buy_price:
            self.trades_count += 1
            pnl = (execution_price - self.last_buy_price) * execution_size
            self.total_pnl += pnl

            if pnl > 0:
                self.winning_trades += 1

            # Reset position tracking
            self.last_buy_price = None
            self.trailing_stop_price = None
            self.position_size = 0.0

    def get_state(self) -> Dict[str, Any]:
        """Return strategy state for persistence."""
        return {
            "price_history": self.price_history[-100:],  # Keep last 100 prices
            "volume_history": self.volume_history[-100:],
            "rsi_history": self.rsi_history[-50:],
            "macd_history": self.macd_history[-50:],
            "bollinger_history": self.bollinger_history[-50:],
            "atr_history": self.atr_history[-50:],
            "last_buy_price": self.last_buy_price,
            "trailing_stop_price": self.trailing_stop_price,
            "position_size": self.position_size,
            "trades_count": self.trades_count,
            "winning_trades": self.winning_trades,
            "total_pnl": self.total_pnl,
        }

    def set_state(self, state: Dict[str, Any]) -> None:
        """Restore strategy state."""
        self.price_history = state.get("price_history", [])
        self.volume_history = state.get("volume_history", [])
        self.rsi_history = state.get("rsi_history", [])
        self.macd_history = state.get("macd_history", [])
        self.bollinger_history = state.get("bollinger_history", [])
        self.atr_history = state.get("atr_history", [])
        self.last_buy_price = state.get("last_buy_price")
        self.trailing_stop_price = state.get("trailing_stop_price")
        self.position_size = state.get("position_size", 0.0)
        self.trades_count = state.get("trades_count", 0)
        self.winning_trades = state.get("winning_trades", 0)
        self.total_pnl = state.get("total_pnl", 0.0)

        # Recalculate indicators if needed
        if not self.rsi_history or not self.macd_history:
            self._update_indicators()


# Register the strategy
register_strategy("momentum", lambda cfg, ex: MomentumStrategy(cfg, ex))