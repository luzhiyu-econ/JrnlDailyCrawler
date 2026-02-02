"""Translation utilities."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List

from openai import OpenAI

from .config import get_env
from .logger import logger


class Translator:
    def __init__(self, settings: dict):
        translation = settings.get("translation", {})
        self.enabled = bool(translation.get("enabled", True))
        self.provider = translation.get("api_provider", "deepseek")
        self.model = translation.get("model", "deepseek-chat")
        self.batch_size = int(translation.get("batch_size", 4))
        self.max_concurrent = int(translation.get("max_concurrent", 8))
        self.temperature = float(translation.get("temperature", 0.3))
        self.max_tokens = int(translation.get("max_tokens", 1500))
        self.timeout = int(translation.get("timeout", 60))

        self.client = None
        if not self.enabled:
            return

        if self.provider == "deepseek":
            api_key = get_env("DEEPSEEK_API_KEY")
            base_url = get_env("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
        else:
            api_key = get_env("OPENAI_API_KEY")
            base_url = get_env("OPENAI_BASE_URL", "https://api.openai.com/v1")

        if api_key:
            self.client = OpenAI(api_key=api_key, base_url=base_url, timeout=self.timeout)
        else:
            logger.warning("Translation is enabled but API key is missing. Skipping translation.")

    def translate_texts(self, texts: List[str]) -> List[str]:
        if not self.enabled or not self.client:
            return texts

        results = [None] * len(texts)

        def _translate_one(idx: int, text: str) -> None:
            if not text:
                results[idx] = text
                return
            try:
                resp = self.client.chat.completions.create(
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    messages=[
                        {"role": "system", "content": "Translate to Simplified Chinese. Only return the translation."},
                        {"role": "user", "content": text},
                    ],
                )
                results[idx] = resp.choices[0].message.content.strip()
            except Exception as exc:
                logger.warning(f"Translate failed: {exc}")
                results[idx] = text

        with ThreadPoolExecutor(max_workers=self.max_concurrent) as executor:
            futures = []
            for i, text in enumerate(texts):
                futures.append(executor.submit(_translate_one, i, text))
            for _ in as_completed(futures):
                pass

        return results
