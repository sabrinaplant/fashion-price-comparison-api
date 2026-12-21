# Fashion Price & Preference Comparison System

A backend REST API that scrapes product data from fashion retailers (Lucy & Yak and Boohoo), stores it in a PostgreSQL database with price history, and lets you compare products by price, material and a simple sustainability indicator.

![Swagger UI showing the API endpoints](docs/swagger.png)
*The interactive API documentation (Swagger UI), with endpoints for products, comparison and scraping.*

## Why this project matters

Comparing clothes fairly is harder than it looks: prices change often, and the detail that matters most for sustainability, what a garment is actually made of, is buried on individual product pages. This API collects that data from a sustainability-focused brand (Lucy & Yak) and a fast-fashion retailer (Boohoo), tracks prices over time, and lets you compare products by price, material and a simple sustainability indicator, so cost and impact can be weighed up in one place.

## Features
- Web scraping–based data acquisition from multiple fashion retailers  
- PostgreSQL relational database with historical price tracking  
- Normalised schema separating brands, products, and price history  
- CRUD API endpoints for product management  
- Analytical comparison endpoint with filtering and ranking logic  
- High-level sustainability indicators based on material and brand data  
- Automated testing using pytest 

## Technology Stack
- Python 3
- FastAPI – REST API framework
- PostgreSQL – relational database
- SQLAlchemy / psycopg2 – database access
- BeautifulSoup – HTML parsing for web scraping
- pytest – automated testing

## Data Sources
- **Lucy & Yak**  
  Product data scraped from public collection and individual product pages.

- **Boohoo**  
  Product URLs discovered via a public XML sitemap, with individual product pages scraped for attributes such as price and material composition.

Data collection is intentionally limited in scale to ensure ethical scraping practices.


## Database Design
- brands – brand metadata and sustainability score  
- products – static product information (name, category, material, retailer, URL)  
- price_history – time-stamped price data for historical tracking  

Prices are stored separately from products to avoid duplication and enable long-term price analysis.


## API Endpoints
- GET /products
- GET /products/{id}  
- POST /products  
- PUT /products/{id}
- DELETE /products/{id} 
- GET /compare 
- POST /scrape  
- GET /health

All endpoints are documented and testable via Swagger UI.


## Running the project locally

You need Python 3 and a running PostgreSQL database.

**1. Install the dependencies**

```
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**2. Connect the database**

Create a `.env` file in the project folder with your own database details (this file is not included in the repository):

```
DATABASE_URL=postgresql://your_user:your_password@localhost:5432/your_database
```

The database needs three tables: `brands`, `products` and `price_history` (see *Database Design* above).

**3. Start the API**

```
uvicorn src.api.main:app --reload
```

Swagger UI is then available at http://127.0.0.1:8000/docs

**4. Run the tests**

```
pytest
```

The tests use a fake database, so they run without PostgreSQL.

This project was developed as a backend-focused prototype for my assessment. Sustainability scoring is indicative and rule-based.