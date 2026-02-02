from typing import List, Dict
from bs4 import BeautifulSoup
from urllib.parse import urljoin

from .utils import fetch_html, parse_price_gbp

LUCY_BASE = "https://lucyandyak.com"

def scrape_lucy_yak_collection(collection_url: str, limit: int = 10) -> List[Dict]:
    
    html = fetch_html(collection_url)
    soup = BeautifulSoup(html, "lxml")

    results: List[Dict] = []
    seen_urls = set()  # avoid duplicates

    # Find all product links
    for a in soup.select('a[href*="/products/"]'):
        href = a.get("href")
        if not href:
            continue

        # Build full URL, strip query params
        product_url = urljoin(LUCY_BASE, href.split("?")[0])
        if product_url in seen_urls:
            continue

        # Walk up the DOM to find the product "card" container
        # (helps me grab price + name from the same block)
        card = a
        for _ in range(4):
            if card and card.name != "body":
                card = card.parent
            else:
                break

        # Extract text from card 
        card_text = card.get_text(" ", strip=True) if card else a.get_text(" ", strip=True)
        price = parse_price_gbp(card_text)

        # Product name use anchor text, fallback to card text
        name = a.get_text(" ", strip=True) or card_text
        if not name:
            continue

        # Only keep items where we found a price 
        if price is None:
            continue

        seen_urls.add(product_url)

        results.append({
            "retailer": "Lucy & Yak",
            "brand": "Lucy & Yak",
            "name": name[:250],  # truncate long names
            "category": None,
            "material": None,  # could enhance later
            "colour": None,
            "size_range": None,
            "product_url": product_url,
            "price_gbp": price,
        })

        # Stop once limit is hit
        if len(results) >= limit:
            break

    return results