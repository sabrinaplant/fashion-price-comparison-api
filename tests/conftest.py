import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.api.database import get_db


class _FakeResult:
    """Mimics SQLAlchemy result object enough for my endpoints."""
    def __init__(self, rows=None, one=None, scalar_value=None):
        self._rows = rows or []
        self._one = one
        self._scalar_value = scalar_value

    def mappings(self):
        return self

    def all(self):
        return self._rows

    def fetchone(self):
        return self._one

    def scalar(self):
        return self._scalar_value


class FakeSession:
    """Minimal fake Session to satisfy db.execute() and db.commit()."""
    def execute(self, query, params=None):
        # Default: return empty list (e.g. GET /products)
        return _FakeResult(rows=[])

    def commit(self):
        return None

    def close(self):
        return None


@pytest.fixture
def client():
    # Overriding the database dependency to avoid real DB access during tests, to prove my endpoints + error handling work 
    def override_get_db():
        db = FakeSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
