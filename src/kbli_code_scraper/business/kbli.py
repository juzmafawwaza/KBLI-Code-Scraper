"""
Scraper KBLI 2025 — klasifikasi.web.bps.go.id
===============================================
Mengambil seluruh hierarki KBLI 2025:
  Kategori (A-V) → Golongan Pokok (2 digit) → Golongan (3 digit)
  → Subgolongan (4 digit) → Kelompok (5 digit)

Output: kbli2025_lengkap.csv  (15 kolom, 1 baris per kelompok)

Instalasi:
    pip install cloudscraper beautifulsoup4

Jalankan:
    python scraper_kbli.py
"""

import csv
import time
import re
import os
from bs4 import BeautifulSoup
from datetime import datetime
from pathlib import Path

try:
    import cloudscraper
except ImportError:
    print("[ERROR] Library 'cloudscraper' belum terinstall.")
    print("        Jalankan: pip install cloudscraper")
    exit(1)

# ─────────────────────────────────────────────────────────────────────────────
# Konfigurasi
# ─────────────────────────────────────────────────────────────────────────────

ROOT_DIR   = Path(__file__).resolve().parents[3]
OUTPUT_DIR = ROOT_DIR / "data" / "output" / "business" / "kbli"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

BASE       = "https://klasifikasi.web.bps.go.id/app/view/kbli2025"
OUTPUT_CSV = str(OUTPUT_DIR / "kbli2025_lengkap.csv")
DELAY      = 1.5
MAX_RETRY  = 4

FIELDNAMES = [
    "kode_kategori",    "nama_kategori",    "deskripsi_kategori",
    "kode_gol_pokok",   "nama_gol_pokok",   "deskripsi_gol_pokok",
    "kode_golongan",    "nama_golongan",    "deskripsi_golongan",
    "kode_subgolongan", "nama_subgolongan", "deskripsi_subgolongan",
    "kode_kelompok",    "nama_kelompok",    "deskripsi_kelompok",
]

KATEGORI_KODES = [chr(c) for c in range(ord('A'), ord('V') + 1)]

# ─────────────────────────────────────────────────────────────────────────────
# Logger
# ─────────────────────────────────────────────────────────────────────────────

_log_file = None

