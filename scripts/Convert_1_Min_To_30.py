import argparse
import csv
from datetime import datetime, time, timedelta, timezone
from pathlib import Path


INDIA_TIME = timezone(timedelta(hours=5, minutes=30))
SESSION_START = time(9, 15)
SESSION_END = time(15, 30)
BAR_MINUTES = 30


def convert_csv(input_path, output_path):
	with Path(input_path).open("r", newline="", encoding="utf-8-sig") as source:
		reader = csv.DictReader(source)
		required = {"Timestamp", "Open", "High", "Low", "Close"}
		missing = required - set(reader.fieldnames or [])
		if missing:
			raise ValueError(f"Input CSV is missing columns: {', '.join(sorted(missing))}")

		minute_rows = []
		for line_number, row in enumerate(reader, start=2):
			try:
				timestamp = datetime.fromisoformat(row["Timestamp"])
				prices = tuple(float(row[name]) for name in ("Open", "High", "Low", "Close"))
			except (TypeError, ValueError) as error:
				raise ValueError(f"Invalid timestamp or OHLC data on CSV row {line_number}") from error

			if not SESSION_START <= timestamp.time() < SESSION_END:
				continue

			minute_rows.append((timestamp, *prices))

	minute_rows.sort(key=lambda row: row[0])
	bars = {}

	for timestamp, open_price, high_price, low_price, close_price in minute_rows:
		minutes_from_open = (
			timestamp.hour * 60 + timestamp.minute
			- (SESSION_START.hour * 60 + SESSION_START.minute)
		)
		interval = minutes_from_open // BAR_MINUTES
		bar_timestamp = datetime.combine(timestamp.date(), SESSION_START) + timedelta(
			minutes=interval * BAR_MINUTES
		)
		key = (timestamp.date(), interval)

		if key not in bars:
			bars[key] = {
				"timestamp": bar_timestamp,
				"open": open_price,
				"high": high_price,
				"low": low_price,
				"close": close_price,
				"count": 1,
			}
		else:
			bar = bars[key]
			bar["high"] = max(bar["high"], high_price)
			bar["low"] = min(bar["low"], low_price)
			bar["close"] = close_price
			bar["count"] += 1

	output_path = Path(output_path)
	output_path.parent.mkdir(parents=True, exist_ok=True)
	with output_path.open("w", newline="", encoding="utf-8") as destination:
		writer = csv.writer(destination)
		writer.writerow(["Epoch", "Timestamp", "Open", "High", "Low", "Close", "OneMinCandles"])

		for bar in sorted(bars.values(), key=lambda item: item["timestamp"]):
			timestamp = bar["timestamp"]
			epoch = int(timestamp.replace(tzinfo=INDIA_TIME).timestamp())
			writer.writerow([
				epoch,
				timestamp.isoformat(),
				bar["open"],
				bar["high"],
				bar["low"],
				bar["close"],
				bar["count"],
			])

	return len(bars), len(minute_rows)


def main():
	parser = argparse.ArgumentParser(
		description="Convert one-minute OHLC CSV data into 30-minute OHLC bars."
	)
	parser.add_argument("input", type=Path, help="Path to the one-minute CSV file")
	parser.add_argument(
		"-o", "--output", type=Path,
		help="Output CSV path (default: input filename with _30min added)",
	)
	args = parser.parse_args()

	output_path = args.output or args.input.with_name(f"{args.input.stem}_30min.csv")
	bar_count, minute_count = convert_csv(args.input, output_path)
	print(f"Converted {minute_count} one-minute rows into {bar_count} 30-minute bars.")
	print(f"Saved: {output_path}")
	print("Any incomplete 30-minute intervals are included with their available rows.")


if __name__ == "__main__":
	main()
