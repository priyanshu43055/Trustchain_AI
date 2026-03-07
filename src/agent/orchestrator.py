"""Agent Orchestrator - Coordinates verification tools using LLM-based planning"""

import json
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import boto3
from src.shared.config import (
    BEDROCK_MODEL_ID,
    BEDROCK_MAX_TOKENS,
    BEDROCK_TEMPERATURE,
    AGENT_TIMEOUT
)


@dataclass
class VerificationResult:
    """Complete verification result"""
    product_trust_score: float  # 0-100
    seller_trust_score: float  # 0-100
    confidence: float  # 0.0-1.0
    explanation: str
    evidence: List[Dict[str, Any]]
    red_flags: List[str]
    recommendations: List[str]
    risk_level: str  # low, medium, high
    
    def to_dict(self):
        return {
            "product_trust_score": self.product_trust_score,
            "seller_trust_score": self.seller_trust_score,
            "confidence": self.confidence,
            "explanation": self.explanation,
            "evidence": self.evidence,
            "red_flags": self.red_flags,
            "recommendations": self.recommendations,
            "risk_level": self.risk_level
        }


@dataclass
class AgentState:
    """State maintained across tool invocations"""
    url: str
    start_time: float
    tool_results: Dict[str, Any] = field(default_factory=dict)
    completed_tools: List[str] = field(default_factory=list)
    failed_tools: List[str] = field(default_factory=list)
    
    def is_timeout(self) -> bool:
        """Check if agent has exceeded timeout"""
        return (time.time() - self.start_time) > AGENT_TIMEOUT
    
    def add_tool_result(self, tool_name: str, result: Any):
        """Add result from a tool execution"""
        self.tool_results[tool_name] = result
        self.completed_tools.append(tool_name)
    
    def mark_tool_failed(self, tool_name: str):
        """Mark a tool as failed"""
        self.failed_tools.append(tool_name)


