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
    Extract first price in GBP format from a string.
    Returns None if no price found.
    """
    if not text:
        return None
    # Look for £ followed by digits 
    m = re.search(r"£\s*([0-9]+(?:\.[0-9]{1,2})?)", text)
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None