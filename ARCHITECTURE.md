# TrustChain Architecture

## Overview

TrustChain is an AI agent system that verifies product authenticity and seller trustworthiness for Indian e-commerce platforms. The system uses AWS services extensively and follows a serverless, event-driven architecture.

## High-Level Architecture

```
User → API Gateway → Agent Orchestrator (Lambda + Bedrock)
                            ↓
                    Verification Tools (Lambda)
                            ↓
                    AWS AI Services (Rekognition, Comprehend, SageMaker)
                            ↓
                    Data Storage (DynamoDB, S3)
```

## Components

### 1. Agent Orchestrator

- **Technology**: AWS Lambda (Python 3.11) + Amazon Bedrock (Claude 3 Sonnet)
- **Purpose**: Intelligent verification planning and reasoning
- **Responsibilities**:
  - Receive verification requests
  - Plan which tools to invoke based on URL and platform
  - Reason about tool results
  - Adapt strategy based on findings
  - Generate trust scores and explanations

### 2. Verification Tools

Independent Lambda functions for specific verification tasks:

- **URL Parser**: Extract platform and product identifiers
- **Web Scraper**: Fetch product page data
- **Image Analyzer**: Check image authenticity (Rekognition)
- **Text Analyzer**: Detect fraud patterns (Comprehend)
- **Price Checker**: Detect price anomalies
- **Seller Analyzer**: Check seller reputation
- **Cross-Platform Search**: Find product on other platforms
- **Govt Data Verifier**: Check certifications (FSSAI, BIS, Trademark)
- **Score Aggregator**: Compute final trust scores

### 3. Data Storage

#### DynamoDB Tables

- **verification_results**: Completed verifications (90-day TTL)
- **seller_database**: Known sellers with reputation data
- **product_database**: Known products with authenticity data
- **fraud_patterns**: Identified fraud patterns

#### S3 Buckets

- **product-images**: Product images (archived to Glacier after 90 days)
- **training-data**: ML training data (versioned)

### 4. AI/ML Services

- **Amazon Bedrock**: Claude 3 Sonnet for agent orchestration
- **Amazon Rekognition**: Image analysis, logo detection, text extraction
- **Amazon Comprehend**: Sentiment analysis, entity extraction, fraud detection
- **Amazon SageMaker**: Custom anomaly detection models (future)

## Data Flow

1. **Request Ingestion**
   - User submits product URL via API Gateway
   - Request validated and forwarded to Agent Orchestrator

2. **Agent Planning**
   - Agent Orchestrator initializes conversation with Claude
   - Claude analyzes URL and plans tool invocations

3. **Tool Execution**
   - Agent invokes verification tools (parallel where possible)
   - Tools execute and return results

4. **Iterative Reasoning**
   - Claude reasons about results
   - Decides if additional tools needed
   - Repeats until sufficient evidence gathered

5. **Score Computation**
   - Agent invokes score aggregator with all evidence
   - Claude generates explanation and recommendations

6. **Storage & Response**
   - Results stored in DynamoDB
   - Images stored in S3
   - Response returned to user

## Security

### Data Encryption

- **In Transit**: TLS 1.3 for all communications
- **At Rest**:
  - DynamoDB: AWS managed encryption
  - S3: SSE-S3 encryption

### Access Control

- IAM roles with least privilege for all Lambda functions
- Separate roles for different tool types
- No hardcoded credentials (IAM roles and Secrets Manager)

### Input Validation

- URL validation before processing
- Request payload size limits (10 KB)
- Sanitization of scraped data

## Scalability

### Serverless Architecture

- Lambda functions scale automatically
- DynamoDB on-demand pricing scales with load
- S3 scales infinitely

### Performance Optimizations

- Parallel tool execution where possible
- Caching (product cache: 24h, certification cache: 7 days)
- Lambda provisioned concurrency for critical functions

### Cost Optimization

- On-demand pricing for DynamoDB (no idle costs)
- S3 lifecycle policies (archive to Glacier after 90 days)
- Lambda memory optimization (512-1024 MB)

## Monitoring

### CloudWatch Logs

- All Lambda functions log to CloudWatch
- 30-day retention for cost optimization
- Structured logging for easy querying

### CloudWatch Metrics

- Lambda invocations, errors, duration
- DynamoDB read/write capacity, throttles
- S3 storage size, request count

### Alarms (Future)

- Error rate thresholds
- Latency thresholds
- Cost anomalies

## Deployment

### Infrastructure as Code

- AWS CDK (Python) for all infrastructure
- Version controlled in Git
- Reproducible deployments

### CI/CD (Future)

- GitHub Actions for automated testing
- Automated deployment on merge to main
- Blue-green deployments for zero downtime

## Cost Estimation

For 10,000 verifications/day (300K/month):

| Service            | Monthly Cost |
| ------------------ | ------------ |
| Lambda             | ~$100        |
| Bedrock (Claude 3) | ~$150        |
| Rekognition        | ~$45         |
| Comprehend         | ~$15         |
| DynamoDB           | ~$50         |
| S3                 | ~$20         |
| CloudWatch         | ~$10         |
| **Total**          | **~$390**    |

**Per verification cost**: ~₹1.30 (well under ₹2 target)

## Future Enhancements

### Phase 1 (Current)

- Core verification tools
- Basic agent orchestration
- DynamoDB and S3 storage

### Phase 2

- API Gateway integration
- Web UI (React)
- Multi-language support (Hindi)

### Phase 3

- Custom ML models (SageMaker)
- Real-time status updates (WebSocket)
- Advanced caching strategies

### Phase 4

- Mobile app integration
- Platform partnerships (ONDC)
- Advanced analytics dashboard
