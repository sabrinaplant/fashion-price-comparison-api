from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from src.api.database import get_db

router = APIRouter()


@router.get("/")
def compare_products(
    max_price: float,
    material: str,
    db: Session = Depends(get_db)
):
    """
    Compare products by:
    - latest price snapshot
    - max price filter
    - material filter 
    """
    query = text("""
        WITH latest_prices AS (
            SELECT DISTINCT ON (ph.product_id)
                ph.product_id,
                ph.price_gbp,
                ph.scraped_at
            FROM price_history ph
            ORDER BY ph.product_id, ph.scraped_at DESC
        )
        SELECT
            p.name,
            p.material,
            lp.price_gbp,
            p.retailer,
            lp.scraped_at
        FROM products p
        JOIN latest_prices lp ON lp.product_id = p.id
        WHERE lp.price_gbp <= :max_price
          AND p.material ILIKE :material
        ORDER BY lp.price_gbp ASC;
    """)

    result = db.execute(query, {
        "max_price": max_price,
        "material": f"%{material}%"
    })

    return result.mappings().all()
