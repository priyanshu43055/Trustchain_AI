# TrustChain AWS Architecture Diagram

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           CLIENT LAYER                                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                      │
│  │   Web UI     │  │   Mobile     │  │  ONDC        │                      │
│  │  (S3+CF)     │  │   Apps       │  │  Integration │                      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘                      │
└─────────┼──────────────────┼──────────────────┼────────────────────────────┘
          │                  │                  │
          └──────────────────┴──────────────────┘
                             │
┌────────────────────────────┼────────────────────────────────────────────────┐
│                    API GATEWAY LAYER                                         │
│                             │                                                │
│  ┌──────────────────────────▼────────────────────────────┐                 │
│  │  Amazon API Gateway                                    │                 │
│  │  • POST /api/v1/verify                                 │                 │
│  │  • Authentication (API Keys)                           │                 │
│  │  • Rate Limiting (1000 req/min)                        │                 │
│  │  • Request Validation                                  │                 │
│  │  • CORS Configuration                                  │                 │
│  └──────────────────────────┬────────────────────────────┘                 │
└─────────────────────────────┼──────────────────────────────────────────────┘
                              │
┌─────────────────────────────┼──────────────────────────────────────────────┐
│                    ORCHESTRATION LAYER                                       │
│                              │                                               │
│  ┌───────────────────────────▼──────────────────────────┐                  │
│  │  Agent Orchestrator Lambda                            │                  │
│  │  • Receives verification requests                     │                  │
│  │  • Manages agent loop                                 │                  │
│  │  • Coordinates tool execution                         │                  │
│  │  • Handles state management                           │                  │
│  │  • Timeout handling (30s max)                         │                  │
│  └───────────────┬──────────────────────┬────────────────┘                  │
│                  │                      │                                    │
│                  ▼                      ▼                                    │
│  ┌───────────────────────┐  ┌──────────────────────────┐                   │
│  │  Amazon Bedrock       │  │  Tool Invocation         │                   │
│  │  (Claude 3 Sonnet)    │  │  Dispatcher              │                   │
│  │  • Agent Planning     │  │  • Routes to Lambda      │                   │
│  │  • Reasoning          │  │  • Parallel execution    │                   │
│  │  • Explanation Gen    │  │  • Result aggregation    │                   │
│  └───────────────────────┘  └──────────┬───────────────┘                   │
└──────────────────────────────────────────┼─────────────────────────────────┘
                                           │
┌──────────────────────────────────────────┼─────────────────────────────────┐
│                    VERIFICATION TOOLS LAYER (Lambda Functions)               │
│                                           │                                  │
│  ┌────────────────────────────────────────┴──────────────────────────────┐ │
│  │                                                                         │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                │ │
│  │  │ URL Parser   │  │ Web Scraper  │  │ Image        │                │ │
│  │  │ Lambda       │  │ Lambda       │  │ Analyzer     │                │ │
│  │  │              │  │ • Requests   │  │ Lambda       │                │ │
│  │  │              │  │ • BS4        │  │              │                │ │
│  │  └──────────────┘  └──────┬───────┘  └──────┬───────┘                │ │
│  │                            │                  │                        │ │
│  │  ┌──────────────┐  ┌──────▼───────┐  ┌──────▼───────┐                │ │
│  │  │ Text         │  │ Price        │  │ Cross-       │                │ │
│  │  │ Analyzer     │  │ Anomaly      │  │ Platform     │                │ │
│  │  │ Lambda       │  │ Detector     │  │ Search       │                │ │
│  │  │              │  │ Lambda       │  │ Lambda       │                │ │
│  │  └──────┬───────┘  └──────┬───────┘  └──────────────┘                │ │
│  │         │                  │                                           │ │
│  │  ┌──────▼───────┐  ┌──────▼───────┐  ┌──────────────┐                │ │
│  │  │ Govt Data    │  │ Seller       │  │ Score        │                │ │
│  │  │ Verifier     │  │ Reputation   │  │ Aggregator   │                │ │
│  │  │ Lambda       │  │ Analyzer     │  │ Lambda       │                │ │
│  │  │              │  │ Lambda       │  │              │                │ │
│  │  └──────┬───────┘  └──────┬───────┘  └──────────────┘                │ │
│  │         │                  │                                           │ │
│  └─────────┼──────────────────┼───────────────────────────────────────────┘ │
└────────────┼──────────────────┼─────────────────────────────────────────────┘
             │                  │
┌────────────┼──────────────────┼─────────────────────────────────────────────┐
│                    AWS AI/ML SERVICES LAYER                                  │
│             │                  │                                             │
│  ┌──────────▼────────┐  ┌──────▼──────────┐  ┌──────────────────┐          │
│  │  Amazon           │  │  Amazon         │  │  Amazon          │          │
│  │  Rekognition      │  │  Comprehend     │  │  SageMaker       │          │
│  │  • DetectLabels   │  │  • Sentiment    │  │  • Anomaly       │          │
│  │  • DetectText     │  │  • Entities     │  │    Detection     │          │
│  │  • Custom Labels  │  │  • Custom       │  │  • Price Model   │          │
│  │  • Image Quality  │  │    Classifier   │  │  • Seller Model  │          │
│  └───────────────────┘  └─────────────────┘  └──────────────────┘          │
└──────────────────────────────────────────────────────────────────────────────┘
             │                  │                  │
