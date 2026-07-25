# KBLI Code Scraper

Python scraper for Indonesian KBLI 2025 classification codes from `klasifikasi.web.bps.go.id`.

| Source | Module | Default output |
| --- | --- | --- |
| KBLI 2025 | `kbli_code_scraper.business.kbli` | `data/output/business/kbli/kbli2025_lengkap.csv` |

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

## Usage

Use the CLI launcher:

```powershell
kbli-code-scraper
```

Or run the Python module directly:

```powershell
python -m kbli_code_scraper.business.kbli
```

## Notes

- The `data/output/` folder is ignored by Git so large scraping results are not committed.
- The scraper uses `cloudscraper` and `beautifulsoup4`.
- The source website may change its HTML/API structure over time, so the parser may need updates if outputs become empty.

## Publish To GitHub

After creating an empty GitHub repository:

```powershell
git remote add origin https://github.com/juzmafawwaza/KBLI-Code-Scraper.git
git push -u origin main
```
