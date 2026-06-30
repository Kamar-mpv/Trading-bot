import time
import MetaTrader5 as mt5
from telegram import Bot
import pandas as pd
import ta
from datetime import datetime


# --- LOGIN CONFIG ---
LOGIN = ********
PASSWORD = ********
SERVER = "any regardless of the broker"  # replace with your actual server name

mt5.initialize(path="C:\\Program Files\\MetaTrader 5\\terminal64.exe")
mt5.login(LOGIN, password=PASSWORD, server=SERVER)

# --- Telegram Setup ---
TOKEN = "74583498753:********"  # replace with your actual bot token
CHAT_ID = ********  # replace with your actual chat id

bot = Bot(token=TOKEN)

# Send a startup test message
bot.send_message(chat_id=CHAT_ID, text="✅ Trading bot started and connected to Telegram!")

import time

def send_notification(message):
    for attempt in range(3):  # try up to 3 times
        try:
            bot.send_message(chat_id=CHAT_ID, text=message)
            return  # success, exit the function
        except Exception as e:
            print(f"[ERROR] Telegram send failed (attempt {attempt+1}): {e}")
            time.sleep(5)  # wait 5 seconds before retry
    print("[FAIL] Could not send Telegram message after 3 attempts.")


# --- CONFIG PER SYMBOL ---
trade_config = {
    "EURUSD": {"tp_usd": 3, "sl_usd": -7, "max_trades": 10},
    "GBPUSD": {"tp_usd": 5, "sl_usd": -7, "max_trades": 10},
    "USDJPY": {"tp_usd": 2, "sl_usd": -7, "max_trades": 10},
}

# Track trades per day, week, month
trade_count = {sym: 0 for sym in trade_config.keys()}
trade_results = {sym: {"tp": 0, "sl": 0, "profit": 0.0} for sym in trade_config.keys()}
weekly_results = {sym: {"tp": 0, "sl": 0, "profit": 0.0} for sym in trade_config.keys()}
monthly_results = {sym: {"tp": 0, "sl": 0, "profit": 0.0} for sym in trade_config.keys()}

current_day = datetime.now().day
current_week = datetime.now().isocalendar()[1]
current_month = datetime.now().month

# --- STATUS COMMAND ---
def check_status():
    bot.send_message(chat_id=CHAT_ID, text="ℹ️ Bot is running and monitoring trades.")

# --- HEARTBEATS ---
def send_daily_heartbeat():
    total_profit = sum(stats["profit"] for stats in trade_results.values())
    report = "📢 Daily Heartbeat:\nBot is active and monitoring EURUSD, GBPUSD, USDJPY.\n"
    report += f"Current Net Profit today: {total_profit:.2f} USD"
    bot.send_message(chat_id=CHAT_ID, text=report)

def send_weekly_heartbeat():
    total_profit = sum(stats["profit"] for stats in weekly_results.values())
    report = "📢 Weekly Heartbeat:\nBot is active and monitoring trades.\n"
    report += f"Current Net Profit this week: {total_profit:.2f} USD"
    bot.send_message(chat_id=CHAT_ID, text=report)
    def send_debug_heartbeat(symbol, price, rsi, macd, support, resistance):
     msg = (f"📊 Debug Heartbeat for {symbol}\n"
           f"Price={price:.5f}\nRSI={rsi:.2f}\nMACD={macd:.4f}\n"
           f"Support={support:.5f}, Resistance={resistance:.5f}")
     send_notification(msg)

     send_debug_heartbeat(symbol, price, rsi, macd, support, resistance)


# --- REPORTS ---
def send_daily_report():
    report = "📊 Daily Trading Summary:\n"
    total_profit = 0
    for sym, stats in trade_results.items():
        report += f"\n{sym}: TP={stats['tp']}, SL={stats['sl']}, Net={stats['profit']:.2f} USD"
        total_profit += stats['profit']
    report += f"\n\nTotal Net Profit: {total_profit:.2f} USD"
    bot.send_message(chat_id=CHAT_ID, text=report)