class AgentOrchestrator:
    """Orchestrates verification tools using LLM-based planning"""
    
    def __init__(self):
        self.bedrock_client = boto3.client('bedrock-runtime')
        self.lambda_client = boto3.client('lambda')
    
    def verify_product(self, url: str, language: str = "en") -> VerificationResult:
        """
        Main verification workflow.
        
        Args:
            url: Product URL to verify
            language: Language for explanation (en or hi)
        
        Returns:
            VerificationResult with scores, explanation, and recommendations
        """
        state = AgentState(url=url, start_time=time.time())
        
        # Step 1: Parse URL
        url_result = self._invoke_tool("url_parser", {"url": url})
        if not url_result or not url_result.get("is_valid"):
            return self._create_error_result("Invalid URL format")
        
        state.add_tool_result("url_parser", url_result)
        platform = url_result.get("platform")
        
        # Step 2: Scrape product data
        if not state.is_timeout():
            scrape_result = self._invoke_tool("web_scraper", {
                "url": url,
                "platform": platform
            })
            if scrape_result:
                state.add_tool_result("web_scraper", scrape_result)
        
        # Step 3: Run verification tools in parallel (with timeout checks)
        verification_tools = []
        
        # Image analysis
        if not state.is_timeout() and "web_scraper" in state.tool_results:
            images = state.tool_results["web_scraper"].get("images", [])
            if images:
                verification_tools.append(("image_analyzer", {"images": images}))
        
        # Text analysis
        if not state.is_timeout() and "web_scraper" in state.tool_results:
            title = state.tool_results["web_scraper"].get("title", "")
            description = state.tool_results["web_scraper"].get("description", "")
            if title or description:
                verification_tools.append(("text_analyzer", {
                    "title": title,
                    "description": description
                }))
        
        # Price analysis
        if not state.is_timeout() and "web_scraper" in state.tool_results:
            price = state.tool_results["web_scraper"].get("price")
            category = state.tool_results["web_scraper"].get("category")
            brand = state.tool_results["web_scraper"].get("brand")
            if price and category:
                verification_tools.append(("price_checker", {
                    "price": price,
                    "category": category,
                    "brand": brand
                }))
        
        # Seller analysis
        if not state.is_timeout() and "web_scraper" in state.tool_results:
            seller_id = state.tool_results["web_scraper"].get("seller_id")
            seller_name = state.tool_results["web_scraper"].get("seller_name")
            if seller_id:
                verification_tools.append(("seller_analyzer", {
                    "seller_id": seller_id,
                    "seller_name": seller_name,
                    "platform": platform
                }))
        
        # Execute verification tools
        for tool_name, params in verification_tools:
            if state.is_timeout():
                break
            
            result = self._invoke_tool(tool_name, params)
            if result:
                state.add_tool_result(tool_name, result)
            else:
                state.mark_tool_failed(tool_name)
        
        # Step 4: Aggregate scores
        scores = self._aggregate_scores(state)
        
        # Step 5: Generate explanation and recommendations
        explanation, red_flags, recommendations = self._generate_explanation(
            state, scores, language
        )
        
        # Step 6: Calculate risk level
        risk_level = self._calculate_risk_level(
            scores["product_score"],
            scores["seller_score"]
        )
        
        return VerificationResult(
            product_trust_score=scores["product_score"],
            seller_trust_score=scores["seller_score"],
            confidence=scores["confidence"],
            explanation=explanation,
            evidence=self._extract_evidence(state),
            red_flags=red_flags,
            recommendations=recommendations,
            risk_level=risk_level
        )
    
    def _invoke_tool(self, tool_name: str, params: Dict[str, Any]) -> Optional[Dict]:
        """
        Invoke a verification tool Lambda function.
        
        Args:
            tool_name: Name of the tool to invoke
            params: Parameters for the tool
        
        Returns:
            Tool result or None if failed
        """
        try:
            # Import and call tool directly (for testing/local execution)
            # In production, this would invoke Lambda functions
            if tool_name == "url_parser":
                from src.tools.url_parser import parse_url
                result = parse_url(params["url"])
                return result.to_dict() if result else None
            
            elif tool_name == "web_scraper":
                from src.tools.web_scraper import scrape_product
                result = scrape_product(params["url"], params.get("platform"))
                return result.__dict__ if result else None
            
            elif tool_name == "image_analyzer":
                from src.tools.image_analyzer import analyze_images
                result = analyze_images(params["images"])
                return result.to_dict() if result else None
            
            elif tool_name == "text_analyzer":
                from src.tools.text_analyzer import analyze_text
                result = analyze_text(
                    params.get("title", ""),
                    params.get("description", "")
                )
                return result.to_dict() if result else None
            
            elif tool_name == "price_checker":
                from src.tools.price_checker import check_price
                result = check_price(
                    params["price"],
                    params["category"],
                    params.get("brand")
                )
                return result.to_dict() if result else None
            
            elif tool_name == "seller_analyzer":
                from src.tools.seller_analyzer import analyze_seller
                result = analyze_seller(
                    params["seller_id"],
                    params.get("seller_name"),
                    params.get("platform")
                )
                return result.to_dict() if result else None
            
            return None
        
        except Exception as e:
            print(f"Error invoking tool {tool_name}: {str(e)}")
            return None
    
    def _aggregate_scores(self, state: AgentState) -> Dict[str, float]:
        """Aggregate scores from all verification tools"""
        from src.tools.score_aggregator import aggregate_scores
        
        # Extract scores from tool results
        image_score = None
        if "image_analyzer" in state.tool_results:
            image_score = state.tool_results["image_analyzer"].get("quality_score")
        
        text_score = None
        if "text_analyzer" in state.tool_results:
            fraud_prob = state.tool_results["text_analyzer"].get("fraud_probability", 0)
            text_score = 1.0 - fraud_prob  # Invert fraud probability
        
        price_score = None
        if "price_checker" in state.tool_results:
            anomaly_score = state.tool_results["price_checker"].get("anomaly_score", 0)
            price_score = 1.0 - anomaly_score  # Invert anomaly score
        
        seller_score = None
        if "seller_analyzer" in state.tool_results:
            seller_score = state.tool_results["seller_analyzer"].get("reputation_score")
        
        # Aggregate
        result = aggregate_scores(
            image_score=image_score,
            text_score=text_score,
            price_score=price_score,
            seller_score=seller_score
        )
        
        return {
            "product_score": result.product_score,
            "seller_score": result.seller_score,
            "confidence": result.confidence
        }
    
    def _generate_explanation(
        self,
        state: AgentState,
        scores: Dict[str, float],
        language: str
    ) -> tuple[str, List[str], List[str]]:
        """Generate human-readable explanation and recommendations"""
        red_flags = []
        recommendations = []
        
        # Collect red flags from tool results
        if "image_analyzer" in state.tool_results:
            anomalies = state.tool_results["image_analyzer"].get("anomalies", [])
            red_flags.extend(anomalies)
        
        if "text_analyzer" in state.tool_results:
            fraud_indicators = state.tool_results["text_analyzer"].get("fraud_indicators", [])
            red_flags.extend(fraud_indicators)
        
        if "price_checker" in state.tool_results:
            if state.tool_results["price_checker"].get("is_high_risk"):
                red_flags.append("Price significantly below market average")
        
        if "seller_analyzer" in state.tool_results:
            seller_flags = state.tool_results["seller_analyzer"].get("red_flags", [])
            red_flags.extend(seller_flags)
        
        # Generate explanation
        product_score = scores["product_score"]
        seller_score = scores["seller_score"]
        
        if language == "hi":
            explanation = self._generate_hindi_explanation(product_score, seller_score, red_flags)
        else:
            explanation = self._generate_english_explanation(product_score, seller_score, red_flags)
        
        # Generate recommendations
        if product_score < 40 or seller_score < 40:
            recommendations.append("Avoid purchasing this product - high risk of fraud")
        elif product_score < 70 or seller_score < 70:
            recommendations.append("Exercise caution - verify seller credentials before purchase")
            recommendations.append("Check for official certifications and warranties")
        else:
            recommendations.append("Product appears legitimate - proceed with normal caution")
        
        return explanation, red_flags, recommendations
    
    def _generate_english_explanation(
        self,
        product_score: float,
        seller_score: float,
        red_flags: List[str]
    ) -> str:
        """Generate English explanation"""
        explanation = f"Product Trust Score: {product_score:.1f}/100. "
        explanation += f"Seller Trust Score: {seller_score:.1f}/100. "
        
        if red_flags:
            explanation += f"Found {len(red_flags)} red flags: "
            explanation += ", ".join(red_flags[:3])  # Show top 3
            if len(red_flags) > 3:
                explanation += f" and {len(red_flags) - 3} more."
        else:
            explanation += "No significant red flags detected."
        
        return explanation
    
    def _generate_hindi_explanation(
        self,
        product_score: float,
        seller_score: float,
        red_flags: List[str]
    ) -> str:
        """Generate Hindi explanation"""
        explanation = f"उत्पाद विश्वास स्कोर: {product_score:.1f}/100. "
        explanation += f"विक्रेता विश्वास स्कोर: {seller_score:.1f}/100. "
        
        if red_flags:
            explanation += f"{len(red_flags)} चेतावनी संकेत मिले।"
        else:
            explanation += "कोई महत्वपूर्ण चेतावनी संकेत नहीं मिले।"
        
        return explanation
    
    def _calculate_risk_level(self, product_score: float, seller_score: float) -> str:
        """Calculate risk level based on scores"""
        if product_score < 40 or seller_score < 40:
            return "high"
        elif product_score < 70 or seller_score < 70:
            return "medium"
        else:
            return "low"
    
    def _extract_evidence(self, state: AgentState) -> List[Dict[str, Any]]:
        """Extract evidence from tool results"""
        evidence = []
        
        for tool_name, result in state.tool_results.items():
            evidence.append({
                "tool": tool_name,
                "data": result
            })
        
        return evidence
    
    def _create_error_result(self, error_message: str) -> VerificationResult:
        """Create error result"""
        return VerificationResult(
            product_trust_score=0.0,
            seller_trust_score=0.0,
            confidence=0.0,
            explanation=f"Verification failed: {error_message}",
            evidence=[],
            red_flags=[error_message],
            recommendations=["Unable to verify product"],
            risk_level="unknown"
        )


def lambda_handler(event, context):
    """AWS Lambda handler"""
    try:
        # Parse request body if it's a string
        if isinstance(event.get("body"), str):
            body = json.loads(event["body"])
        else:
            body = event
        
        url = body.get("url")
        language = body.get("language", "en")
        
        # Validate URL
        if not url:
            return {
                "statusCode": 400,
                "headers": {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*"
                },
                "body": json.dumps({
                    "error": "Invalid request",
                    "message": "URL is required"
                })
            }
        
        # Validate language
        if language not in ["en", "hi"]:
            return {
                "statusCode": 400,
                "headers": {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*"
                },
                "body": json.dumps({
                    "error": "Invalid request",
                    "message": "Language must be 'en' or 'hi'"
                })
            }
        
        # Execute verification
        orchestrator = AgentOrchestrator()
        result = orchestrator.verify_product(url, language)
        
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps(result.to_dict())
        }
    
    except json.JSONDecodeError:
        return {
            "statusCode": 400,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({
                "error": "Invalid request",
                "message": "Request body must be valid JSON"
            })
        }
    
    except Exception as e:
        print(f"Error processing request: {str(e)}")
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({
                "error": "Internal server error",
                "message": "An error occurred while processing your request"
            })
        }
