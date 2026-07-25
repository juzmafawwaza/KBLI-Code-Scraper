import argparse


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="kbli-code-scraper",
        description="Scrape Indonesian KBLI 2025 classification codes.",
    )
    parser.parse_args(argv)

    from kbli_code_scraper.business.kbli import main as run_kbli

    run_kbli()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
