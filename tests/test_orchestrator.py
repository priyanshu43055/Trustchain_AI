"""Unit tests for agent orchestrator"""

import pytest
from unittest.mock import Mock, patch
from src.agent.orchestrator import (
    AgentOrchestrator,
    AgentState,
    VerificationResult
)


class TestAgentState:
    """Test agent state management"""
    
    def test_state_initialization(self):
        """Test state is properly initialized"""
        state = AgentState(url="https://example.com", start_time=0.0)
        
        assert state.url == "https://example.com"
        assert state.start_time == 0.0
        assert len(state.tool_results) == 0
        assert len(state.completed_tools) == 0
        assert len(state.failed_tools) == 0
    
    def test_add_tool_result(self):
        """Test adding tool results"""
        state = AgentState(url="https://example.com", start_time=0.0)
        
        state.add_tool_result("url_parser", {"platform": "amazon"})
        
        assert "url_parser" in state.tool_results
        assert "url_parser" in state.completed_tools
        assert state.tool_results["url_parser"]["platform"] == "amazon"
    
    def test_mark_tool_failed(self):
        """Test marking tool as failed"""
        state = AgentState(url="https://example.com", start_time=0.0)
        
        state.mark_tool_failed("web_scraper")
        
        assert "web_scraper" in state.failed_tools
    
    def test_timeout_check(self):
        """Test timeout detection"""
        import time
        
        # Not timed out
        state = AgentState(url="https://example.com", start_time=time.time())
        assert not state.is_timeout()
        
        # Timed out
        state_old = AgentState(url="https://example.com", start_time=time.time() - 100)
        assert state_old.is_timeout()


