import re
import time
from typing import Optional
import requests

DEFAULT_HEADERS = {
    "User-Agent": "UAL-CriticalProject3/1.0 (academic prototype; contact: student)",
    "Accept-Language": "en-GB,en;q=0.9",
}

def fetch_html(url: str, timeout: int = 25) -> str:
    """
    Fetch HTML from a public page.
    Uses polite headers so I identify myself as an academic project.
    """
    resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
    resp.raise_for_status()  # raise error 
    return resp.text

def polite_sleep(seconds: float = 1.2) -> None:
    """
    Wait between requests to avoid hammering the server.
    Being a good web citizen.
    """
    time.sleep(seconds)

def parse_price_gbp(text: str) -> Optional[float]:
    """
    Extract first price in GBP format (£X.XX) from a string.
    Returns None if no price found.
    Improved to avoid matching promotional text like "75% OFF".
    """
    if not text:
        return None
    
    # Look for £ followed by digits (with optional .XX)
    # Avoid matching percentages before the £ symbol
    pattern = r'£\s*([0-9]+(?:\.[0-9]{1,2})?)'
    matches = re.findall(pattern, text)
    
    if not matches:
        return None
    
    # Convert all matches to floats and filter out unrealistic prices
    prices = []
    for match in matches:
        try:
            price = float(match)
            # Filter: price should be between £1 and £500 (realistic for fashion)
            if 1.0 <= price <= 500.0:
                prices.append(price)
        except ValueError:
            continue
    
    # Return the first realistic price found
    if prices:
        return prices[0]
    
    return None