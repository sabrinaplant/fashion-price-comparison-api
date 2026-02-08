from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from src.api.database import get_db

router = APIRouter()


@router.get("/")
def compare_products(
    max_price: Optional[float] = Query(None, description="Maximum price filter"),
    material: Optional[str] = Query(None, description="Material keyword (e.g., 'cotton', 'organic')"),
    category: Optional[str] = Query(None, description="Product category (e.g., 'Dresses', 'Outerwear')"),
    retailer: Optional[str] = Query(None, description="Retailer name (e.g., 'Lucy & Yak', 'Boohoo')"),
    min_sustainability: Optional[str] = Query(
        None, description="Minimum sustainability label: High, Medium, Low, Unknown"
    ),
    brand_min_score: Optional[int] = Query(
        None, description="Minimum brand sustainability score (0-100). Uses brands.sustainability_score"
    ),
    sort_by: str = Query("price", description="Sort by: 'price' or 'sustainability'"),
    db: Session = Depends(get_db),
):
    """
    Compare products with optional filtering + sustainability.

    Sustainability is derived from material composition (rule-based).
    Brand sustainability score (brands.sustainability_score).
    """

    base_query = """
        WITH latest_prices AS (
            SELECT DISTINCT ON (ph.product_id)
                ph.product_id,
                ph.price_gbp,
                ph.scraped_at
            FROM price_history ph
            ORDER BY ph.product_id, ph.scraped_at DESC
        ),
        product_sustainability AS (
            SELECT
                p.id,
                p.brand_id,
                p.retailer,
                p.name,
                p.category,
                p.material,
                p.product_url,
                CASE
                    WHEN p.material ILIKE '%organic%' OR p.material ILIKE '%recycled%' THEN 'High'
                    WHEN p.material ILIKE '%cotton%' AND p.material NOT ILIKE '%organic%' THEN 'Medium'
                    WHEN p.material IS NULL THEN 'Unknown'
                    ELSE 'Low'
                END AS sustainability_label
            FROM products p
        )
        SELECT
            ps.retailer,
            ps.name,
            ps.category,
            ps.material,
            ps.sustainability_label,
            lp.price_gbp,
            ps.product_url,
            lp.scraped_at,
            b.name AS brand,
            b.sustainability_score
        FROM product_sustainability ps
        JOIN latest_prices lp ON lp.product_id = ps.id
        LEFT JOIN brands b ON b.id = ps.brand_id
        WHERE 1=1
    """

    params = {}

    # Filters
    if max_price is not None:
        base_query += " AND lp.price_gbp <= :max_price"
        params["max_price"] = max_price

    if material:
        base_query += " AND ps.material ILIKE :material"
        params["material"] = f"%{material}%"

    if category:
        base_query += " AND ps.category = :category"
        params["category"] = category

    if retailer:
        base_query += " AND ps.retailer = :retailer"
        params["retailer"] = retailer

    # Sustainability filter - minimum threshold
    if min_sustainability:
        sustainability_hierarchy = {
            "High": ["High"],
            "Medium": ["High", "Medium"],
            "Low": ["High", "Medium", "Low"],
            "Unknown": ["High", "Medium", "Low", "Unknown"]
        }
        
        if min_sustainability in sustainability_hierarchy:
            allowed_labels = sustainability_hierarchy[min_sustainability]
            placeholders = ", ".join([f":sustainability_{i}" for i in range(len(allowed_labels))])
            base_query += f" AND ps.sustainability_label IN ({placeholders})"
            
            for i, label in enumerate(allowed_labels):
                params[f"sustainability_{i}"] = label
    # Optional brand score filter (works even if column is NULL everywhere)
    if brand_min_score is not None:
        # COALESCE makes NULL scores behave like 0, so filter is stable
        base_query += " AND COALESCE(b.sustainability_score, 0) >= :brand_min_score"
        params["brand_min_score"] = brand_min_score

    # Sorting
    if sort_by == "sustainability":
        base_query += """
            ORDER BY
                CASE ps.sustainability_label
                    WHEN 'High' THEN 1
                    WHEN 'Medium' THEN 2
                    WHEN 'Low' THEN 3
                    ELSE 4
                END,
                lp.price_gbp ASC
        """
    else:
        base_query += " ORDER BY lp.price_gbp ASC"

    base_query += " LIMIT 50"

    result = db.execute(text(base_query), params).mappings().all()

    products = []
    for row in result:
        products.append(
            {
                "retailer": row["retailer"],
                "brand": row["brand"],
                "brand_sustainability_score": row["sustainability_score"],
                "name": row["name"],
                "category": row["category"],
                "material": row["material"],
                "sustainability": row["sustainability_label"],
                "price_gbp": float(row["price_gbp"]),
                "url": row["product_url"],
                "scraped_at": row["scraped_at"].isoformat() if row["scraped_at"] else None,
            }
        )

    return {
        "filters_applied": {
            "max_price": max_price,
            "material": material,
            "category": category,
            "retailer": retailer,
            "min_sustainability": min_sustainability,
            "brand_min_score": brand_min_score,
            "sort_by": sort_by,
        },
        "count": len(products),
        "products": products,
    }