class TestAgentOrchestrator:
    """Test agent orchestrator"""
    
    def test_orchestrator_initialization(self):
        """Test orchestrator initializes correctly"""
        with patch('boto3.client'):
            orchestrator = AgentOrchestrator()
            assert orchestrator is not None
    
    def test_calculate_risk_level(self):
        """Test risk level calculation"""
        with patch('boto3.client'):
            orchestrator = AgentOrchestrator()
            
            # High risk
            assert orchestrator._calculate_risk_level(30, 50) == "high"
            assert orchestrator._calculate_risk_level(50, 30) == "high"
            
            # Medium risk
            assert orchestrator._calculate_risk_level(50, 60) == "medium"
            assert orchestrator._calculate_risk_level(60, 50) == "medium"
            
            # Low risk
            assert orchestrator._calculate_risk_level(80, 90) == "low"
            assert orchestrator._calculate_risk_level(75, 75) == "low"
    
    def test_generate_english_explanation(self):
        """Test English explanation generation"""
        with patch('boto3.client'):
            orchestrator = AgentOrchestrator()
            
            explanation = orchestrator._generate_english_explanation(
                product_score=75.0,
                seller_score=80.0,
                red_flags=["Low image quality", "Suspicious pricing"]
            )
            
            assert "75.0" in explanation
            assert "80.0" in explanation
            assert "red flags" in explanation.lower()
    
    def test_generate_hindi_explanation(self):
        """Test Hindi explanation generation"""
        with patch('boto3.client'):
            orchestrator = AgentOrchestrator()
            
            explanation = orchestrator._generate_hindi_explanation(
                product_score=75.0,
                seller_score=80.0,
                red_flags=["Low image quality"]
            )
            
            assert "75.0" in explanation
            assert "80.0" in explanation
            assert "चेतावनी" in explanation  # Warning in Hindi
    
    def test_extract_evidence(self):
        """Test evidence extraction"""
        with patch('boto3.client'):
            orchestrator = AgentOrchestrator()
            
            state = AgentState(url="https://example.com", start_time=0.0)
            state.add_tool_result("url_parser", {"platform": "amazon"})
            state.add_tool_result("web_scraper", {"title": "Product"})
            
            evidence = orchestrator._extract_evidence(state)
            
            assert len(evidence) == 2
            assert evidence[0]["tool"] == "url_parser"
            assert evidence[1]["tool"] == "web_scraper"
    
    def test_create_error_result(self):
        """Test error result creation"""
        with patch('boto3.client'):
            orchestrator = AgentOrchestrator()
            
            result = orchestrator._create_error_result("Invalid URL")
            
            assert isinstance(result, VerificationResult)
            assert result.product_trust_score == 0.0
            assert result.seller_trust_score == 0.0
            assert result.confidence == 0.0
            assert "Invalid URL" in result.explanation
            assert result.risk_level == "unknown"
    
    def test_aggregate_scores(self):
        """Test score aggregation"""
        with patch('boto3.client'):
            orchestrator = AgentOrchestrator()
            
            state = AgentState(url="https://example.com", start_time=0.0)
            state.add_tool_result("image_analyzer", {"quality_score": 0.8})
            state.add_tool_result("text_analyzer", {"fraud_probability": 0.2})
            state.add_tool_result("price_checker", {"anomaly_score": 0.1})
            state.add_tool_result("seller_analyzer", {"reputation_score": 0.9})
            
            scores = orchestrator._aggregate_scores(state)
            
            assert "product_score" in scores
            assert "seller_score" in scores
            assert "confidence" in scores
            assert 0 <= scores["product_score"] <= 100
            assert 0 <= scores["seller_score"] <= 100
    
    def test_generate_explanation_with_red_flags(self):
        """Test explanation generation with red flags"""
        with patch('boto3.client'):
            orchestrator = AgentOrchestrator()
            
            state = AgentState(url="https://example.com", start_time=0.0)
            state.add_tool_result("image_analyzer", {
                "anomalies": ["Low quality images"]
            })
            state.add_tool_result("text_analyzer", {
                "fraud_indicators": ["Excessive superlatives"]
            })
            state.add_tool_result("price_checker", {
                "is_high_risk": True
            })
            state.add_tool_result("seller_analyzer", {
                "red_flags": ["New account"]
            })
            
            scores = {"product_score": 45.0, "seller_score": 50.0, "confidence": 0.8}
            explanation, red_flags, recommendations = orchestrator._generate_explanation(
                state, scores, "en"
            )
            
            assert len(red_flags) >= 3
            assert len(recommendations) > 0
            assert "45.0" in explanation
    
    def test_generate_explanation_no_red_flags(self):
        """Test explanation generation without red flags"""
        with patch('boto3.client'):
            orchestrator = AgentOrchestrator()
            
            state = AgentState(url="https://example.com", start_time=0.0)
            state.add_tool_result("image_analyzer", {"anomalies": []})
            state.add_tool_result("text_analyzer", {"fraud_indicators": []})
            
            scores = {"product_score": 85.0, "seller_score": 90.0, "confidence": 0.9}
            explanation, red_flags, recommendations = orchestrator._generate_explanation(
                state, scores, "en"
            )
            
            assert len(red_flags) == 0
            assert "No significant red flags" in explanation
    
    def test_recommendations_high_risk(self):
        """Test recommendations for high risk products"""
        with patch('boto3.client'):
            orchestrator = AgentOrchestrator()
            
            state = AgentState(url="https://example.com", start_time=0.0)
            scores = {"product_score": 30.0, "seller_score": 35.0, "confidence": 0.8}
            
            _, _, recommendations = orchestrator._generate_explanation(state, scores, "en")
            
            assert any("Avoid" in rec or "high risk" in rec for rec in recommendations)
    
    def test_recommendations_medium_risk(self):
        """Test recommendations for medium risk products"""
        with patch('boto3.client'):
            orchestrator = AgentOrchestrator()
            
            state = AgentState(url="https://example.com", start_time=0.0)
            scores = {"product_score": 60.0, "seller_score": 55.0, "confidence": 0.8}
            
            _, _, recommendations = orchestrator._generate_explanation(state, scores, "en")
            
            assert any("caution" in rec.lower() for rec in recommendations)
    
    def test_recommendations_low_risk(self):
        """Test recommendations for low risk products"""
        with patch('boto3.client'):
            orchestrator = AgentOrchestrator()
            
            state = AgentState(url="https://example.com", start_time=0.0)
            scores = {"product_score": 85.0, "seller_score": 90.0, "confidence": 0.9}
            
            _, _, recommendations = orchestrator._generate_explanation(state, scores, "en")
            
            assert any("legitimate" in rec.lower() or "proceed" in rec.lower() for rec in recommendations)


class TestLambdaHandler:
    """Test Lambda handler"""
    
    def test_lambda_handler_missing_url(self):
        """Test handler with missing URL"""
        from src.agent.orchestrator import lambda_handler
        
        with patch('boto3.client'):
            response = lambda_handler({}, None)
            
            assert response["statusCode"] == 400
            assert "error" in response["body"]
    
    @patch('src.agent.orchestrator.AgentOrchestrator')
    def test_lambda_handler_success(self, mock_orchestrator_class):
        """Test successful handler execution"""
        from src.agent.orchestrator import lambda_handler
        
        # Mock the orchestrator
        mock_orchestrator = Mock()
        mock_result = VerificationResult(
            product_trust_score=75.0,
            seller_trust_score=80.0,
            confidence=0.9,
            explanation="Test explanation",
            evidence=[],
            red_flags=[],
            recommendations=["Test recommendation"],
            risk_level="low"
        )
        mock_orchestrator.verify_product.return_value = mock_result
        mock_orchestrator_class.return_value = mock_orchestrator
        
        with patch('boto3.client'):
            response = lambda_handler({"url": "https://example.com"}, None)
            
            assert response["statusCode"] == 200
            assert "body" in response
