# TrustChain Setup Guide

This guide will help you set up the TrustChain development environment and deploy the infrastructure to AWS.

## Prerequisites

Before you begin, ensure you have:

1. **Python 3.11 or higher**

   ```bash
   python3 --version
   ```

2. **AWS CLI configured**

   ```bash
   aws configure
   ```

   You'll need:
   - AWS Access Key ID
   - AWS Secret Access Key
   - Default region (recommend: ap-south-1 for India)

3. **AWS CDK CLI** (optional, will be installed via pip)

   ```bash
   npm install -g aws-cdk
   ```

4. **Git** (for version control)

## Quick Start

### 1. Clone and Setup

```bash
# Run the setup script
bash setup.sh
```

This script will:

- Check Python version
- Create virtual environment
- Install all dependencies
- Install infrastructure dependencies

### 2. Activate Virtual Environment

```bash
source venv/bin/activate  # On Linux/Mac
# OR
venv\Scripts\activate  # On Windows
```

### 3. Configure Environment

Copy the example environment file and update with your values:

```bash
cp .env.example .env
```

Edit `.env` and set:

- `AWS_ACCOUNT_ID`: Your AWS account ID
- Other settings as needed (defaults should work for most cases)

### 4. Bootstrap AWS CDK (First Time Only)

```bash
cd infrastructure
cdk bootstrap
```

This creates the necessary S3 bucket and IAM roles for CDK deployments.

### 5. Deploy Infrastructure

```bash
# Preview changes
cdk diff

# Deploy
cdk deploy
```

This will create:

- 4 DynamoDB tables
- 2 S3 buckets
- IAM roles for Lambda functions
- CloudWatch log groups

**Note**: Deployment takes ~5-10 minutes.

## Project Structure

```
trustchain/
├── src/                    # Source code
│   ├── agent/             # Agent orchestrator
│   ├── tools/             # Verification tools
│   └── shared/            # Shared utilities and models
├── infrastructure/         # AWS CDK infrastructure
├── tests/                 # Test suite
├── docs/                  # Documentation
├── requirements.txt       # Python dependencies
├── setup.sh              # Setup script
├── Makefile              # Common commands
└── README.md             # Project overview
```

## Development Workflow

### Running Tests

```bash
# All tests
make test

# Unit tests only
make test-unit

# Property-based tests only
make test-property

# With coverage
make coverage
```

### Code Quality

```bash
# Format code
make format

# Lint code
make lint
```

### Infrastructure Management

```bash
# Deploy changes
make deploy

# Destroy infrastructure (WARNING: deletes all data)
make destroy
```

## Verification

After deployment, verify the infrastructure:

### 1. Check DynamoDB Tables

```bash
aws dynamodb list-tables --region ap-south-1
```

You should see:

- trustchain-verification-results
- trustchain-seller-database
- trustchain-product-database
- trustchain-fraud-patterns

### 2. Check S3 Buckets

```bash
aws s3 ls
```

You should see:

- trustchain-product-images-{account-id}
- trustchain-training-data-{account-id}

### 3. Check IAM Roles

```bash
aws iam list-roles --query 'Roles[?contains(RoleName, `trustchain`)].RoleName'
```

You should see:

- trustchain-lambda-base-role
- trustchain-agent-orchestrator-role
- trustchain-image-analyzer-role
- trustchain-text-analyzer-role

## Next Steps

After infrastructure is deployed:

1. **Implement Lambda Functions**: Start with task 2 (URL Parser)
2. **Write Tests**: Follow TDD approach
3. **Deploy Functions**: Package and deploy Lambda functions
4. **Test End-to-End**: Verify complete verification flow

## Troubleshooting

### Python Version Issues

If you get Python version errors:

```bash
# Install Python 3.11 (Ubuntu/Debian)
sudo apt update
sudo apt install python3.11 python3.11-venv

# Use specific Python version
python3.11 -m venv venv
```

### AWS Credentials Issues

If AWS commands fail:

```bash
# Check credentials
aws sts get-caller-identity

# Reconfigure if needed
aws configure
```

### CDK Bootstrap Issues

If bootstrap fails:

```bash
# Check you have required permissions
aws iam get-user

# Bootstrap with explicit account/region
cdk bootstrap aws://ACCOUNT-ID/REGION
```

### Deployment Failures

If deployment fails:

```bash
# Check CloudFormation events
aws cloudformation describe-stack-events --stack-name TrustChainStack

# View CDK output
cd infrastructure
cdk deploy --verbose
```

## Cost Management

### Estimated Costs

For development (low usage):

- DynamoDB: ~$1-5/month (on-demand)
- S3: ~$1-2/month (minimal storage)
- CloudWatch: ~$1/month (logs)
- **Total**: ~$3-8/month

For production (10K verifications/day):

- See ARCHITECTURE.md for detailed breakdown
- **Total**: ~$390/month (~₹1.30 per verification)

### Cost Optimization Tips

1. **Use Free Tier**: AWS Free Tier covers many services for 12 months
2. **Delete Unused Resources**: Run `make destroy` when not in use
3. **Monitor Costs**: Set up AWS Budgets alerts
4. **Optimize Lambda**: Right-size memory allocation

## Getting Help

- **Documentation**: See README.md and ARCHITECTURE.md
- **Issues**: Check GitHub issues
- **AWS Support**: Use AWS Support Center for infrastructure issues

## Clean Up

To remove all infrastructure and avoid charges:

```bash
make destroy
```

**Warning**: This deletes all data permanently!

## Additional Resources

- [AWS CDK Documentation](https://docs.aws.amazon.com/cdk/)
- [AWS Lambda Best Practices](https://docs.aws.amazon.com/lambda/latest/dg/best-practices.html)
- [Amazon Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [DynamoDB Best Practices](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html)
