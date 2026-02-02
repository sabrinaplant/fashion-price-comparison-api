from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from src.api.database import get_db
from src.scraper.lucy_yak import scrape_lucy_yak_collection
from src.scraper.boohoo import scrape_boohoo_from_sitemap
from src.api.etl_loader import upsert_brand, upsert_product, insert_price_history

router = APIRouter()

# Hardcoded URLs for the two retailers I'm scraping
LUCY_URL = "https://lucyandyak.com/collections/shop-everything"
BOOHOO_SITEMAP = "https://www.boohoo.com/sitemap/boohooww/products-1.xml"

@router.post("/")
def run_scrape(
    source: str = Query(..., description="lucy_yak or boohoo"),
    limit: int = Query(10, ge=1, le=30),
    db: Session = Depends(get_db),
):
    """
    Trigger scraping for either Lucy & Yak or Boohoo.
    Extracts products, transforms data, loads into DB.
    """
    source = source.lower().strip()

    # Step 1: Extract 
    if source == "lucy_yak":
        items = scrape_lucy_yak_collection(LUCY_URL, limit=limit)
    elif source == "boohoo":
        items = scrape_boohoo_from_sitemap(BOOHOO_SITEMAP, limit=limit)
    else:
        raise HTTPException(status_code=400, detail="source must be lucy_yak or boohoo")

    # Step 2: Transform & Load
    inserted = 0
    for item in items:
        # Upsert brand first (returns brand_id)
        brand_id = upsert_brand(db, item["brand"])
        # Upsert product (returns product_id)
        product_id = upsert_product(db, brand_id, item)
        # Always insert a new price_history row (tracks historical pricing)
        insert_price_history(db, product_id, item["price_gbp"])
        inserted += 1

    # Commit all changes at once
    db.commit()

    return {
        "source": source,
        "requested": limit,
        "scraped": len(items),
        "loaded": inserted,
    }