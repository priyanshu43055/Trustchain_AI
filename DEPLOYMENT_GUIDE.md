# TrustChain Deployment Guide

This guide walks you through deploying TrustChain infrastructure to AWS and running the web UI for manual testing.

## Prerequisites

Before starting, ensure you have:

1. **AWS Account** with appropriate permissions
2. **AWS CLI** installed and configured
3. **Node.js** (v16 or later) and npm installed
4. **Python 3.11** installed
5. **AWS CDK** installed globally

## Step 1: Install AWS CLI and Configure

### Install AWS CLI

**On Linux:**

```bash
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install
```

**On macOS:**

```bash
brew install awscli
```

**Verify installation:**

```bash
aws --version
```

### Configure AWS Credentials

```bash
aws configure
```

You'll be prompted for:

- AWS Access Key ID
- AWS Secret Access Key
- Default region (use `ap-south-1` for India)
- Default output format (use `json`)

**Verify configuration:**

```bash
aws sts get-caller-identity
```

This should display your AWS account ID and user information.

## Step 2: Install AWS CDK

```bash
npm install -g aws-cdk
```

**Verify installation:**

```bash
cdk --version
```

## Step 3: Bootstrap AWS CDK (First Time Only)

If this is your first time using CDK in your AWS account/region:

```bash
cd infrastructure
cdk bootstrap aws://YOUR-ACCOUNT-ID/ap-south-1
```

Replace `YOUR-ACCOUNT-ID` with your actual AWS account ID (from Step 1).

## Step 4: Install Python Dependencies

### Install main project dependencies:

```bash
# From project root
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Install CDK dependencies:

```bash
cd infrastructure
pip install -r requirements.txt
cd ..
```

## Step 5: Review and Deploy Infrastructure

### Review what will be deployed:

```bash
cd infrastructure
cdk synth
```

This generates CloudFormation template. Review the output to see what resources will be created.

### Deploy to AWS:

```bash
cdk deploy
```

You'll see a summary of resources to be created:

- DynamoDB tables (4 tables)
- S3 buckets (2 buckets)
- IAM roles (4 roles)
- CloudWatch log groups (10 log groups)
- Lambda function (1 function)
- API Gateway (1 API with endpoints)

**Type 'y' to confirm deployment.**

Deployment takes 5-10 minutes. You'll see progress updates.

### Save Important Outputs

After deployment completes, CDK will output important values. **Save these:**

```
Outputs:
TrustChainStack.ApiEndpoint = https://xxxxxxxxxx.execute-api.ap-south-1.amazonaws.com/v1
TrustChainStack.ApiKeyId = xxxxxxxxxx
```

## Step 6: Get Your API Key

The API key is created but you need to retrieve its value:

```bash
aws apigateway get-api-keys --include-values --query "items[?name=='trustchain-api-key'].value" --output text
```

**Save this API key** - you'll need it for the UI configuration.

## Step 7: Configure the Web UI

### Navigate to UI directory:

```bash
cd ui
```

### Create environment file:

```bash
cp .env.example .env
```

### Edit .env file:

```bash
nano .env  # or use your preferred editor
```

Update with your values:

```env
REACT_APP_API_URL=https://xxxxxxxxxx.execute-api.ap-south-1.amazonaws.com
REACT_APP_API_KEY=your-api-key-from-step-6
```

**Important:**

- Remove `/v1` from the API URL (the app adds `/api/v1/verify`)
- Use the actual API key value from Step 6

## Step 8: Install UI Dependencies

```bash
npm install
```

This installs React and all required packages. Takes 2-3 minutes.

## Step 9: Start the Development Server

```bash
npm start
```

The UI will automatically open in your browser at `http://localhost:3000`

If it doesn't open automatically:

```bash
open http://localhost:3000  # macOS
xdg-open http://localhost:3000  # Linux
```

## Step 10: Test the Application

### Test 1: Valid Amazon India URL

1. In the UI, enter:

   ```
   https://www.amazon.in/dp/B08L5TNJHG
   ```

2. Click "Verify"

3. You should see:
   - Loading spinner
   - After 5-15 seconds: verification results
   - Product and seller trust scores
   - Risk level indicator
   - Explanation
   - Red flags (if any)
   - Recommendations

### Test 2: Valid Flipkart URL

```
https://www.flipkart.com/samsung-galaxy-m32/p/itm123456789
```

### Test 3: Language Switching

1. Click "हिंदी" button at the top
2. Verify a product URL
3. Results should be in Hindi

### Test 4: Invalid URL

```
https://invalid-website.com/product
```

Should show error message.

