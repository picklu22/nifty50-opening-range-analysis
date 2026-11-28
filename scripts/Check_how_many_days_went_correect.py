import argparse
import csv
from collections import defaultdict
from datetime import datetime
from html import escape
from pathlib import Path


REQUIRED_COLUMNS = ("Timestamp", "High", "Low", "Close")


def load_bars(input_path):
	with Path(input_path).open("r", newline="", encoding="utf-8-sig") as source:
		reader = csv.DictReader(source)
		missing = set(REQUIRED_COLUMNS) - set(reader.fieldnames or [])
		if missing:
			raise ValueError(f"Input CSV is missing columns: {', '.join(sorted(missing))}")

		bars_by_day = defaultdict(list)
		for line_number, row in enumerate(reader, start=2):
			try:
				timestamp = datetime.fromisoformat(row["Timestamp"])
				high = float(row["High"])
				low = float(row["Low"])
				close = float(row["Close"])
			except (TypeError, ValueError) as error:
				raise ValueError(f"Invalid timestamp or price on CSV row {line_number}") from error

			bars_by_day[timestamp.date()].append({
				"timestamp": timestamp,
				"high": high,
				"low": low,
				"close": close,
			})

	for bars in bars_by_day.values():
		bars.sort(key=lambda bar: bar["timestamp"])

	return bars_by_day


def find_breakouts(bars_by_day):
	breakouts = {}

	for day, bars in sorted(bars_by_day.items()):
		first_bar = bars[0]
		high_break = None
		low_break = None

		for bar in bars[1:]:
			if high_break is None and bar["high"] > first_bar["high"]:
				high_break = bar["timestamp"]
			if low_break is None and bar["low"] < first_bar["low"]:
				low_break = bar["timestamp"]

		if high_break is None and low_break is None:
			first_break = "No break"
		elif high_break is None:
			first_break = "Low first"
		elif low_break is None:
			first_break = "High first"
		elif high_break == low_break:
			first_break = "Both in same candle"
		elif high_break < low_break:
			first_break = "High first"
		else:
			first_break = "Low first"

		breakouts[day] = {
			"high_break": high_break,
			"low_break": low_break,
			"first_break": first_break,
		}

	return breakouts


def calculate_kpis(bars_by_day, breakouts):
	kpi_counts = {
		"High breaks first, then low breaks, day closes down": 0,
		"Low breaks first, then high breaks, day closes up": 0,
		"High breaks only, low holds, day closes up": 0,
		"Low breaks only, high holds, day closes down": 0,
	}

	for day, bars in bars_by_day.items():
		first_close = bars[0]["close"]
		end_close = bars[-1]["close"]
		up_day = end_close > first_close
		down_day = end_close < first_close
		breakout = breakouts[day]
		high_broke = breakout["high_break"] is not None
		low_broke = breakout["low_break"] is not None

		if high_broke and low_broke and breakout["high_break"] < breakout["low_break"] and down_day:
			kpi_counts["High breaks first, then low breaks, day closes down"] += 1
		if high_broke and low_broke and breakout["low_break"] < breakout["high_break"] and up_day:
			kpi_counts["Low breaks first, then high breaks, day closes up"] += 1
		if high_broke and not low_broke and up_day:
			kpi_counts["High breaks only, low holds, day closes up"] += 1
		if low_broke and not high_broke and down_day:
			kpi_counts["Low breaks only, high holds, day closes down"] += 1

	return kpi_counts


def write_html_report(output_path, input_path, bars_by_day, breakouts):
	day_count = len(bars_by_day)
	kpi_counts = calculate_kpis(bars_by_day, breakouts)

	summary_cards = "".join(
		f'<article class="summary"><h2>{escape(label)}</h2><p class="number">{count}</p>'
		f'<p>{count / day_count:.1%} of {day_count} dates</p></article>' if day_count else
		f'<article class="summary"><h2>{escape(label)}</h2><p class="number">0</p>'
		'<p>No dates to analyze</p></article>'
		for label, count in kpi_counts.items()
	)

	daily_rows = []
	for day, bars in sorted(bars_by_day.items()):
		first_bar = bars[0]
		end_close = bars[-1]["close"]
		day_high = max(bar["high"] for bar in bars)
		day_low = min(bar["low"] for bar in bars)
		percent_change = (end_close - first_bar["close"]) / first_bar["close"] * 100 if first_bar["close"] else 0.0
		direction = "Up" if percent_change > 0 else "Down" if percent_change < 0 else "Unchanged"
		breakout = breakouts[day]
		values = (
			day.isoformat(), f'{first_bar["close"]:.2f}',
			f'{first_bar["high"]:.2f}', f'{first_bar["low"]:.2f}',
			f"{day_high:.2f}", f"{day_low:.2f}", f"{end_close:.2f}",
			f"{percent_change:+.2f}%", direction,
			"Yes" if breakout["high_break"] else "No",
			breakout["high_break"].strftime("%H:%M") if breakout["high_break"] else "-",
			"Yes" if breakout["low_break"] else "No",
			breakout["low_break"].strftime("%H:%M") if breakout["low_break"] else "-",
			breakout["first_break"],
		)
		daily_rows.append("<tr>" + "".join(f"<td>{escape(value)}</td>" for value in values) + "</tr>")

	document = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>First 30-minute range breakout report</title>
