from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re
import json

from .utils import fetch_html, parse_price_gbp, polite_sleep

LUCY_BASE = "https://lucyandyak.com"


def _classify_category(product_name: str) -> Optional[str]:
    """
    Simple category classification based on product name keywords.
    Order matters - check more specific terms first.
    """
    name_lower = product_name.lower()
# Check for specific product types first
    if "gift card" in name_lower:
        return "Gift Card"
    elif "dungaree" in name_lower:
        return "Dungarees"
    elif "jumpsuit" in name_lower:
        return "Jumpsuits"
    elif any(word in name_lower for word in ["trouser", "trousers", "pant", "pants", "jean", "jeans"]):
        return "Bottoms"
    elif any(word in name_lower for word in ["jacket", "fleece", "coat"]):
        return "Outerwear"
    elif any(word in name_lower for word in ["cardigan", "jumper", "sweater"]):
        return "Knitwear"
    elif any(word in name_lower for word in ["dress", "maxi", "midi", "mini"]):
        return "Dresses"
    elif any(word in name_lower for word in ["top", "shirt", "blouse", "tee", "raglan"]):
        return "Tops"
    else:
        return "Other"


def _extract_material_simple(soup: BeautifulSoup) -> Optional[str]:
    """
    Extract material info from Lucy & Yak product pages.
    Looks for percentage + fabric keyword patterns.
    """
    text = soup.get_text(" ", strip=True)
     # Search for percentage followed by fabric type ("100% ORGANIC COTTON")

    fabric_keywords = r"(?:cotton|polyester|elastane|organic|recycled|wool|linen|viscose|nylon|spandex|acrylic)"
    pattern = r"\d+%\s*" + fabric_keywords

    matches = re.findall(pattern, text, re.IGNORECASE)
    if matches:
        first_match = matches[0]
        idx = text.lower().find(first_match.lower())
        if idx != -1:
            snippet = text[max(0, idx - 10): idx + 150]
             # Stop at delimiters like "Colour:", "Size:" to avoid capturing extra text
             
            comp_match = re.search(
                r"(\d+%[^\.!?\n]+?)(?:\s+(?:Colour|Color|Size|UK|Variant|sold out))",
                snippet,
                re.IGNORECASE,
            )
            if comp_match:
                material = comp_match.group(1).strip()
            else:
                comp_match = re.search(r"(\d+%\s+\w+(?:\s+\w+){0,3})", snippet)
                if comp_match:
                    material = comp_match.group(1).strip()
                else:
                    material = first_match

            # Clean up emojis and normalize whitespace
            material = re.sub(r"(🌱|♻️|emoji|icon)", "", material)
            material = " ".join(material.split())
            return material[:120]
        
    # Fallback: look for "100% ORGANIC COTTON" or similar patterns
    organic_pattern = r"100%\s*(?:ORGANIC|Organic)?\s*(?:COTTON|Cotton|RECYCLED|Recycled)(?:\s+\w+)?"
    match = re.search(organic_pattern, text)
    if match:
        material = match.group(0).strip()
        material = re.split(r"(?:Colour|Color|Size)", material)[0].strip()
        return material[:120]

    return None


def scrape_lucy_yak_collection(collection_url: str, limit: int = 10) -> List[Dict]:
    """
    Scrape product links from a Lucy & Yak collection page.
    Then fetch each product page to extract clean name, price, and composition.
    """
    html = fetch_html(collection_url)
    soup = BeautifulSoup(html, "lxml")

    results: List[Dict] = []
    seen_urls = set()

    # Find all product links on the collection page
    for a in soup.select('a[href*="/products/"]'):
        href = a.get("href")
        if not href:
            continue

        product_url = urljoin(LUCY_BASE, href.split("?")[0])
        if product_url in seen_urls:
            continue
        seen_urls.add(product_url)

        try:
            product_html = fetch_html(product_url)
            psoup = BeautifulSoup(product_html, "lxml")
        except Exception:
            continue

        # Extract product name from <h1> tag
        name = None
        h1 = psoup.find("h1")
        if h1:
            name = h1.get_text(" ", strip=True)

        if not name:
            name = a.get_text(" ", strip=True)

        if not name:
            continue

        price = None

        # Method 1: JSON-LD
        scripts = psoup.find_all("script", {"type": "application/ld+json"})
        for script in scripts:
            if script.string:
                try:
                    data = json.loads(script.string)
                    if isinstance(data, dict) and data.get("@type") == "Product":
                        offers = data.get("offers", {})
                        if isinstance(offers, dict):
                            price_str = offers.get("price")
                            if price_str:
                                price = float(price_str)
                                break
                except Exception:
                    pass

        # Method 2: element with "price" in class
        if price is None:
            price_elem = psoup.find("span", {"class": re.compile(r"price", re.I)})
            if price_elem:
                price = parse_price_gbp(price_elem.get_text())

        # Method 3: fallback to all text
        if price is None:
            text_blob = psoup.get_text(" ", strip=True)
            price = parse_price_gbp(text_blob)

        if price is None or price == 0:
            continue

        material = _extract_material_simple(psoup)

        results.append({
            "retailer": "Lucy & Yak",
            "brand": "Lucy & Yak",
            "name": name[:250],
            "category": _classify_category(name),
            "material": material[:120] if material else None,
            "product_url": product_url,
            "price_gbp": price,
        })

        polite_sleep(1.2)

        if len(results) >= limit:
            break

    return results
