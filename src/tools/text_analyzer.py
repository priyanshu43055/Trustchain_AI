"""Text Analyzer Tool - Analyzes product descriptions for fraud patterns using AWS Comprehend"""

import logging
import re
from typing import List, Tuple, Dict
import boto3
from src.shared.models import TextAnalysisResult
from src.shared.config import AWS_REGION

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
comprehend_client = boto3.client('comprehend', region_name=AWS_REGION)


class TextAnalyzer:
    """Analyzer for product text using AWS Comprehend and fraud pattern detection"""
    
    # Fraud pattern indicators
    EXCESSIVE_SUPERLATIVES = [
        '100% original', '100% genuine', '100% authentic',
        'guaranteed authentic', 'guaranteed original', 'guaranteed genuine',
        'best quality', 'premium quality', 'top quality',
        'super premium', 'ultra premium', 'highest quality',
        'perfect condition', 'brand new sealed', 'factory sealed'
    ]
    
    # Common spelling errors in brand names (examples)
    BRAND_MISSPELLINGS = {
        'appel': 'apple',
        'samsang': 'samsung',
        'addidas': 'adidas',
        'nikee': 'nike',
        'puma': 'puma',  # correct spelling for reference
    }
    
    # Vague description indicators
    VAGUE_PHRASES = [
        'good product', 'nice product', 'best product',
        'quality product', 'original product', 'genuine product',
        'as shown in picture', 'as per image', 'see image',
        'contact for details', 'call for details', 'whatsapp for details'
    ]
    
    # Critical information keywords
    WARRANTY_KEYWORDS = ['warranty', 'guarantee', 'warrantee']
    RETURN_KEYWORDS = ['return', 'refund', 'exchange', 'replacement']
    
    @staticmethod
    def detect_sentiment(text: str) -> Tuple[str, Dict[str, float]]:
        """
        Detect sentiment using AWS Comprehend
        
        Args:
            text: Text to analyze
            
        Returns:
            Tuple of (sentiment, sentiment_scores)
        """
        try:
            # Truncate text if too long (Comprehend has 5000 byte limit)
            text_bytes = text.encode('utf-8')
            if len(text_bytes) > 5000:
                text = text[:4500]  # Leave some buffer
            
            response = comprehend_client.detect_sentiment(
                Text=text,
                LanguageCode='en'
            )
            
            sentiment = response['Sentiment'].lower()
            sentiment_scores = response['SentimentScore']
            
            # Convert to regular dict with lowercase keys
            scores = {
                'positive': sentiment_scores.get('Positive', 0.0),
                'negative': sentiment_scores.get('Negative', 0.0),
                'neutral': sentiment_scores.get('Neutral', 0.0),
                'mixed': sentiment_scores.get('Mixed', 0.0)
            }
            
            return sentiment, scores
        
        except Exception as e:
            logger.error(f"Failed to detect sentiment: {str(e)}")
            return 'neutral', {'positive': 0.0, 'negative': 0.0, 'neutral': 1.0, 'mixed': 0.0}
    
    @staticmethod
    def detect_entities(text: str) -> List[str]:
        """
        Detect entities using AWS Comprehend
        
        Args:
            text: Text to analyze
            
        Returns:
            List of detected entities
        """
        try:
            # Truncate text if too long
            text_bytes = text.encode('utf-8')
            if len(text_bytes) > 5000:
                text = text[:4500]
            
            response = comprehend_client.detect_entities(
                Text=text,
                LanguageCode='en'
            )
            
            entities = []
            for entity in response.get('Entities', []):
                entity_type = entity['Type']
                entity_text = entity['Text']
                confidence = entity['Score']
                
                # Only include high-confidence entities
                if confidence > 0.7:
                    entities.append(f"{entity_text} ({entity_type})")
            
            return entities
        
        except Exception as e:
            logger.error(f"Failed to detect entities: {str(e)}")
            return []
    
    @staticmethod
    def detect_excessive_superlatives(text: str) -> List[str]:
        """
        Detect excessive use of superlatives and authenticity claims
        
        Args:
            text: Text to analyze
            
        Returns:
            List of detected superlative patterns
        """
        detected = []
        text_lower = text.lower()
        
        for superlative in TextAnalyzer.EXCESSIVE_SUPERLATIVES:
            if superlative in text_lower:
                detected.append(f"excessive_claim: {superlative}")
        
        # Count exclamation marks (excessive use is suspicious)
        exclamation_count = text.count('!')
        if exclamation_count > 5:
            detected.append(f"excessive_exclamations: {exclamation_count}")
        
        # Count capital letters (excessive caps is suspicious)
        if len(text) > 0:
            caps_ratio = sum(1 for c in text if c.isupper()) / len(text)
            if caps_ratio > 0.3:
                detected.append(f"excessive_capitals: {caps_ratio:.1%}")
        
        return detected
    
    @staticmethod
    def detect_spelling_errors(text: str) -> List[str]:
        """
        Detect common spelling errors in brand names
        
        Args:
            text: Text to analyze
            
        Returns:
            List of detected spelling errors
        """
        detected = []
        text_lower = text.lower()
        
        for misspelling, correct in TextAnalyzer.BRAND_MISSPELLINGS.items():
            # Use word boundaries to avoid false positives
            pattern = r'\b' + re.escape(misspelling) + r'\b'
            if re.search(pattern, text_lower):
                detected.append(f"brand_misspelling: {misspelling} (should be {correct})")
        
        return detected
    
    @staticmethod
    def detect_vague_descriptions(text: str) -> List[str]:
        """
        Detect vague or generic descriptions
        
        Args:
            text: Text to analyze
            
        Returns:
            List of detected vague phrases
        """
        detected = []
        text_lower = text.lower()
        
        vague_count = 0
        for vague_phrase in TextAnalyzer.VAGUE_PHRASES:
            if vague_phrase in text_lower:
                vague_count += 1
        
        if vague_count > 2:
            detected.append(f"vague_description: {vague_count} generic phrases")
        
        # Check if description is too short (less than 50 characters is suspicious)
        if len(text.strip()) < 50:
            detected.append(f"very_short_description: {len(text)} chars")
        
        return detected
    
    @staticmethod
    def check_missing_information(text: str) -> List[str]:
        """
        Check for missing critical information (warranty, return policy)
        
        Args:
            text: Text to analyze
            
        Returns:
            List of missing information items
        """
        missing = []
        text_lower = text.lower()
        
        # Check for warranty information
        has_warranty = any(keyword in text_lower for keyword in TextAnalyzer.WARRANTY_KEYWORDS)
        if not has_warranty:
            missing.append("no_warranty_information")
        
        # Check for return policy
        has_return = any(keyword in text_lower for keyword in TextAnalyzer.RETURN_KEYWORDS)
        if not has_return:
            missing.append("no_return_policy")
        
        return missing
    
    @staticmethod
    def calculate_fraud_probability(fraud_indicators: List[str], missing_info: List[str]) -> float:
        """
        Calculate overall fraud probability based on detected indicators
        
        Args:
            fraud_indicators: List of detected fraud patterns
            missing_info: List of missing information items
            
        Returns:
            Fraud probability (0.0 to 1.0)
        """
        # Base probability
        fraud_prob = 0.0
        
        # Each fraud indicator increases probability
        fraud_prob += len(fraud_indicators) * 0.15
        
        # Missing information increases probability
        fraud_prob += len(missing_info) * 0.10
        
        # Cap at 1.0
        fraud_prob = min(1.0, fraud_prob)
        
        return round(fraud_prob, 2)
    
    @staticmethod
    def analyze_text(title: str, description: str) -> TextAnalysisResult:
        """
        Analyze product text using AWS Comprehend
        
        Args:
            title: Product title
            description: Product description
            
        Returns:
            TextAnalysisResult with sentiment, entities, fraud indicators
        """
        # Combine title and description for analysis
        combined_text = f"{title}. {description}"
        
        if not combined_text.strip():
            return TextAnalysisResult(
                sentiment='neutral',
                sentiment_scores={'positive': 0.0, 'negative': 0.0, 'neutral': 1.0, 'mixed': 0.0},
                entities=[],
                fraud_probability=0.5,
                fraud_indicators=["no_text_provided"],
                confidence=1.0,
                missing_information=[]
            )
        
        logger.info(f"Analyzing text: {combined_text[:100]}...")
        
        # Detect sentiment
        sentiment, sentiment_scores = TextAnalyzer.detect_sentiment(combined_text)
        
        # Detect entities
        entities = TextAnalyzer.detect_entities(combined_text)
        
        # Detect fraud patterns
        fraud_indicators = []
        
        # Check for excessive superlatives
        superlatives = TextAnalyzer.detect_excessive_superlatives(combined_text)
        fraud_indicators.extend(superlatives)
        
        # Check for spelling errors
        spelling_errors = TextAnalyzer.detect_spelling_errors(combined_text)
        fraud_indicators.extend(spelling_errors)
        
        # Check for vague descriptions
        vague_patterns = TextAnalyzer.detect_vague_descriptions(combined_text)
        fraud_indicators.extend(vague_patterns)
        
        # Check for missing information
        missing_info = TextAnalyzer.check_missing_information(combined_text)
        
        # Calculate fraud probability
        fraud_probability = TextAnalyzer.calculate_fraud_probability(
            fraud_indicators, missing_info
        )
        
        # Calculate confidence based on text length
        text_length = len(combined_text)
        if text_length > 200:
            confidence = 1.0
        elif text_length > 100:
            confidence = 0.8
        else:
            confidence = 0.6
        
        return TextAnalysisResult(
            sentiment=sentiment,
            sentiment_scores=sentiment_scores,
            entities=entities,
            fraud_probability=fraud_probability,
            fraud_indicators=fraud_indicators,
            confidence=round(confidence, 2),
            missing_information=missing_info
        )


def lambda_handler(event, context):
    """
    AWS Lambda handler for text analysis
    
    Expected event format:
    {
        "title": "Apple iPhone 13 Pro",
        "description": "Brand new sealed iPhone 13 Pro with 1 year warranty..."
    }
    
    Returns:
    {
        "statusCode": 200,
        "body": {
            "sentiment": "positive",
            "sentiment_scores": {"positive": 0.95, "negative": 0.01, "neutral": 0.03, "mixed": 0.01},
            "entities": ["Apple (ORGANIZATION)", "iPhone 13 Pro (COMMERCIAL_ITEM)"],
            "fraud_probability": 0.15,
            "fraud_indicators": ["excessive_claim: 100% original"],
            "confidence": 1.0,
            "missing_information": []
        }
    }
    """
    try:
        # Extract parameters from event
        title = event.get('title', '')
        description = event.get('description', '')
        
        # Validate inputs
        if not title and not description:
            return {
                'statusCode': 400,
                'body': {
                    'error': 'No title or description provided'
                }
            }
        
        # Analyze text
        result = TextAnalyzer.analyze_text(title, description)
        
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
