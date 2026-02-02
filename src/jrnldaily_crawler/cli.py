"""CLI entrypoint."""
import argparse
from pathlib import Path

from .config import load_settings, OUTPUT_DIR
from .logger import logger
from .openalex_crawler import OpenAlexCrawler


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="JrnlDaily OpenAlex Crawler")
    parser.add_argument("--start-date", type=str, help="YYYY-MM-DD")
    parser.add_argument("--end-date", type=str, help="YYYY-MM-DD")
    parser.add_argument("--days-back", type=int, help="override days_back in settings")
    parser.add_argument("--output-format", choices=["xlsx", "csv", "json"], default=None)
    parser.add_argument("--output-dir", type=str, default=None)
    return parser


def main():
    settings = load_settings()
    args = build_parser().parse_args()

    if args.days_back is not None:
        settings.setdefault("crawler", {})["days_back"] = args.days_back

    crawler = OpenAlexCrawler(settings=settings)
    df = crawler.run(start_date=args.start_date, end_date=args.end_date)

    if df.empty:
        logger.info("No papers found.")
        return 0

    output_format = args.output_format or settings.get("output", {}).get("format", "xlsx")
    output_dir = Path(args.output_dir) if args.output_dir else OUTPUT_DIR
    path = crawler.export(df, output_format=output_format, output_dir=output_dir)

    logger.info(f"Exported: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
