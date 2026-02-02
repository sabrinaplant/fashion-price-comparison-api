from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from src.api.database import get_db

# Router for product-related CRUD operations
router = APIRouter()

@router.get("/")
def list_products(db: Session = Depends(get_db)):
    # Retrieve all products and join with brands to return readable brand names
    # LEFT JOIN ensures products without a brand are still included
    query = text("""
        SELECT p.id, p.retailer, p.name, p.material, p.colour,
               b.name AS brand
        FROM products p
        LEFT JOIN brands b ON p.brand_id = b.id
        ORDER BY p.id;
    """)
    result = db.execute(query)
    return result.mappings().all()

@router.post("/")
def create_product(product: dict, db: Session = Depends(get_db)):
    # Extract brand name from the request payload (if provided)
    brand_name = product.get("brand")

    brand_id = None
    if brand_name:
        # Attempt to resolve brand name to an existing brand_id
        find_brand = text("SELECT id FROM brands WHERE name = :name;")
        brand_row = db.execute(find_brand, {"name": brand_name}).fetchone()

        if brand_row:
            brand_id = brand_row[0]
        else:
            # Insert new brand if it does not already exist
            insert_brand = text(
                "INSERT INTO brands (name) VALUES (:name) RETURNING id;"
            )
            brand_id = db.execute(insert_brand, {"name": brand_name}).scalar()

    # Prepare parameters for product insertion
    # .get() is used so optional fields can be safely omitted
    params = {
        "brand_id": brand_id,
        "retailer": product.get("retailer"),
        "name": product.get("name"),
        "category": product.get("category"),
        "material": product.get("material"),
        "colour": product.get("colour"),
        "size_range": product.get("size_range"),
        "product_url": product.get("product_url"),
    }

    # Insert product record into the database and return its generated ID
    query = text("""
        INSERT INTO products
        (brand_id, retailer, name, category, material, colour, size_range, product_url)
        VALUES
        (:brand_id, :retailer, :name, :category, :material, :colour, :size_range, :product_url)
        RETURNING id;
    """)
    result = db.execute(query, params)
    db.commit()
    return {"id": result.scalar()}
