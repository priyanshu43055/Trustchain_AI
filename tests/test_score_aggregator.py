"""Unit tests for score aggregator"""

import pytest
from src.tools.score_aggregator import aggregate_scores, TrustScores, _adjust_weights


class TestScoreAggregator:
    """Test score aggregation logic"""
    
    def test_all_signals_present(self):
        """Test aggregation with all signals available"""
        result = aggregate_scores(
            image_score=0.8,
            text_score=0.7,
            price_score=0.9,
            cross_platform_score=0.85,
            govt_score=0.75,
            seller_score=0.8
        )
        
        assert isinstance(result, TrustScores)
        assert 0 <= result.product_score <= 100
        assert 0 <= result.seller_score <= 100
        assert result.confidence == 1.0  # All signals present
        assert result.seller_score == 80.0  # 0.8 * 100
    
    def test_partial_signals(self):
        """Test aggregation with only some signals available"""
        result = aggregate_scores(
            image_score=0.8,
            text_score=0.7,
            seller_score=0.6
        )
        
        assert isinstance(result, TrustScores)
        assert 0 <= result.product_score <= 100
        assert result.seller_score == 60.0
        assert result.confidence == 0.5  # 3 out of 6 signals
    
    def test_no_seller_score(self):
        """Test when seller score is missing"""
        result = aggregate_scores(
            image_score=0.8,
            text_score=0.7,
            price_score=0.9
        )
        
        assert result.seller_score == 50.0  # Default when missing
        assert result.confidence == 0.5  # 3 out of 6 signals
    
    def test_only_seller_score(self):
        """Test with only seller score available"""
        result = aggregate_scores(seller_score=0.9)
        
        assert result.seller_score == 90.0
        assert result.product_score == 0.0  # No product signals
        assert result.confidence < 1.0
    
    def test_score_range_validation(self):
        """Test that scores are within valid range 0-100"""
        result = aggregate_scores(
            image_score=1.0,
            text_score=1.0,
            price_score=1.0,
            cross_platform_score=1.0,
            govt_score=1.0,
            seller_score=1.0
        )
        
        assert 0 <= result.product_score <= 100
        assert 0 <= result.seller_score <= 100
        assert result.product_score == 100.0
        assert result.seller_score == 100.0
    
    def test_low_scores(self):
        """Test with all low scores"""
        result = aggregate_scores(
            image_score=0.1,
            text_score=0.2,
            price_score=0.15,
            seller_score=0.1
        )
        
        assert result.product_score < 30
        assert result.seller_score == 10.0
    
    def test_mixed_scores(self):
        """Test with mixed high and low scores"""
        result = aggregate_scores(
            image_score=0.9,  # High
            text_score=0.2,   # Low
            price_score=0.1,  # Low
            seller_score=0.8  # High
        )
        
        assert 0 <= result.product_score <= 100
        assert result.seller_score == 80.0
    
    def test_confidence_calculation(self):
        """Test confidence score calculation"""
        # All signals
        result_all = aggregate_scores(
            image_score=0.8, text_score=0.7, price_score=0.9,
            cross_platform_score=0.85, govt_score=0.75, seller_score=0.8
        )
        assert result_all.confidence == 1.0
        
        # Half signals
        result_half = aggregate_scores(
            image_score=0.8, text_score=0.7, price_score=0.9
        )
        assert result_half.confidence == 0.5
        
        # One signal
        result_one = aggregate_scores(image_score=0.8)
        assert result_one.confidence < 0.2
    
    def test_weights_adjustment(self):
        """Test that weights are properly adjusted for missing signals"""
        result = aggregate_scores(
            image_score=0.8,
            text_score=0.7
        )
        
        # Weights should be adjusted and sum to 1.0
        total_weight = sum(result.weights_used.values())
        assert abs(total_weight - 1.0) < 0.01
    
    def test_zero_scores(self):
        """Test with zero scores"""
        result = aggregate_scores(
            image_score=0.0,
            text_score=0.0,
            price_score=0.0,
            seller_score=0.0
        )
        
        assert result.product_score == 0.0
        assert result.seller_score == 0.0
    
    def test_none_values(self):
        """Test that None values are handled correctly"""
        result = aggregate_scores(
            image_score=0.8,
            text_score=None,
            price_score=0.9,
            seller_score=None
        )
        
        assert result.product_score > 0
        assert result.seller_score == 50.0  # Default
    
    def test_lambda_handler(self):
        """Test Lambda handler function"""
        from src.tools.score_aggregator import lambda_handler
        
        event = {
            'image_score': 0.8,
            'text_score': 0.7,
            'price_score': 0.9,
            'seller_score': 0.8
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        assert 'body' in response
        assert 'product_score' in response['body']
        assert 'seller_score' in response['body']
        assert 'confidence' in response['body']


class TestWeightAdjustment:
    """Test weight adjustment logic"""
    
    def test_adjust_weights_all_present(self):
        """Test weight adjustment when all signals are present"""
        available = {
            'image_analysis': 0.8,
            'text_analysis': 0.7,
            'price_analysis': 0.9,
            'cross_platform': 0.85,
            'govt_verification': 0.75
        }
        base_weights = {
            'image_analysis': 0.20,
            'text_analysis': 0.15,
            'price_analysis': 0.20,
            'cross_platform': 0.15,
            'govt_verification': 0.15,
            'seller_analysis': 0.15
        }
        
        adjusted = _adjust_weights(available, base_weights)
        
        # Should sum to 1.0
        assert abs(sum(adjusted.values()) - 1.0) < 0.01
        # Should have 5 weights (seller excluded)
        assert len(adjusted) == 5
    
    def test_adjust_weights_partial(self):
        """Test weight adjustment with partial signals"""
        available = {
            'image_analysis': 0.8,
            'text_analysis': 0.7
        }
        base_weights = {
            'image_analysis': 0.20,
            'text_analysis': 0.15,
            'price_analysis': 0.20
        }
        
        adjusted = _adjust_weights(available, base_weights)
        
        # Should sum to 1.0
        assert abs(sum(adjusted.values()) - 1.0) < 0.01
        # Should have 2 weights
        assert len(adjusted) == 2
        # Image should have higher weight than text
        assert adjusted['image_analysis'] > adjusted['text_analysis']
    
    def test_adjust_weights_empty(self):
        """Test weight adjustment with no signals"""
        available = {}
        base_weights = {'image_analysis': 0.20}
        
        adjusted = _adjust_weights(available, base_weights)
        
        assert len(adjusted) == 0
    
    def test_adjust_weights_proportional(self):
        """Test that weights maintain proportional relationships"""
        available = {
            'image_analysis': 0.8,
            'price_analysis': 0.9
        }
        base_weights = {
            'image_analysis': 0.20,
            'price_analysis': 0.20
        }
        
        adjusted = _adjust_weights(available, base_weights)
        
        # Both should have equal weight since base weights are equal
        assert abs(adjusted['image_analysis'] - adjusted['price_analysis']) < 0.01
        assert adjusted['image_analysis'] == 0.5