<style>
:root {{ color-scheme: light; font-family: "Segoe UI", sans-serif; color: #202b30; background: #f3f6f5; }}
body {{ margin: 0; }}
main {{ max-width: 1280px; margin: 0 auto; padding: 32px 22px 48px; }}
header {{ border-bottom: 2px solid #176b5b; padding-bottom: 18px; margin-bottom: 22px; }}
h1 {{ margin: 0 0 8px; font-size: 28px; }}
h2 {{ font-size: 16px; margin: 0 0 14px; }}
.meta, .note {{ color: #526267; font-size: 14px; }}
.summary-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(270px, 1fr)); gap: 14px; margin: 20px 0 28px; }}
.summary {{ background: white; border: 1px solid #d5dfdc; border-top: 4px solid #176b5b; padding: 16px; }}
.summary p {{ margin: 8px 0 0; }}
.number {{ font-size: 30px; font-weight: 700; color: #176b5b; }}
.table-wrap {{ overflow-x: auto; background: white; border: 1px solid #d5dfdc; }}
table {{ border-collapse: collapse; width: 100%; min-width: 950px; font-size: 13px; }}
th, td {{ text-align: left; padding: 10px 11px; border-bottom: 1px solid #e3e9e7; white-space: nowrap; }}
th {{ background: #e7efec; position: sticky; top: 0; }}
tbody tr:hover {{ background: #f4f8f6; }}
.empty {{ text-align: center; padding: 24px; color: #526267; }}
@media (max-width: 600px) {{ main {{ padding: 22px 12px 32px; }} h1 {{ font-size: 23px; }} }}
</style>
</head>
<body><main>
<header>
<h1>First 30-minute range breakout report</h1>
<div class="meta">Input: {escape(Path(input_path).name)} | Dates analyzed: {len(bars_by_day)}</div>
</header>
<section class="summary-grid">{summary_cards}</section>
<p class="note">Day direction compares the last available close with the first 30-minute close. A high or low break means a later candle crossed that first candle's high or low. “First” means the break happened in an earlier 30-minute candle; if both levels break in the same candle, neither ordered-break KPI counts it. “Only” means the opposite level never broke. KPI percentages use all analyzed dates as the denominator.</p>
<h2>All dates ({len(bars_by_day)})</h2>
<div class="table-wrap"><table>
<thead><tr><th>Date</th><th>First candle close</th><th>First candle high</th><th>First candle low</th><th>Day high</th><th>Day low</th><th>Day-end close</th><th>Change from first close</th><th>Direction</th><th>High broken</th><th>High break time</th><th>Low broken</th><th>Low break time</th><th>First break</th></tr></thead>
<tbody>{''.join(daily_rows)}</tbody>
</table></div>
</main></body></html>'''

	Path(output_path).write_text(document, encoding="utf-8")


def print_summary(kpi_counts, day_count):
	print(f"Dates analyzed: {day_count}")
	for label, count in kpi_counts.items():
		percentage = count / day_count * 100 if day_count else 0.0
		print(f"{label}: {count} dates ({percentage:.1f}%)")


def main():
	parser = argparse.ArgumentParser(
		description="Check when the first 30-minute high or low is broken later that day."
	)
	parser.add_argument("input", type=Path, help="Path to a 30-minute OHLC CSV file")
	parser.add_argument("-o", "--output", type=Path, help="Path for the HTML report")
	args = parser.parse_args()

	project_root = Path(__file__).resolve().parents[1]
	output_path = args.output or project_root / "docs" / "reports" / f"{args.input.stem}_same_day_report.html"
	bars_by_day = load_bars(args.input)
	breakouts = find_breakouts(bars_by_day)
	kpi_counts = calculate_kpis(bars_by_day, breakouts)
	write_html_report(output_path, args.input, bars_by_day, breakouts)
	print_summary(kpi_counts, len(bars_by_day))
	print(f"HTML report saved to: {output_path}")


if __name__ == "__main__":
	main()