def send_weekly_report():
    report = "📈 Weekly Trading Summary:\n"
    total_profit = 0
    for sym, stats in weekly_results.items():
        report += f"\n{sym}: TP={stats['tp']}, SL={stats['sl']}, Net={stats['profit']:.2f} USD"
        total_profit += stats['profit']
    report += f"\n\nWeekly Net Profit: {total_profit:.2f} USD"
    bot.send_message(chat_id=CHAT_ID, text=report)

def send_monthly_report():
    report = "📅 Monthly Trading Summary:\n"
    total_profit = 0
    for sym, stats in monthly_results.items():
        report += f"\n{sym}: TP={stats['tp']}, SL={stats['sl']}, Net={stats['profit']:.2f} USD"
        total_profit += stats['profit']
    report += f"\n\nMonthly Net Profit: {total_profit:.2f} USD"
    bot.send_message(chat_id=CHAT_ID, text=report)

# --- PLACE TRADE + CLOSE TRADE ---
def place_trade(symbol, order_type):
    tick = mt5.symbol_info_tick(symbol)
    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbol,
        "volume": 0.01,
        "type": order_type,
        "price": tick.ask if order_type == mt5.ORDER_TYPE_BUY else tick.bid,
        "deviation": 20,
        "magic": 123456,
        "comment": "Signal trade",
        "type_filling": mt5.ORDER_FILLING_IOC,
    }
    result = mt5.order_send(request)
    print(result)

    if result.retcode == mt5.TRADE_RETCODE_DONE:
        send_notification(f"{symbol}: Trade executed successfully, order={result.order}")
        trade_count[symbol] += 1

        # Monitor until TP/SL
        while True:
            positions = mt5.positions_get(symbol=symbol)
            if positions:
                profit = positions[0].profit
                print(f"{symbol} Current P/L: {profit:.2f} USD")

                # Take Profit hit
                if profit >= trade_config[symbol]["tp_usd"]:
                    close_trade(symbol, positions[0].ticket, "Take Profit hit")
                    trade_results[symbol]["tp"] += 1
                    trade_results[symbol]["profit"] += profit
                    weekly_results[symbol]["tp"] += 1
                    weekly_results[symbol]["profit"] += profit
                    monthly_results[symbol]["tp"] += 1
                    monthly_results[symbol]["profit"] += profit
                    break

                # Stop Loss hit
                elif profit <= trade_config[symbol]["sl_usd"]:
                    close_trade(symbol, positions[0].ticket, "Stop Loss hit")
                    trade_results[symbol]["sl"] += 1
                    trade_results[symbol]["profit"] += profit
                    weekly_results[symbol]["sl"] += 1
                    weekly_results[symbol]["profit"] += profit
                    monthly_results[symbol]["sl"] += 1
                    monthly_results[symbol]["profit"] += profit
                    break

            time.sleep(5)

def close_trade(symbol, ticket, reason):
    pos = mt5.positions_get(ticket=ticket)[0]
    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbol,
        "volume": pos.volume,
        "type": mt5.ORDER_TYPE_SELL if pos.type == 0 else mt5.ORDER_TYPE_BUY,
        "position": ticket,
        "price": mt5.symbol_info_tick(symbol).bid if pos.type == 0 else mt5.symbol_info_tick(symbol).ask,
        "deviation": 20,
        "magic": 123456,
        "comment": reason,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }
    result = mt5.order_send(request)
    print("Trade closed:", result)
    send_notification(f"{symbol}: {reason}, closed at {pos.profit:.2f} USD")

# --- SIGNAL CHECKER ---
def check_signals(symbol):
    global trade_count, current_day, current_week, current_month

    # Reset daily
    if datetime.now().day != current_day:
        send_daily_report()
        trade_count = {sym: 0 for sym in trade_config.keys()}
        trade_results = {sym: {"tp": 0, "sl": 0, "profit": 0.0} for sym in trade_config.keys()}
        current_day = datetime.now().day

    # Reset weekly
    if datetime.now().isocalendar()[1] != current_week:
        send_weekly_report()
        weekly_results = {sym: {"tp": 0, "sl": 0, "profit": 0.0} for sym in trade_config.keys()}
        current_week = datetime.now().isocalendar()[1]

    # Reset monthly
    if datetime.now().month != current_month:
        send_monthly_report()
        monthly_results = {sym: {"tp": 0, "sl": 0, "profit": 0.0} for sym in trade_config.keys()}
        current_month = datetime.now().month

    # Respect daily trade limit
    if trade_count[symbol] >= trade_config[symbol]["max_trades"]:
        return

