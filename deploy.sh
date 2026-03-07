#!/bin/bash

# TrustChain Deployment Script
# This script automates the deployment process

set -e  # Exit on error

echo "🚀 TrustChain Deployment Script"
echo "================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check prerequisites
echo "📋 Checking prerequisites..."

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    echo -e "${RED}❌ AWS CLI not found. Please install it first.${NC}"
    echo "Visit: https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html"
    exit 1
fi
echo -e "${GREEN}✓ AWS CLI installed${NC}"

# Check AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}❌ AWS credentials not configured.${NC}"
    echo "Run: aws configure"
    exit 1
fi
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo -e "${GREEN}✓ AWS credentials configured (Account: $ACCOUNT_ID)${NC}"

# Check Node.js
if ! command -v node &> /dev/null; then
    echo -e "${RED}❌ Node.js not found. Please install Node.js 16 or later.${NC}"
    exit 1
fi
NODE_VERSION=$(node --version)
echo -e "${GREEN}✓ Node.js installed ($NODE_VERSION)${NC}"

# Check CDK
if ! command -v cdk &> /dev/null; then
    echo -e "${YELLOW}⚠ AWS CDK not found. Installing...${NC}"
    npm install -g aws-cdk
fi
CDK_VERSION=$(cdk --version)
echo -e "${GREEN}✓ AWS CDK installed ($CDK_VERSION)${NC}"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 not found. Please install Python 3.11 or later.${NC}"
    exit 1
fi
PYTHON_VERSION=$(python3 --version)
echo -e "${GREEN}✓ Python installed ($PYTHON_VERSION)${NC}"

echo ""
echo "📦 Installing dependencies..."

# Install Python dependencies
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate
echo "Installing Python packages..."
pip install -q -r requirements.txt
pip install -q -r infrastructure/requirements.txt

echo -e "${GREEN}✓ Python dependencies installed${NC}"

echo ""
echo "🏗️  Deploying AWS infrastructure..."
echo "This may take 5-10 minutes..."
echo ""

cd infrastructure

# Bootstrap CDK if needed
if ! aws cloudformation describe-stacks --stack-name CDKToolkit &> /dev/null; then
    echo "Bootstrapping CDK (first time only)..."
    cdk bootstrap aws://$ACCOUNT_ID/ap-south-1
fi

# Deploy stack
echo "Deploying TrustChain stack..."
cdk deploy --require-approval never --outputs-file outputs.json

if [ $? -ne 0 ]; then
    echo -e "${RED}❌ Deployment failed${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Infrastructure deployed successfully${NC}"

# Extract outputs
if [ -f outputs.json ]; then
    API_ENDPOINT=$(cat outputs.json | grep -o '"ApiEndpoint"[^,]*' | cut -d'"' -f4)
    echo ""
    echo "📝 Deployment outputs:"
    echo "API Endpoint: $API_ENDPOINT"
fi

cd ..

# Get API key
echo ""
echo "🔑 Retrieving API key..."
API_KEY=$(aws apigateway get-api-keys --include-values --query "items[?name=='trustchain-api-key'].value" --output text)

if [ -z "$API_KEY" ]; then
    echo -e "${YELLOW}⚠ Could not retrieve API key automatically${NC}"
    echo "Please run manually:"
    echo "aws apigateway get-api-keys --include-values --query \"items[?name=='trustchain-api-key'].value\" --output text"
else
    echo -e "${GREEN}✓ API key retrieved${NC}"
fi

# Configure UI
echo ""
echo "⚙️  Configuring web UI..."

cd ui

if [ ! -f .env ]; then
    cp .env.example .env
    
    if [ ! -z "$API_ENDPOINT" ] && [ ! -z "$API_KEY" ]; then
        # Remove /v1 from endpoint if present
        API_BASE_URL=$(echo $API_ENDPOINT | sed 's/\/v1$//')
        
        # Update .env file
        sed -i.bak "s|REACT_APP_API_URL=.*|REACT_APP_API_URL=$API_BASE_URL|" .env
        sed -i.bak "s|REACT_APP_API_KEY=.*|REACT_APP_API_KEY=$API_KEY|" .env
        rm .env.bak
        
        echo -e "${GREEN}✓ .env file configured${NC}"
    else
        echo -e "${YELLOW}⚠ Please manually update ui/.env with your API endpoint and key${NC}"
    fi
else
    echo -e "${YELLOW}⚠ .env file already exists, skipping configuration${NC}"
fi

# Install UI dependencies
if [ ! -d "node_modules" ]; then
    echo ""
    echo "📦 Installing UI dependencies..."
    npm install
    echo -e "${GREEN}✓ UI dependencies installed${NC}"
fi

cd ..

echo ""
echo "✅ Deployment complete!"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📋 Summary"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "API Endpoint: $API_ENDPOINT"
echo "API Key: $API_KEY"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 Next Steps"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "1. Start the web UI:"
echo "   cd ui && npm start"
echo ""
echo "2. Open browser to: http://localhost:3000"
echo ""
echo "3. Test with a product URL:"
echo "   https://www.amazon.in/dp/B08L5TNJHG"
echo ""
echo "4. View logs:"
echo "   aws logs tail /aws/lambda/trustchain-agent-orchestrator --follow"
echo ""
echo "5. When done testing, cleanup:"
echo "   cd infrastructure && cdk destroy"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
