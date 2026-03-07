"""Score Aggregator Tool - Aggregates verification signals into trust scores"""

from typing import Dict, Optional, List
from dataclasses import dataclass
from src.shared.config import SCORING_WEIGHTS


@dataclass
class TrustScores:
    """Aggregated trust scores"""
    product_score: float  # 0-100
    seller_score: float  # 0-100
    confidence: float  # 0.0-1.0
    weights_used: Dict[str, float]
    
    def to_dict(self):
        return {
            "product_score": self.product_score,
            "seller_score": self.seller_score,
            "confidence": self.confidence,
            "weights_used": self.weights_used
        }


def aggregate_scores(
    image_score: Optional[float] = None,
    text_score: Optional[float] = None,
    price_score: Optional[float] = None,
    cross_platform_score: Optional[float] = None,
    govt_score: Optional[float] = None,
    seller_score: Optional[float] = None
) -> TrustScores:
    """
    Aggregate verification signals into product and seller trust scores.
    
    Args:
        image_score: Image analysis score (0.0-1.0)
        text_score: Text analysis score (0.0-1.0)
        price_score: Price analysis score (0.0-1.0)
        cross_platform_score: Cross-platform consistency score (0.0-1.0)
        govt_score: Government verification score (0.0-1.0)
        seller_score: Seller reputation score (0.0-1.0)
    
    Returns:
        TrustScores with product_score, seller_score, and confidence
    """
    # Collect available scores for product
    product_signals = {}
    if image_score is not None:
        product_signals['image_analysis'] = image_score
    if text_score is not None:
        product_signals['text_analysis'] = text_score
    if price_score is not None:
        product_signals['price_analysis'] = price_score
    if cross_platform_score is not None:
        product_signals['cross_platform'] = cross_platform_score
    if govt_score is not None:
        product_signals['govt_verification'] = govt_score
    
    # Calculate adjusted weights for product score
    product_weights = _adjust_weights(product_signals, SCORING_WEIGHTS)
    
    # Calculate weighted product score
    product_score_value = 0.0
    for signal, score in product_signals.items():
        product_score_value += score * product_weights[signal]
    
    # Convert to 0-100 scale
    product_score_final = product_score_value * 100
    
    # Seller score is direct (already 0.0-1.0)
    seller_score_final = (seller_score * 100) if seller_score is not None else 50.0
    
    # Calculate confidence based on data completeness
    total_signals = 6  # Total possible signals
    available_signals = len(product_signals) + (1 if seller_score is not None else 0)
    confidence = available_signals / total_signals
    
    return TrustScores(
        product_score=round(product_score_final, 2),
        seller_score=round(seller_score_final, 2),
        confidence=round(confidence, 2),
        weights_used=product_weights
    )


def _adjust_weights(available_signals: Dict[str, float], base_weights: Dict[str, float]) -> Dict[str, float]:
    """
    Adjust weights based on available data.
    Redistributes weights from missing signals to available ones.
    
    Args:
        available_signals: Dictionary of available signal names and their scores
        base_weights: Base weights for all signals
    
    Returns:
        Adjusted weights that sum to 1.0
    """
    # Calculate total weight of available signals
    total_available_weight = sum(
        base_weights[signal] for signal in available_signals.keys()
        if signal in base_weights
    )
    
    if total_available_weight == 0:
        # No valid signals, return empty weights
        return {}
    
    # Normalize weights to sum to 1.0
    adjusted_weights = {}
    for signal in available_signals.keys():
        if signal in base_weights:
            adjusted_weights[signal] = base_weights[signal] / total_available_weight
    
    return adjusted_weights


def lambda_handler(event, context):
    """AWS Lambda handler for score aggregation"""
    # Extract scores from event
    image_score = event.get('image_score')
    text_score = event.get('text_score')
    price_score = event.get('price_score')
    cross_platform_score = event.get('cross_platform_score')
    govt_score = event.get('govt_score')
    seller_score = event.get('seller_score')
    
    # Aggregate scores
    result = aggregate_scores(
        image_score=image_score,
        text_score=text_score,
        price_score=price_score,
        cross_platform_score=cross_platform_score,
        govt_score=govt_score,
        seller_score=seller_score
    )
    
    return {
        'statusCode': 200,
        'body': result.to_dict()
    }
