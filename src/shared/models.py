"""Data models for TrustChain verification system"""

from dataclasses import dataclass
from typing import Optional, List, Dict
from enum import Enum


class Platform(str, Enum):
    """Supported e-commerce platforms"""
    AMAZON_INDIA = "amazon_india"
    FLIPKART = "flipkart"
    MEESHO = "meesho"
    INDIAMART = "indiamart"
    ONDC = "ondc"
    UNKNOWN = "unknown"


@dataclass
class URLParseResult:
    """Result of URL parsing operation"""
    platform: Platform
    product_id: Optional[str] = None
    seller_id: Optional[str] = None
    category: Optional[str] = None
    raw_url: str = ""
    is_valid: bool = True
    error_message: Optional[str] = None

    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            "platform": self.platform.value,
            "product_id": self.product_id,
            "seller_id": self.seller_id,
            "category": self.category,
            "raw_url": self.raw_url,
            "is_valid": self.is_valid,
            "error_message": self.error_message
        }


@dataclass
class ProductData:
    """Structured product data from scraping"""
    platform: str
    product_id: str
    title: str
    description: str
    price: float
    currency: str = "INR"
    images: List[str] = None
    category: Optional[str] = None
    brand: Optional[str] = None
    seller_id: Optional[str] = None
    seller_name: Optional[str] = None
    rating: Optional[float] = None
    review_count: Optional[int] = None
    certifications: List[str] = None

    def __post_init__(self):
        if self.images is None:
            self.images = []
        if self.certifications is None:
            self.certifications = []


@dataclass
class ImageAnalysisResult:
    """Result of image analysis operation"""
    quality_score: float  # 0.0 to 1.0
    logos_detected: List[str]
    anomalies: List[str]
    confidence: float  # 0.0 to 1.0
    text_in_images: List[str] = None
    image_count: int = 0
    low_quality_count: int = 0
    watermark_detected: bool = False
    stock_photo_indicators: bool = False
    
    def __post_init__(self):
        if self.text_in_images is None:
            self.text_in_images = []
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            "quality_score": self.quality_score,
            "logos_detected": self.logos_detected,
            "anomalies": self.anomalies,
            "confidence": self.confidence,
            "text_in_images": self.text_in_images,
            "image_count": self.image_count,
            "low_quality_count": self.low_quality_count,
            "watermark_detected": self.watermark_detected,
            "stock_photo_indicators": self.stock_photo_indicators
        }


@dataclass
class TextAnalysisResult:
    """Result of text analysis operation"""
    sentiment: str  # positive, negative, neutral, mixed
    sentiment_scores: Dict[str, float]  # Detailed sentiment scores
    entities: List[str]  # Detected entities (brands, certifications, etc.)
    fraud_probability: float  # 0.0 to 1.0
    fraud_indicators: List[str]  # Specific fraud patterns detected
    confidence: float  # 0.0 to 1.0
    missing_information: List[str] = None  # Missing critical info (warranty, return policy)
    
    def __post_init__(self):
        if self.missing_information is None:
            self.missing_information = []
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            "sentiment": self.sentiment,
            "sentiment_scores": self.sentiment_scores,
            "entities": self.entities,
            "fraud_probability": self.fraud_probability,
            "fraud_indicators": self.fraud_indicators,
            "confidence": self.confidence,
            "missing_information": self.missing_information
        }


@dataclass
class PriceAnalysisResult:
    """Result of price anomaly detection operation"""
    anomaly_score: float  # 0.0 to 1.0 (higher = more anomalous)
    market_average: float  # Average market price for category/brand
    deviation_percent: float  # Percentage deviation from market average
    explanation: str  # Human-readable explanation
    is_high_risk: bool  # True if price is >40% below market
    confidence: float  # 0.0 to 1.0
    sample_size: int = 0  # Number of products used for market average
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            "anomaly_score": self.anomaly_score,
            "market_average": self.market_average,
            "deviation_percent": self.deviation_percent,
            "explanation": self.explanation,
            "is_high_risk": self.is_high_risk,
            "confidence": self.confidence,
            "sample_size": self.sample_size
        }


@dataclass
class SellerAnalysisResult:
    """Result of seller reputation analysis operation"""
    reputation_score: float  # 0.0 to 1.0 (higher = more trustworthy)
    account_age_days: int  # Age of seller account in days
    red_flags: List[str]  # Specific red flags detected
    known_fraudster: bool  # True if seller is in fraud database
    confidence: float  # 0.0 to 1.0
    review_pattern_suspicious: bool = False  # True if review pattern is suspicious
    product_portfolio_diverse: bool = False  # True if seller has diverse unrelated products
    positive_review_percentage: Optional[float] = None  # Percentage of positive reviews
    recent_review_count: Optional[int] = None  # Number of reviews in last 30 days
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            "reputation_score": self.reputation_score,
            "account_age_days": self.account_age_days,
            "red_flags": self.red_flags,
            "known_fraudster": self.known_fraudster,
            "confidence": self.confidence,
            "review_pattern_suspicious": self.review_pattern_suspicious,
            "product_portfolio_diverse": self.product_portfolio_diverse,
            "positive_review_percentage": self.positive_review_percentage,
            "recent_review_count": self.recent_review_count
        }
