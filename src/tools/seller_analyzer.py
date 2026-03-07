"""Seller Analyzer Tool - Analyzes seller reputation and behavior patterns"""

import logging
from typing import Optional, List, Dict
from datetime import datetime, timedelta
import boto3
from boto3.dynamodb.conditions import Key, Attr
from src.shared.models import SellerAnalysisResult
from src.shared.config import (
    AWS_REGION,
    SELLER_DATABASE_TABLE,
    FRAUD_PATTERNS_TABLE,
    SELLER_NEW_ACCOUNT_DAYS,
    SELLER_SUSPICIOUS_REVIEW_THRESHOLD,
    SELLER_SUSPICIOUS_REVIEW_COUNT
)

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)


class SellerAnalyzer:
    """Analyzer for seller reputation and behavior patterns"""
    
    def __init__(self):
        """Initialize the seller analyzer with DynamoDB connections"""
        try:
            self.seller_table = dynamodb.Table(SELLER_DATABASE_TABLE)
            self.fraud_table = dynamodb.Table(FRAUD_PATTERNS_TABLE)
        except Exception as e:
            logger.error(f"Failed to initialize DynamoDB tables: {str(e)}")
            self.seller_table = None
            self.fraud_table = None
    
    def check_fraud_database(self, seller_id: str, platform: str) -> bool:
        """
        Check if seller is in the known fraudulent sellers database
        
        Args:
            seller_id: Platform-specific seller identifier
            platform: Platform name
            
        Returns:
            True if seller is known fraudster, False otherwise
        """
        if not self.fraud_table:
            logger.warning("Fraud table not initialized, skipping fraud check")
            return False
        
        try:
            # Query fraud database with composite key
            response = self.fraud_table.get_item(
                Key={
                    'seller_id': seller_id,
                    'platform': platform
                }
            )
            
            item = response.get('Item')
            if item:
                logger.warning(f"FRAUD ALERT: Seller {seller_id} on {platform} found in fraud database")
                return True
            
            return False
        
        except Exception as e:
            logger.error(f"Failed to check fraud database: {str(e)}")
            return False
    
    def analyze_account_age(self, account_age_days: int) -> tuple[bool, Optional[str]]:
        """
        Analyze seller account age for risk
        
        Args:
            account_age_days: Age of seller account in days
            
        Returns:
            Tuple of (is_risky, red_flag_message)
        """
        if account_age_days < SELLER_NEW_ACCOUNT_DAYS:
            return True, f"New seller account (only {account_age_days} days old, threshold: {SELLER_NEW_ACCOUNT_DAYS} days)"
        
        return False, None
    
    def analyze_review_patterns(
        self,
        positive_review_percentage: Optional[float],
        recent_review_count: Optional[int]
    ) -> tuple[bool, Optional[str]]:
        """
        Analyze review patterns for suspicious behavior
        
        Args:
            positive_review_percentage: Percentage of positive reviews (0.0 to 1.0)
            recent_review_count: Number of reviews in last 30 days
            
        Returns:
            Tuple of (is_suspicious, red_flag_message)
        """
        # Check if we have review data
        if positive_review_percentage is None or recent_review_count is None:
            return False, None
        
        # Flag if >95% positive with >50 reviews in 30 days
        if (positive_review_percentage > SELLER_SUSPICIOUS_REVIEW_THRESHOLD and 
            recent_review_count > SELLER_SUSPICIOUS_REVIEW_COUNT):
            return True, (
                f"Suspicious review pattern: {positive_review_percentage*100:.1f}% positive reviews "
                f"with {recent_review_count} reviews in last 30 days (possible fake review campaign)"
            )
        
        return False, None
    
    def analyze_product_portfolio(self, product_categories: Optional[List[str]]) -> tuple[bool, Optional[str]]:
        """
        Analyze product portfolio for diversity (counterfeiters often sell diverse unrelated products)
        
        Args:
            product_categories: List of product categories sold by seller
            
        Returns:
            Tuple of (is_diverse, red_flag_message)
        """
        if not product_categories or len(product_categories) < 3:
            return False, None
        
        # Check for highly diverse categories (potential red flag)
        # Common diverse category combinations that are suspicious:
        suspicious_combinations = [
            {'electronics', 'food', 'cosmetics'},
            {'electronics', 'clothing', 'food'},
            {'pharmaceuticals', 'electronics', 'toys'}
        ]
        
        category_set = set(cat.lower() for cat in product_categories)
        
        for suspicious_combo in suspicious_combinations:
            if suspicious_combo.issubset(category_set):
                return True, (
                    f"Diverse unrelated product portfolio ({len(product_categories)} categories) "
                    "which is common among counterfeit sellers"
                )
        
        # If more than 8 different categories, also flag
        if len(product_categories) > 8:
            return True, (
                f"Very diverse product portfolio ({len(product_categories)} categories) "
                "which is unusual for legitimate sellers"
            )
        
        return False, None
    
    def calculate_reputation_score(
        self,
        account_age_days: int,
        positive_review_percentage: Optional[float],
        recent_review_count: Optional[int],
        known_fraudster: bool,
        red_flags: List[str]
    ) -> float:
        """
        Calculate overall reputation score (0.0 to 1.0)
        
        Args:
            account_age_days: Age of seller account
            positive_review_percentage: Percentage of positive reviews
            recent_review_count: Number of recent reviews
            known_fraudster: Whether seller is in fraud database
            red_flags: List of detected red flags
            
        Returns:
            Reputation score (0.0 = fraudulent, 1.0 = trustworthy)
        """
        # Start with base score
        score = 0.5
        
        # Known fraudster = immediate 0 score
        if known_fraudster:
            return 0.0
        
        # Account age factor (0.0 to 0.3)
        if account_age_days >= 365:
            age_score = 0.3
        elif account_age_days >= 180:
            age_score = 0.2
        elif account_age_days >= SELLER_NEW_ACCOUNT_DAYS:
            age_score = 0.1
        else:
            age_score = 0.0
        
        score += age_score
        
        # Review pattern factor (0.0 to 0.2)
        if positive_review_percentage is not None:
            # Ideal is 80-95% positive
            if 0.80 <= positive_review_percentage <= 0.95:
                review_score = 0.2
            elif 0.70 <= positive_review_percentage < 0.80:
                review_score = 0.15
            elif positive_review_percentage > 0.95:
                # Too perfect is suspicious
                review_score = 0.05
            else:
                review_score = 0.1
            
            score += review_score
        
        # Deduct for red flags (each red flag reduces score)
        red_flag_penalty = len(red_flags) * 0.15
        score -= red_flag_penalty
        
        # Ensure score is in valid range
        return max(0.0, min(1.0, round(score, 2)))
    
    def analyze_seller(
        self,
        seller_id: str,
        platform: str,
        seller_data: Dict
    ) -> SellerAnalysisResult:
        """
        Analyze seller reputation and behavior
        
        Args:
            seller_id: Platform-specific seller identifier
            platform: Platform name
            seller_data: Seller information from product page including:
                - account_age_days: int
                - positive_review_percentage: float (optional)
                - recent_review_count: int (optional)
                - product_categories: List[str] (optional)
                - seller_name: str (optional)
            
        Returns:
            SellerAnalysisResult with reputation score, red flags, history
        """
        logger.info(f"Analyzing seller: seller_id={seller_id}, platform={platform}")
        
        # Extract seller data
        account_age_days = seller_data.get('account_age_days', 0)
        positive_review_percentage = seller_data.get('positive_review_percentage')
        recent_review_count = seller_data.get('recent_review_count')
        product_categories = seller_data.get('product_categories', [])
        
        # Initialize red flags list
        red_flags = []
        
        # Check fraud database
        known_fraudster = self.check_fraud_database(seller_id, platform)
        if known_fraudster:
            red_flags.append("Seller found in known fraudster database")
        
        # Analyze account age
        age_risky, age_flag = self.analyze_account_age(account_age_days)
        if age_risky and age_flag:
            red_flags.append(age_flag)
        
        # Analyze review patterns
        review_suspicious, review_flag = self.analyze_review_patterns(
            positive_review_percentage,
            recent_review_count
        )
        if review_suspicious and review_flag:
            red_flags.append(review_flag)
        
        # Analyze product portfolio
        portfolio_diverse, portfolio_flag = self.analyze_product_portfolio(product_categories)
        if portfolio_diverse and portfolio_flag:
            red_flags.append(portfolio_flag)
        
        # Calculate reputation score
        reputation_score = self.calculate_reputation_score(
            account_age_days,
            positive_review_percentage,
            recent_review_count,
            known_fraudster,
            red_flags
        )
        
        # Calculate confidence based on available data
        data_points = 1  # Always have account age
        if positive_review_percentage is not None:
            data_points += 1
        if recent_review_count is not None:
            data_points += 1
        if product_categories:
            data_points += 1
        
        confidence = min(data_points / 4.0, 1.0)
        
        logger.info(
            f"Seller analysis complete: reputation_score={reputation_score}, "
            f"red_flags={len(red_flags)}, confidence={confidence}"
        )
        
        return SellerAnalysisResult(
            reputation_score=reputation_score,
            account_age_days=account_age_days,
            red_flags=red_flags,
            known_fraudster=known_fraudster,
            confidence=round(confidence, 2),
            review_pattern_suspicious=review_suspicious,
            product_portfolio_diverse=portfolio_diverse,
            positive_review_percentage=positive_review_percentage,
            recent_review_count=recent_review_count
        )


