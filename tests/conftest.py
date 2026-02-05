import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.api.database import get_db



# Fake SQLAlchemy-ish results

class FakeResult:
    def __init__(self, rows=None, scalar_value=None):
        self._rows = rows or []
        self._scalar_value = scalar_value

    def mappings(self):
        return self

    def all(self):
        return self._rows

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def scalar(self):
        return self._scalar_value


# Fake in-memory DB session

class FakeDB:
    """
    Minimal in-memory DB that supports the SQL patterns used in my products routes.

    It supports:
    - GET /products 
    - GET /products/id
    - POST /products (brand lookup/insert + product insert RETURNING id)
    - PUT /products/id (exists check + update)
    - DELETE /products/id (exists check + delete)
    - DELETE price_history rows by product_id 
    """
    def __init__(self):
        self.products = {}  # id - product dict
        self.brands = {}    # id - brand dict
        self.brand_by_name = {}  # name - brand_id
        self.price_history = []  # list of dicts

        self._next_product_id = 1
        self._next_brand_id = 1

    def execute(self, statement, params=None):
        params = params or {}
        sql = str(statement).lower().strip()

        #  brands: find existing by name
        if "select id from brands where name" in sql:
            name = (params.get("name") or "").strip().lower()
            brand_id = self.brand_by_name.get(name)
            if brand_id is None:
                return FakeResult(rows=[])
            return FakeResult(rows=[(brand_id,)])

        #  brands: insert new and RETURNING id
        if "insert into brands" in sql and "returning id" in sql:
            name = (params.get("name") or "").strip()
            key = name.lower()
            if key in self.brand_by_name:
                return FakeResult(scalar_value=self.brand_by_name[key])

            brand_id = self._next_brand_id
            self._next_brand_id += 1
            self.brands[brand_id] = {"id": brand_id, "name": name}
            self.brand_by_name[key] = brand_id
            return FakeResult(scalar_value=brand_id)

        #  products: list with LEFT JOIN brands
        if "from products p" in sql and "left join brands b" in sql and "order by p.id" in sql:
            rows = []
            for pid in sorted(self.products.keys()):
                p = self.products[pid]
                bname = None
                bid = p.get("brand_id")
                if bid and bid in self.brands:
                    bname = self.brands[bid]["name"]

                rows.append({
                    "id": pid,
                    "retailer": p.get("retailer"),
                    "name": p.get("name"),
                    "category": p.get("category"),
                    "material": p.get("material"),
                    "product_url": p.get("product_url"),
                    "brand": bname,
                })
            return FakeResult(rows=rows)

        #  products: get one by id with LEFT JOIN
        if "from products p" in sql and "where p.id = :id" in sql:
            pid = params.get("id")
            if pid not in self.products:
                return FakeResult(rows=[])

            p = self.products[pid]
            bname = None
            bid = p.get("brand_id")
            if bid and bid in self.brands:
                bname = self.brands[bid]["name"]

            # Build an object that has mapping like SQLAlchemy Row
            row_obj = type("Row", (), {"_mapping": {
                "id": pid,
                "retailer": p.get("retailer"),
                "name": p.get("name"),
                "category": p.get("category"),
                "material": p.get("material"),
                "product_url": p.get("product_url"),
                "brand": bname,
            }})()
            return FakeResult(rows=[row_obj])

        #  products: exists check used by PUT/DELETE
        if "select id from products where id = :id" in sql:
            pid = params.get("id")
            if pid in self.products:
                return FakeResult(rows=[(pid,)])
            return FakeResult(rows=[])

        #  products: insert and RETURNING id (POST /products)
        if "insert into products" in sql and "returning id" in sql:
            pid = self._next_product_id
            self._next_product_id += 1

            self.products[pid] = {
                "id": pid,
                "brand_id": params.get("brand_id"),
                "retailer": params.get("retailer"),
                "name": params.get("name"),
                "category": params.get("category"),
                "material": params.get("material"),
                "product_url": params.get("product_url"),
            }
            return FakeResult(scalar_value=pid)

        #  products: update PUT
        if sql.startswith("update products set"):
            pid = params.get("id")
            if pid not in self.products:
                return FakeResult()

            # update only keys that exist in our stored dict
            for k, v in params.items():
                if k == "id":
                    continue
                if k in self.products[pid]:
                    self.products[pid][k] = v
            return FakeResult()

        #  price_history: delete by product_id 
        if "delete from price_history where product_id = :id" in sql:
            pid = params.get("id")
            self.price_history = [r for r in self.price_history if r.get("product_id") != pid]
            return FakeResult()

        #  products: delete by id
        if "delete from products where id = :id" in sql:
            pid = params.get("id")
            if pid in self.products:
                del self.products[pid]
            return FakeResult()

        # Default: empty result
        return FakeResult()

    def commit(self):
        return

    def close(self):
        return



@pytest.fixture
def db():
    return FakeDB()


@pytest.fixture
def client(db):
    # Override dependency so API uses FakeDB instead of real Postgres
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
