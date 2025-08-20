# backend/app/main.py
from typing import List, Dict, Any
import time
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Relative imports from the scraper module within the same 'app' package
from .scraper import fetch_sports_data, fetch_location_news, SPORTS_SOURCES, LOCAL_NEWS_SOURCES

# --- Logging Configuration ---
# Configure logging to provide timestamps and severity levels for better monitoring
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# --- FastAPI App Initialization ---
app = FastAPI(
    title="News + Sports Aggregator API",
    description="An API for fetching aggregated news from various RSS feeds, categorized by sports and location.",
    version="1.1.0",
)

# --- CORS Middleware ---
# Configure Cross-Origin Resource Sharing to allow requests from your frontend development server.
# For production, you should restrict this to your actual frontend domain.
origins = [
    "http://localhost:3000",  # Default Create React App
    "http://localhost:5173",  # Default Vite React App
    "http://localhost",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET"], # Only allow GET requests
    allow_headers=["*"],
)

# --- In-Memory Cache ---
# A simple dictionary to cache results and reduce redundant fetches.
CACHE: Dict[str, tuple] = {}
CACHE_DURATION_SECONDS = 900  # Cache data for 15 minutes

# --- Dynamic Validation Lists ---
# Generate valid categories from the scraper's dictionaries to avoid code duplication.
VALID_SPORTS_CATEGORIES = list(SPORTS_SOURCES.keys())
VALID_LOCATIONS = list(LOCAL_NEWS_SOURCES.keys())


# --- Pydantic Models for Data Validation & OpenAPI Docs ---
class Article(BaseModel):
    title: str
    link: str
    published: str | None = None
    summary: str
    image: str | None = None

class NewsResponse(BaseModel):
    location: str
    local_news: List[Article]
    global_news: List[Article]


# --- API Endpoints ---

@app.get("/api/sports/{category}", response_model=List[Article], tags=["Sports"])
async def get_sports_news(category: str):
    """
    Fetches sports news for a specific category.
    Results are cached to improve performance.
    """
    category_clean = category.lower().strip()
    if category_clean not in VALID_SPORTS_CATEGORIES:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid category. Please choose from: {', '.join(VALID_SPORTS_CATEGORIES)}"
        )

    cache_key = f"sports:{category_clean}"
    now = time.time()
    
    # Check cache first
    cached_data = CACHE.get(cache_key)
    if cached_data and (now - cached_data[0] < CACHE_DURATION_SECONDS):
        logger.info("Returning cached sports data for '%s'", category_clean)
        return cached_data[1]

    # Fetch fresh data if not in cache or expired
    logger.info("Fetching fresh sports data for '%s'", category_clean)
    fresh_data = fetch_sports_data(category_clean)
    if not fresh_data:
        raise HTTPException(status_code=404, detail=f"No sports news found for '{category_clean}'.")
    
    # Store fresh data in cache
    CACHE[cache_key] = (now, fresh_data)
    return fresh_data


@app.get("/api/news/{location}", response_model=NewsResponse, tags=["News"])
async def get_location_news(location: str):
    """
    Fetches local and global news for a specific location.
    Results are cached to improve performance.
    """
    location_clean = location.strip().lower()
    cache_key = f"news:{location_clean}"
    now = time.time()

    # Check cache first
    cached_data = CACHE.get(cache_key)
    if cached_data and (now - cached_data[0] < CACHE_DURATION_SECONDS):
        logger.info("Returning cached news for '%s'", location_clean)
        return cached_data[1]

    # Fetch fresh data
    logger.info("Fetching fresh news for location '%s'", location_clean)
    fresh_data = fetch_location_news(location_clean)
    if not fresh_data.get("local_news") and not fresh_data.get("global_news"):
        raise HTTPException(status_code=404, detail=f"No news could be found for '{location_clean}'.")
    
    # Store fresh data in cache
    CACHE[cache_key] = (now, fresh_data)
    return fresh_data


@app.get("/", tags=["Meta"])
def root():
    """
    Root endpoint providing basic API information and available categories.
    """
    return {
        "message": "Welcome to the News + Sports Aggregator API 🚀",
        "endpoints": {
            "sports": f"/api/sports/{{category}} (Available: {', '.join(VALID_SPORTS_CATEGORIES)})",
            "news": f"/api/news/{{location}} (Available: {', '.join(VALID_LOCATIONS)})",
            "api_docs": "/docs"
        }
    }
