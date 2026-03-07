"""Unit tests for Price Checker Tool"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from decimal import Decimal
from src.tools.price_checker import PriceChecker, lambda_handler


class TestPriceChecker:
    """Test suite for PriceChecker class"""
    
    @patch('src.tools.price_checker.dynamodb')
    def test_query_historical_prices_with_category_and_brand(self, mock_dynamodb):
        """Test querying historical prices with category and brand filters"""
        # Mock DynamoDB table
        mock_table = MagicMock()
        mock_dynamodb.Table.return_value = mock_table
        
        # Mock scan response
        mock_table.scan.return_value = {
            'Items': [
                {'product_id': '1', 'price': Decimal('95000'), 'category': 'electronics', 'brand': 'Apple'},
                {'product_id': '2', 'price': Decimal('92000'), 'category': 'electronics', 'brand': 'Apple'},
                {'product_id': '3', 'price': Decimal('98000'), 'category': 'electronics', 'brand': 'Apple'},
            ]
        }
        
        checker = PriceChecker()
        results = checker.query_historical_prices('electronics', 'Apple')
        
        assert len(results) == 3
        assert all(item['category'] == 'electronics' for item in results)
        assert all(item['brand'] == 'Apple' for item in results)
    
    @patch('src.tools.price_checker.dynamodb')
    def test_query_historical_prices_no_filters(self, mock_dynamodb):
        """Test querying historical prices without filters"""
        # Mock DynamoDB table
        mock_table = MagicMock()
        mock_dynamodb.Table.return_value = mock_table
        
        # Mock scan response
        mock_table.scan.return_value = {
            'Items': [
                {'product_id': '1', 'price': Decimal('1000')},
                {'product_id': '2', 'price': Decimal('2000')},
            ]
        }
        
        checker = PriceChecker()
        results = checker.query_historical_prices(None, None)
        
        assert len(results) == 2
    
    @patch('src.tools.price_checker.dynamodb')
    def test_query_historical_prices_error_handling(self, mock_dynamodb):
        """Test error handling in historical price query"""
        # Mock DynamoDB table to raise exception
        mock_table = MagicMock()
        mock_dynamodb.Table.return_value = mock_table
        mock_table.scan.side_effect = Exception("DynamoDB error")
        
        checker = PriceChecker()
        results = checker.query_historical_prices('electronics', 'Apple')
        
        # Should return empty list on error
        assert results == []
    
    def test_calculate_market_average_with_data(self):
        """Test market average calculation with valid data"""
        checker = PriceChecker()
        
        historical_prices = [
            {'price': Decimal('95000')},
            {'price': Decimal('92000')},
            {'price': Decimal('98000')},
            {'price': Decimal('90000')},
        ]
        
        average, sample_size = checker.calculate_market_average(historical_prices)
        
        assert average == 93750.0  # (95000 + 92000 + 98000 + 90000) / 4
        assert sample_size == 4
    
    def test_calculate_market_average_with_float_prices(self):
        """Test market average calculation with float prices"""
        checker = PriceChecker()
        
        historical_prices = [
            {'price': 1000.0},
            {'price': 2000.0},
            {'price': 3000.0},
        ]
        
        average, sample_size = checker.calculate_market_average(historical_prices)
        
        assert average == 2000.0
        assert sample_size == 3
    
    def test_calculate_market_average_empty_data(self):
        """Test market average calculation with empty data"""
        checker = PriceChecker()
        
        average, sample_size = checker.calculate_market_average([])
        
        assert average == 0.0
        assert sample_size == 0
    
    def test_calculate_market_average_missing_prices(self):
        """Test market average calculation with missing prices"""
        checker = PriceChecker()
        
        historical_prices = [
            {'product_id': '1'},  # No price
            {'price': Decimal('1000')},
            {'product_id': '2'},  # No price
        ]
        
        average, sample_size = checker.calculate_market_average(historical_prices)
        
        assert average == 1000.0
        assert sample_size == 1
    
    def test_compute_deviation_below_market(self):
        """Test deviation computation for price below market"""
        checker = PriceChecker()
        
        deviation = checker.compute_deviation(45000, 95000)
        
        # (45000 - 95000) / 95000 * 100 = -52.63%
        assert deviation == -52.63
    
    def test_compute_deviation_above_market(self):
        """Test deviation computation for price above market"""
        checker = PriceChecker()
        
        deviation = checker.compute_deviation(105000, 95000)
        
        # (105000 - 95000) / 95000 * 100 = 10.53%
        assert deviation == 10.53
    
    def test_compute_deviation_at_market(self):
        """Test deviation computation for price at market average"""
        checker = PriceChecker()
        
        deviation = checker.compute_deviation(95000, 95000)
        
        assert deviation == 0.0
    
    def test_compute_deviation_zero_market(self):
        """Test deviation computation with zero market average"""
        checker = PriceChecker()
        
        deviation = checker.compute_deviation(1000, 0)
        
        assert deviation == 0.0
    
    def test_calculate_anomaly_score_no_anomaly(self):
        """Test anomaly score for price at or above market"""
        checker = PriceChecker()
        
        # Price at market
        score = checker.calculate_anomaly_score(0.0)
        assert score == 0.0
        
        # Price above market
        score = checker.calculate_anomaly_score(10.0)
        assert score == 0.0
    
    def test_calculate_anomaly_score_low_anomaly(self):
        """Test anomaly score for price 10% below market"""
        checker = PriceChecker()
        
        score = checker.calculate_anomaly_score(-10.0)
        
        # 10% below = low anomaly (0.0-0.3 range)
        assert 0.0 < score <= 0.3
    
    def test_calculate_anomaly_score_medium_anomaly(self):
        """Test anomaly score for price 30% below market"""
        checker = PriceChecker()
        
        score = checker.calculate_anomaly_score(-30.0)
        
        # 30% below = medium anomaly (0.3-0.7 range)
        assert 0.3 < score <= 0.7
    
    def test_calculate_anomaly_score_high_anomaly(self):
        """Test anomaly score for price 50% below market"""
        checker = PriceChecker()
        
        score = checker.calculate_anomaly_score(-50.0)
        
        # 50% below = high anomaly (0.7-1.0 range)
        assert 0.7 <= score <= 1.0
    
    def test_calculate_anomaly_score_extreme_anomaly(self):
        """Test anomaly score for price 90% below market"""
        checker = PriceChecker()
        
        score = checker.calculate_anomaly_score(-90.0)
        
        # Should be very high (close to 1.0)
        assert score >= 0.9
        assert score <= 1.0
    
    def test_generate_explanation_insufficient_data(self):
        """Test explanation generation with insufficient data"""
        checker = PriceChecker()
        
        explanation = checker.generate_explanation(1000, 0, 0, False, 0)
        
        assert "Insufficient market data" in explanation
    
    def test_generate_explanation_normal_price(self):
        """Test explanation generation for normal price"""
        checker = PriceChecker()
        
        explanation = checker.generate_explanation(92000, 95000, -3.16, False, 25)
        
        assert "₹92000.00" in explanation
        assert "₹95000.00" in explanation
        assert "3.2%" in explanation
        assert "within normal range" in explanation
    
    def test_generate_explanation_high_risk(self):
        """Test explanation generation for high-risk price"""
        checker = PriceChecker()
        
        explanation = checker.generate_explanation(45000, 95000, -52.63, True, 25)
        
        assert "MAJOR RED FLAG" in explanation
        assert "₹45000.00" in explanation
        assert "₹95000.00" in explanation
        assert "52.6%" in explanation
        assert "counterfeit" in explanation.lower()
    
    def test_generate_explanation_notable_discount(self):
        """Test explanation generation for notable discount (20-40% below)"""
        checker = PriceChecker()
        
        explanation = checker.generate_explanation(70000, 95000, -26.32, False, 25)
        
        assert "₹70000.00" in explanation
        assert "₹95000.00" in explanation
        assert "26.3%" in explanation
        assert "notable" in explanation.lower()
        assert "warrants caution" in explanation.lower()
    
    def test_generate_explanation_above_market(self):
        """Test explanation generation for price above market"""
        checker = PriceChecker()
        
        explanation = checker.generate_explanation(105000, 95000, 10.53, False, 25)
        
        assert "₹105000.00" in explanation
        assert "₹95000.00" in explanation
        assert "10.5%" in explanation
        assert "above market average" in explanation
    
    @patch('src.tools.price_checker.dynamodb')
    def test_check_price_anomaly_normal_price(self, mock_dynamodb):
        """Test price anomaly check with normal price"""
        # Mock DynamoDB table
        mock_table = MagicMock()
        mock_dynamodb.Table.return_value = mock_table
        
        # Mock scan response with historical prices
        mock_table.scan.return_value = {
            'Items': [
                {'price': Decimal('95000')},
                {'price': Decimal('92000')},
                {'price': Decimal('98000')},
            ]
        }
        
        checker = PriceChecker()
        result = checker.check_price_anomaly(92000, 'electronics', 'Apple')
        
        # Normal price should have low anomaly score
        assert result.anomaly_score < 0.3
        assert not result.is_high_risk
        assert result.market_average > 0
        assert result.confidence > 0
        assert result.sample_size == 3
    
    @patch('src.tools.price_checker.dynamodb')
    def test_check_price_anomaly_high_risk_price(self, mock_dynamodb):
        """Test price anomaly check with high-risk price (>40% below market)"""
        # Mock DynamoDB table
        mock_table = MagicMock()
        mock_dynamodb.Table.return_value = mock_table
        
        # Mock scan response
        mock_table.scan.return_value = {
            'Items': [
                {'price': Decimal('95000')},
                {'price': Decimal('92000')},
                {'price': Decimal('98000')},
            ]
        }
        
        checker = PriceChecker()
        result = checker.check_price_anomaly(45000, 'electronics', 'Apple')
        
        # High-risk price should be flagged
        assert result.is_high_risk
        assert result.anomaly_score > 0.7
        assert "MAJOR RED FLAG" in result.explanation
        assert result.deviation_percent < -40
    
    @patch('src.tools.price_checker.dynamodb')
    def test_check_price_anomaly_no_historical_data(self, mock_dynamodb):
        """Test price anomaly check with no historical data"""
        # Mock DynamoDB table
        mock_table = MagicMock()
        mock_dynamodb.Table.return_value = mock_table
        
        # Mock empty scan response
        mock_table.scan.return_value = {'Items': []}
        
        checker = PriceChecker()
        result = checker.check_price_anomaly(45000, 'electronics', 'Apple')
        
        # Should return low confidence result
        assert result.confidence == 0.0
        assert result.market_average == 0.0
        assert result.sample_size == 0
        assert "Insufficient market data" in result.explanation
    
    @patch('src.tools.price_checker.dynamodb')
    def test_check_price_anomaly_invalid_price(self, mock_dynamodb):
        """Test price anomaly check with invalid price"""
        checker = PriceChecker()
        
        # Test with zero price
        result = checker.check_price_anomaly(0, 'electronics', 'Apple')
        assert "Invalid price" in result.explanation
        
        # Test with negative price
        result = checker.check_price_anomaly(-1000, 'electronics', 'Apple')
        assert "Invalid price" in result.explanation
    
    @patch('src.tools.price_checker.dynamodb')
    def test_check_price_anomaly_confidence_levels(self, mock_dynamodb):
        """Test confidence levels based on sample size"""
        # Mock DynamoDB table
        mock_table = MagicMock()
        mock_dynamodb.Table.return_value = mock_table
        
        checker = PriceChecker()
        
        # Test with large sample (>=50)
        mock_table.scan.return_value = {
            'Items': [{'price': Decimal('1000')}] * 50
        }
        result = checker.check_price_anomaly(1000, 'electronics', 'Apple')
        assert result.confidence == 1.0
        
        # Test with medium sample (20-49)
        mock_table.scan.return_value = {
            'Items': [{'price': Decimal('1000')}] * 25
        }
        result = checker.check_price_anomaly(1000, 'electronics', 'Apple')
        assert result.confidence == 0.8
        
        # Test with small sample (10-19)
        mock_table.scan.return_value = {
            'Items': [{'price': Decimal('1000')}] * 15
        }
        result = checker.check_price_anomaly(1000, 'electronics', 'Apple')
        assert result.confidence == 0.6
        
        # Test with very small sample (<10)
        mock_table.scan.return_value = {
            'Items': [{'price': Decimal('1000')}] * 5
        }
        result = checker.check_price_anomaly(1000, 'electronics', 'Apple')
        assert result.confidence == 0.4


class TestLambdaHandler:
    """Test suite for Lambda handler"""
    
    @patch('src.tools.price_checker.PriceChecker')
    def test_lambda_handler_success(self, mock_checker_class):
        """Test Lambda handler with valid input"""
        # Mock PriceChecker
        mock_checker = MagicMock()
        mock_checker_class.return_value = mock_checker
        
        from src.shared.models import PriceAnalysisResult
        mock_result = PriceAnalysisResult(
            anomaly_score=0.15,
            market_average=95000.0,
            deviation_percent=-3.16,
            explanation="Price is within normal range",
            is_high_risk=False,
            confidence=0.8,
            sample_size=25
        )
        mock_checker.check_price_anomaly.return_value = mock_result
        
        # Create event
        event = {
            'price': 92000.0,
            'category': 'electronics',
            'brand': 'Apple'
        }
        
        # Call handler
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        assert response['body']['anomaly_score'] == 0.15
        assert response['body']['market_average'] == 95000.0
        assert not response['body']['is_high_risk']
    
    def test_lambda_handler_missing_price(self):
        """Test Lambda handler with missing price"""
        event = {
            'category': 'electronics',
            'brand': 'Apple'
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 400
        assert 'error' in response['body']
        assert 'required' in response['body']['error'].lower()
    
    def test_lambda_handler_invalid_price_type(self):
        """Test Lambda handler with invalid price type"""
        event = {
            'price': 'invalid',
            'category': 'electronics',
            'brand': 'Apple'
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 400
        assert 'error' in response['body']
        assert 'valid number' in response['body']['error'].lower()
    
    @patch('src.tools.price_checker.PriceChecker')
    def test_lambda_handler_price_conversion(self, mock_checker_class):
        """Test Lambda handler converts price to float"""
        # Mock PriceChecker
        mock_checker = MagicMock()
        mock_checker_class.return_value = mock_checker
        
        from src.shared.models import PriceAnalysisResult
        mock_result = PriceAnalysisResult(
            anomaly_score=0.0,
            market_average=1000.0,
            deviation_percent=0.0,
            explanation="Test",
            is_high_risk=False,
            confidence=1.0,
            sample_size=10
        )
        mock_checker.check_price_anomaly.return_value = mock_result
        
        # Create event with string price
        event = {
            'price': '1000',
            'category': 'electronics',
            'brand': 'Apple'
        }
        
        # Call handler
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        # Verify price was converted to float
        mock_checker.check_price_anomaly.assert_called_once_with(1000.0, 'electronics', 'Apple')
    
    @patch('src.tools.price_checker.PriceChecker')
    def test_lambda_handler_optional_parameters(self, mock_checker_class):
        """Test Lambda handler with optional category and brand"""
        # Mock PriceChecker
        mock_checker = MagicMock()
        mock_checker_class.return_value = mock_checker
        
        from src.shared.models import PriceAnalysisResult
        mock_result = PriceAnalysisResult(
            anomaly_score=0.0,
            market_average=0.0,
            deviation_percent=0.0,
            explanation="Insufficient data",
            is_high_risk=False,
            confidence=0.0,
            sample_size=0
        )
        mock_checker.check_price_anomaly.return_value = mock_result
        
        # Create event with only price
        event = {
            'price': 1000.0
        }
        
        # Call handler
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        # Verify None was passed for category and brand
        mock_checker.check_price_anomaly.assert_called_once_with(1000.0, None, None)
    
    @patch('src.tools.price_checker.PriceChecker')
    def test_lambda_handler_error(self, mock_checker_class):
        """Test Lambda handler with internal error"""
        # Mock PriceChecker to raise exception
        mock_checker = MagicMock()
        mock_checker_class.return_value = mock_checker
        mock_checker.check_price_anomaly.side_effect = Exception("Test error")
        
        event = {
            'price': 1000.0,
            'category': 'electronics',
            'brand': 'Apple'
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 500
        assert 'error' in response['body']
