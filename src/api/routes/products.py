from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from src.api.database import get_db

router = APIRouter()


@router.get("/")
def list_products(db: Session = Depends(get_db)):
    """
    Retrieve all products and join with brands to show brand name.
    CRUD: Read operation.
    """
    query = text("""
        SELECT
            p.id,
            p.retailer,
            p.name,
            p.category,
            p.material,
            p.product_url,
            b.name AS brand
        FROM products p
        LEFT JOIN brands b ON p.brand_id = b.id
        ORDER BY p.id;
    """)
    result = db.execute(query)
    return result.mappings().all()


@router.get("/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    """
    Retrieve a single product by ID.
    CRUD: Read operation (single record).
    """
    query = text("""
        SELECT
            p.id,
            p.retailer,
            p.name,
            p.category,
            p.material,
            p.product_url,
            b.name AS brand
        FROM products p
        LEFT JOIN brands b ON p.brand_id = b.id
        WHERE p.id = :id;
    """)
    result = db.execute(query, {"id": product_id}).fetchone()
    
    if not result:
        raise HTTPException(status_code=404, detail="Product not found")
    
    return dict(result._mapping)


@router.post("/")
def create_product(product: dict, db: Session = Depends(get_db)):
    """
    Create a new product record.
    CRUD: Create operation.
    """
    brand_name = product.get("brand")
    brand_id = None

    if brand_name:
        # Check if brand exists
        find_brand = text("SELECT id FROM brands WHERE name = :name;")
        brand_row = db.execute(find_brand, {"name": brand_name}).fetchone()

        if brand_row:
            brand_id = brand_row[0]
        else:
            # Create new brand if doesn't exist
            insert_brand = text(
                "INSERT INTO brands (name) VALUES (:name) RETURNING id;"
            )
            brand_id = db.execute(insert_brand, {"name": brand_name}).scalar()

    params = {
        "brand_id": brand_id,
        "retailer": product.get("retailer"),
        "name": product.get("name"),
        "category": product.get("category"),
        "material": product.get("material"),
        "product_url": product.get("product_url"),
    }

    query = text("""
        INSERT INTO products
        (brand_id, retailer, name, category, material, product_url)
        VALUES
        (:brand_id, :retailer, :name, :category, :material, :product_url)
        RETURNING id;
    """)
    result = db.execute(query, params)
    db.commit()
    
    new_id = result.scalar()
    return {
        "message": "Product created successfully",
        "id": new_id
    }


@router.put("/{product_id}")
def update_product(
    product_id: int,
    name: Optional[str] = None,
    material: Optional[str] = None,
    category: Optional[str] = None,
    retailer: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Update an existing product's details.
    CRUD: Update operation.
    Only updates fields that are provided (partial update).
    """
    # Check if product exists
    check = db.execute(
        text("SELECT id FROM products WHERE id = :id"),
        {"id": product_id}
    ).fetchone()
    
    if not check:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Build update query dynamically based on provided fields
    updates = []
    params = {"id": product_id}
    
    if name is not None:
        updates.append("name = :name")
        params["name"] = name
    if material is not None:
        updates.append("material = :material")
        params["material"] = material
    if category is not None:
        updates.append("category = :category")
        params["category"] = category
    if retailer is not None:
        updates.append("retailer = :retailer")
        params["retailer"] = retailer
    
    if not updates:
        raise HTTPException(
            status_code=400, 
            detail="No fields provided to update"
        )
    
    # Execute update
    query = f"UPDATE products SET {', '.join(updates)} WHERE id = :id"
    db.execute(text(query), params)
    db.commit()
    
    return {
        "message": "Product updated successfully",
        "product_id": product_id,
        "updated_fields": list(params.keys())[1:]  # exclude 'id'
    }


@router.delete("/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db)):
    """
    Delete a product from the database.
    CRUD: Delete operation.
    Also deletes associated price_history records.
    """
    # Check if product exists
    check = db.execute(
        text("SELECT id FROM products WHERE id = :id"),
        {"id": product_id}
    ).fetchone()
    
    if not check:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Delete associated price history first 
    db.execute(
        text("DELETE FROM price_history WHERE product_id = :id"),
        {"id": product_id}
    )
    
    # Delete the product
    db.execute(
        text("DELETE FROM products WHERE id = :id"),
        {"id": product_id}
    )
    
    db.commit()
    
    return {
        "message": "Product deleted successfully",
        "product_id": product_id
    }
