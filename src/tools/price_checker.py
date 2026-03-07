"""Price Checker Tool - Detects price anomalies by comparing against market averages"""

import logging
from typing import Optional, List, Dict
from decimal import Decimal
import boto3
from boto3.dynamodb.conditions import Key, Attr
from src.shared.models import PriceAnalysisResult
from src.shared.config import (
    AWS_REGION,
    PRODUCT_DATABASE_TABLE,
    PRICE_ANOMALY_THRESHOLD
)

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)


class PriceChecker:
    """Analyzer for price anomalies using historical market data"""
    
    def __init__(self):
        """Initialize the price checker with DynamoDB connection"""
        try:
            self.product_table = dynamodb.Table(PRODUCT_DATABASE_TABLE)
        except Exception as e:
            logger.error(f"Failed to initialize DynamoDB table: {str(e)}")
            self.product_table = None
    
    def query_historical_prices(
        self,
        category: Optional[str],
        brand: Optional[str],
        limit: int = 100
    ) -> List[Dict]:
        """
        Query DynamoDB for historical prices of similar products
        
        Args:
            category: Product category for filtering
            brand: Brand name for filtering
            limit: Maximum number of records to retrieve
            
        Returns:
            List of product records with prices
        """
        if not self.product_table:
            logger.warning("Product table not initialized, returning empty results")
            return []
        
        try:
            # Build filter expression
            filter_expressions = []
            
            if category:
                filter_expressions.append(Attr('category').eq(category))
            
            if brand:
                filter_expressions.append(Attr('brand').eq(brand))
            
            # Combine filters
            if filter_expressions:
                filter_expr = filter_expressions[0]
                for expr in filter_expressions[1:]:
                    filter_expr = filter_expr & expr
                
                # Scan with filter (in production, use GSI for better performance)
                response = self.product_table.scan(
                    FilterExpression=filter_expr,
                    Limit=limit
                )
            else:
                # No filters, just scan
                response = self.product_table.scan(Limit=limit)
            
            items = response.get('Items', [])
            logger.info(f"Found {len(items)} historical products for category={category}, brand={brand}")
            
            return items
        
        except Exception as e:
            logger.error(f"Failed to query historical prices: {str(e)}")
            return []
    
    def calculate_market_average(self, historical_prices: List[Dict]) -> tuple[float, int]:
        """
        Calculate market average price from historical data
        
        Args:
            historical_prices: List of product records with prices
            
        Returns:
            Tuple of (average_price, sample_size)
        """
        if not historical_prices:
            return 0.0, 0
        
        # Extract prices and convert Decimal to float
        prices = []
        for product in historical_prices:
            price = product.get('price')
            if price is not None:
                # Handle both Decimal and float types
                if isinstance(price, Decimal):
                    prices.append(float(price))
                else:
                    prices.append(float(price))
        
        if not prices:
            return 0.0, 0
        
        # Calculate average
        average = sum(prices) / len(prices)
        
        logger.info(f"Calculated market average: ₹{average:.2f} from {len(prices)} samples")
        
        return round(average, 2), len(prices)
    
    def compute_deviation(self, current_price: float, market_average: float) -> float:
        """
        Compute percentage deviation from market average
        
        Args:
            current_price: Current product price
            market_average: Market average price
            
        Returns:
            Deviation percentage (negative means below average)
        """
        if market_average == 0:
            return 0.0
        
        deviation = ((current_price - market_average) / market_average) * 100
        return round(deviation, 2)
    
    def calculate_anomaly_score(self, deviation_percent: float) -> float:
        """
        Calculate anomaly score based on deviation
        
        Args:
            deviation_percent: Percentage deviation from market average
            
        Returns:
            Anomaly score (0.0 to 1.0, higher = more anomalous)
        """
        # Negative deviation (below market) is more suspicious
        if deviation_percent >= 0:
            # Price at or above market - not anomalous
            return 0.0
        
        # Convert negative deviation to positive anomaly score
        abs_deviation = abs(deviation_percent)
        
        # Scale: 0-20% below = low anomaly (0.0-0.3)
        # 20-40% below = medium anomaly (0.3-0.7)
        # 40%+ below = high anomaly (0.7-1.0)
        if abs_deviation < 20:
            score = abs_deviation / 20 * 0.3
        elif abs_deviation < 40:
            score = 0.3 + ((abs_deviation - 20) / 20 * 0.4)
        else:
            score = 0.7 + min((abs_deviation - 40) / 60 * 0.3, 0.3)
        
        return round(min(score, 1.0), 2)
    
    def generate_explanation(
        self,
        current_price: float,
        market_average: float,
        deviation_percent: float,
        is_high_risk: bool,
        sample_size: int
    ) -> str:
        """
        Generate human-readable explanation of price analysis
        
        Args:
            current_price: Current product price
            market_average: Market average price
            deviation_percent: Percentage deviation
            is_high_risk: Whether price is flagged as high risk
            sample_size: Number of products used for average
            
        Returns:
            Explanation string
        """
        if market_average == 0:
            return "Insufficient market data to determine if price is anomalous"
        
        if deviation_percent >= 0:
            return f"Price is ₹{current_price:.2f}, which is {deviation_percent:.1f}% above market average of ₹{market_average:.2f}. This is within normal range."
        
        abs_deviation = abs(deviation_percent)
        
        if is_high_risk:
            return (
                f"MAJOR RED FLAG: Price is ₹{current_price:.2f}, which is {abs_deviation:.1f}% below "
                f"market average of ₹{market_average:.2f}. This significant discount is highly suspicious "
                f"and may indicate a counterfeit product. Based on {sample_size} similar products."
            )
        elif abs_deviation > 20:
            return (
                f"Price is ₹{current_price:.2f}, which is {abs_deviation:.1f}% below market average of "
                f"₹{market_average:.2f}. This discount is notable and warrants caution. "
                f"Based on {sample_size} similar products."
            )
        else:
            return (
                f"Price is ₹{current_price:.2f}, which is {abs_deviation:.1f}% below market average of "
                f"₹{market_average:.2f}. This is within normal range, possibly due to sales or promotions. "
                f"Based on {sample_size} similar products."
            )
    
    def check_price_anomaly(
        self,
        price: float,
        product_category: Optional[str],
        brand: Optional[str]
    ) -> PriceAnalysisResult:
        """
        Check if price is anomalous using market data
        
        Args:
            price: Listed price to check
            product_category: Category for comparison
            brand: Brand name for comparison
            
        Returns:
            PriceAnalysisResult with anomaly score, market average, explanation
        """
        logger.info(f"Checking price anomaly: price=₹{price}, category={product_category}, brand={brand}")
        
        # Validate price
        if price <= 0:
            return PriceAnalysisResult(
                anomaly_score=0.0,
                market_average=0.0,
                deviation_percent=0.0,
                explanation="Invalid price (must be positive)",
                is_high_risk=False,
                confidence=1.0,
                sample_size=0
            )
        
        # Query historical prices
        historical_prices = self.query_historical_prices(product_category, brand)
        
        # Calculate market average
        market_average, sample_size = self.calculate_market_average(historical_prices)
        
        # If no market data, return low confidence result
        if market_average == 0 or sample_size == 0:
            return PriceAnalysisResult(
                anomaly_score=0.0,
                market_average=0.0,
                deviation_percent=0.0,
                explanation="Insufficient market data to determine if price is anomalous",
                is_high_risk=False,
                confidence=0.0,
                sample_size=0
            )
        
        # Compute deviation
        deviation_percent = self.compute_deviation(price, market_average)
        
        # Calculate anomaly score
        anomaly_score = self.calculate_anomaly_score(deviation_percent)
        
        # Determine if high risk (>40% below market)
        is_high_risk = deviation_percent < 0 and abs(deviation_percent) > (PRICE_ANOMALY_THRESHOLD * 100)
        
        # Generate explanation
        explanation = self.generate_explanation(
            price, market_average, deviation_percent, is_high_risk, sample_size
        )
        
        # Calculate confidence based on sample size
        if sample_size >= 50:
            confidence = 1.0
        elif sample_size >= 20:
            confidence = 0.8
        elif sample_size >= 10:
            confidence = 0.6
        else:
            confidence = 0.4
        
        return PriceAnalysisResult(
            anomaly_score=anomaly_score,
            market_average=market_average,
            deviation_percent=deviation_percent,
            explanation=explanation,
            is_high_risk=is_high_risk,
            confidence=round(confidence, 2),
            sample_size=sample_size
        )


def lambda_handler(event, context):
    """
    AWS Lambda handler for price anomaly detection
    
    Expected event format:
    {
        "price": 45000.0,
        "category": "electronics",
        "brand": "Apple"
    }
    
    Returns:
    {
        "statusCode": 200,
        "body": {
            "anomaly_score": 0.85,
            "market_average": 95000.0,
            "deviation_percent": -52.6,
            "explanation": "MAJOR RED FLAG: Price is ₹45000.00, which is 52.6% below...",
            "is_high_risk": true,
            "confidence": 0.8,
            "sample_size": 25
        }
    }
    """
    try:
        # Extract parameters from event
        price = event.get('price')
        category = event.get('category')
        brand = event.get('brand')
        
        # Validate inputs
        if price is None:
            return {
                'statusCode': 400,
                'body': {
                    'error': 'Price is required'
                }
            }
        
        # Convert price to float if needed
        try:
            price = float(price)
        except (ValueError, TypeError):
            return {
                'statusCode': 400,
                'body': {
                    'error': 'Price must be a valid number'
                }
            }
        
        # Create price checker and analyze
        checker = PriceChecker()
        result = checker.check_price_anomaly(price, category, brand)
        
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
