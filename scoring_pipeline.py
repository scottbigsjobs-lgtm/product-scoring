import sqlite3
from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Optional
import os

DB_PATH = "products.db"

WEIGHTS = {
    "google_trends_level": 0.12,
    "google_trends_change": 0.08,
    "social_buzz": 0.10,
    "fb_ads_activity": 0.08,
    "marketplace_rank": 0.10,
    "review_velocity": 0.12,
    "price_competitiveness": 0.08,
    "supplier_reliability": 0.10,
    "product_lifecycle": 0.06,
    "content_virality": 0.08,
    "category_tailwind": 0.04,
    "return_risk": 0.04,
}

HIGHER_BETTER = {
    "google_trends_level": True,
    "google_trends_change": True,
    "social_buzz": True,
    "fb_ads_activity": True,
    "marketplace_rank": False,
    "review_velocity": True,
    "price_competitiveness": True,
    "supplier_reliability": True,
    "product_lifecycle": True,
    "content_virality": True,
    "category_tailwind": True,
    "return_risk": False,
}

CATEGORY_TAILWIND = {
    "pets": 80,
    "beauty": 75,
    "wellness": 78,
    "gadgets": 70,
    "home_fitness": 72,
}

@dataclass
class Product:
    id: str
    name: str
    keyword: str
    category: str
    supplier_id: Optional[str] = None

@dataclass
class ProductSignals:
    product_id: str
    google_trends_level: float
    google_trends_change: float
    social_buzz: float
    fb_ads_activity: float
    marketplace_rank: float
    review_velocity: float
    price_competitiveness: float
    supplier_reliability: float
    product_lifecycle: float
    content_virality: float
    category_tailwind: float
    return_risk: float

def min_max_normalize(values: List[float], higher_better: bool) -> List[float]:
    if not values:
        return []
    v_min, v_max = min(values), max(values)
    if v_max == v_min:
        return [50.0 for _ in values]
    out = []
    for v in values:
        score = (v - v_min) / (v_max - v_min) * 100
        if not higher_better:
            score = 100 - score
        out.append(score)
    return out

def normalize_signals(signal_list: List[ProductSignals]) -> List[Dict]:
    signal_names = list(WEIGHTS.keys())
    per_signal_values: Dict[str, List[float]] = {s: [] for s in signal_names}
    for s in signal_list:
        for name in signal_names:
            per_signal_values[name].append(getattr(s, name))
    per_signal_norm: Dict[str, List[float]] = {}
    for name in signal_names:
        per_signal_norm[name] = min_max_normalize(per_signal_values[name], HIGHER_BETTER[name])
    normalized = []
    for idx, s in enumerate(signal_list):
        norm = {name: per_signal_norm[name][idx] for name in signal_names}
        normalized.append({"product_id": s.product_id, "norm_signals": norm})
    return normalized

def compute_winner_score(norm_signals: Dict[str, float]) -> float:
    return sum(WEIGHTS[name] * norm_signals[name] for name in WEIGHTS.keys())

def get_products_from_db() -> List[Product]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, name, keyword, category, supplier_id FROM products")
    rows = cur.fetchall()
    conn.close()
    return [Product(id=r[0], name=r[1], keyword=r[2], category=r[3], supplier_id=r[4]) for r in rows]

def save_weekly_scores(week_start: date, scores: List[Dict]):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    for row in scores:
        cur.execute("INSERT INTO weekly_scores (product_id, week_start, winner_score) VALUES (?, ?, ?)",
                   (row["product_id"], week_start.isoformat(), row["winner_score"]))
    conn.commit()
    conn.close()

# DUMMY DATA FETCHERS (replace with real APIs later)
def fetch_google_trends(keyword: str) -> Dict[str, float]:
    return {"google_trends_level": 50.0, "google_trends_change": 0.10}

def fetch_olostep_amazon(keyword: str) -> Dict[str, float]:
    return {"marketplace_rank": 10, "review_velocity": 5.0, "avg_competitor_price": 39.90}

def fetch_social_metrics(keyword: str) -> Dict[str, float]:
    return {"social_buzz": 1000.0, "content_virality": 7.0}

def fetch_supplier_metrics(supplier_id: Optional[str]) -> Dict[str, float]:
    return {"supplier_reliability": 0.95, "return_risk": 0.05}

def estimate_product_lifecycle(keyword: str) -> float:
    return 0.8

def compute_price_competitiveness(planned_price: float, avg_competitor_price: float) -> float:
    if avg_competitor_price <= 0:
        return 0.0
    return (avg_competitor_price - planned_price) / avg_competitor_price

def get_category_tailwind(category: str) -> float:
    return CATEGORY_TAILWIND.get(category, 50)

def run_weekly_scoring(products: List[Product], planned_prices: Dict[str, float]) -> List[Dict]:
    signal_rows: List[ProductSignals] = []
    for p in products:
        trends = fetch_google_trends(p.keyword)
        marketplace = fetch_olostep_amazon(p.keyword)
        social = fetch_social_metrics(p.keyword)
        supplier = fetch_supplier_metrics(p.supplier_id)
        planned_price = planned_prices.get(p.id, marketplace["avg_competitor_price"])
        price_comp = compute_price_competitiveness(planned_price, marketplace["avg_competitor_price"])
        lifecycle_score = estimate_product_lifecycle(p.keyword)
        cat_tailwind = get_category_tailwind(p.category)
        signal_rows.append(ProductSignals(
            product_id=p.id,
            google_trends_level=trends["google_trends_level"],
            google_trends_change=trends["google_trends_change"],
            social_buzz=social["social_buzz"],
            fb_ads_activity=25.0,  # dummy
            marketplace_rank=marketplace["marketplace_rank"],
            review_velocity=marketplace["review_velocity"],
            price_competitiveness=price_comp,
            supplier_reliability=supplier["supplier_reliability"],
            product_lifecycle=lifecycle_score,
            content_virality=social["content_virality"],
            category_tailwind=cat_tailwind,
            return_risk=supplier["return_risk"],
        ))
    normalized = normalize_signals(signal_rows)
    results = [{"product_id": item["product_id"], "winner_score": compute_winner_score(item["norm_signals"])} 
               for item in normalized]
    return sorted(results, key=lambda x: x["winner_score"], reverse=True)

if __name__ == "__main__":
    products = get_products_from_db()
    planned_prices = {"p1": 59.9, "p2": 29.9, "p3": 19.9}
    scores = run_weekly_scoring(products, planned_prices)
    save_weekly_scores(date.today(), scores)
    print("Top 3 products this week:")
    for i, row in enumerate(scores[:3], 1):
        print(f"{i}. {row['product_id']} - Score: {row['winner_score']:.1f}")