┌────────────┼──────────────────┼──────────────────┼───────────────────────────┐
│                    DATA STORAGE LAYER                                         │
│             │                  │                  │                           │
│  ┌──────────▼──────────────────▼──────────────────▼─────────────┐            │
│  │  Amazon DynamoDB                                              │            │
│  │  ┌─────────────────────┐  ┌─────────────────────┐            │            │
│  │  │ verification_results│  │ seller_database     │            │            │
│  │  │ • request_id (PK)   │  │ • seller_id (PK)    │            │            │
│  │  │ • url               │  │ • platform (SK)     │            │            │
│  │  │ • scores            │  │ • reputation_score  │            │            │
│  │  │ • evidence          │  │ • red_flags         │            │            │
│  │  │ • timestamp         │  │ • account_age       │            │            │
│  │  └─────────────────────┘  └─────────────────────┘            │            │
│  │  ┌─────────────────────┐  ┌─────────────────────┐            │            │
│  │  │ product_database    │  │ fraud_patterns      │            │            │
│  │  │ • product_id (PK)   │  │ • pattern_id (PK)   │            │            │
│  │  │ • platform (SK)     │  │ • pattern_type      │            │            │
│  │  │ • authenticity      │  │ • indicators        │            │            │
│  │  │ • price_history     │  │ • confidence        │            │            │
│  │  └─────────────────────┘  └─────────────────────┘            │            │
│  └───────────────────────────────────────────────────────────────┘            │
│                                                                                │
│  ┌────────────────────────────────────────────────────────────────┐           │
│  │  Amazon S3                                                      │           │
│  │  ┌──────────────────────┐  ┌──────────────────────┐            │           │
│  │  │ product-images/      │  │ training-data/       │            │           │
│  │  │ • Scraped images     │  │ • Model training     │            │           │
│  │  │ • Analysis cache     │  │ • Labeled datasets   │            │           │
│  │  │ • Encrypted at rest  │  │ • Feature data       │            │           │
│  │  └──────────────────────┘  └──────────────────────┘            │           │
│  │  ┌──────────────────────┐                                      │           │
│  │  │ web-ui/              │                                      │           │
│  │  │ • React app          │                                      │           │
│  │  │ • Static assets      │                                      │           │
│  │  └──────────────────────┘                                      │           │
│  └────────────────────────────────────────────────────────────────┘           │
└────────────────────────────────────────────────────────────────────────────────┘
             │
┌────────────┼────────────────────────────────────────────────────────────────┐
│                    MONITORING & SECURITY LAYER                               │
│             │                                                                │
│  ┌──────────▼──────────────────────────────────────────────────┐            │
│  │  Amazon CloudWatch                                           │            │
│  │  • Logs (all Lambda functions)                               │            │
│  │  • Metrics (latency, errors, invocations)                    │            │
│  │  • Dashboards (real-time monitoring)                         │            │
│  │  • Alarms (error thresholds, latency spikes)                 │            │
│  │  • X-Ray Tracing (distributed tracing)                       │            │
│  └──────────────────────────────────────────────────────────────┘            │
│                                                                               │
│  ┌──────────────────────────────────────────────────────────────┐            │
│  │  AWS IAM                                                      │            │
│  │  • Lambda execution roles (least privilege)                  │            │
│  │  • API Gateway authorization                                 │            │
│  │  • Service-to-service permissions                            │            │
│  └──────────────────────────────────────────────────────────────┘            │
│                                                                               │
│  ┌──────────────────────────────────────────────────────────────┐            │
│  │  AWS Secrets Manager                                          │            │
│  │  • API keys (external services)                              │            │
│  │  • Database credentials                                       │            │
│  │  • Government API tokens                                      │            │
│  └──────────────────────────────────────────────────────────────┘            │
│                                                                               │
│  ┌──────────────────────────────────────────────────────────────┐            │
│  │  Amazon CloudFront                                            │            │
│  │  • CDN for Web UI                                             │            │
│  │  • HTTPS/TLS 1.3                                              │            │
│  │  • Edge caching                                               │            │
│  └──────────────────────────────────────────────────────────────┘            │
└───────────────────────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────────────────────┐
│                    EXTERNAL INTEGRATIONS                                      │
│                                                                               │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐           │
│  │  E-commerce      │  │  Government      │  │  External        │           │
│  │  Platforms       │  │  APIs            │  │  Price APIs      │           │
│  │  • Amazon.in     │  │  • FSSAI         │  │  • Market data   │           │
│  │  • Flipkart      │  │  • BIS           │  │  • Price history │           │
│  │  • Meesho        │  │  • Trademark     │  │                  │           │
│  │  • Indiamart     │  │  • GST           │  │                  │           │
│  │  • ONDC          │  │                  │  │                  │           │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘           │
└───────────────────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Client Layer
- **Web UI**: React SPA hosted on S3 + CloudFront
- **Mobile Apps**: Native/hybrid apps for iOS/Android
- **ONDC Integration**: API integration for ONDC platforms

