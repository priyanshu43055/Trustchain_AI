"""Unit tests for Text Analyzer Tool"""

import pytest
from unittest.mock import Mock, patch
from src.tools.text_analyzer import TextAnalyzer, lambda_handler


class TestTextAnalyzer:
    """Test suite for TextAnalyzer class"""
    
    @patch('src.tools.text_analyzer.comprehend_client')
    def test_detect_sentiment_positive(self, mock_comprehend):
        """Test sentiment detection with positive text"""
        # Mock Comprehend response
        mock_comprehend.detect_sentiment.return_value = {
            'Sentiment': 'POSITIVE',
            'SentimentScore': {
                'Positive': 0.95,
                'Negative': 0.01,
                'Neutral': 0.03,
                'Mixed': 0.01
            }
        }
        
        sentiment, scores = TextAnalyzer.detect_sentiment("Great product! Highly recommended.")
        
        assert sentiment == 'positive'
        assert scores['positive'] == 0.95
        assert scores['negative'] == 0.01
    
    @patch('src.tools.text_analyzer.comprehend_client')
    def test_detect_sentiment_negative(self, mock_comprehend):
        """Test sentiment detection with negative text"""
        # Mock Comprehend response
        mock_comprehend.detect_sentiment.return_value = {
            'Sentiment': 'NEGATIVE',
            'SentimentScore': {
                'Positive': 0.02,
                'Negative': 0.92,
                'Neutral': 0.05,
                'Mixed': 0.01
            }
        }
        
        sentiment, scores = TextAnalyzer.detect_sentiment("Terrible product. Do not buy.")
        
        assert sentiment == 'negative'
        assert scores['negative'] == 0.92
    
    @patch('src.tools.text_analyzer.comprehend_client')
    def test_detect_sentiment_long_text_truncation(self, mock_comprehend):
        """Test sentiment detection with text exceeding 5000 bytes"""
        # Create long text
        long_text = "A" * 6000
        
        # Mock Comprehend response
        mock_comprehend.detect_sentiment.return_value = {
            'Sentiment': 'NEUTRAL',
            'SentimentScore': {
                'Positive': 0.25,
                'Negative': 0.25,
                'Neutral': 0.45,
                'Mixed': 0.05
            }
        }
        
        sentiment, scores = TextAnalyzer.detect_sentiment(long_text)
        
        # Should handle truncation gracefully
        assert sentiment == 'neutral'
        mock_comprehend.detect_sentiment.assert_called_once()
    
    @patch('src.tools.text_analyzer.comprehend_client')
    def test_detect_sentiment_error_handling(self, mock_comprehend):
        """Test sentiment detection error handling"""
        # Mock Comprehend to raise exception
        mock_comprehend.detect_sentiment.side_effect = Exception("API error")
        
        sentiment, scores = TextAnalyzer.detect_sentiment("Test text")
        
        # Should return neutral sentiment on error
        assert sentiment == 'neutral'
        assert scores['neutral'] == 1.0
    
    @patch('src.tools.text_analyzer.comprehend_client')
    def test_detect_entities(self, mock_comprehend):
        """Test entity detection"""
        # Mock Comprehend response
        mock_comprehend.detect_entities.return_value = {
            'Entities': [
                {'Type': 'ORGANIZATION', 'Text': 'Apple', 'Score': 0.95},
                {'Type': 'COMMERCIAL_ITEM', 'Text': 'iPhone 13 Pro', 'Score': 0.90},
                {'Type': 'QUANTITY', 'Text': '128GB', 'Score': 0.85},
                {'Type': 'PERSON', 'Text': 'John', 'Score': 0.60}  # Low confidence, should be filtered
            ]
        }
        
        entities = TextAnalyzer.detect_entities("Apple iPhone 13 Pro 128GB")
        
        # Should only include high-confidence entities (>0.7)
        assert len(entities) == 3
        assert 'Apple (ORGANIZATION)' in entities
        assert 'iPhone 13 Pro (COMMERCIAL_ITEM)' in entities
        assert 'John (PERSON)' not in entities  # Filtered due to low confidence
    
    def test_detect_excessive_superlatives(self):
        """Test detection of excessive superlatives"""
        text = "100% original product! Guaranteed authentic! Best quality ever!!!!!!"
        
        detected = TextAnalyzer.detect_excessive_superlatives(text)
        
        # Should detect multiple superlatives
        assert len(detected) > 0
        assert any('100% original' in d for d in detected)
        assert any('guaranteed authentic' in d for d in detected)
        assert any('best quality' in d for d in detected)
        # Need more than 5 exclamations to trigger
        assert any('excessive_exclamations' in d for d in detected)
    
    def test_detect_excessive_capitals(self):
        """Test detection of excessive capital letters"""
        text = "AMAZING PRODUCT!!! BUY NOW!!!"
        
        detected = TextAnalyzer.detect_excessive_superlatives(text)
        
        # Should detect excessive capitals
        assert any('excessive_capitals' in d for d in detected)
    
    def test_detect_spelling_errors(self):
        """Test detection of brand name misspellings"""
        text = "Appel iPhone 13 Pro, Samsang Galaxy"
        
        detected = TextAnalyzer.detect_spelling_errors(text)
        
        # Should detect misspellings
        assert len(detected) > 0
        assert any('appel' in d.lower() for d in detected)
    
    def test_detect_spelling_errors_no_errors(self):
        """Test spelling detection with correct spelling"""
        text = "Apple iPhone 13 Pro, Samsung Galaxy"
        
        detected = TextAnalyzer.detect_spelling_errors(text)
        
        # Should not detect any errors
        assert len(detected) == 0
    
    def test_detect_vague_descriptions(self):
        """Test detection of vague descriptions"""
        text = "Good product. Nice product. Quality product. As shown in picture."
        
        detected = TextAnalyzer.detect_vague_descriptions(text)
        
        # Should detect vague phrases
        assert len(detected) > 0
        assert any('vague_description' in d for d in detected)
    
    def test_detect_very_short_description(self):
        """Test detection of very short descriptions"""
        text = "Good"
        
        detected = TextAnalyzer.detect_vague_descriptions(text)
        
        # Should flag very short description
        assert any('very_short_description' in d for d in detected)
    
    def test_check_missing_information_no_warranty(self):
        """Test detection of missing warranty information"""
        text = "Great product with free shipping and 30-day return policy"
        
        missing = TextAnalyzer.check_missing_information(text)
        
        # Should flag missing warranty
        assert 'no_warranty_information' in missing
        assert 'no_return_policy' not in missing  # Return policy is mentioned
    
    def test_check_missing_information_no_return_policy(self):
        """Test detection of missing return policy"""
        text = "Great product with 1 year warranty"
        
        missing = TextAnalyzer.check_missing_information(text)
        
        # Should flag missing return policy
        assert 'no_return_policy' in missing
        assert 'no_warranty_information' not in missing  # Warranty is mentioned
    
    def test_check_missing_information_both_present(self):
        """Test when both warranty and return policy are present"""
        text = "Great product with 1 year warranty and 30-day return policy"
        
        missing = TextAnalyzer.check_missing_information(text)
        
        # Should not flag anything
        assert len(missing) == 0
    
    def test_calculate_fraud_probability_no_indicators(self):
        """Test fraud probability calculation with no indicators"""
        fraud_prob = TextAnalyzer.calculate_fraud_probability([], [])
        
        assert fraud_prob == 0.0
    
    def test_calculate_fraud_probability_with_indicators(self):
        """Test fraud probability calculation with indicators"""
        fraud_indicators = ['excessive_claim: 100% original', 'vague_description']
        missing_info = ['no_warranty_information']
        
        fraud_prob = TextAnalyzer.calculate_fraud_probability(fraud_indicators, missing_info)
        
        # Should be > 0 with indicators
        assert fraud_prob > 0.0
        # 2 fraud indicators * 0.15 + 1 missing info * 0.10 = 0.40
        assert fraud_prob == 0.40
    
    def test_calculate_fraud_probability_capped_at_one(self):
        """Test fraud probability is capped at 1.0"""
        # Create many indicators to exceed 1.0
        fraud_indicators = ['indicator'] * 10
        missing_info = ['missing'] * 10
        
        fraud_prob = TextAnalyzer.calculate_fraud_probability(fraud_indicators, missing_info)
        
        # Should be capped at 1.0
        assert fraud_prob == 1.0
    
    @patch('src.tools.text_analyzer.TextAnalyzer.detect_sentiment')
    @patch('src.tools.text_analyzer.TextAnalyzer.detect_entities')
    def test_analyze_text_genuine_product(self, mock_entities, mock_sentiment):
        """Test text analysis with genuine product description"""
        # Mock responses
        mock_sentiment.return_value = ('positive', {
            'positive': 0.90,
            'negative': 0.02,
            'neutral': 0.07,
            'mixed': 0.01
        })
        mock_entities.return_value = ['Apple (ORGANIZATION)', 'iPhone 13 Pro (COMMERCIAL_ITEM)']
        
        title = "Apple iPhone 13 Pro 128GB"
        description = "Brand new Apple iPhone 13 Pro with 128GB storage. Comes with 1 year manufacturer warranty and 30-day return policy. Genuine product with official Apple certification."
        
        result = TextAnalyzer.analyze_text(title, description)
        
        # Genuine product should have low fraud probability
        assert result.fraud_probability < 0.5
        assert result.sentiment == 'positive'
        assert len(result.entities) > 0
        assert result.confidence >= 0.8  # Long description = high confidence
    
    @patch('src.tools.text_analyzer.TextAnalyzer.detect_sentiment')
    @patch('src.tools.text_analyzer.TextAnalyzer.detect_entities')
    def test_analyze_text_fraudulent_product(self, mock_entities, mock_sentiment):
        """Test text analysis with fraudulent product description"""
        # Mock responses
        mock_sentiment.return_value = ('positive', {
            'positive': 0.95,
            'negative': 0.01,
            'neutral': 0.03,
            'mixed': 0.01
        })
        mock_entities.return_value = []
        
        title = "Appel iPhone 13 Pro"
        description = "100% original!!! Guaranteed authentic!!! Best quality!!! Good product!!!"
        
        result = TextAnalyzer.analyze_text(title, description)
        
        # Fraudulent product should have high fraud probability
        assert result.fraud_probability > 0.3
        assert len(result.fraud_indicators) > 0
        assert any('excessive_claim' in ind for ind in result.fraud_indicators)
        assert any('brand_misspelling' in ind for ind in result.fraud_indicators)
    
    @patch('src.tools.text_analyzer.TextAnalyzer.detect_sentiment')
    @patch('src.tools.text_analyzer.TextAnalyzer.detect_entities')
    def test_analyze_text_vague_description(self, mock_entities, mock_sentiment):
        """Test text analysis with vague description"""
        # Mock responses
        mock_sentiment.return_value = ('neutral', {
            'positive': 0.30,
            'negative': 0.20,
            'neutral': 0.45,
            'mixed': 0.05
        })
        mock_entities.return_value = []
        
        title = "Phone"
        description = "Good product. Nice product. Quality product. As shown in picture."
        
        result = TextAnalyzer.analyze_text(title, description)
        
        # Vague description should be flagged (need >2 vague phrases)
        assert any('vague_description' in ind for ind in result.fraud_indicators)
        assert result.fraud_probability > 0.0
    
    def test_analyze_text_empty_input(self):
        """Test text analysis with empty input"""
        result = TextAnalyzer.analyze_text("", "")
        
        # Should handle empty input gracefully
        assert result.sentiment == 'neutral'
        # Empty input will have very short description + missing info flags
        # 1 fraud indicator * 0.15 + 2 missing info * 0.10 = 0.35
        assert result.fraud_probability > 0.0
        assert result.confidence >= 0.6
    
    @patch('src.tools.text_analyzer.TextAnalyzer.detect_sentiment')
    @patch('src.tools.text_analyzer.TextAnalyzer.detect_entities')
    def test_analyze_text_short_description_low_confidence(self, mock_entities, mock_sentiment):
        """Test that short descriptions result in lower confidence"""
        # Mock responses
        mock_sentiment.return_value = ('neutral', {
            'positive': 0.30,
            'negative': 0.20,
            'neutral': 0.45,
            'mixed': 0.05
        })
        mock_entities.return_value = []
        
        # Short description (< 100 chars)
        title = "Phone"
        description = "Good phone"
        
        result = TextAnalyzer.analyze_text(title, description)
        
        # Short description should have lower confidence
        assert result.confidence < 1.0
        assert result.confidence <= 0.6


