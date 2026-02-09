from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Dict, Any


def upsert_brand(db: Session, brand_name: str) -> int:
    """
    Insert brand if missing. Return brand_id.
    Assumes brand name is unique.
    """
    # Insert brand or return existing ID if name already exists
    q = text("""
        INSERT INTO brands (name)
        VALUES (:name)
        ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name
        RETURNING id;
    """)
    return db.execute(q, {"name": brand_name}).scalar()


def upsert_product(db: Session, brand_id: int, product: Dict[str, Any]) -> int:
    """
    Upsert product on product_url. Return product_id.
    Assumes products(product_url) is unique.
    """
    # Insert new product or update existing if product_url matches
    q = text("""
        INSERT INTO products
        (brand_id, retailer, name, category, material, product_url)
        VALUES
        (:brand_id, :retailer, :name, :category, :material, :product_url)
        ON CONFLICT (product_url) DO UPDATE SET
          brand_id = EXCLUDED.brand_id,
          retailer = EXCLUDED.retailer,
          name = EXCLUDED.name,
          category = EXCLUDED.category,
          material = EXCLUDED.material
        RETURNING id;
    """)

    # Extract product fields from dictionary
    params = {
        "brand_id": brand_id,
        "retailer": product.get("retailer"),
        "name": product.get("name"),
        "category": product.get("category"),
        "material": product.get("material"),
        "product_url": product.get("product_url"),
    }

    return db.execute(q, params).scalar()


def insert_price_history(db: Session, product_id: int, price_gbp: float) -> None:
    """
    Insert a new price snapshot for a product.
    """
    # Always insert new price record with current timestamp
    q = text("""
        INSERT INTO price_history (product_id, price_gbp, scraped_at)
        VALUES (:product_id, :price_gbp, NOW());
    """)
    db.execute(q, {"product_id": product_id, "price_gbp": price_gbp})