# How to Test TrustChain - Complete Guide

This guide explains exactly how to test the TrustChain system, step by step.

## 🎯 Two Testing Options

### Option A: Local Testing (Easiest - Start Here!)

- ✅ No AWS account needed
- ✅ No deployment required
- ✅ Works in 5 minutes
- ❌ Uses mock data

### Option B: AWS Deployment (Full System)

- ✅ Real AWS services
- ✅ Complete functionality
- ❌ Requires AWS account
- ❌ Takes 15-20 minutes

---

## 🚀 Option A: Local Testing (Recommended First)

### Step 1: Install Python Dependencies

Open terminal in project root:

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate
# On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

**Expected output:** Packages installing, no errors

### Step 2: Start the API Server

In the same terminal:

```bash
python3 local_server.py
```

**Expected output:**

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚀 TrustChain Local Development Server
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

API running at: http://localhost:3001
Health check:   http://localhost:3001/health
Verify endpoint: POST http://localhost:3001/api/v1/verify
```

**Keep this terminal open!**

### Step 3: Configure the UI

Open a **new terminal** in project root:

```bash
cd ui

# Create environment file
cp .env.example .env
```

Edit `ui/.env` file (use any text editor):

```env
REACT_APP_API_URL=http://localhost:3001
REACT_APP_API_KEY=test-api-key
```

Save the file.

### Step 4: Install UI Dependencies

In the same terminal (ui directory):

```bash
npm install
```

**Expected output:** Packages installing (takes 2-3 minutes)

### Step 5: Start the UI

```bash
npm start
```

**Expected output:**

```
Compiled successfully!

You can now view trustchain-ui in the browser.

  Local:            http://localhost:3000
  On Your Network:  http://192.168.x.x:3000
```

Browser should automatically open to `http://localhost:3000`

### Step 6: Test the Application

You should see the TrustChain interface with:

- 🔒 TrustChain logo
- Language selector (English/हिंदी)
- URL input box
- Verify button

**Test 1: Valid URL**

1. Enter this URL:

   ```
   https://www.amazon.in/dp/B08L5TNJHG
   ```

2. Click "Verify"

3. You should see:
   - Loading spinner (2-3 seconds)
   - Product Trust Score (0-100)
   - Seller Trust Score (0-100)
   - Risk level badge (colored)
   - Confidence percentage
   - Explanation text
   - Recommendations

**Test 2: Language Switching**

1. Click "हिंदी" button at top
2. Enter same URL
3. Click "सत्यापित करें"
4. Results should be in Hindi

**Test 3: Different Platform**

Try a Flipkart URL:

```
https://www.flipkart.com/samsung-galaxy-m32/p/itm123456789
```

**Test 4: Invalid URL**

Try an invalid URL:

```
https://invalid-website.com/product
```

Should show error message.

### ✅ Success Criteria

- [ ] API server starts without errors
- [ ] UI opens in browser
- [ ] Can enter URLs
- [ ] Verification completes in 2-5 seconds
- [ ] See trust scores and risk level
- [ ] Language switching works
- [ ] Invalid URLs show errors

---

## 🚀 Option B: AWS Deployment

### Prerequisites Check

Before starting, verify you have:

```bash
# Check AWS CLI
aws --version
# Should show: aws-cli/2.x.x

# Check AWS credentials
aws sts get-caller-identity
# Should show your account ID

# Check Node.js
node --version
# Should show: v16.x.x or higher

# Check Python
python3 --version
# Should show: Python 3.10.x or higher

# Check CDK
cdk --version
# Should show: 2.x.x
```