## Troubleshooting

### Issue: "Command 'cdk' not found"

**Solution:**

```bash
npm install -g aws-cdk
# Restart terminal
```

### Issue: "Unable to resolve AWS account"

**Solution:**

```bash
aws configure
# Re-enter your credentials
```

### Issue: CDK deployment fails with "Access Denied"

**Solution:** Your AWS user needs these permissions:

- CloudFormation full access
- IAM role creation
- DynamoDB table creation
- S3 bucket creation
- Lambda function creation
- API Gateway creation

Ask your AWS administrator to grant these permissions.

### Issue: UI shows "No response from server"

**Possible causes:**

1. **Wrong API URL in .env**
   - Check the URL matches CDK output
   - Ensure no trailing slash
   - Should be: `https://xxx.execute-api.ap-south-1.amazonaws.com`

2. **Wrong API Key**
   - Verify the key from Step 6
   - No extra spaces or quotes

3. **CORS issues**
   - Check browser console (F12)
   - API Gateway CORS should be configured automatically

4. **Lambda function not deployed**
   ```bash
   aws lambda list-functions --query "Functions[?FunctionName=='trustchain-agent-orchestrator']"
   ```
   Should return function details.

### Issue: Lambda timeout errors

**Solution:** The orchestrator has 30-second timeout. If verification takes longer:

1. Check CloudWatch logs:
   ```bash
   aws logs tail /aws/lambda/trustchain-agent-orchestrator --follow
   ```
2. Look for errors in tool invocations

### Issue: npm install fails

**Solution:**

```bash
# Clear npm cache
npm cache clean --force

# Delete node_modules and package-lock.json
rm -rf node_modules package-lock.json

# Reinstall
npm install
```

### Issue: React app won't start

**Solution:**

```bash
# Check Node version (needs v16+)
node --version

# If too old, update Node.js
# Then try again
npm start
```

## Viewing Logs

### CloudWatch Logs for Lambda:

```bash
# View orchestrator logs
aws logs tail /aws/lambda/trustchain-agent-orchestrator --follow

# View specific tool logs
aws logs tail /aws/lambda/trustchain-url-parser --follow
aws logs tail /aws/lambda/trustchain-web-scraper --follow
```

### API Gateway Logs:

```bash
aws logs tail /aws/apigateway/TrustChainApi --follow
```

## Testing Without UI (Using curl)

If you want to test the API directly:

```bash
curl -X POST https://YOUR-API-URL.execute-api.ap-south-1.amazonaws.com/api/v1/verify \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: YOUR-API-KEY" \
  -d '{
    "url": "https://www.amazon.in/dp/B08L5TNJHG",
    "language": "en"
  }'
```

## Cleanup (When Done Testing)

To avoid AWS charges, delete all resources:

```bash
cd infrastructure
cdk destroy
```

Type 'y' to confirm. This removes:

- All Lambda functions
- API Gateway
- DynamoDB tables (data will be lost!)
- S3 buckets (must be empty first)
- IAM roles
- CloudWatch logs

**Note:** Some resources like S3 buckets with data may need manual deletion.

## Cost Estimation

For testing/development usage:

- **DynamoDB**: ~$1-5/month (on-demand pricing)
- **Lambda**: Free tier covers most testing (1M requests/month free)
- **API Gateway**: ~$3.50 per million requests
- **S3**: ~$0.023 per GB/month
- **CloudWatch Logs**: ~$0.50 per GB ingested

**Estimated monthly cost for light testing: $5-15**

## Next Steps After Successful Testing

1. **Add sample data to DynamoDB** for price checking and seller analysis
2. **Configure AWS Secrets Manager** for API keys
3. **Set up CloudWatch alarms** for monitoring
4. **Deploy UI to S3 + CloudFront** for production
5. **Configure custom domain** for API Gateway
6. **Enable AWS X-Ray** for distributed tracing
7. **Set up CI/CD pipeline** for automated deployments

## Support

If you encounter issues:

1. Check CloudWatch logs (see "Viewing Logs" section)
2. Verify all prerequisites are installed
3. Ensure AWS credentials have sufficient permissions
4. Check the IMPLEMENTATION_STATUS.md for architecture details

## Quick Reference Commands

```bash
# Deploy infrastructure
cd infrastructure && cdk deploy

# Get API key
aws apigateway get-api-keys --include-values --query "items[?name=='trustchain-api-key'].value" --output text

# Start UI
cd ui && npm start

# View logs
aws logs tail /aws/lambda/trustchain-agent-orchestrator --follow

# Destroy infrastructure
cd infrastructure && cdk destroy
```
