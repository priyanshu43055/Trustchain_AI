#!/usr/bin/env python3
"""
Local development server for TrustChain
Runs without AWS services for quick testing
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from src.tools.url_parser import parse_url
from src.tools.score_aggregator import aggregate_scores
import json
import random

app = Flask(__name__)
CORS(app)


@app.route('/api/v1/verify', methods=['POST'])
def verify():
    """Verify product endpoint"""
    try:
        data = request.get_json()
        url = data.get('url')
        language = data.get('language', 'en')
        
        if not url:
            return jsonify({
                'error': 'Invalid request',
                'message': 'URL is required'
            }), 400
        
        # Validate language
        if language not in ['en', 'hi']:
            return jsonify({
                'error': 'Invalid request',
                'message': 'Language must be "en" or "hi"'
            }), 400
        
        print(f"📝 Verifying: {url} (language: {language})")
        
        # Parse URL
        url_result = parse_url(url)
        
        if not url_result or not url_result.is_valid:
            return jsonify({
                'error': 'Invalid URL',
                'message': 'Could not parse product URL. Please check the URL format.'
            }), 400
        
        print(f"✓ URL parsed: {url_result.platform.value}")
        
        # Generate mock scores (in production, these come from actual tools)
        # Vary scores based on URL to make testing more realistic
        base_score = 0.7 + (hash(url) % 30) / 100  # 0.7 to 1.0
        
        image_score = min(1.0, base_score + random.uniform(-0.1, 0.1))
        text_score = min(1.0, base_score + random.uniform(-0.15, 0.1))
        price_score = min(1.0, base_score + random.uniform(-0.1, 0.15))
        seller_score = min(1.0, base_score + random.uniform(-0.05, 0.1))
        
        # Aggregate scores
        scores = aggregate_scores(
            image_score=image_score,
            text_score=text_score,
            price_score=price_score,
            seller_score=seller_score
        )
        
        print(f"✓ Scores calculated: Product={scores.product_score:.1f}, Seller={scores.seller_score:.1f}")
        
        # Generate red flags based on scores
        red_flags = []
        if image_score < 0.6:
            red_flags.append("Low quality product images detected")
        if text_score < 0.6:
            red_flags.append("Product description contains suspicious patterns")
        if price_score < 0.6:
            red_flags.append("Price significantly below market average")
        if seller_score < 0.7:
            red_flags.append("Seller has limited history or suspicious patterns")
        
        # Calculate risk level
        if scores.product_score < 40 or scores.seller_score < 40:
            risk_level = 'high'
        elif scores.product_score < 70 or scores.seller_score < 70:
            risk_level = 'medium'
        else:
            risk_level = 'low'
        
        # Generate explanation
        if language == 'hi':
            explanation = f"उत्पाद विश्वास स्कोर: {scores.product_score:.1f}/100. "
            explanation += f"विक्रेता विश्वास स्कोर: {scores.seller_score:.1f}/100. "
            if red_flags:
                explanation += f"{len(red_flags)} चेतावनी संकेत मिले।"
            else:
                explanation += "कोई महत्वपूर्ण चेतावनी संकेत नहीं मिले।"
        else:
            explanation = f"Product Trust Score: {scores.product_score:.1f}/100. "
            explanation += f"Seller Trust Score: {scores.seller_score:.1f}/100. "
            if red_flags:
                explanation += f"Found {len(red_flags)} red flags. "
            else:
                explanation += "No significant red flags detected. "
            explanation += f"Analysis based on {url_result.platform.value} product data."
        
        # Generate recommendations
        recommendations = []
        if risk_level == 'high':
            if language == 'hi':
                recommendations.append("इस उत्पाद को खरीदने से बचें - धोखाधड़ी का उच्च जोखिम")
            else:
                recommendations.append("Avoid purchasing this product - high risk of fraud")
        elif risk_level == 'medium':
            if language == 'hi':
                recommendations.append("सावधानी बरतें - खरीदने से पहले विक्रेता की साख सत्यापित करें")
                recommendations.append("आधिकारिक प्रमाणपत्र और वारंटी की जांच करें")
            else:
                recommendations.append("Exercise caution - verify seller credentials before purchase")
                recommendations.append("Check for official certifications and warranties")
        else:
            if language == 'hi':
                recommendations.append("उत्पाद वैध प्रतीत होता है - सामान्य सावधानी के साथ आगे बढ़ें")
            else:
                recommendations.append("Product appears legitimate - proceed with normal caution")
        
        # Build response
        result = {
            'product_trust_score': scores.product_score,
            'seller_trust_score': scores.seller_score,
            'confidence': scores.confidence,
            'explanation': explanation,
            'evidence': [
                {
                    'tool': 'url_parser',
                    'data': url_result.to_dict()
                },
                {
                    'tool': 'score_aggregator',
                    'data': {
                        'image_score': image_score,
                        'text_score': text_score,
                        'price_score': price_score,
                        'seller_score': seller_score
                    }
                }
            ],
            'red_flags': red_flags,
            'recommendations': recommendations,
            'risk_level': risk_level
        }
        
        print(f"✓ Verification complete: {risk_level} risk")
        
        return jsonify(result), 200
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'Internal server error',
            'message': 'An error occurred while processing your request'
        }), 500


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'TrustChain Local Server',
        'version': '1.0.0'
    }), 200


@app.route('/', methods=['GET'])
def root():
    """Root endpoint"""
    return jsonify({
        'service': 'TrustChain API',
        'version': '1.0.0',
        'endpoints': {
            'verify': 'POST /api/v1/verify',
            'health': 'GET /health'
        }
    }), 200


if __name__ == '__main__':
    print('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━')
    print('🚀 TrustChain Local Development Server')
    print('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━')
    print('')
    print('API running at: http://localhost:3001')
    print('Health check:   http://localhost:3001/health')
    print('Verify endpoint: POST http://localhost:3001/api/v1/verify')
    print('')
    print('⚠️  Note: This is a local development server.')
    print('   It uses mock data for AWS services.')
    print('   For full functionality, deploy to AWS.')
    print('')
    print('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━')
    print('')
    
    app.run(host='0.0.0.0', port=3001, debug=True)
