from fastapi import FastAPI
from src.api.routes import products, compare, scrape

# Main FastAPI application entry point
# Registers API routes and provides basic service metadata
app = FastAPI(
    title="Fashion Price Comparison API",
    description="API for comparing fashion products by price and preferences",
    version="1.0.0"
)

# Register product CRUD routes
app.include_router(products.router, prefix="/products", tags=["Products"])

# Register analytical comparison endpoint
app.include_router(compare.router, prefix="/compare", tags=["Comparison"])

# Register scraping endpoint
app.include_router(scrape.router, prefix="/scrape", tags=["Scrape"])

@app.get("/")
def root():
    # Basic root endpoint to confirm API is running
    return {"status": "API running", "docs": "/docs"}

@app.get("/health")
def health():
    # Simple health check endpoint used during testing
    return {"database": "connected"}
