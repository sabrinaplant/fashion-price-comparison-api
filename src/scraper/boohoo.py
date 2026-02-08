from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import xml.etree.ElementTree as ET
import re
import json

from .utils import fetch_html, polite_sleep


def _parse_sitemap_urls(xml_text: str, limit: int = 10) -> List[str]:
    """
    Parse <loc> URLs out of a sitemap XML.
    """
    urls: List[str] = []
    root = ET.fromstring(xml_text)

    # Sitemap namespaces vary, im just finding all tags ending with 'loc'
    for el in root.iter():
        if el.tag.endswith("loc") and el.text:
            urls.append(el.text.strip())
            if len(urls) >= limit:
                break
    return urls


def _classify_category(product_name: str) -> Optional[str]:
    """
    Simple category classification based on product name keywords.
    Order matters - check more specific terms first.
    """
    name_lower = product_name.lower()

    if "jumpsuit" in name_lower or "romper" in name_lower:
        return "Jumpsuits"
    elif any(word in name_lower for word in ["trouser", "trousers", "pant", "pants", "jean", "jeans", "jogger"]):
        return "Bottoms"
    elif any(word in name_lower for word in ["jacket", "coat", "blazer", "hoodie", "sweatshirt"]):
        return "Outerwear"
    elif any(word in name_lower for word in ["cardigan", "jumper", "sweater", "knit"]):
        return "Knitwear"
    elif any(word in name_lower for word in ["dress", "maxi", "midi", "mini"]):
        return "Dresses"
    elif any(word in name_lower for word in ["top", "shirt", "blouse", "tee", "t-shirt", "bodysuit", "cami"]):
        return "Tops"
    elif any(word in name_lower for word in ["skirt", "skort"]):
        return "Skirts"
    elif any(word in name_lower for word in ["short", "shorts"]):
        return "Shorts"
    elif any(word in name_lower for word in ["legging", "leggings"]):
        return "Activewear"
    else:
        return "Other"


def _extract_material_boohoo(soup: BeautifulSoup) -> Optional[str]:
    """
    Extract material composition from Boohoo product pages.
    Attempts several patterns.
    """
    text = soup.get_text(" ", strip=True)

    # Method 1: Looking for explicit labels like "Main:" / "Fabric:" / "Shell:"
    main_pattern = r"(?:Main|Fabric|Shell):\s*(\d+%\s+[A-Za-z]+(?:\s*,?\s*\d+%\s+[A-Za-z]+)*)"
    match = re.search(main_pattern, text, re.IGNORECASE)
    if match:
        material = match.group(1).strip()
        return material[:120]

    # Method 2: Standard composition pattern: "95% Polyester, 5% Elastane"
    comp_pattern = (
        r"(\d+%\s+(?:Polyester|Cotton|Elastane|Viscose|Nylon|Acrylic|Wool|Linen)"
        r"(?:\s*,?\s*\d+%\s+(?:Polyester|Cotton|Elastane|Viscose|Nylon|Acrylic|Wool|Linen))*)"
    )
    match = re.search(comp_pattern, text, re.IGNORECASE)
    if match:
        material = match.group(1).strip()
        material = re.split(
            r"(?:Lining|Delivery|Care|Wash|Machine|Also available|SKU|Model|according)",
            material,
            flags=re.IGNORECASE,
        )[0].strip().strip(",")
        if len(material) > 5:
            return material[:120]

    # Method 3: Look around "Product Details" / "Fabric"
    idx = text.lower().find("product details")
    if idx == -1:
        idx = text.lower().find("fabric")

    if idx != -1:
        snippet = text[idx: idx + 250]
        comp_match = re.search(r"(\d+%\s+[A-Za-z]+(?:\s*,?\s*\d+%\s+[A-Za-z]+)*)", snippet)
        if comp_match:
            material = comp_match.group(1).strip()
            material = re.split(
                r"(?:Delivery|Care|Wash|Machine|Also|SKU|Model|according|Lining)",
                material,
                flags=re.IGNORECASE,
            )[0].strip().strip(",")
            if len(material) > 5:
                return material[:120]

    return None


def _extract_price_from_jsonld(soup: BeautifulSoup) -> Optional[float]:
    """
    Extract product price from JSON-LD (application/ld+json).
    This avoids accidentally capturing delivery fees like '£5'.
    """
    scripts = soup.find_all("script", {"type": "application/ld+json"})

    for script in scripts:
        if not script.string:
            continue

        try:
            data = json.loads(script.string)
        except Exception:
            continue

        # JSON-LD can be a dict or a list of dicts
        candidates = []
        if isinstance(data, dict):
            candidates = [data]
        elif isinstance(data, list):
            candidates = [d for d in data if isinstance(d, dict)]

        for item in candidates:
            if item.get("@type") != "Product":
                continue

            offers = item.get("offers")

            # offers can be dict
            if isinstance(offers, dict):
                price_val = offers.get("price")
                if price_val is not None:
                    try:
                        return float(price_val)
                    except Exception:
                        pass

            # offers can be list
            if isinstance(offers, list) and offers:
                price_val = offers[0].get("price")
                if price_val is not None:
                    try:
                        return float(price_val)
                    except Exception:
                        pass

    return None


def scrape_boohoo_from_sitemap(sitemap_url: str, limit: int = 10) -> List[Dict]:
    """
    Sitemap-first approach for Boohoo:
    1) Fetch product sitemap XML
    2) Extract first N product URLs
    3) Visit each URL, scrape name + JSON-LD price + material + category
    """
    xml_text = fetch_html(sitemap_url)
    product_urls = _parse_sitemap_urls(xml_text, limit=limit)

    results: List[Dict] = []

    for url in product_urls:
        try:
            html = fetch_html(url)
        except Exception:
            continue

        soup = BeautifulSoup(html, "lxml")

        # Extract product name
        title = None
        h1 = soup.find("h1")
        if h1:
            title = h1.get_text(" ", strip=True)

        if not title and soup.title and soup.title.string:
            title = soup.title.string.strip()

        if not title:
            continue

        # Price: JSON-LD ONLY 
        price = _extract_price_from_jsonld(soup)
        if price is None or price == 0:
            continue

        # Material
        material = _extract_material_boohoo(soup)

        # Category
        category = _classify_category(title)

        results.append({
            "retailer": "Boohoo",
            "brand": "Boohoo",
            "name": title[:250],
            "category": category,
            "material": material[:120] if material else None,
            "product_url": url.split("?")[0],
            "price_gbp": float(price),
        })

        polite_sleep(1.2)

        if len(results) >= limit:
            break

    return results
