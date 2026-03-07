"""Configuration for TrustChain"""

import os
from typing import Dict

# AWS Configuration
AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
AWS_ACCOUNT_ID = os.getenv("AWS_ACCOUNT_ID", "")

# DynamoDB Table Names
VERIFICATION_RESULTS_TABLE = os.getenv(
    "VERIFICATION_RESULTS_TABLE", "trustchain-verification-results"
)
SELLER_DATABASE_TABLE = os.getenv(
    "SELLER_DATABASE_TABLE", "trustchain-seller-database"
)
PRODUCT_DATABASE_TABLE = os.getenv(
    "PRODUCT_DATABASE_TABLE", "trustchain-product-database"
)
FRAUD_PATTERNS_TABLE = os.getenv("FRAUD_PATTERNS_TABLE", "trustchain-fraud-patterns")

# S3 Bucket Names
PRODUCT_IMAGES_BUCKET = os.getenv(
    "PRODUCT_IMAGES_BUCKET", f"trustchain-product-images-{AWS_ACCOUNT_ID}"
)
TRAINING_DATA_BUCKET = os.getenv(
    "TRAINING_DATA_BUCKET", f"trustchain-training-data-{AWS_ACCOUNT_ID}"
)

# Lambda Function Names
LAMBDA_FUNCTIONS: Dict[str, str] = {
    "url_parser": "trustchain-url-parser",
    "web_scraper": "trustchain-web-scraper",
    "image_analyzer": "trustchain-image-analyzer",
    "text_analyzer": "trustchain-text-analyzer",
    "price_checker": "trustchain-price-checker",
    "seller_analyzer": "trustchain-seller-analyzer",
    "cross_platform_search": "trustchain-cross-platform-search",
    "govt_data_verifier": "trustchain-govt-data-verifier",
    "score_aggregator": "trustchain-score-aggregator",
}

# Bedrock Configuration
BEDROCK_MODEL_ID = "anthropic.claude-3-sonnet-20240229-v1:0"
BEDROCK_MAX_TOKENS = 4096
BEDROCK_TEMPERATURE = 0.7

# Timeout Configuration (in seconds)
TOOL_TIMEOUT = 5
AGENT_TIMEOUT = 30

# Cache Configuration (in seconds)
PRODUCT_CACHE_TTL = 86400  # 24 hours
CERTIFICATION_CACHE_TTL = 604800  # 7 days

# Rate Limiting
SCRAPING_RATE_LIMIT = 10  # requests per minute per platform

# Scoring Weights
SCORING_WEIGHTS = {
    "image_analysis": 0.20,
    "text_analysis": 0.15,
    "price_analysis": 0.20,
    "cross_platform": 0.15,
    "govt_verification": 0.15,
    "seller_analysis": 0.15,
}

# Risk Thresholds
RISK_THRESHOLDS = {
    "high": 40,  # Score < 40 = high risk
    "medium": 70,  # Score 40-70 = medium risk
    # Score > 70 = low risk
}

# Anomaly Detection Thresholds
PRICE_ANOMALY_THRESHOLD = 0.40  # 40% below market average
SELLER_NEW_ACCOUNT_DAYS = 90
SELLER_SUSPICIOUS_REVIEW_THRESHOLD = 0.95  # 95% positive reviews
SELLER_SUSPICIOUS_REVIEW_COUNT = 50  # in last 30 days

# Supported Platforms
SUPPORTED_PLATFORMS = [
    "amazon.in",
    "flipkart.com",
    "meesho.com",
    "indiamart.com",
    "ondc",
]

# Regulated Product Categories (require certifications)
REGULATED_CATEGORIES = {
    "food": ["fssai"],
    "electronics": ["bis"],
    "cosmetics": ["trademark"],
    "pharmaceuticals": ["fssai", "trademark"],
}
