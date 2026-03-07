"""Unit tests for Seller Analyzer Tool"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from src.tools.seller_analyzer import SellerAnalyzer, lambda_handler


class TestSellerAnalyzer:
    """Test suite for SellerAnalyzer class"""
    
    @patch('src.tools.seller_analyzer.dynamodb')
    def test_check_fraud_database_known_fraudster(self, mock_dynamodb):
        """Test fraud database check with known fraudster"""
        # Mock DynamoDB tables
        mock_fraud_table = MagicMock()
        mock_seller_table = MagicMock()
        mock_dynamodb.Table.side_effect = [mock_seller_table, mock_fraud_table]
        
        # Mock get_item response - seller found in fraud database
        mock_fraud_table.get_item.return_value = {
            'Item': {
                'seller_id': 'FRAUD123',
                'platform': 'amazon_india',
                'fraud_type': 'counterfeit'
            }
        }
        
        analyzer = SellerAnalyzer()
        result = analyzer.check_fraud_database('FRAUD123', 'amazon_india')
        
        assert result is True
    
    @patch('src.tools.seller_analyzer.dynamodb')
    def test_check_fraud_database_legitimate_seller(self, mock_dynamodb):
        """Test fraud database check with legitimate seller"""
        # Mock DynamoDB tables
        mock_fraud_table = MagicMock()
        mock_seller_table = MagicMock()
        mock_dynamodb.Table.side_effect = [mock_seller_table, mock_fraud_table]
        
        # Mock get_item response - seller not found
        mock_fraud_table.get_item.return_value = {}
        
        analyzer = SellerAnalyzer()
        result = analyzer.check_fraud_database('LEGIT123', 'amazon_india')
        
        assert result is False
    
    @patch('src.tools.seller_analyzer.dynamodb')
    def test_check_fraud_database_error_handling(self, mock_dynamodb):
        """Test fraud database check error handling"""
        # Mock DynamoDB tables
        mock_fraud_table = MagicMock()
        mock_seller_table = MagicMock()
        mock_dynamodb.Table.side_effect = [mock_seller_table, mock_fraud_table]
        
        # Mock get_item to raise exception
        mock_fraud_table.get_item.side_effect = Exception("DynamoDB error")
        
        analyzer = SellerAnalyzer()
        result = analyzer.check_fraud_database('SELLER123', 'amazon_india')
        
        # Should return False on error (fail safe)
        assert result is False
    
    def test_analyze_account_age_new_account(self):
        """Test account age analysis for new account (<90 days)"""
        analyzer = SellerAnalyzer()
        
        is_risky, flag = analyzer.analyze_account_age(45)
        
        assert is_risky is True
        assert flag is not None
        assert "45 days" in flag
        assert "90 days" in flag
    
    def test_analyze_account_age_established_account(self):
        """Test account age analysis for established account (>=90 days)"""
        analyzer = SellerAnalyzer()
        
        is_risky, flag = analyzer.analyze_account_age(180)
        
        assert is_risky is False
        assert flag is None
    
    def test_analyze_account_age_threshold_boundary(self):
        """Test account age analysis at threshold boundary"""
        analyzer = SellerAnalyzer()
        
        # Just below threshold
        is_risky, flag = analyzer.analyze_account_age(89)
        assert is_risky is True
        
        # At threshold
        is_risky, flag = analyzer.analyze_account_age(90)
        assert is_risky is False
        
        # Just above threshold
        is_risky, flag = analyzer.analyze_account_age(91)
        assert is_risky is False
    
    def test_analyze_review_patterns_suspicious(self):
        """Test review pattern analysis with suspicious pattern (>95% positive, >50 reviews)"""
        analyzer = SellerAnalyzer()
        
        is_suspicious, flag = analyzer.analyze_review_patterns(0.98, 75)
        
        assert is_suspicious is True
        assert flag is not None
        assert "98.0%" in flag
        assert "75 reviews" in flag
        assert "fake review campaign" in flag.lower()
    
    def test_analyze_review_patterns_normal(self):
        """Test review pattern analysis with normal pattern"""
        analyzer = SellerAnalyzer()
        
        # Normal percentage, normal count
        is_suspicious, flag = analyzer.analyze_review_patterns(0.85, 30)
        assert is_suspicious is False
        assert flag is None
        
        # High percentage but low count
        is_suspicious, flag = analyzer.analyze_review_patterns(0.98, 20)
        assert is_suspicious is False
        
        # Normal percentage but high count
        is_suspicious, flag = analyzer.analyze_review_patterns(0.85, 75)
        assert is_suspicious is False
    
    def test_analyze_review_patterns_missing_data(self):
        """Test review pattern analysis with missing data"""
        analyzer = SellerAnalyzer()
        
        # Missing percentage
        is_suspicious, flag = analyzer.analyze_review_patterns(None, 75)
        assert is_suspicious is False
        assert flag is None
        
        # Missing count
        is_suspicious, flag = analyzer.analyze_review_patterns(0.98, None)
        assert is_suspicious is False
        assert flag is None
        
        # Both missing
        is_suspicious, flag = analyzer.analyze_review_patterns(None, None)
        assert is_suspicious is False
        assert flag is None
    
    def test_analyze_review_patterns_threshold_boundary(self):
        """Test review pattern analysis at threshold boundaries"""
        analyzer = SellerAnalyzer()
        
        # Just below thresholds
        is_suspicious, flag = analyzer.analyze_review_patterns(0.94, 49)
        assert is_suspicious is False
        
        # At thresholds
        is_suspicious, flag = analyzer.analyze_review_patterns(0.95, 50)
        assert is_suspicious is False
        
        # Just above thresholds
        is_suspicious, flag = analyzer.analyze_review_patterns(0.96, 51)
        assert is_suspicious is True
    
    def test_analyze_product_portfolio_not_diverse(self):
        """Test product portfolio analysis with non-diverse portfolio"""
        analyzer = SellerAnalyzer()
        
        # Few categories
        is_diverse, flag = analyzer.analyze_product_portfolio(['electronics', 'accessories'])
        assert is_diverse is False
        assert flag is None
        
        # Related categories
        is_diverse, flag = analyzer.analyze_product_portfolio(
            ['electronics', 'computers', 'accessories', 'cables', 'chargers']
        )
        assert is_diverse is False
    
    def test_analyze_product_portfolio_suspicious_combinations(self):
        """Test product portfolio analysis with suspicious category combinations"""
        analyzer = SellerAnalyzer()
        
        # Electronics + food + cosmetics
        is_diverse, flag = analyzer.analyze_product_portfolio(
            ['electronics', 'food', 'cosmetics', 'toys', 'clothing']
        )
        assert is_diverse is True
        assert flag is not None
        assert "diverse" in flag.lower()
        
        # Electronics + clothing + food
        is_diverse, flag = analyzer.analyze_product_portfolio(
            ['electronics', 'clothing', 'food', 'accessories']
        )
        assert is_diverse is True
    
    def test_analyze_product_portfolio_too_many_categories(self):
        """Test product portfolio analysis with too many categories (>8)"""
        analyzer = SellerAnalyzer()
        
        categories = [
            'electronics', 'food', 'cosmetics', 'toys', 'clothing',
            'furniture', 'books', 'sports', 'automotive'
        ]
        
        is_diverse, flag = analyzer.analyze_product_portfolio(categories)
        
        assert is_diverse is True
        assert flag is not None
        assert "9 categories" in flag
    
    def test_analyze_product_portfolio_missing_data(self):
        """Test product portfolio analysis with missing data"""
        analyzer = SellerAnalyzer()
        
        # None
        is_diverse, flag = analyzer.analyze_product_portfolio(None)
        assert is_diverse is False
        assert flag is None
        
        # Empty list
        is_diverse, flag = analyzer.analyze_product_portfolio([])
        assert is_diverse is False
        assert flag is None
    
    def test_calculate_reputation_score_known_fraudster(self):
        """Test reputation score calculation for known fraudster"""
        analyzer = SellerAnalyzer()
        
        score = analyzer.calculate_reputation_score(
            account_age_days=365,
            positive_review_percentage=0.85,
            recent_review_count=30,
            known_fraudster=True,
            red_flags=[]
        )
        
        # Known fraudster should always get 0.0
        assert score == 0.0
    
    def test_calculate_reputation_score_new_account(self):
        """Test reputation score calculation for new account"""
        analyzer = SellerAnalyzer()
        
        score = analyzer.calculate_reputation_score(
            account_age_days=45,
            positive_review_percentage=0.85,
            recent_review_count=30,
            known_fraudster=False,
            red_flags=["New account"]
        )
        
        # New account with one red flag should have reduced score
        # Base 0.5 + age 0.0 + review 0.2 - red_flag 0.15 = 0.55
        assert score <= 0.6
    
    def test_calculate_reputation_score_established_seller(self):
        """Test reputation score calculation for established seller"""
        analyzer = SellerAnalyzer()
        
        score = analyzer.calculate_reputation_score(
            account_age_days=1000,
            positive_review_percentage=0.85,
            recent_review_count=100,
            known_fraudster=False,
            red_flags=[]
        )
        
        # Established seller with good reviews should have high score
        assert score >= 0.8
    
    def test_calculate_reputation_score_ideal_reviews(self):
        """Test reputation score calculation with ideal review percentage (80-95%)"""
        analyzer = SellerAnalyzer()
        
        # 85% positive (ideal)
        score_ideal = analyzer.calculate_reputation_score(
            account_age_days=365,
            positive_review_percentage=0.85,
            recent_review_count=50,
            known_fraudster=False,
            red_flags=[]
        )
        
        # 98% positive (too perfect, suspicious)
        score_suspicious = analyzer.calculate_reputation_score(
            account_age_days=365,
            positive_review_percentage=0.98,
            recent_review_count=50,
            known_fraudster=False,
            red_flags=[]
        )
        
        # Ideal should score higher than suspicious
        assert score_ideal > score_suspicious
    
    def test_calculate_reputation_score_red_flag_penalty(self):
        """Test reputation score calculation with red flags"""
        analyzer = SellerAnalyzer()
        
        # No red flags
        score_no_flags = analyzer.calculate_reputation_score(
            account_age_days=365,
            positive_review_percentage=0.85,
            recent_review_count=50,
            known_fraudster=False,
            red_flags=[]
        )
        
        # Multiple red flags
        score_with_flags = analyzer.calculate_reputation_score(
            account_age_days=365,
            positive_review_percentage=0.85,
            recent_review_count=50,
            known_fraudster=False,
            red_flags=["Flag 1", "Flag 2", "Flag 3"]
        )
        
        # Score with flags should be lower
        assert score_with_flags < score_no_flags
        # Each flag reduces score by 0.15
        assert abs((score_no_flags - score_with_flags) - 0.45) < 0.01
    
    def test_calculate_reputation_score_missing_review_data(self):
        """Test reputation score calculation with missing review data"""
        analyzer = SellerAnalyzer()
        
        score = analyzer.calculate_reputation_score(
            account_age_days=365,
            positive_review_percentage=None,
            recent_review_count=None,
            known_fraudster=False,
            red_flags=[]
        )
        
        # Should still calculate score based on account age
        assert 0.0 <= score <= 1.0
    
    def test_calculate_reputation_score_bounds(self):
        """Test reputation score calculation stays within bounds"""
        analyzer = SellerAnalyzer()
        
        # Test with many red flags (should not go below 0)
        score = analyzer.calculate_reputation_score(
            account_age_days=30,
            positive_review_percentage=0.99,
            recent_review_count=100,
            known_fraudster=False,
            red_flags=["Flag 1", "Flag 2", "Flag 3", "Flag 4", "Flag 5"]
        )
        assert score >= 0.0
        
        # Test with perfect conditions (should not exceed 1.0)
        score = analyzer.calculate_reputation_score(
            account_age_days=2000,
            positive_review_percentage=0.85,
            recent_review_count=50,
            known_fraudster=False,
            red_flags=[]
        )
        assert score <= 1.0
    
    @patch('src.tools.seller_analyzer.dynamodb')
    def test_analyze_seller_high_risk(self, mock_dynamodb):
        """Test seller analysis with high-risk seller"""
        # Mock DynamoDB tables
        mock_fraud_table = MagicMock()
        mock_seller_table = MagicMock()
        mock_dynamodb.Table.side_effect = [mock_seller_table, mock_fraud_table]
        
        # Mock fraud check - not in database
        mock_fraud_table.get_item.return_value = {}
        
        analyzer = SellerAnalyzer()
        
        seller_data = {
            'account_age_days': 45,
            'positive_review_percentage': 0.98,
            'recent_review_count': 75,
            'product_categories': ['electronics', 'food', 'cosmetics', 'toys', 'clothing']
        }
        
        result = analyzer.analyze_seller('SELLER123', 'amazon_india', seller_data)
        
        # Should have low reputation score
        assert result.reputation_score < 0.5
        # Should have multiple red flags
        assert len(result.red_flags) >= 2
        # Should flag new account
        assert any('45 days' in flag for flag in result.red_flags)
        # Should flag suspicious reviews
        assert result.review_pattern_suspicious is True
        # Should flag diverse portfolio
        assert result.product_portfolio_diverse is True
        # Should not be known fraudster
        assert result.known_fraudster is False
    
    @patch('src.tools.seller_analyzer.dynamodb')
    def test_analyze_seller_legitimate(self, mock_dynamodb):
        """Test seller analysis with legitimate seller"""
        # Mock DynamoDB tables
        mock_fraud_table = MagicMock()
        mock_seller_table = MagicMock()
        mock_dynamodb.Table.side_effect = [mock_seller_table, mock_fraud_table]
        
        # Mock fraud check - not in database
        mock_fraud_table.get_item.return_value = {}
        
        analyzer = SellerAnalyzer()
        
        seller_data = {
            'account_age_days': 1000,
            'positive_review_percentage': 0.85,
            'recent_review_count': 30,
            'product_categories': ['electronics', 'accessories']
        }
        
        result = analyzer.analyze_seller('SELLER456', 'amazon_india', seller_data)
        
        # Should have high reputation score
        assert result.reputation_score >= 0.7
        # Should have no red flags
        assert len(result.red_flags) == 0
        # Should not flag reviews
        assert result.review_pattern_suspicious is False
        # Should not flag portfolio
        assert result.product_portfolio_diverse is False
        # Should not be known fraudster
        assert result.known_fraudster is False
    
    @patch('src.tools.seller_analyzer.dynamodb')
    def test_analyze_seller_known_fraudster(self, mock_dynamodb):
        """Test seller analysis with known fraudster"""
        # Mock DynamoDB tables
        mock_fraud_table = MagicMock()
        mock_seller_table = MagicMock()
        mock_dynamodb.Table.side_effect = [mock_seller_table, mock_fraud_table]
        
        # Mock fraud check - found in database
        mock_fraud_table.get_item.return_value = {
            'Item': {
                'seller_id': 'FRAUD123',
                'platform': 'amazon_india',
                'fraud_type': 'counterfeit'
            }
        }
        
        analyzer = SellerAnalyzer()
        
        seller_data = {
            'account_age_days': 365,
            'positive_review_percentage': 0.85,
            'recent_review_count': 30,
            'product_categories': ['electronics']
        }
        
        result = analyzer.analyze_seller('FRAUD123', 'amazon_india', seller_data)
        
        # Should have zero reputation score
        assert result.reputation_score == 0.0
        # Should be flagged as known fraudster
        assert result.known_fraudster is True
        # Should have fraud database red flag
        assert any('fraudster database' in flag.lower() for flag in result.red_flags)
    
    @patch('src.tools.seller_analyzer.dynamodb')
    def test_analyze_seller_minimal_data(self, mock_dynamodb):
        """Test seller analysis with minimal data"""
        # Mock DynamoDB tables
        mock_fraud_table = MagicMock()
        mock_seller_table = MagicMock()
        mock_dynamodb.Table.side_effect = [mock_seller_table, mock_fraud_table]
        
        # Mock fraud check - not in database
        mock_fraud_table.get_item.return_value = {}
        
        analyzer = SellerAnalyzer()
        
        # Only account age provided
        seller_data = {
            'account_age_days': 180
        }
        
        result = analyzer.analyze_seller('SELLER789', 'amazon_india', seller_data)
        
        # Should still return valid result
        assert 0.0 <= result.reputation_score <= 1.0
        # Confidence should be low due to missing data
        assert result.confidence < 0.5
        # Review data should be None
        assert result.positive_review_percentage is None
        assert result.recent_review_count is None
    
    @patch('src.tools.seller_analyzer.dynamodb')
    def test_analyze_seller_confidence_calculation(self, mock_dynamodb):
        """Test confidence calculation based on available data"""
        # Mock DynamoDB tables
        mock_fraud_table = MagicMock()
        mock_seller_table = MagicMock()
        mock_dynamodb.Table.side_effect = [mock_seller_table, mock_fraud_table]
        
        # Mock fraud check
        mock_fraud_table.get_item.return_value = {}
        
        analyzer = SellerAnalyzer()
        
        # All data available (4 data points)
        seller_data_full = {
            'account_age_days': 365,
            'positive_review_percentage': 0.85,
            'recent_review_count': 30,
            'product_categories': ['electronics', 'accessories']
        }
        result_full = analyzer.analyze_seller('SELLER1', 'amazon_india', seller_data_full)
        assert result_full.confidence == 1.0
        
        # Partial data (2 data points)
        seller_data_partial = {
            'account_age_days': 365,
            'positive_review_percentage': 0.85
        }
        result_partial = analyzer.analyze_seller('SELLER2', 'amazon_india', seller_data_partial)
        assert result_partial.confidence == 0.5
        
        # Minimal data (1 data point)
        seller_data_minimal = {
            'account_age_days': 365
        }
        result_minimal = analyzer.analyze_seller('SELLER3', 'amazon_india', seller_data_minimal)
        assert result_minimal.confidence == 0.25


class TestLambdaHandler:
    """Test suite for Lambda handler"""
    
    @patch('src.tools.seller_analyzer.SellerAnalyzer')
    def test_lambda_handler_success(self, mock_analyzer_class):
        """Test Lambda handler with valid input"""
        # Mock SellerAnalyzer
        mock_analyzer = MagicMock()
        mock_analyzer_class.return_value = mock_analyzer
        
        from src.shared.models import SellerAnalysisResult
        mock_result = SellerAnalysisResult(
            reputation_score=0.85,
            account_age_days=365,
            red_flags=[],
            known_fraudster=False,
            confidence=1.0,
            review_pattern_suspicious=False,
            product_portfolio_diverse=False,
            positive_review_percentage=0.85,
            recent_review_count=30
        )
        mock_analyzer.analyze_seller.return_value = mock_result
        
        # Create event
        event = {
            'seller_id': 'SELLER123',
            'platform': 'amazon_india',
            'seller_data': {
                'account_age_days': 365,
                'positive_review_percentage': 0.85,
                'recent_review_count': 30
            }
        }
        
        # Call handler
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        assert response['body']['reputation_score'] == 0.85
        assert response['body']['account_age_days'] == 365
        assert not response['body']['known_fraudster']
        assert len(response['body']['red_flags']) == 0
    
    def test_lambda_handler_missing_seller_id(self):
        """Test Lambda handler with missing seller_id"""
        event = {
            'platform': 'amazon_india',
            'seller_data': {}
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 400
        assert 'error' in response['body']
        assert 'seller_id' in response['body']['error'].lower()
    
    def test_lambda_handler_missing_platform(self):
        """Test Lambda handler with missing platform"""
        event = {
            'seller_id': 'SELLER123',
            'seller_data': {}
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 400
        assert 'error' in response['body']
        assert 'platform' in response['body']['error'].lower()
    
    @patch('src.tools.seller_analyzer.SellerAnalyzer')
    def test_lambda_handler_empty_seller_data(self, mock_analyzer_class):
        """Test Lambda handler with empty seller_data"""
        # Mock SellerAnalyzer
        mock_analyzer = MagicMock()
        mock_analyzer_class.return_value = mock_analyzer
        
        from src.shared.models import SellerAnalysisResult
        mock_result = SellerAnalysisResult(
            reputation_score=0.5,
            account_age_days=0,
            red_flags=[],
            known_fraudster=False,
            confidence=0.25
        )
        mock_analyzer.analyze_seller.return_value = mock_result
        
        # Create event with empty seller_data
        event = {
            'seller_id': 'SELLER123',
            'platform': 'amazon_india'
        }
        
        # Call handler
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        # Verify empty dict was passed for seller_data
        mock_analyzer.analyze_seller.assert_called_once_with('SELLER123', 'amazon_india', {})
    
    @patch('src.tools.seller_analyzer.SellerAnalyzer')
    def test_lambda_handler_high_risk_seller(self, mock_analyzer_class):
        """Test Lambda handler with high-risk seller"""
        # Mock SellerAnalyzer
        mock_analyzer = MagicMock()
        mock_analyzer_class.return_value = mock_analyzer
        
        from src.shared.models import SellerAnalysisResult
        mock_result = SellerAnalysisResult(
            reputation_score=0.15,
            account_age_days=45,
            red_flags=[
                "New seller account (only 45 days old, threshold: 90 days)",
                "Suspicious review pattern: 98.0% positive reviews with 75 reviews in last 30 days"
            ],
            known_fraudster=False,
            confidence=0.75,
            review_pattern_suspicious=True,
            product_portfolio_diverse=True,
            positive_review_percentage=0.98,
            recent_review_count=75
        )
        mock_analyzer.analyze_seller.return_value = mock_result
        
        # Create event
        event = {
            'seller_id': 'SUSPICIOUS123',
            'platform': 'meesho',
            'seller_data': {
                'account_age_days': 45,
                'positive_review_percentage': 0.98,
                'recent_review_count': 75,
                'product_categories': ['electronics', 'food', 'cosmetics']
            }
        }
        
        # Call handler
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        assert response['body']['reputation_score'] < 0.5
        assert len(response['body']['red_flags']) >= 2
        assert response['body']['review_pattern_suspicious'] is True
        assert response['body']['product_portfolio_diverse'] is True
    
    @patch('src.tools.seller_analyzer.SellerAnalyzer')
    def test_lambda_handler_error(self, mock_analyzer_class):
        """Test Lambda handler with internal error"""
        # Mock SellerAnalyzer to raise exception
        mock_analyzer = MagicMock()
        mock_analyzer_class.return_value = mock_analyzer
        mock_analyzer.analyze_seller.side_effect = Exception("Test error")
        
        event = {
            'seller_id': 'SELLER123',
            'platform': 'amazon_india',
            'seller_data': {}
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 500
        assert 'error' in response['body']
