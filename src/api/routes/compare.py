from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from src.api.database import get_db

# Router for analytical comparison endpoints
router = APIRouter()

@router.get("/")
def compare_products(
    max_price: float,
    material: str,
    db: Session = Depends(get_db)
):
    # Analytical query:
    # Joins products with price history to compare items
    # Filters by user-defined maximum price and material preference
    query = text("""
        SELECT p.name, p.material, ph.price_gbp, p.retailer
        FROM products p
        JOIN price_history ph ON p.id = ph.product_id
        WHERE ph.price_gbp <= :max_price
          AND p.material ILIKE :material
        ORDER BY ph.price_gbp ASC;
    """)
    
    # Execute query using bound parameters to prevent SQL injection
    result = db.execute(query, {
        "max_price": max_price,
        "material": f"%{material}%"
    })
    
    # Return results as a list of dictionaries for API response
    return result.mappings().all()
