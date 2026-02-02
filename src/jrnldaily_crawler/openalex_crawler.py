"""OpenAlex crawler (open-source edition)."""
from datetime import date, timedelta
from typing import Dict, List, Optional
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from tqdm import tqdm

from .config import load_settings, ensure_dirs, OUTPUT_DIR
from .journal_list import load_journal_list
from .logger import logger
from .translator import Translator


class OpenAlexCrawler:
    def __init__(self, settings: dict = None):
        self.settings = settings or load_settings()
        ensure_dirs()

        crawler = self.settings.get("crawler", {})
        self.email = crawler.get("openalex_email", "")
        self.batch_size = int(crawler.get("batch_size", 25))
        self.per_page = int(crawler.get("per_page", 200))
        self.delay = float(crawler.get("delay", 1.0))
        self.page_delay = float(crawler.get("page_delay", 0.5))
        self.days_back = int(crawler.get("days_back", 3))

        self.translator = Translator(self.settings)

        self.session = requests.Session()
        retry_strategy = Retry(
            total=5,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)
        if self.email:
            self.session.headers.update({"User-Agent": f"JrnlDaily/1.0 (mailto:{self.email})"})

    @staticmethod
    def reconstruct_abstract(inverted_index: dict) -> Optional[str]:
        if not inverted_index:
            return None
        max_index = max((max(indices) for indices in inverted_index.values() if indices), default=0)
        abstract_array = [""] * (max_index + 1)
        for word, indices in inverted_index.items():
            word = str(word) if word is not None else ""
            for index in indices or []:
                if 0 <= index < len(abstract_array):
                    abstract_array[index] = word
        abstract_text = " ".join(item for item in abstract_array if item).strip()
        return abstract_text or None

    def make_request(self, url: str, params: dict) -> Optional[dict]:
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            logger.warning(f"Request failed: {exc}")
            return None

    def fetch_batch(self, source_ids: List[str], start_date: str, end_date: str) -> List[dict]:
        base_url = "https://api.openalex.org/works"
        source_filter = "|".join(source_ids)
        cursor = "*"
        results: List[dict] = []
        page_count = 0

        while True:
            params = {
                "filter": f"primary_location.source.id:{source_filter},from_publication_date:{start_date},to_publication_date:{end_date},type:article",
                "select": ",".join([
                    "id", "doi", "title", "publication_date", "abstract_inverted_index",
                    "authorships", "primary_location", "open_access"
                ]),
                "per_page": self.per_page,
                "sort": "publication_date:desc",
                "mailto": self.email,
            }
            
            # Add cursor only if not first request
            if cursor != "*":
                params["cursor"] = cursor

            data = self.make_request(base_url, params)
            if not data:
                logger.warning(f"No data returned from API")
                break

            batch = data.get("results", [])
            if not batch:
                logger.info(f"No more results after {page_count} pages")
                break

            page_count += 1
            logger.info(f"Page {page_count}: Got {len(batch)} papers, total so far: {len(results) + len(batch)}")

            for work in batch:
                primary_loc = work.get("primary_location") or {}
                source = primary_loc.get("source") or {}
                journal_name = source.get("display_name", "")

                authors = []
                for authorship in work.get("authorships", []) or []:
                    author = authorship.get("author") or {}
                    name = author.get("display_name")
                    if name:
                        authors.append(name)

                abstract = self.reconstruct_abstract(work.get("abstract_inverted_index"))
                results.append({
                    "OpenAlex_ID": (work.get("id", "") or "").split("/")[-1],
                    "DOI": work.get("doi", ""),
                    "Title": work.get("title", ""),
                    "Abstract": abstract,
                    "Journal": journal_name,
                    "Date": work.get("publication_date", ""),
                    "Authors": "; ".join(authors),
                })

            # Get next cursor
            meta = data.get("meta", {})
            next_cursor = meta.get("next_cursor")
            
            if not next_cursor:
                logger.info(f"No more pages. Total papers: {len(results)}")
                break
            
            cursor = next_cursor
            
            # Add delay between pages
            if self.page_delay > 0:
                import time
                time.sleep(self.page_delay)

        return results

    def run(self, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        source_ids, _ = load_journal_list(abs_rank="5")
        if not source_ids:
            logger.warning("No journals to crawl.")
            return pd.DataFrame()

        if not end_date:
            end_date = date.today().strftime("%Y-%m-%d")
        if not start_date:
            start_date = (date.today() - timedelta(days=self.days_back)).strftime("%Y-%m-%d")

        all_papers: List[dict] = []

        for i in tqdm(range(0, len(source_ids), self.batch_size), desc="Fetching"):
            batch_ids = source_ids[i : i + self.batch_size]
            all_papers.extend(self.fetch_batch(batch_ids, start_date, end_date))

        if not all_papers:
            return pd.DataFrame()

        df = pd.DataFrame(all_papers)

        # Translation
        titles = df["Title"].fillna("").tolist()
        abstracts = df["Abstract"].fillna("").tolist()
        df["Title_CN"] = self.translator.translate_texts(titles)
        df["Abstract_CN"] = self.translator.translate_texts(abstracts)

        return df

    def export(self, df: pd.DataFrame, output_format: str = "xlsx", output_dir: Path = None) -> Path:
        if df.empty:
            raise ValueError("No data to export")

        output_dir = output_dir or OUTPUT_DIR
        output_dir.mkdir(parents=True, exist_ok=True)
        file_stem = f"openalex_{date.today().strftime('%Y%m%d')}"

        if output_format == "csv":
            path = output_dir / f"{file_stem}.csv"
            df.to_csv(path, index=False)
        elif output_format == "json":
            path = output_dir / f"{file_stem}.json"
            df.to_json(path, orient="records", force_ascii=False, indent=2)
        else:
            path = output_dir / f"{file_stem}.xlsx"
            df.to_excel(path, index=False)

        return path
