# Nifty 50 Intraday Reports

A small Python project for converting Nifty 50 one-minute OHLC data into 30-minute candles and generating a GitHub Pages report of first-30-minute range breakouts.

## Project layout

```text
Nifty50/
|-- data/                    # Local input and generated CSV files; ignored by Git
|   |-- 1min/
|   |-- 30min/
|   `-- source/
|-- docs/                    # GitHub Pages site root
|   |-- index.html
|   `-- reports/             # Generated HTML reports
|-- scripts/
|   |-- Convert_1_Min_To_30.py
|   |-- Check_how_many_days_went_correect.py
|   `-- convert_30min_to_1min.py
|-- requirements.txt
`-- .gitignore
```

Install the dependency used by the Excel-to-synthetic-minute utility:

```powershell
python -m pip install -r requirements.txt
```

## Generate 30-minute candles

From the project folder, run:

```powershell
python .\scripts\Convert_1_Min_To_30.py .\data\1min\NIFTY50_1min_2017.csv -o .\data\30min\NIFTY50_1min_2017_30min.csv
```

## Generate an HTML report

```powershell
python .\scripts\Check_how_many_days_went_correect.py .\data\30min\NIFTY50_1min_2017_30min.csv
```

The report is written to `docs/reports/` by default. To set a different report path, pass `-o`:

```powershell
python .\scripts\Check_how_many_days_went_correect.py .\data\30min\NIFTY50_1min_2017_30min.csv -o .\docs\reports\my-report.html
```

The breakout report compares later candles against the first 30-minute candle's high and low. Its four KPI combinations also compare the final available close with the first 30-minute close.

## Publish with GitHub Pages

1. Create an empty GitHub repository, then connect and push this project from its folder (replace the URL with your repository URL):

	```powershell
	git remote add origin https://github.com/USERNAME/REPOSITORY.git
	git branch -M main
	git add .
	git commit -m "Prepare Nifty 50 reports for GitHub Pages"
	git push -u origin main
	```

	Market CSV/XLSX data and the local `.venv` are excluded by `.gitignore`.
2. In the repository, open **Settings > Pages**.
3. Choose **Deploy from a branch**, select the `main` branch and `/docs` folder, then save.
4. Open the Pages URL shown in Settings. `docs/index.html` links to the available yearly reports.

Only files committed to GitHub will be hosted; generate reports locally and make sure the resulting HTML files under `docs/reports/` are included when pushing.
