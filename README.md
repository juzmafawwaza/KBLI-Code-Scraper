# KBLI Code Scraper

Scraper kode KBLI 2025 dari `klasifikasi.web.bps.go.id`.

| Sumber | Module | Output default |
| --- | --- | --- |
| KBLI 2025 | `kbli_code_scraper.business.kbli` | `data/output/business/kbli/kbli2025_lengkap.csv` |

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

## Cara Menjalankan

Pakai launcher:

```powershell
kbli-code-scraper
```

Atau langsung dengan module Python:

```powershell
python -m kbli_code_scraper.business.kbli
```

## Catatan

- Folder `data/output/` diabaikan Git agar hasil scraping besar tidak ikut masuk repository.
- Scraper memakai `cloudscraper` dan `beautifulsoup4`.
- Struktur situs/API dapat berubah sewaktu-waktu, jadi parser mungkin perlu disesuaikan kalau output kosong.

## Publish Ke GitHub

Setelah repository kosong dibuat di GitHub:

```powershell
git remote add origin https://github.com/juzmafawwaza/KBLI-Code-Scraper.git
git push -u origin main
```
