from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import xml.etree.ElementTree as ET

from .utils import fetch_html, parse_price_gbp, polite_sleep

def _parse_sitemap_urls(xml_text: str, limit: int = 10) -> List[str]:
    """
    Parse <loc> URLs out of a sitemap XML.
    """
    urls: List[str] = []
    root = ET.fromstring(xml_text)

    # Sitemap namespaces vary; we just find all tags ending with 'loc'
    for el in root.iter():
        if el.tag.endswith("loc") and el.text:
            urls.append(el.text.strip())
            if len(urls) >= limit:
                break
    return urls

def _extract_material_from_text(page_text: str) -> Optional[str]:
    """
    Light heuristic: look for "composition" keyword and grab nearby text.
    Returns None if not found.
    """
    lowered = page_text.lower()
    idx = lowered.find("composition")
    if idx == -1:
        return None
    # Grab ~200 chars around that keyword
    snippet = page_text[idx: idx + 200]
    return snippet.strip()

def scrape_boohoo_from_sitemap(sitemap_url: str, limit: int = 10) -> List[Dict]:
   
    # grab the sitemap
    xml_text = fetch_html(sitemap_url)
    product_urls = _parse_sitemap_urls(xml_text, limit=limit)

    results: List[Dict] = []

    # loop through each product URL
    for url in product_urls:
        try:
            html = fetch_html(url)
        except Exception:
            # If one product fails, just skip it
            continue

        soup = BeautifulSoup(html, "lxml")

        # Extract product name (usually in <h1>)
        title = None
        h1 = soup.find("h1")
        if h1:
            title = h1.get_text(" ", strip=True)

        # Fallback to page title if no h1
        if not title:
            if soup.title and soup.title.string:
                title = soup.title.string.strip()

        # Extract price from page text
        text_blob = soup.get_text(" ", strip=True)
        price = parse_price_gbp(text_blob)

        # Try to extract material composition
        material = _extract_material_from_text(text_blob)

        # Only add if we got name + price
        if title and price is not None:
            results.append({
                "retailer": "Boohoo",
                "brand": "Boohoo",
                "name": title[:250],  # truncate if needed
                "category": None,
                "material": material,  # might be None
                "colour": None,
                "size_range": None,
                "product_url": url.split("?")[0],  # strip query params
                "price_gbp": price,
            })

        # wait between requests
        polite_sleep(1.2)

        # Stop once we've got enough
        if len(results) >= limit:
            break

    return results