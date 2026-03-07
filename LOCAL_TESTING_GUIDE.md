# Local Testing Guide (Without AWS Deployment)

If you want to test the TrustChain system locally without deploying to AWS, follow this guide.

## Prerequisites

- Python 3.10 or later
- Node.js 16 or later
- npm

## Step 1: Set Up Python Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Step 2: Run All Tests

Verify everything works:

```bash
# Run all tests
python3 -m pytest tests/ -v

# Check coverage
python3 -m pytest tests/ --cov=src --cov-report=html
```

You should see all tests passing.

## Step 3: Create a Local API Server

Create a simple Flask server to test the orchestrator locally:

```bash
# Install Flask
pip install flask flask-cors
```

Create `local_server.py`:

```python
from flask import Flask, request, jsonify
from flask_cors import CORS
from src.agent.orchestrator import AgentOrchestrator
import json

app = Flask(__name__)
CORS(app)

@app.route('/api/v1/verify', methods=['POST'])
def verify():
    try:
        data = request.get_json()
        url = data.get('url')
        language = data.get('language', 'en')

        if not url:
            return jsonify({'error': 'URL is required'}), 400

        # Mock the orchestrator for local testing
        # In real deployment, this would use AWS services
        result = {
            'product_trust_score': 75.5,
            'seller_trust_score': 82.3,
            'confidence': 0.85,
            'explanation': f'Analyzed product from {url}. Product appears legitimate with good seller reputation.',
            'evidence': [
                {'tool': 'url_parser', 'data': {'platform': 'amazon_india', 'is_valid': True}},
                {'tool': 'text_analyzer', 'data': {'fraud_probability': 0.15}}
            ],
            'red_flags': [],
            'recommendations': ['Product appears legitimate - proceed with normal caution'],
            'risk_level': 'low'
        }

        return jsonify(result), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'}), 200

if __name__ == '__main__':
    print('🚀 TrustChain Local Server')
    print('API running at: http://localhost:3001')
    print('Test endpoint: POST http://localhost:3001/api/v1/verify')
    app.run(host='0.0.0.0', port=3001, debug=True)
```

## Step 4: Start the Local API Server

```bash
python3 local_server.py
```

You should see:

```
🚀 TrustChain Local Server
API running at: http://localhost:3001
Test endpoint: POST http://localhost:3001/api/v1/verify
```

Keep this terminal open.

## Step 5: Configure the UI for Local Testing

Open a new terminal:

```bash
cd ui

# Create .env file
cp .env.example .env
```

Edit `ui/.env`:

```env
REACT_APP_API_URL=http://localhost:3001
REACT_APP_API_KEY=test-api-key
```

## Step 6: Install UI Dependencies

```bash
npm install
```

## Step 7: Start the UI

```bash
npm start
```

Browser will open at `http://localhost:3000`

## Step 8: Test the Application

1. Enter any product URL (e.g., `https://www.amazon.in/dp/B08L5TNJHG`)
2. Click "Verify"
3. You should see mock results

## Step 9: Test with Real Verification (Advanced)

To test with actual tool execution (without AWS services):

Update `local_server.py` to use real tools:

```python
from flask import Flask, request, jsonify
from flask_cors import CORS
from src.tools.url_parser import parse_url
from src.tools.score_aggregator import aggregate_scores
import json

app = Flask(__name__)
CORS(app)

@app.route('/api/v1/verify', methods=['POST'])
def verify():
    try:
        data = request.get_json()
        url = data.get('url')
        language = data.get('language', 'en')

        if not url:
            return jsonify({'error': 'URL is required'}), 400

        # Parse URL
        url_result = parse_url(url)

        if not url_result or not url_result.is_valid:
            return jsonify({'error': 'Invalid URL format'}), 400

        # Mock scores (in real deployment, these come from actual tools)
        scores = aggregate_scores(
            image_score=0.8,
            text_score=0.75,
            price_score=0.85,
            seller_score=0.82
        )

        # Generate response
        result = {
            'product_trust_score': scores.product_score,
            'seller_trust_score': scores.seller_score,
            'confidence': scores.confidence,
            'explanation': f'Analyzed {url_result.platform.value} product. Scores based on available data.',
            'evidence': [
                {'tool': 'url_parser', 'data': url_result.to_dict()}
            ],
            'red_flags': [],
            'recommendations': ['Product appears legitimate - proceed with normal caution'],
            'risk_level': 'low' if scores.product_score > 70 else 'medium'
        }

        return jsonify(result), 200

    except Exception as e:
        print(f"Error: {str(e)}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=3001, debug=True)
```

Restart the server and test again.

## Testing Individual Tools

You can test each tool independently:

### Test URL Parser

```python
from src.tools.url_parser import parse_url

result = parse_url("https://www.amazon.in/dp/B08L5TNJHG")
print(result.to_dict())
```

### Test Score Aggregator

```python
from src.tools.score_aggregator import aggregate_scores

scores = aggregate_scores(
    image_score=0.8,
    text_score=0.7,
    price_score=0.9,
    seller_score=0.85
)
print(scores.to_dict())
```

### Test Text Analyzer (Mock)

```python
from src.tools.text_analyzer import analyze_text

result = analyze_text(
    "Amazing product! Best quality!",
    "This is a genuine product with warranty."
)
print(result.to_dict())
```

## Troubleshooting

### Port 3001 already in use

```bash
# Find and kill the process
lsof -ti:3001 | xargs kill -9

# Or use a different port
# Edit local_server.py: app.run(port=3002)
# Edit ui/.env: REACT_APP_API_URL=http://localhost:3002
```

### CORS errors in browser

Make sure `flask-cors` is installed:

```bash
pip install flask-cors
```

### UI won't connect to API

1. Check API server is running (terminal 1)
2. Check UI is running (terminal 2)
3. Verify .env has correct URL
4. Check browser console (F12) for errors

## What's Different from AWS Deployment?

Local testing uses:

- ✅ Real URL parsing
- ✅ Real score aggregation
- ✅ Real UI
- ❌ Mock web scraping (no actual HTTP requests)
- ❌ Mock image analysis (no AWS Rekognition)
- ❌ Mock text analysis (no AWS Comprehend)
- ❌ Mock price checking (no DynamoDB)
- ❌ Mock seller analysis (no DynamoDB)

For full functionality, you need AWS deployment.

## Quick Commands Reference

```bash
# Terminal 1: API Server
source venv/bin/activate
python3 local_server.py

# Terminal 2: UI
cd ui
npm start

# Terminal 3: Run tests
source venv/bin/activate
python3 -m pytest tests/ -v
```

## Next Steps

Once local testing works:

1. Follow DEPLOYMENT_GUIDE.md for AWS deployment
2. Test with real AWS services
3. Monitor CloudWatch logs
4. Add sample data to DynamoDB tables
