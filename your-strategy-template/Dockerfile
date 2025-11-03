# Momentum Trading Strategy Bot - Dockerfile
FROM python:3.11-slim

LABEL description="Momentum Trading Strategy Bot with Flask Web Interface"
LABEL strategy="momentum"
LABEL indicators="RSI,MACD,Volume"
LABEL features="flask-web-interface,dashboard-integration"

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy base bot infrastructure
COPY base-bot-template/ /app/base/

# Copy momentum strategy files
COPY your-strategy-template/ /app/

# Install Python dependencies
RUN pip install --no-cache-dir -r /app/requirements.txt

# Make startup script executable
RUN chmod +x /app/startup.py

# Create logs directory
RUN mkdir -p /app/logs

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/api/status')" || exit 1

# Expose ports (Flask web interface + bot control)
EXPOSE 5000 8080 3010

# Default environment variables
ENV BOT_EXCHANGE=paper
ENV BOT_STRATEGY=momentum
ENV BOT_SYMBOL=BTC-USD
ENV BOT_STARTING_CASH=10000.0
ENV BOT_SLEEP=300
ENV FLASK_ENV=production
ENV PYTHONUNBUFFERED=1

# Strategy-specific defaults
ENV RSI_BUY_THRESHOLD=30.0
ENV RSI_SELL_THRESHOLD=70.0
ENV MACD_FAST_PERIOD=12
ENV MACD_SLOW_PERIOD=26
ENV MACD_SIGNAL_PERIOD=9
ENV VOLUME_THRESHOLD=1.5
ENV STOP_LOSS_PCT=0.05
ENV TAKE_PROFIT_PCT=0.10
ENV MAX_POSITION_SIZE=0.20
ENV TRAILING_STOP_PCT=0.03

# Start the momentum trading bot with Flask interface
CMD ["python", "/app/startup.py"]