def lambda_handler(event, context):
    """
    AWS Lambda handler for seller reputation analysis
    
    Expected event format:
    {
        "seller_id": "SELLER123",
        "platform": "amazon_india",
        "seller_data": {
            "account_age_days": 45,
            "positive_review_percentage": 0.98,
            "recent_review_count": 75,
            "product_categories": ["electronics", "food", "cosmetics"],
            "seller_name": "TechDeals2024"
        }
    }
    
    Returns:
    {
        "statusCode": 200,
        "body": {
            "reputation_score": 0.15,
            "account_age_days": 45,
            "red_flags": [
                "New seller account (only 45 days old, threshold: 90 days)",
                "Suspicious review pattern: 98.0% positive reviews with 75 reviews in last 30 days"
            ],
            "known_fraudster": false,
            "confidence": 0.75,
            "review_pattern_suspicious": true,
            "product_portfolio_diverse": true,
            "positive_review_percentage": 0.98,
            "recent_review_count": 75
        }
    }
    """
    try:
        # Extract parameters from event
        seller_id = event.get('seller_id')
        platform = event.get('platform')
        seller_data = event.get('seller_data', {})
        
        # Validate inputs
        if not seller_id:
            return {
                'statusCode': 400,
                'body': {
                    'error': 'seller_id is required'
                }
            }
        
        if not platform:
            return {
                'statusCode': 400,
                'body': {
                    'error': 'platform is required'
                }
            }
        
        # Create seller analyzer and analyze
        analyzer = SellerAnalyzer()
        result = analyzer.analyze_seller(seller_id, platform, seller_data)
        
        # Return response
        return {
            'statusCode': 200,
            'body': result.to_dict()
        }
    
    except Exception as e:
        logger.error(f"Lambda handler error: {str(e)}", exc_info=True)
        return {
            'statusCode': 500,
            'body': {
                'error': f"Internal error: {str(e)}"
            }
        }