def setup_log():
    global _log_file
    log_path = OUTPUT_CSV.replace(".csv", "_log.txt")
    _log_file = open(log_path, "w", encoding="utf-8")
    log(f"Log dimulai : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"Output CSV  : {OUTPUT_CSV}")
    log("=" * 70)

def log(msg: str, also_print: bool = True):
    timestamp = datetime.now().strftime("%H:%M:%S")
    full = f"[{timestamp}] {msg}"
    if also_print:
        print(full)
    if _log_file:
        _log_file.write(full + "\n")
        _log_file.flush()

def close_log():
    if _log_file:
        _log_file.close()

# ─────────────────────────────────────────────────────────────────────────────
# HTTP — cloudscraper (bypass Cloudflare)
# ─────────────────────────────────────────────────────────────────────────────

scraper = cloudscraper.create_scraper(
    browser={"browser": "chrome", "platform": "windows", "mobile": False}
)

_cache = {}
_stats = {"ok": 0, "error": 0, "skip": 0}

def fetch_html(kode: str) -> str:
    url = f"{BASE}/{kode}"

    if url in _cache:
        log(f"      [CACHE] {url}", also_print=False)
        return _cache[url]

    for attempt in range(1, MAX_RETRY + 1):
        try:
            t0 = time.time()
            r  = scraper.get(url, timeout=30)
            elapsed_ms = int((time.time() - t0) * 1000)

            if r.status_code == 200:
                log(f"      [HTTP 200] {url}  ({elapsed_ms} ms, {len(r.text):,} chars)", also_print=False)
                _cache[url] = r.text
                _stats["ok"] += 1
                return r.text

            elif r.status_code == 404:
                log(f"      [HTTP 404] {url} — halaman tidak ditemukan.")
                _stats["skip"] += 1
                return ""

            else:
                wait = 3 * attempt
                log(f"      [HTTP {r.status_code}] {url} — percobaan {attempt}/{MAX_RETRY}, tunggu {wait}s...")
                time.sleep(wait)

        except Exception as e:
            wait = 2 * attempt
            log(f"      [ERROR] {url} — percobaan {attempt}/{MAX_RETRY}: {e}")
            if attempt == MAX_RETRY:
                _stats["error"] += 1
                return ""
            time.sleep(wait)

    _stats["error"] += 1
    return ""

# ─────────────────────────────────────────────────────────────────────────────
# Parser
# ─────────────────────────────────────────────────────────────────────────────

def bersihkan(text: str) -> str:
    text = text.replace("\xa0", " ").replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", text).strip()

def parse_halaman(html: str) -> dict:
    if not html:
        return {}

    soup  = BeautifulSoup(html, "html.parser")
    hasil = {}

    h3 = soup.find("h3", class_="mt-1")
    hasil["nama"] = bersihkan(h3.get_text()) if h3 else ""

    kode_card = soup.find("div", class_="card bg-primary text-white mb-2")
    if kode_card:
        lines = [l.strip() for l in kode_card.get_text("\n").splitlines() if l.strip()]
        hasil["kode"] = lines[-1] if len(lines) >= 2 else ""
    else:
        hasil["kode"] = ""

    deskripsi = ""
    for li in soup.select("ul.list-group li.list-group-item"):
        b = li.find("b")
        if b and "Deskripsi" in b.get_text():
            teks = re.sub(r"Deskripsi\s*:", "", li.get_text(separator=" "), flags=re.IGNORECASE)
            deskripsi = bersihkan(teks)
            break
    hasil["deskripsi"] = deskripsi

    turunan = []
    for li in soup.select("ul.list-group li.list-group-item"):
        b = li.find("b")
        if b and "Klasifikasi Turunan" in b.get_text():
            for a in li.find_all("a", href=True):
                b_putih = a.find("b", class_="text-white")
                kode_turunan = bersihkan(b_putih.get_text()) if b_putih else ""
                nama_turunan = re.sub(r"^\s*" + re.escape(kode_turunan) + r"\s*", "", bersihkan(a.get_text())).strip()
                if kode_turunan:
                    turunan.append({"kode": kode_turunan, "nama": nama_turunan, "href": a["href"]})
            break
    hasil["turunan"] = turunan

    return hasil

# ─────────────────────────────────────────────────────────────────────────────
# Scraper hierarki
# ─────────────────────────────────────────────────────────────────────────────

def scrape_semua(writer: csv.DictWriter) -> int:
    total     = 0
    total_kat = len(KATEGORI_KODES)

    for idx_kat, kat_kode in enumerate(KATEGORI_KODES, 1):

        # LEVEL 1 — KATEGORI
        log(f"\n{'='*70}")
        log(f"[KATEGORI {idx_kat}/{total_kat}] Mengambil kode: {kat_kode}")
        html_kat = fetch_html(kat_kode)
        time.sleep(DELAY)
        kat = parse_halaman(html_kat)
        if not kat:
            log(f"  [SKIP] Kategori {kat_kode} — tidak ada data.")
            continue
        log(f"  ✓ Kategori   : [{kat['kode']}] {kat['nama']}")
        log(f"  ✓ Turunan GP : {len(kat['turunan'])} golongan pokok ditemukan")

        if not kat["turunan"]:
            writer.writerow({"kode_kategori": kat["kode"], "nama_kategori": kat["nama"], "deskripsi_kategori": kat["deskripsi"], **{k: "" for k in FIELDNAMES[3:]}})
            total += 1
            log(f"  → Baris ditulis (kategori saja). Total: {total}")
            continue

        for idx_gp, gp in enumerate(kat["turunan"], 1):

            # LEVEL 2 — GOLONGAN POKOK
            log(f"\n  [{idx_gp}/{len(kat['turunan'])}] GP: Mengambil kode: {gp['kode']}")
            html_gp = fetch_html(gp["kode"])
            time.sleep(DELAY)
            gp_data = parse_halaman(html_gp)
            if not gp_data:
                log(f"    [SKIP] Golongan Pokok {gp['kode']} — gagal fetch.")
                continue
            log(f"    ✓ Golongan Pokok : [{gp_data['kode']}] {gp_data['nama']}")
            log(f"    ✓ Turunan Gol    : {len(gp_data['turunan'])} golongan ditemukan")

            if not gp_data["turunan"]:
                writer.writerow({"kode_kategori": kat["kode"], "nama_kategori": kat["nama"], "deskripsi_kategori": kat["deskripsi"], "kode_gol_pokok": gp_data["kode"], "nama_gol_pokok": gp_data["nama"], "deskripsi_gol_pokok": gp_data["deskripsi"], **{k: "" for k in FIELDNAMES[6:]}})
                total += 1
                log(f"    → Baris ditulis (GP tanpa turunan). Total: {total}")
                continue

            for idx_gol, gol in enumerate(gp_data["turunan"], 1):

                # LEVEL 3 — GOLONGAN
                log(f"\n    [{idx_gol}/{len(gp_data['turunan'])}] GOL: Mengambil kode: {gol['kode']}")
                html_gol = fetch_html(gol["kode"])
                time.sleep(DELAY)
                gol_data = parse_halaman(html_gol)
                if not gol_data:
                    log(f"      [SKIP] Golongan {gol['kode']} — gagal fetch.")
                    continue
                log(f"      ✓ Golongan   : [{gol_data['kode']}] {gol_data['nama']}")
                log(f"      ✓ Turunan Sub: {len(gol_data['turunan'])} subgolongan ditemukan")

                if not gol_data["turunan"]:
                    writer.writerow({"kode_kategori": kat["kode"], "nama_kategori": kat["nama"], "deskripsi_kategori": kat["deskripsi"], "kode_gol_pokok": gp_data["kode"], "nama_gol_pokok": gp_data["nama"], "deskripsi_gol_pokok": gp_data["deskripsi"], "kode_golongan": gol_data["kode"], "nama_golongan": gol_data["nama"], "deskripsi_golongan": gol_data["deskripsi"], **{k: "" for k in FIELDNAMES[9:]}})
                    total += 1
                    log(f"      → Baris ditulis (Golongan tanpa turunan). Total: {total}")
                    continue

                for idx_sub, sub in enumerate(gol_data["turunan"], 1):

                    # LEVEL 4 — SUBGOLONGAN
                    log(f"\n      [{idx_sub}/{len(gol_data['turunan'])}] SUB: Mengambil kode: {sub['kode']}")
                    html_sub = fetch_html(sub["kode"])
                    time.sleep(DELAY)
                    sub_data = parse_halaman(html_sub)
                    if not sub_data:
                        log(f"        [SKIP] Subgolongan {sub['kode']} — gagal fetch.")
                        continue
                    log(f"        ✓ Subgolongan : [{sub_data['kode']}] {sub_data['nama']}")
                    log(f"        ✓ Turunan Kel : {len(sub_data['turunan'])} kelompok ditemukan")

                    if not sub_data["turunan"]:
                        writer.writerow({"kode_kategori": kat["kode"], "nama_kategori": kat["nama"], "deskripsi_kategori": kat["deskripsi"], "kode_gol_pokok": gp_data["kode"], "nama_gol_pokok": gp_data["nama"], "deskripsi_gol_pokok": gp_data["deskripsi"], "kode_golongan": gol_data["kode"], "nama_golongan": gol_data["nama"], "deskripsi_golongan": gol_data["deskripsi"], "kode_subgolongan": sub_data["kode"], "nama_subgolongan": sub_data["nama"], "deskripsi_subgolongan": sub_data["deskripsi"], "kode_kelompok": "", "nama_kelompok": "", "deskripsi_kelompok": ""})
                        total += 1
                        log(f"        → Baris ditulis (Sub tanpa turunan). Total: {total}")
                        continue

                    for idx_kel, kel in enumerate(sub_data["turunan"], 1):

                        # LEVEL 5 — KELOMPOK
                        log(f"\n        [{idx_kel}/{len(sub_data['turunan'])}] KEL: Mengambil kode: {kel['kode']}")
                        html_kel = fetch_html(kel["kode"])
                        time.sleep(DELAY)
                        kel_data = parse_halaman(html_kel)
                        if not kel_data:
                            log(f"          [SKIP] Kelompok {kel['kode']} — gagal fetch.")
                            continue
                        log(f"          ✓ Kelompok : [{kel_data['kode']}] {kel_data['nama'][:60]}")
                        writer.writerow({"kode_kategori": kat["kode"], "nama_kategori": kat["nama"], "deskripsi_kategori": kat["deskripsi"], "kode_gol_pokok": gp_data["kode"], "nama_gol_pokok": gp_data["nama"], "deskripsi_gol_pokok": gp_data["deskripsi"], "kode_golongan": gol_data["kode"], "nama_golongan": gol_data["nama"], "deskripsi_golongan": gol_data["deskripsi"], "kode_subgolongan": sub_data["kode"], "nama_subgolongan": sub_data["nama"], "deskripsi_subgolongan": sub_data["deskripsi"], "kode_kelompok": kel_data["kode"], "nama_kelompok": kel_data["nama"], "deskripsi_kelompok": kel_data["deskripsi"]})
                        total += 1
                        log(f"          → Baris #{total}: {kat['kode']} › {gp_data['kode']} › {gol_data['kode']} › {sub_data['kode']} › {kel_data['kode']}")

    return total

# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    setup_log()
    log("=" * 70)
    log("  Scraper KBLI 2025 — klasifikasi.web.bps.go.id")
    log("=" * 70)
    log(f"  Versi    : kbli2025 (eksklusif)")
    log(f"  Hierarki : Kategori → GP → Golongan → Sub → Kelompok")
    log(f"  Kategori : {', '.join(KATEGORI_KODES)}")
    log(f"  Output   : {OUTPUT_CSV}")
    log(f"  Delay    : {DELAY}s per request")
    log("=" * 70)

    start = datetime.now()

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        total = scrape_semua(writer)

    elapsed = int((datetime.now() - start).total_seconds())
    log("\n" + "=" * 70)
    log(f"  SELESAI dalam {elapsed//60}m {elapsed%60}s")
    log(f"  Total baris ditulis : {total:,}")
    log(f"  Request berhasil    : {_stats['ok']:,}")
    log(f"  Request error       : {_stats['error']:,}")
    log(f"  Request skip (404)  : {_stats['skip']:,}")
    log(f"  File output         : {os.path.abspath(OUTPUT_CSV)}")
    log("=" * 70)

    log("\n  Preview 3 baris pertama:")
    with open(OUTPUT_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for j, row in enumerate(reader):
            if j >= 3:
                break
            log(f"\n  Baris {j+1}:")
            for k, v in row.items():
                log(f"    {k:<22}: {str(v)[:70]}")

    close_log()

if __name__ == "__main__":
    main()
