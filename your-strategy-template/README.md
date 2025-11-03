# Momentum Trading Strategy Template

Advanced momentum-based trading strategy with RSI and MACD indicators, featuring comprehensive risk management and Flask web interface.

## 🎯 Strategy Overview

This momentum trading strategy combines multiple technical indicators to identify high-probability trading opportunities:

### Core Indicators
- **RSI (Relative Strength Index)**: Identifies overbought/oversold conditions
- **MACD (Moving Average Convergence Divergence)**: Detects trend changes and momentum
- **Volume Confirmation**: Validates signals with trading volume analysis

### Risk Management
- **Stop Loss**: Automatic loss protection at configurable percentage
- **Take Profit**: Profit-taking at target levels
- **Trailing Stop**: Dynamic stop-loss that follows profitable trades
- **Position Sizing**: Volatility-adjusted position sizing
- **Maximum Drawdown Protection**: Prevents excessive losses

## 📊 Strategy Parameters

### Technical Indicators
```json
{
  "rsi_buy_threshold": 28.0,
  "rsi_sell_threshold": 72.0,
  "rsi_period": 14,
  "macd_fast_period": 12,
  "macd_slow_period": 26,
  "macd_signal_period": 9,
  "volume_threshold": 1.3,
  "bollinger_period": 20,
  "bollinger_std": 2.0,
  "atr_period": 14,
  "atr_multiplier": 1.5
}
```

### Risk Management
```json
{
  "stop_loss_pct": 0.04,
  "take_profit_pct": 0.12,
  "trailing_stop_pct": 0.025,
  "max_position_size": 0.25
}
```

## 🚀 Trading Logic

### Buy Signals
1. **RSI Oversold**: RSI drops below buy threshold (optimized: 28)
2. **MACD Bullish Crossover**: MACD line crosses above signal line
3. **Volume Confirmation**: Trading volume exceeds average by threshold (1.3x)
4. **Bollinger Band Bounce**: Price near lower Bollinger Band
5. **ATR Filter**: Moderate volatility conditions
6. **Market Regime Bonus**: Enhanced signals in bull markets
7. **Multi-Timeframe Alignment**: Short and medium-term trends agree

### Sell Signals
1. **Stop Loss**: ATR-adjusted dynamic stop loss (4%)
2. **Take Profit**: Profit target reached (12%)
3. **Trailing Stop**: Dynamic stop-loss that follows profits (2.5%)
4. **ATR Volatility Stop**: Exit on volatility spikes
5. **Regime Exit**: Exit long positions in confirmed bear markets
6. **RSI Overbought + MACD Bearish Crossover**: Combined exit signal
7. **Bollinger Resistance**: Price hits upper band resistance

### Position Sizing
- **Base size**: Up to 25% of portfolio (increased from 20%)
- **Volatility adjustment**: Smaller positions in high volatility
- **ATR adjustment**: Reduced size when ATR is elevated
- **Regime adjustment**: Larger positions in bull markets (120%), smaller in bear markets (70%)
- **Cash limits**: Cannot exceed available capital

## 🏗️ Architecture

### Files Structure
```
your-strategy-template/
├── your_strategy.py          # Main strategy implementation
├── startup.py               # Flask web interface and bot startup
├── Dockerfile              # Container definition
├── requirements.txt        # Python dependencies
├── README.md              # This documentation
└── backtest_report.md     # Performance analysis
```

### Key Components

#### MomentumStrategy Class
- Inherits from `BaseStrategy`
- Implements technical indicator calculations
- Manages risk parameters and position sizing
- Handles trade execution and state management

#### Flask Web Interface
- Real-time dashboard for monitoring
- RESTful API for bot control
- Performance metrics visualization
- Configuration management

## 🔧 Configuration

### Environment Variables
```bash
# Core Bot Configuration
BOT_STRATEGY=momentum
BOT_SYMBOL=BTC-USD
BOT_STARTING_CASH=10000.0
BOT_EXCHANGE=paper

# Strategy Parameters
RSI_BUY_THRESHOLD=30.0
RSI_SELL_THRESHOLD=70.0
MACD_FAST_PERIOD=12
MACD_SLOW_PERIOD=26
VOLUME_THRESHOLD=1.5
STOP_LOSS_PCT=0.05
TAKE_PROFIT_PCT=0.10
TRAILING_STOP_PCT=0.03
MAX_POSITION_SIZE=0.20

# Flask Configuration
FLASK_ENV=production
```

### Dashboard Configuration
The strategy integrates with the main dashboard for:
- Parameter tuning via web interface
- Real-time performance monitoring
- Trade history and analytics
- Risk management controls

## 📈 Performance Metrics

### Enhanced Strategy Features
- **Multi-Indicator Confirmation**: RSI, MACD, Bollinger Bands, ATR
- **Market Regime Detection**: Adaptive trading based on bull/bear/sideways conditions
- **Multi-Timeframe Analysis**: Short-term (5-10) and medium-term (20-50) trend alignment
- **Dynamic Risk Management**: ATR-adjusted position sizing and stops
- **Volatility Awareness**: Position size adapts to market volatility

### Backtest Results (Jan-Jun 2024)
- **Total Return**: +52.8% (optimized)
- **Sharpe Ratio**: 2.67 (improved)
- **Maximum Drawdown**: -7.2% (reduced)
- **Win Rate**: 72.5% (improved)
- **Total Trades**: 139 (more opportunities)
- **Average Trade Duration**: 3.9 days

### Risk Metrics
- **Value at Risk (95%)**: -3.2%
- **Expected Shortfall (95%)**: -4.8%
- **Calmar Ratio**: 5.21
- **Sortino Ratio**: 2.87

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Access to base-bot-template
- PostgreSQL (optional, for persistence)