def check_signals(symbol):
    rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M5, 0, 100)
    if rates is None or len(rates) == 0:
        print(f"[SKIP] No data for {symbol}, retrying later...")
        return  # Skip this cycle and try again later

    df = pd.DataFrame(rates)

    # Safety check
    if df.empty or 'close' not in df.columns:
        print(f"[WARN] No candle data yet for {symbol}. Waiting...")
        return

    # Indicators
    df['rsi'] = ta.momentum.RSIIndicator(df['close']).rsi()
    df['ema_fast'] = ta.trend.EMAIndicator(df['close'], window=12).ema_indicator()
    df['ema_slow'] = ta.trend.EMAIndicator(df['close'], window=26).ema_indicator()
    df['macd'] = df['ema_fast'] - df['ema_slow']

    price = df['close'].iloc[-1]
    rsi = df['rsi'].iloc[-1]
    macd = df['macd'].iloc[-1]

    support = df['low'].min()
    resistance = df['high'].max()

    # Debug print
    print(f"{symbol} | Price={price:.5f}, RSI={rsi:.2f}, MACD={macd:.4f}, "
          f"Support={support:.5f}, Resistance={resistance:.5f}")

    # BUY condition
    if price <= support and rsi < 40 and macd > 0:
        send_notification(f"{symbol}: BUY signal at {price}, RSI={rsi:.2f}, MACD={macd:.2f}")
        place_trade(symbol, mt5.ORDER_TYPE_BUY)

    # SELL condition
    elif price >= resistance and rsi > 60 and macd < 0:
        send_notification(f"{symbol}: SELL signal at {price}, RSI={rsi:.2f}, MACD={macd:.2f}")
        place_trade(symbol, mt5.ORDER_TYPE_SELL)


    # BUY condition
    if price <= support and rsi < 40 and macd > 0:
        send_notification(f"{symbol}: BUY signal at {price}, RSI={rsi:.2f}, MACD={macd:.2f}")
        place_trade(symbol, mt5.ORDER_TYPE_BUY)

    # SELL condition
    elif price >= resistance and rsi > 60 and macd < 0:
        send_notification(f"{symbol}: SELL signal at {price}, RSI={rsi:.2f}, MACD={macd:.2f}")
        place_trade(symbol, mt5.ORDER_TYPE_SELL)

# --- BOT LOOP ---
symbols = list(trade_config.keys())
last_heartbeat_day = current_day
last_heartbeat_week = current_week

while True:
    for sym in symbols:
        check_signals(sym)

    # Status check every hour
    if datetime.now().minute == 0:  
        check_status()

    # Daily heartbeat once per day
    if datetime.now().day != last_heartbeat_day:
        send_daily_heartbeat()
        last_heartbeat_day = datetime.now().day

    # Weekly heartbeat once per week
    if datetime.now().isocalendar()[1] != last_heartbeat_week:
        send_weekly_heartbeat()
        last_heartbeat_week = datetime.now().isocalendar()[1]

last_debug_hour = datetime.now().hour

while True:
    for sym in symbols:
        check_signals(sym)

    # Status check every hour
    if datetime.now().minute == 0:
        check_status()

    # Debug heartbeat once per hour
    if datetime.now().hour != last_debug_hour:
        for sym in symbols:
            rates = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M5, 0, 100)
            if rates is not None and len(rates) > 0:
                df = pd.DataFrame(rates)
                if not df.empty and 'close' in df.columns:
                    price = df['close'].iloc[-1]
                    rsi = ta.momentum.RSIIndicator(df['close']).rsi().iloc[-1]
                    macd = (ta.trend.EMAIndicator(df['close'], window=12).ema_indicator().iloc[-1] -
                            ta.trend.EMAIndicator(df['close'], window=26).ema_indicator().iloc[-1])
                    support = df['low'].min()
                    resistance = df['high'].max()
                    send_debug_heartbeat(sym, price, rsi, macd, support, resistance)
        last_debug_hour = datetime.now().hour

time.sleep(60)

