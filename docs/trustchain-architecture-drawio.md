# TrustChain Architecture - draw.io Instructions

## Quick Steps:

1. Go to https://app.diagrams.net/
2. Create a new diagram
3. Use AWS shape library (More Shapes → AWS Architecture)
4. Follow the layout below

## Architecture Layout:

### Top Layer (Client)
- Users icon
- Web UI (S3 + CloudFront)
- Mobile Apps
- ONDC Integration

### API Layer
- API Gateway (with auth, rate limiting)

### Orchestration Layer
- Agent Orchestrator Lambda
- Amazon Bedrock (Claude 3)

### Verification Tools Layer (9 Lambda functions)
- URL Parser
- Web Scraper
- Image Analyzer
- Text Analyzer
- Price Checker
- Cross-Platform Search
- Govt Data Verifier
- Seller Reputation Analyzer
- Score Aggregator

### AI/ML Services Layer
- Amazon Rekognition
- Amazon Comprehend
- Amazon SageMaker

### Data Storage Layer
- 4 DynamoDB tables
- 3 S3 buckets

### Monitoring & Security
- CloudWatch
- IAM
- Secrets Manager

### External Services
- E-commerce Platforms
- Government APIs
- Price APIs

## AWS Icons to Use:
- Lambda: Orange function icon
- Bedrock: Purple AI icon
- API Gateway: Pink gateway icon
- DynamoDB: Blue database icon
- S3: Green bucket icon
- Rekognition: Teal eye icon
- Comprehend: Teal document icon
- SageMaker: Teal brain icon
- CloudWatch: Orange monitoring icon
- IAM: Red lock icon
- Secrets Manager: Red key icon
- CloudFront: Purple CDN icon
