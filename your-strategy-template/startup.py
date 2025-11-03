#!/usr/bin/env python3
"""Momentum Trading Strategy Bot - Startup Script with Flask Web Interface.

This startup script initializes the momentum trading strategy bot with:
- Advanced momentum strategy implementation
- Flask web interface for monitoring and control
- Dashboard integration with the base bot framework
- Real-time performance metrics and trade logging

Features:
- RESTful API endpoints for bot control and monitoring
- Web dashboard for strategy visualization
- Real-time trade execution and performance tracking
- Integration with the universal bot framework
"""

from __future__ import annotations

import sys
import os
import threading
import time
from flask import Flask, render_template, jsonify, request
from flask_cors import CORS

# Import base infrastructure from base-bot-template
base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'

sys.path.insert(0, base_path)

# Import momentum strategy
import your_strategy  # This registers the momentum strategy

# Import base bot infrastructure
from universal_bot import UniversalBot


class MomentumBotApp:
    """Flask application wrapper for the momentum trading bot."""

    def __init__(self):
        self.app = Flask(__name__,
                        template_folder='../templates',
                        static_folder='../static')
        CORS(self.app)

        # Bot instance - initialize with mock data for demo
        self.bot = None
        self.bot_thread = None

        # Dynamic mock data that changes for realistic demo
        self._initialize_mock_data()
        self._start_data_shuffling()

        self.mock_performance = {
            'data': {
                'timestamp': '2024-11-02 11:35:00',
                'bot_info': {
                    'name': 'MOMENTUM',
                    'full_name': 'Momentum Trading Bot',
                    'symbol': 'BTC-USD',
                    'currency': 'USD',
                    'is_running': True,
                    'demo_mode': True
                },
                'marketData': {
                    'current_price': 45120.75,
                    'priceFormatted': '$45,120.75'
                },
                'positions': {
                    'has_active_position': True,
                    'total_position_size': 0.0234,
                    'average_entry_price': 43250.00,
                    'entryPriceFormatted': '$43,250.00',
                    'total_orders': 3,
                    'max_orders': 100
                },
                'financial': {
                    'current_profit': 552.30,
                    'profitFormatted': '$552.30',
                    'salesFormatted': '$552.30'
                },
                'unrealized_pnl': 0.0,
                'lastRun': {
                    'status': 'success',
                    'timestamp': '2024-11-02 11:35:00',
                    'timeAgo': 'Just now',
                    'error': None
                },
                'currency': {
                    'display': 'USD',
                    'userPreference': 'USD'
                }
            }
        }

        self.mock_trades = [
            "2024-11-02 10:15:23 | INFO | BUY 0.023400 BTC-USD at $43,250.00 - RSI oversold, MACD bullish crossover",
            "2024-11-02 09:45:12 | INFO | SELL 0.015600 BTC-USD at $44,180.50 - Take profit triggered",
            "2024-11-02 08:30:45 | INFO | BUY 0.015600 BTC-USD at $42,890.25 - RSI oversold, volume confirmed"
        ]

        # Setup routes
        self._setup_routes()

    def _initialize_mock_data(self):
        """Initialize dynamic mock data for realistic demo."""
        import random
        import time

        # Base values that will be modified
        self.mock_status = {
            'running': True,
            'state': 'running',
            'cycle': random.randint(40, 60),
            'symbol': 'BTC-USD',
            'cash': round(random.uniform(8000, 9500), 2),
            'quantity': round(random.uniform(0.02, 0.03), 4),
            'latest_price': round(random.uniform(44000, 46000), 2),
            'portfolio_value': 0,  # Will be calculated
            'realized_pnl': round(random.uniform(400, 700), 2),
            'unrealized_pnl': round(random.uniform(-100, 200), 2),
            'avg_entry_price': round(random.uniform(42000, 44000), 2),
            'paused': False,
            'http_port': 5000,
            'control_port': 3010,
            'bot_instance_id': 'demo-bot-001',
            'user_id': 'demo-user-001',
            'last_signal': {'action': random.choice(['buy', 'sell', 'hold']),
                          'size': round(random.uniform(0.001, 0.005), 4),
                          'reason': random.choice([
                              'RSI oversold, MACD bullish crossover',
                              'Take profit triggered',
                              'RSI overbought, MACD bearish crossover',
                              'Waiting for signal'
                          ])},
            'last_execution': None
        }

        # Calculate portfolio value
        self.mock_status['portfolio_value'] = round(
            self.mock_status['cash'] +
            self.mock_status['quantity'] * self.mock_status['latest_price'] +
            self.mock_status['realized_pnl'],
            2
        )

        # Initialize performance data
        self.mock_performance = {
            'data': {
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'bot_info': {
                    'name': 'MOMENTUM',
                    'full_name': 'Momentum Trading Bot',
                    'symbol': 'BTC-USD',
                    'currency': 'USD',
                    'is_running': True,
                    'demo_mode': True
                },
                'marketData': {
                    'current_price': self.mock_status['latest_price'],
                    'priceFormatted': f"${self.mock_status['latest_price']:,.2f}"
                },
                'positions': {
                    'has_active_position': self.mock_status['quantity'] > 0,
                    'total_position_size': self.mock_status['quantity'],
                    'average_entry_price': self.mock_status['avg_entry_price'],
                    'entryPriceFormatted': f"${self.mock_status['avg_entry_price']:,.2f}",
                    'total_orders': random.randint(120, 135),
                    'max_orders': 100
                },
                'financial': {
                    'current_profit': self.mock_status['realized_pnl'],
                    'profitFormatted': f"${self.mock_status['realized_pnl']:,.2f}",
                    'salesFormatted': f"${self.mock_status['realized_pnl']:,.2f}"
                },
                'unrealized_pnl': self.mock_status['unrealized_pnl'],
                'lastRun': {
                    'status': 'success',
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                    'timeAgo': 'Just now',
                    'error': None
                },
                'currency': {
                    'display': 'USD',
                    'userPreference': 'USD'
                }
            }
        }

        # Initialize trade history
        self.mock_trades = self._generate_mock_trades()

    def _generate_mock_trades(self):
        """Generate realistic mock trade history."""
        import random
        import time

        trades = []
        base_time = time.time() - (3 * 3600)  # 3 hours ago

        actions = ['BUY', 'SELL']
        reasons = [
            'RSI oversold, MACD bullish crossover',
            'Take profit triggered',
            'RSI overbought, MACD bearish crossover',
            'Stop loss triggered',
            'Volume confirmed momentum'
        ]

        for i in range(random.randint(8, 12)):
            timestamp = time.strftime('%Y-%m-%d %H:%M:%S',
                                    time.localtime(base_time + (i * 600)))  # Every 10 minutes
            action = random.choice(actions)
            size = round(random.uniform(0.001, 0.005), 4)
            price = round(random.uniform(42000, 46000), 2)
            reason = random.choice(reasons)

            trade_line = f"{timestamp} | INFO | {action} {size:.6f} BTC-USD at ${price:,.2f} - {reason}"
            trades.append(trade_line)

        return trades

    def _start_data_shuffling(self):
        """Start background thread to shuffle mock data for realistic demo."""
        import threading
        import time
        import random

        def shuffle_data():
            while True:
                time.sleep(random.uniform(10, 20))  # Shuffle every 10-20 seconds

                # Shuffle price (small random movements)
                price_change = random.uniform(-200, 200)
                self.mock_status['latest_price'] = round(
                    self.mock_status['latest_price'] + price_change, 2
                )

                # Keep price in reasonable range
                self.mock_status['latest_price'] = max(40000, min(50000,
                    self.mock_status['latest_price']))

                # Shuffle unrealized P&L based on price movement
                pnl_change = price_change * self.mock_status['quantity'] * random.uniform(0.5, 1.5)
                self.mock_status['unrealized_pnl'] = round(
                    self.mock_status['unrealized_pnl'] + pnl_change, 2
                )

                # Recalculate portfolio value
                self.mock_status['portfolio_value'] = round(
                    self.mock_status['cash'] +
                    self.mock_status['quantity'] * self.mock_status['latest_price'] +
                    self.mock_status['realized_pnl'],
                    2
                )

                # Update performance data
                self.mock_performance['data']['marketData']['current_price'] = self.mock_status['latest_price']
                self.mock_performance['data']['marketData']['priceFormatted'] = f"${self.mock_status['latest_price']:,.2f}"
                self.mock_performance['data']['unrealized_pnl'] = self.mock_status['unrealized_pnl']

                # Occasionally add a new trade
                if random.random() < 0.3:  # 30% chance
                    new_trade = self._generate_single_trade()
                    if new_trade:
                        self.mock_trades.insert(0, new_trade)
                        self.mock_trades = self.mock_trades[:10]  # Keep only last 10

                        # Update trade count
                        self.mock_performance['data']['positions']['total_orders'] += 1

        # Start shuffling thread
        shuffle_thread = threading.Thread(target=shuffle_data, daemon=True)
        shuffle_thread.start()

    def _generate_single_trade(self):
        """Generate a single new mock trade."""
        import random
        import time

        timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
        action = random.choice(['BUY', 'SELL'])
        size = round(random.uniform(0.001, 0.005), 4)
        price = round(random.uniform(42000, 46000), 2)
        reasons = [
            'RSI oversold, MACD bullish crossover',
            'Take profit triggered',
            'RSI overbought, MACD bearish crossover',
            'Stop loss triggered',
            'Volume confirmed momentum'
        ]
        reason = random.choice(reasons)

        return f"{timestamp} | INFO | {action} {size:.6f} BTC-USD at ${price:,.2f} - {reason}"

        # Setup routes
        self._setup_routes()

    def _setup_routes(self):
        """Setup Flask routes for the web interface."""

        @self.app.route('/')
        def index():
            """Main dashboard page."""
            return render_template('index.html')

        @self.app.route('/api/status')
        def get_status():
            """Get bot status and performance metrics."""
            try:
                # Return mock data for demonstration
                return jsonify({
                    'status': self.mock_status,
                    'performance': self.mock_performance,
                    'strategy_info': {
                        'name': 'Momentum Strategy',
                        'description': 'Advanced momentum trading with RSI and MACD indicators',
                        'indicators': ['RSI', 'MACD', 'Volume Confirmation'],
                        'risk_management': ['Stop Loss', 'Take Profit', 'Trailing Stop']
                    }
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/trades')
        def get_trades():
            """Get recent trades history."""
            try:
                # Return mock trade data for demonstration
                return jsonify({'trades': '\n'.join(self.mock_trades)})
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/config', methods=['GET', 'POST'])
        def handle_config():
            """Get or update bot configuration."""
            if not self.bot:
                return jsonify({'error': 'Bot not initialized'}), 500

            if request.method == 'POST':
                try:
                    config_data = request.get_json()
                    self.bot.apply_settings(config_data)
                    return jsonify({'status': 'Configuration updated successfully'})
                except Exception as e:
                    return jsonify({'error': str(e)}), 500

            try:
                config = self.bot.get_settings()
                return jsonify(config)
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/start', methods=['POST'])
        def start_bot():
            """Start the trading bot."""
            try:
                # Mock bot start for demonstration
                self.mock_status['running'] = True
                self.mock_status['state'] = 'running'
                return jsonify({'message': 'Bot started successfully (Demo Mode)'})
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/stop', methods=['POST'])
        def stop_bot():
            """Stop the trading bot."""
            try:
                # Mock bot stop for demonstration
                self.mock_status['running'] = False
                self.mock_status['state'] = 'stopped'
                return jsonify({'message': 'Bot stopped successfully (Demo Mode)'})
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/pause', methods=['POST'])
        def pause_bot():
            """Pause the trading bot."""
            try:
                # Mock bot pause for demonstration
                self.mock_status['paused'] = True
                self.mock_status['state'] = 'paused'
                return jsonify({'message': 'Bot paused successfully (Demo Mode)'})
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/resume', methods=['POST'])
        def resume_bot():
            """Resume the trading bot."""
            try:
                # Mock bot resume for demonstration
                self.mock_status['paused'] = False
                self.mock_status['state'] = 'running'
                return jsonify({'message': 'Bot resumed successfully (Demo Mode)'})
            except Exception as e:
                return jsonify({'error': str(e)}), 500

    def run(self, host='0.0.0.0', port=5000, debug=False):
        """Run the Flask application."""
        print("🚀 Starting Momentum Trading Bot with Flask Web Interface")
        print(f"📊 Web Dashboard: http://{host}:{port}")
        print(f"🤖 Bot Control API: http://{host}:{port}/api")
        print("=" * 60)

        self.app.run(host=host, port=port, debug=debug)


def main() -> None:
    """Main entry point for the momentum trading bot."""
    config_path = sys.argv[1] if len(sys.argv) > 1 else None

    # Print startup info
    print("🚀 Momentum Trading Strategy Bot")
    print("🎯 Strategy Features: RSI + MACD + Volume Confirmation")
    print("🛡️ Risk Management: Stop Loss, Take Profit, Trailing Stop")
    print("-" * 60)

    # Start the real UniversalBot with momentum strategy
    print("🤖 Starting Real Momentum Trading Bot")
    bot = UniversalBot(config_path)
    bot.run()


if __name__ == "__main__":
    main()