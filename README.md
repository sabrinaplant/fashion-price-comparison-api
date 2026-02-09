
# Fashion Price & Preference Comparison System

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


## In order to run the project locally

python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn src.api.main:app --reload

Swagger UI available at:
http://127.0.0.1:8000/docs

GitHub link:
https://github.com/sabrinaplant/fashion-price-comparison-api.git

This project was developed as a backend-focused prototype for my assessment. Sustainability scoring is indicative and rule-based.