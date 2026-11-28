import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

from openpyxl import load_workbook


PROJECT_ROOT = Path(__file__).resolve().parents[1]
INPUT_FILE = PROJECT_ROOT / "data" / "source" / "NIFTY50_30min_2017.xlsx"
OUTPUT_FILE = PROJECT_ROOT / "data" / "1min" / "NIFTY50_1min_2017_synthetic.csv"
SHEET_NAME = "30min_OHLC"
INDIA_TIME = timezone(timedelta(hours=5, minutes=30))
REQUIRED_COLUMNS = ("Timestamp", "Open", "High", "Low", "Close", "OneMinCandles")


def expand_candle(timestamp, open_price, high_price, low_price, close_price, minute_count):
    if not isinstance(timestamp, datetime):
        raise ValueError(f"Invalid timestamp: {timestamp!r}")

    minute_count = int(minute_count)
    if minute_count < 1:
        raise ValueError(f"OneMinCandles must be positive, got {minute_count}")

    open_price, high_price, low_price, close_price = map(
        float, (open_price, high_price, low_price, close_price)
    )
    if high_price < max(open_price, close_price) or low_price > min(open_price, close_price):
        raise ValueError(f"Invalid OHLC values at {timestamp}")

    bars = []
    previous_close = open_price
    high_minute = minute_count // 3
    low_minute = (2 * minute_count) // 3

    for minute in range(minute_count):
        minute_time = timestamp + timedelta(minutes=minute)
        minute_open = open_price if minute == 0 else previous_close
        if minute == minute_count - 1:
            minute_close = close_price
        else:
            fraction = (minute + 1) / minute_count
            minute_close = round(open_price + (close_price - open_price) * fraction, 2)

        minute_high = max(minute_open, minute_close)
        minute_low = min(minute_open, minute_close)
        if minute == high_minute:
            minute_high = max(minute_high, high_price)
        if minute == low_minute:
            minute_low = min(minute_low, low_price)

        epoch = int(minute_time.replace(tzinfo=INDIA_TIME).timestamp())
        bars.append((epoch, minute_time.isoformat(), minute_open, minute_high, minute_low, minute_close))
        previous_close = minute_close

    return bars


def main():
    workbook = load_workbook(INPUT_FILE, read_only=True, data_only=True)
    try:
        if SHEET_NAME not in workbook.sheetnames:
            raise ValueError(f"Worksheet {SHEET_NAME!r} was not found")

        sheet = workbook[SHEET_NAME]
        rows = sheet.iter_rows(values_only=True)
        headers = next(rows, None)
        if not headers:
            raise ValueError(f"Worksheet {SHEET_NAME!r} is empty")

        columns = {name: index for index, name in enumerate(headers)}
        missing = [name for name in REQUIRED_COLUMNS if name not in columns]
        if missing:
            raise ValueError(f"Missing workbook columns: {', '.join(missing)}")

        source_count = 0
        minute_count = 0
        with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as output:
            writer = csv.writer(output)
            writer.writerow(("Epoch", "Timestamp", "Open", "High", "Low", "Close"))

            for row_number, row in enumerate(rows, start=2):
                if not row or all(value is None for value in row):
                    continue
                try:
                    bars = expand_candle(*(row[columns[name]] for name in REQUIRED_COLUMNS))
                except (TypeError, ValueError, IndexError) as error:
                    raise ValueError(f"Invalid data on worksheet row {row_number}: {error}") from error

                writer.writerows(bars)
                source_count += 1
                minute_count += len(bars)
    finally:
        workbook.close()

    print(f"Converted {source_count} rows into {minute_count} synthetic one-minute candles.")
    print(f"Output: {OUTPUT_FILE}")
    print("Minute prices are synthetic; actual intraminute prices cannot be recovered from 30-minute OHLC.")


if __name__ == "__main__":
    main()
