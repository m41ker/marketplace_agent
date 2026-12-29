"""Гибридный анализатор: ручной ввод + опциональный парсинг WB."""

import requests
from typing import List, Dict, Optional

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

class MarketplaceAnalyzer:
    def __init__(self):
        self.wb_api_url = "https://search.wb.ru/exactmatch/ru/common/v4/search"

    def analyze_manual_examples(self, examples: List[Dict[str, str]]) -> Dict:
        if not examples:
            return {"keywords": [], "avg_title_len": 0, "avg_desc_len": 0}

        keywords = []
        title_lens = []
        desc_lens = []

        for ex in examples:
            title_lens.append(len(ex.get("title", "")))
            desc_lens.append(len(ex.get("description", "")))
            words = ex.get("title", "").lower().split()
            keywords.extend([w for w in words if len(w) > 3])

        return {
            "keywords": list(set(keywords))[:20],
            "avg_title_len": sum(title_lens) / len(title_lens),
            "avg_desc_len": sum(desc_lens) / len(desc_lens),
            "example_count": len(examples)
        }

    def fetch_wb_competitors(self, query: str, limit: int = 5) -> List[Dict]:
        params = {
            "query": query,
            "resultset": "catalog",
            "limit": limit,
            "sort": "popular"
        }
        
        try:
            response = requests.get(self.wb_api_url, params=params, headers=HEADERS, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            products = []
            for item in data.get("data", {}).get("products", []):
                products.append({
                    "title": item.get("name", ""),
                    "price": item.get("salePriceU", 0) / 100,
                    "rating": item.get("rating", 0),
                    "feedbacks": item.get("feedbacks", 0)
                })
            return products
        except Exception as e:
            print(f"Ошибка парсинга WB API: {e}")
            return []

    def get_analysis(self, platform: str, manual_examples: List[Dict], search_query: Optional[str] = None) -> Dict:
        analysis = self.analyze_manual_examples(manual_examples)
        analysis["platform"] = platform
        
        if platform == "wb" and search_query:
            api_data = self.fetch_wb_competitors(search_query)
            analysis["wb_api_data"] = api_data
            
        return analysis