If any command fails, see [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for installation instructions.

### Automated Deployment

Use the deployment script:

```bash
./deploy.sh
```

This script will:

1. ✅ Check all prerequisites
2. ✅ Install dependencies
3. ✅ Deploy AWS infrastructure
4. ✅ Configure UI
5. ✅ Show you the API endpoint and key

**Time: 15-20 minutes**

### Manual Deployment

If automated script fails, follow [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for step-by-step manual deployment.

### After Deployment

1. **Save the outputs:**

   ```
   API Endpoint: https://xxxxxxxxxx.execute-api.ap-south-1.amazonaws.com
   API Key: xxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

2. **Start the UI:**

   ```bash
   cd ui
   npm start
   ```

3. **Test with real URLs** (same as local testing)

### View Logs

Monitor what's happening:

```bash
# View orchestrator logs
aws logs tail /aws/lambda/trustchain-agent-orchestrator --follow

# View API Gateway logs
aws logs tail /aws/apigateway/TrustChainApi --follow
```

---

## 🧪 Running Tests

### Run All Tests

```bash
source venv/bin/activate
python3 -m pytest tests/ -v
```

**Expected output:** All tests passing (100+ tests)

### Run Specific Test File

```bash
python3 -m pytest tests/test_score_aggregator.py -v
```

### Run with Coverage

```bash
python3 -m pytest tests/ --cov=src --cov-report=html
```

Then open `htmlcov/index.html` in browser to see coverage report.

---

## 🔍 Troubleshooting

### Issue: "Port 3001 already in use"

**Solution:**

```bash
# Find and kill the process
lsof -ti:3001 | xargs kill -9

# Then restart
python3 local_server.py
```

### Issue: "Module not found"

**Solution:**

```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: "npm install fails"

**Solution:**

```bash
cd ui
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

### Issue: UI shows "No response from server"

**Check:**

1. Is API server running? (Check terminal 1)
2. Is .env file correct? (Should be `http://localhost:3001`)
3. Any errors in browser console? (Press F12)

### Issue: AWS deployment fails

**Common causes:**

1. AWS credentials not configured: `aws configure`
2. Insufficient permissions: Contact AWS admin
3. CDK not bootstrapped: `cd infrastructure && cdk bootstrap`

See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for detailed troubleshooting.

---

## 📊 What to Expect

### Local Testing Results

- **Speed:** 2-5 seconds per verification
- **Scores:** Vary based on URL (mock data)
- **Risk Levels:** Mix of low/medium/high
- **Red Flags:** Some URLs will show flags

### AWS Deployment Results

- **Speed:** 5-15 seconds per verification
- **Scores:** Based on actual analysis
- **More accurate:** Uses real AWS services
- **Costs:** ~$0.01-0.05 per verification

---

## 🎯 Testing Checklist

### Basic Functionality

- [ ] Local server starts
- [ ] UI loads in browser
- [ ] Can enter URL
- [ ] Verification completes
- [ ] Shows trust scores
- [ ] Shows risk level
- [ ] Shows recommendations

### Language Support

- [ ] English works
- [ ] Hindi works
- [ ] Can switch between languages

### Error Handling

- [ ] Invalid URL shows error
- [ ] Empty URL shows error
- [ ] Network error handled gracefully

### Different Platforms

- [ ] Amazon India URL works
- [ ] Flipkart URL works
- [ ] Meesho URL works
- [ ] Indiamart URL works

---

## 📞 Getting Help

If you're stuck:

1. **Check the error message** - It usually tells you what's wrong
2. **Look at terminal output** - Both API and UI terminals
3. **Check browser console** - Press F12 in browser
4. **Review the guides:**
   - [LOCAL_TESTING_GUIDE.md](LOCAL_TESTING_GUIDE.md) - Local testing details
   - [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) - AWS deployment details
   - [QUICK_START.md](QUICK_START.md) - Quick reference

---

## ⏭️ Next Steps

After successful testing:

### For Development

1. Modify tools in `src/tools/`
2. Run tests: `pytest tests/`
3. Test changes locally
4. Deploy to AWS when ready

### For Production

1. Add sample data to DynamoDB
2. Configure CloudWatch alarms
3. Deploy UI to S3 + CloudFront
4. Set up custom domain
5. Enable production logging

---

## 💡 Pro Tips

1. **Always test locally first** - It's faster and free
2. **Keep terminals open** - You need both API and UI running
3. **Check logs** - They show what's happening
4. **Use the automated script** - `./deploy.sh` saves time
5. **Monitor AWS costs** - Check billing dashboard regularly

---

## 🎉 Success!

If you can:

- ✅ Start both servers
- ✅ Open the UI
- ✅ Verify a product URL
- ✅ See trust scores and recommendations
- ✅ Switch languages

**Congratulations! TrustChain is working!** 🎊

Now you can:

- Test with different URLs
- Deploy to AWS for full functionality
- Customize the system for your needs
- Add more verification tools
