# TrustChain Infrastructure

This directory contains AWS CDK infrastructure code for TrustChain.

## Architecture Overview

The infrastructure includes:

### DynamoDB Tables

- **verification_results**: Stores completed verification results with 90-day TTL
- **seller_database**: Known sellers with reputation data
- **product_database**: Known products with authenticity data
- **fraud_patterns**: Identified fraud patterns for fast lookup

### S3 Buckets

- **product-images**: Stores product images (archived to Glacier after 90 days)
- **training-data**: Stores data for ML model training (versioned)

### IAM Roles

- **lambda-base-role**: Base execution role for Lambda functions
- **agent-orchestrator-role**: Role with Bedrock and Lambda invocation permissions
- **image-analyzer-role**: Role with Rekognition permissions
- **text-analyzer-role**: Role with Comprehend permissions

All roles have DynamoDB and S3 access with least privilege principles.

### CloudWatch Log Groups

Log groups for all Lambda functions with 30-day retention:

- `/aws/lambda/trustchain-agent-orchestrator`
- `/aws/lambda/trustchain-url-parser`
- `/aws/lambda/trustchain-web-scraper`
- `/aws/lambda/trustchain-image-analyzer`
- `/aws/lambda/trustchain-text-analyzer`
- `/aws/lambda/trustchain-price-checker`
- `/aws/lambda/trustchain-seller-analyzer`
- `/aws/lambda/trustchain-cross-platform-search`
- `/aws/lambda/trustchain-govt-data-verifier`
- `/aws/lambda/trustchain-score-aggregator`

## Prerequisites

1. AWS CLI configured with appropriate credentials
2. AWS CDK CLI installed: `npm install -g aws-cdk`
3. Python 3.11+
4. Virtual environment activated

## Deployment

### First Time Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Bootstrap CDK (only needed once per account/region):

```bash
cdk bootstrap
```

### Deploy Infrastructure

Deploy the stack:

```bash
cdk deploy
```

View changes before deploying:

```bash
cdk diff
```

### Destroy Infrastructure

To remove all resources:

```bash
cdk destroy
```

**Warning**: This will delete all data in DynamoDB tables and S3 buckets (unless retention policies prevent it).

## Configuration

Set the AWS account and region in `cdk.json` context or via environment variables:

```bash
export CDK_DEFAULT_ACCOUNT=123456789012
export CDK_DEFAULT_REGION=ap-south-1
```

## Cost Estimation

Estimated monthly costs (assuming 10,000 verifications/day):

- **DynamoDB**: ~$50 (on-demand pricing)
- **S3**: ~$20 (storage + requests)
- **Lambda**: ~$100 (compute time)
- **Bedrock**: ~$150 (Claude 3 Sonnet usage)
- **Rekognition**: ~$45 (image analysis)
- **Comprehend**: ~$15 (text analysis)
- **CloudWatch**: ~$10 (logs + metrics)

**Total**: ~$390/month for 300K verifications (~₹1.30 per verification)

## Security

- All data encrypted at rest (DynamoDB and S3)
- All data encrypted in transit (TLS 1.3)
- IAM roles follow least privilege principle
- No public access to S3 buckets
- CloudWatch logs for audit trail

## Monitoring

After deployment, monitor the stack via:

- CloudWatch Logs: `/aws/lambda/trustchain-*`
- CloudWatch Metrics: Lambda invocations, errors, duration
- DynamoDB Metrics: Read/write capacity, throttles
- S3 Metrics: Storage size, request count

## Troubleshooting

### CDK Bootstrap Issues

If bootstrap fails, ensure you have appropriate IAM permissions:

- `cloudformation:*`
- `s3:*`
- `iam:*`
- `ssm:*`

### Deployment Failures

Check CloudFormation console for detailed error messages:

```bash
aws cloudformation describe-stack-events --stack-name TrustChainStack
```

### Resource Limits

If you hit AWS service limits (e.g., Lambda concurrent executions), request limit increases via AWS Support.
