"""Property-based tests for score aggregator

**Property 4: Trust Score Validity**
**Property 7: Score Reflects Evidence Quality**
**Validates: Requirements 1.4, 2.6, 3.5**
"""

from hypothesis import given, strategies as st
from src.tools.score_aggregator import aggregate_scores


# Strategy for valid scores (0.0 to 1.0)
score_strategy = st.one_of(st.none(), st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False))


@given(
    image_score=score_strategy,
    text_score=score_strategy,
    price_score=score_strategy,
    cross_platform_score=score_strategy,
    govt_score=score_strategy,
    seller_score=score_strategy
)
def test_property_trust_score_validity(
    image_score, text_score, price_score, cross_platform_score, govt_score, seller_score
):
    """
    **Property 4: Trust Score Validity**
    
    Trust scores must always be in valid range (0-100) and confidence in range (0.0-1.0)
    regardless of input combinations.
    
    **Validates: Requirements 1.4, 2.6, 3.5**
    """
    result = aggregate_scores(
        image_score=image_score,
        text_score=text_score,
        price_score=price_score,
        cross_platform_score=cross_platform_score,
        govt_score=govt_score,
        seller_score=seller_score
    )
    
    # Scores must be in valid range
    assert 0 <= result.product_score <= 100, f"Product score {result.product_score} out of range"
    assert 0 <= result.seller_score <= 100, f"Seller score {result.seller_score} out of range"
    
    # Confidence must be in valid range
    assert 0.0 <= result.confidence <= 1.0, f"Confidence {result.confidence} out of range"
    
    # Weights must sum to approximately 1.0 (or 0 if no signals)
    if result.weights_used:
        total_weight = sum(result.weights_used.values())
        assert abs(total_weight - 1.0) < 0.01, f"Weights sum to {total_weight}, expected 1.0"


@given(
    score1=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    score2=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)
)
def test_property_score_reflects_evidence_quality(score1, score2):
    """
    **Property 7: Score Reflects Evidence Quality**
    
    Higher quality evidence (higher scores) should result in higher trust scores.
    If all input scores increase, the output trust score should not decrease.
    
    **Validates: Requirements 1.4, 2.6, 3.5**
    """
    # Create two scenarios with different score levels
    low_score = min(score1, score2)
    high_score = max(score1, score2)
    
    result_low = aggregate_scores(
        image_score=low_score,
        text_score=low_score,
        price_score=low_score
    )
    
    result_high = aggregate_scores(
        image_score=high_score,
        text_score=high_score,
        price_score=high_score
    )
    
    # Higher input scores should produce higher or equal output scores
    assert result_high.product_score >= result_low.product_score, \
        f"Higher inputs ({high_score}) produced lower score ({result_high.product_score}) than lower inputs ({low_score}, {result_low.product_score})"


@given(
    image_score=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    text_score=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)
)
def test_property_confidence_increases_with_data(image_score, text_score):
    """
    **Property: Confidence Increases with More Data**
    
    More available signals should result in higher confidence scores.
    
    **Validates: Requirements 1.4, 2.6**
    """
    # One signal
    result_one = aggregate_scores(image_score=image_score)
    
    # Two signals
    result_two = aggregate_scores(image_score=image_score, text_score=text_score)
    
    # More signals should have higher or equal confidence
    assert result_two.confidence >= result_one.confidence, \
        f"Two signals ({result_two.confidence}) has lower confidence than one signal ({result_one.confidence})"


@given(
    seller_score=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)
)
def test_property_seller_score_direct_mapping(seller_score):
    """
    **Property: Seller Score Direct Mapping**
    
    Seller score should be directly mapped from input (0.0-1.0) to output (0-100).
    
    **Validates: Requirements 3.5**
    """
    result = aggregate_scores(seller_score=seller_score)
    
    expected_seller_score = seller_score * 100
    
    # Allow small rounding differences
    assert abs(result.seller_score - expected_seller_score) < 0.1, \
        f"Seller score {result.seller_score} doesn't match expected {expected_seller_score}"