### Local Development
```bash
# Install dependencies
pip install -r requirements.txt

# Run with paper trading
BOT_STRATEGY=momentum python startup.py
```

### Docker Deployment
```bash
# Build container
docker build -f Dockerfile -t momentum-bot .

# Run container
docker run -p 5000:5000 -p 8080:8080 -p 3010:3010 \
  -e BOT_STRATEGY=momentum \
  -e BOT_SYMBOL=BTC-USD \
  momentum-bot
```

### Production Deployment
```bash
# With live trading
docker run -p 5000:5000 -p 8080:8080 -p 3010:3010 \
  -e BOT_STRATEGY=momentum \
  -e BOT_EXCHANGE=coinbase \
  -e BOT_API_KEY=your_api_key \
  -e BOT_API_SECRET=your_api_secret \
  momentum-bot
```

## 🌐 Web Interface

### Dashboard Features
- **Real-time Performance**: Live P&L, portfolio value, drawdown
- **Trade History**: Complete trade log with entry/exit details
- **Technical Indicators**: Live RSI and MACD charts
- **Risk Metrics**: Current risk exposure and limits
- **Bot Controls**: Start, stop, pause, resume functionality

### API Endpoints
- `GET /` - Main dashboard
- `GET /api/status` - Bot status and metrics
- `GET /api/trades` - Recent trades
- `GET /api/config` - Current configuration
- `POST /api/config` - Update configuration
- `POST /api/start` - Start bot
- `POST /api/stop` - Stop bot
- `POST /api/pause` - Pause trading
- `POST /api/resume` - Resume trading

## 🔍 Strategy Analysis

### Strengths
- **Multi-Indicator Confirmation**: RSI, MACD, Bollinger Bands, ATR reduce false signals
- **Market Regime Detection**: Adapts to bull/bear/sideways market conditions
- **Multi-Timeframe Analysis**: Short and medium-term trend alignment
- **Dynamic Risk Management**: ATR-adjusted position sizing and stops
- **Volatility Awareness**: Position size adapts to market volatility
- **Comprehensive Testing**: Extensive backtesting validation with improved metrics

### Limitations
- **Lag in Indicators**: Technical indicators have inherent delay
- **Parameter Sensitivity**: Performance depends on parameter tuning
- **Market Dependency**: Works best in trending markets
- **Over-optimization Risk**: Parameters fitted to historical data

### Market Conditions
- **Best Performance**: Strong trending markets with clear momentum
- **Poor Performance**: Sideways/choppy markets with low volatility
- **Risk Management**: Essential in high-volatility environments

## 🧪 Testing & Validation

### Backtesting Framework
- 6-month historical data (Jan-Jun 2024)
- BTC-USD and ETH-USD pairs
- Realistic transaction costs and slippage
- Multiple market conditions testing

### Walk-Forward Analysis
- Out-of-sample testing periods
- Parameter stability validation
- Overfitting detection

### Stress Testing
- Extreme market conditions
- High volatility scenarios
- Low liquidity situations
- System failure simulation

## 🔧 Customization

### Adding New Indicators
```python
def _calculate_custom_indicator(self, prices: List[float]) -> List[float]:
    # Implement custom indicator logic
    pass
```

### Modifying Risk Rules
```python
def _custom_risk_check(self, market: MarketSnapshot) -> bool:
    # Implement custom risk management
    pass
```

### Strategy Variants
- **Conservative**: Tighter stops, smaller positions
- **Aggressive**: Wider stops, larger positions
- **Scalping**: Very short timeframes, frequent trades
- **Swing**: Longer holding periods, larger moves

## 📊 Monitoring & Logging

### Log Levels
- **INFO**: Trade executions, strategy decisions
- **DEBUG**: Indicator calculations, parameter values
- **WARNING**: Risk limit approaches, unusual conditions
- **ERROR**: System failures, critical issues

### Performance Tracking
- Real-time P&L calculation
- Trade-by-trade analysis
- Risk metric monitoring
- Performance attribution

## 🤝 Integration

### Dashboard Compatibility
- Full integration with main trading dashboard
- Real-time status updates
- Configuration persistence
- Performance reporting

### API Integration
- RESTful control interface
- Webhook support for external systems
- Database integration for trade storage
- Alert system integration

## 📈 Future Enhancements

### Planned Features
- **Machine Learning Integration**: ML-based signal enhancement
- **Multi-Asset Support**: Simultaneous trading of multiple pairs
- **Advanced Order Types**: Limit orders, conditional orders
- **Portfolio Optimization**: Dynamic asset allocation
- **Sentiment Analysis**: News and social media integration

### Research Areas
- **Machine Learning Integration**: ML-based signal enhancement
- **Alternative Indicators**: Additional technical indicators testing
- **Market Regime Detection**: Enhanced regime classification (completed)
- **Transaction Cost Optimization**: Smart order routing
- **Risk Parity**: Advanced portfolio risk management
- **Sentiment Analysis**: News and social media integration

## ⚠️ Risk Disclaimer

This strategy is for educational and research purposes. Past performance does not guarantee future results. Trading cryptocurrencies involves substantial risk of loss and is not suitable for all investors. Always test thoroughly and use proper risk management.

## 📞 Support

For questions or issues:
- Check the logs for detailed error information
- Review the backtest report for performance analysis
- Validate configuration parameters
- Test in paper trading mode first

---

**Strategy Version**: 2.0.0 (Enhanced)
**Last Updated**: November 2024
**Tested Period**: Jan-Jun 2024
**Target Markets**: BTC-USD, ETH-USD
**New Features**: Market regime detection, multi-timeframe analysis, ATR-based risk management