### 2. API Gateway Layer
- **Amazon API Gateway**: RESTful API endpoint
  - Authentication: API key-based
  - Rate limiting: 1000 requests/min per key
  - Request validation and CORS

### 3. Orchestration Layer
- **Agent Orchestrator Lambda**: Main coordination logic
  - Python 3.11 runtime
  - Memory: 1024 MB
  - Timeout: 30 seconds
- **Amazon Bedrock (Claude 3)**: LLM for planning and reasoning
- **Tool Dispatcher**: Routes requests to verification tools

### 4. Verification Tools Layer (9 Lambda Functions)
1. **URL Parser**: Extract platform and product IDs
2. **Web Scraper**: Fetch product data (requests + BeautifulSoup)
3. **Image Analyzer**: Visual authenticity checks (Rekognition)
4. **Text Analyzer**: Fraud pattern detection (Comprehend)
5. **Price Anomaly Detector**: Price comparison (SageMaker)
6. **Cross-Platform Search**: Multi-platform verification
7. **Govt Data Verifier**: Certification checks (FSSAI, BIS)
8. **Seller Reputation Analyzer**: Behavioral analysis
9. **Score Aggregator**: Weighted scoring

### 5. AI/ML Services Layer
- **Amazon Rekognition**: Image analysis
  - DetectLabels, DetectText, Custom Labels
- **Amazon Comprehend**: Text analysis
  - Sentiment, Entity extraction, Custom classifier
- **Amazon SageMaker**: Custom ML models
  - Price anomaly detection
  - Seller behavior analysis

### 6. Data Storage Layer
- **DynamoDB Tables** (4 tables):
  - verification_results: Completed verifications
  - seller_database: Seller reputation data
  - product_database: Product authenticity data
  - fraud_patterns: Known fraud patterns
- **S3 Buckets** (3 buckets):
  - product-images: Scraped images
  - training-data: ML training datasets
  - web-ui: Static web assets

### 7. Monitoring & Security Layer
- **CloudWatch**: Logs, metrics, dashboards, alarms, X-Ray tracing
- **IAM**: Role-based access control (least privilege)
- **Secrets Manager**: Secure credential storage
- **CloudFront**: CDN with TLS 1.3

### 8. External Integrations
- **E-commerce Platforms**: Amazon, Flipkart, Meesho, Indiamart, ONDC
- **Government APIs**: FSSAI, BIS, Trademark, GST
- **Price APIs**: Market data and price history

## Data Flow

1. **User Request** → API Gateway → Agent Orchestrator Lambda
2. **Agent Planning** → Bedrock (Claude) decides which tools to invoke
3. **Tool Execution** → Multiple Lambda functions execute in parallel
4. **AI Analysis** → Rekognition, Comprehend, SageMaker process data
5. **Data Storage** → Results stored in DynamoDB, images in S3
6. **Agent Reasoning** → Bedrock synthesizes evidence and generates explanation
7. **Response** → API Gateway returns trust scores and explanation to user

## Security Features

- **Encryption**: TLS 1.3 in transit, AES-256 at rest
- **Authentication**: API key-based with rate limiting
- **IAM**: Least privilege roles for all services
- **Secrets**: Stored in AWS Secrets Manager
- **Monitoring**: CloudWatch logs and alarms
- **Compliance**: Indian data protection regulations

## Scalability Features

- **Serverless**: Auto-scaling Lambda functions
- **Parallel Execution**: Tools run concurrently
- **Caching**: DynamoDB for fast lookups, CloudFront for CDN
- **Rate Limiting**: API Gateway throttling
- **Regional**: Deployed in ap-south-1 (Mumbai) for low latency

## Cost Optimization

- **Lambda**: Pay per invocation
- **DynamoDB**: On-demand pricing
- **S3**: Lifecycle policies for old data
- **Caching**: Reduces redundant API calls
- **Bedrock**: Efficient prompt engineering

## Estimated Monthly Costs (at scale)

- Lambda: $200-300 (100K verifications/day)
- DynamoDB: $100-150
- S3: $50-75
- Bedrock: $400-500
- Rekognition: $150-200
- Comprehend: $100-150
- SageMaker: $200-250
- API Gateway: $50-75
- CloudWatch: $50-75
- **Total**: ~$1,300-1,800/month

**Per-verification cost**: ~₹1.50-2.00 (within target of ₹2)
