# TrustChain - AI Agent for Fake Product Detection & Seller Verification

An AI-powered system for detecting counterfeit products and verifying seller authenticity on Indian e-commerce platforms.

## 🎯 Overview

TrustChain uses multiple verification tools orchestrated by an AI agent to analyze products and sellers across platforms like Amazon India, Flipkart, Meesho, Indiamart, and ONDC.

## ✨ Features

- ✅ Multi-platform support (Amazon India, Flipkart, Meesho, Indiamart, ONDC)
- ✅ Image analysis using AWS Rekognition
- ✅ Text analysis using AWS Comprehend
- ✅ Price anomaly detection
- ✅ Seller reputation analysis
- ✅ Weighted score aggregation
- ✅ Multi-language support (English, Hindi)
- ✅ RESTful API with authentication
- ✅ Modern web UI with visual indicators

## 🏗️ Architecture

```
User → Web UI (React)
         ↓
    API Gateway (POST /api/v1/verify)
         ↓
    Agent Orchestrator Lambda
         ↓
    ┌────┴────┬────────┬──────────┬──────────┬──────────┐
    ↓         ↓        ↓          ↓          ↓          ↓
URL Parser  Scraper  Image    Text      Price    Seller
                    Analyzer  Analyzer  Checker  Analyzer
         ↓
    Score Aggregator
         ↓
    Verification Result
```

## 🚀 Quick Start

### Option 1: Local Testing (Recommended for First Time)

Test the system locally without AWS deployment:

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start local API server
python3 local_server.py

# 3. In another terminal, start UI
cd ui
npm install
npm start

# 4. Open browser to http://localhost:3000
```

See [LOCAL_TESTING_GUIDE.md](LOCAL_TESTING_GUIDE.md) for detailed instructions.

### Option 2: AWS Deployment (Full Functionality)

Deploy to AWS for complete functionality:

```bash
# Automated deployment
./deploy.sh

# Or manual deployment - see DEPLOYMENT_GUIDE.md
```

See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for detailed instructions.

## 📚 Documentation

- **[LOCAL_TESTING_GUIDE.md](LOCAL_TESTING_GUIDE.md)** - Test locally without AWS
- **[DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)** - Deploy to AWS step-by-step
- **[IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md)** - Current implementation status
- **[SETUP_GUIDE.md](SETUP_GUIDE.md)** - Initial project setup
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - System architecture details

## 🧪 Testing

Run all tests:

```bash
# Activate virtual environment
source venv/bin/activate

# Run tests
python3 -m pytest tests/ -v

# Run with coverage
python3 -m pytest tests/ --cov=src --cov-report=html
```

Test coverage:

- Score Aggregator: 100%
- Text Analyzer: 98%
- Price Checker: 95%
- Seller Analyzer: 92%
- URL Parser: 89%
- Web Scraper: 86%
- Image Analyzer: 83%

## 📁 Project Structure

```
TrustChain_AI/
├── src/
│   ├── agent/
│   │   └── orchestrator.py      # Main agent orchestrator
│   ├── tools/
│   │   ├── url_parser.py        # URL parsing
│   │   ├── web_scraper.py       # Web scraping
│   │   ├── image_analyzer.py    # Image analysis
│   │   ├── text_analyzer.py     # Text analysis
│   │   ├── price_checker.py     # Price checking
│   │   ├── seller_analyzer.py   # Seller analysis
│   │   └── score_aggregator.py  # Score aggregation
│   └── shared/
│       ├── models.py            # Data models
│       └── config.py            # Configuration
├── tests/                       # Comprehensive test suite
├── infrastructure/              # AWS CDK infrastructure
├── ui/                         # React web interface
├── local_server.py             # Local development server
├── deploy.sh                   # Automated deployment script
└── docs/                       # Additional documentation
```

## 🔧 Requirements

- Python 3.10+
- Node.js 16+
- AWS Account (for full deployment)
- AWS CLI (for deployment)
- AWS CDK (for deployment)

## 🎨 Web UI Features

- Clean, modern interface
- Language selector (English/Hindi)
- Real-time verification status
- Visual risk indicators (🟢 Low, 🟡 Medium, 🔴 High)
- Product and seller trust scores
- Confidence level display
- Red flags list
- Actionable recommendations
- Responsive design

## 🔑 API Endpoints

### POST /api/v1/verify

Verify a product URL.

**Request:**

```json
{
  "url": "https://www.amazon.in/dp/B08L5TNJHG",
  "language": "en"
}
```

**Response:**

```json
{
  "product_trust_score": 75.5,
  "seller_trust_score": 82.3,
  "confidence": 0.85,
  "explanation": "Product Trust Score: 75.5/100...",
  "evidence": [...],
  "red_flags": [],
  "recommendations": ["Product appears legitimate..."],
  "risk_level": "low"
}
```

## 🛠️ Development

### Run Local Server

```bash
python3 local_server.py
```

### Run UI Development Server

```bash
cd ui
npm start
```

### Run Tests

```bash
python3 -m pytest tests/ -v
```

### Deploy to AWS

```bash
./deploy.sh
```

## 📊 Monitoring

View Lambda logs:

```bash
aws logs tail /aws/lambda/trustchain-agent-orchestrator --follow
```

View API Gateway logs:

```bash
aws logs tail /aws/apigateway/TrustChainApi --follow
```

## 🧹 Cleanup

Remove all AWS resources:

```bash
cd infrastructure
cdk destroy
```

## 💰 Cost Estimation

For testing/development:

- DynamoDB: ~$1-5/month
- Lambda: Free tier covers most testing
- API Gateway: ~$3.50 per million requests
- S3: ~$0.023 per GB/month
- CloudWatch: ~$0.50 per GB

**Estimated monthly cost: $5-15**

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request

## 📝 License

MIT License

## 🆘 Support

- Check [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for deployment issues
- Check [LOCAL_TESTING_GUIDE.md](LOCAL_TESTING_GUIDE.md) for local testing
- Review CloudWatch logs for runtime errors
- See [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) for current status

## 🎯 Next Steps

1. **Local Testing**: Follow [LOCAL_TESTING_GUIDE.md](LOCAL_TESTING_GUIDE.md)
2. **AWS Deployment**: Follow [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)
3. **Add Sample Data**: Populate DynamoDB tables
4. **Configure Monitoring**: Set up CloudWatch alarms
5. **Production Deployment**: Deploy UI to S3 + CloudFront