class TestLambdaHandler:
    """Test suite for Lambda handler"""
    
    @patch('src.tools.text_analyzer.TextAnalyzer.analyze_text')
    def test_lambda_handler_success(self, mock_analyze):
        """Test Lambda handler with valid input"""
        # Mock analyze_text
        from src.shared.models import TextAnalysisResult
        mock_result = TextAnalysisResult(
            sentiment='positive',
            sentiment_scores={'positive': 0.95, 'negative': 0.01, 'neutral': 0.03, 'mixed': 0.01},
            entities=['Apple (ORGANIZATION)'],
            fraud_probability=0.15,
            fraud_indicators=[],
            confidence=1.0,
            missing_information=[]
        )
        mock_analyze.return_value = mock_result
        
        # Create event
        event = {
            'title': 'Apple iPhone 13 Pro',
            'description': 'Brand new iPhone with warranty'
        }
        
        # Call handler
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        assert response['body']['sentiment'] == 'positive'
        assert response['body']['fraud_probability'] == 0.15
    
    def test_lambda_handler_no_text(self):
        """Test Lambda handler with no text"""
        event = {
            'title': '',
            'description': ''
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 400
        assert 'error' in response['body']
    
    @patch('src.tools.text_analyzer.TextAnalyzer.analyze_text')
    def test_lambda_handler_error(self, mock_analyze):
        """Test Lambda handler with internal error"""
        # Mock analyze_text to raise exception
        mock_analyze.side_effect = Exception("Test error")
        
        event = {
            'title': 'Test Product',
            'description': 'Test description'
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 500
        assert 'error' in response['body']
    
    @patch('src.tools.text_analyzer.TextAnalyzer.analyze_text')
    def test_lambda_handler_title_only(self, mock_analyze):
        """Test Lambda handler with only title"""
        # Mock analyze_text
        from src.shared.models import TextAnalysisResult
        mock_result = TextAnalysisResult(
            sentiment='neutral',
            sentiment_scores={'positive': 0.30, 'negative': 0.20, 'neutral': 0.45, 'mixed': 0.05},
            entities=[],
            fraud_probability=0.20,
            fraud_indicators=['very_short_description'],
            confidence=0.6,
            missing_information=['no_warranty_information', 'no_return_policy']
        )
        mock_analyze.return_value = mock_result
        
        # Create event with only title
        event = {
            'title': 'Phone',
            'description': ''
        }
        
        # Call handler
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        assert response['body']['fraud_probability'] > 0.0
