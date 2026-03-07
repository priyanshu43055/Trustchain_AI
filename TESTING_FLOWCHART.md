# TrustChain Testing Flowchart

## 🎯 Start Here

```
┌─────────────────────────────────────┐
│  Do you have an AWS account and     │
│  want to test with real services?   │
└─────────────┬───────────────────────┘
              │
        ┌─────┴─────┐
        │           │
       YES         NO
        │           │
        │           └──────────────────────┐
        │                                  │
        ▼                                  ▼
┌───────────────────┐          ┌──────────────────────┐
│  AWS DEPLOYMENT   │          │   LOCAL TESTING      │
│  (Full System)    │          │   (Quick & Easy)     │
└─────────┬─────────┘          └──────────┬───────────┘
          │                               │
          │                               │
```

---

## 🏃 Local Testing Path (5 minutes)

```
START
  │
  ├─► Step 1: Install Python dependencies
  │   $ pip install -r requirements.txt
  │   ✓ Takes 2-3 minutes
  │
  ├─► Step 2: Start API server (Terminal 1)
  │   $ python3 local_server.py
  │   ✓ Should show "API running at: http://localhost:3001"
  │
  ├─► Step 3: Configure UI
  │   $ cd ui
  │   $ cp .env.example .env
  │   Edit .env: REACT_APP_API_URL=http://localhost:3001
  │
  ├─► Step 4: Install UI dependencies
  │   $ npm install
  │   ✓ Takes 2-3 minutes
  │
  ├─► Step 5: Start UI (Terminal 2)
  │   $ npm start
  │   ✓ Browser opens to http://localhost:3000
  │
  └─► Step 6: Test!
      Enter URL → Click Verify → See Results

      ✅ SUCCESS!
```

---

## 🚀 AWS Deployment Path (15-20 minutes)

```
START
  │
  ├─► Prerequisites Check
  │   ├─ AWS CLI installed? $ aws --version
  │   ├─ AWS configured? $ aws sts get-caller-identity
  │   ├─ Node.js installed? $ node --version
  │   ├─ Python installed? $ python3 --version
  │   └─ CDK installed? $ cdk --version
  │
  ├─► Option A: Automated (Recommended)
  │   $ ./deploy.sh
  │   ✓ Handles everything automatically
  │   ✓ Takes 15-20 minutes
  │   │
  │   └─► Deployment Complete
  │       ├─ API Endpoint: https://xxx.amazonaws.com
  │       └─ API Key: xxxxxxxxxx
  │
  ├─► Option B: Manual
  │   See DEPLOYMENT_GUIDE.md
  │
  └─► Start UI
      $ cd ui
      $ npm start

      ✅ SUCCESS!
```

---

## 🧪 Testing Flow

```
┌──────────────────────────────────────────────────┐
│              TrustChain UI                       │
│  http://localhost:3000                           │
└────────────────┬─────────────────────────────────┘
                 │
                 │ User enters product URL
                 │
                 ▼
┌──────────────────────────────────────────────────┐
│  POST /api/v1/verify                             │
│  {                                               │
│    "url": "https://amazon.in/dp/B08L5TNJHG",    │
│    "language": "en"                              │
│  }                                               │
└────────────────┬─────────────────────────────────┘
                 │
                 │ API request
                 │
                 ▼
┌──────────────────────────────────────────────────┐
│  Local Server / API Gateway                      │
│  Validates request                               │
└────────────────┬─────────────────────────────────┘
                 │
                 │ Invokes orchestrator
                 │
                 ▼
┌──────────────────────────────────────────────────┐
│  Agent Orchestrator                              │
│  Coordinates verification tools                  │
└────────────────┬─────────────────────────────────┘
                 │
                 ├─► URL Parser
                 │   ✓ Extracts platform, product ID
                 │
                 ├─► Web Scraper (mock in local)
                 │   ✓ Gets product data
                 │
                 ├─► Image Analyzer (mock in local)
                 │   ✓ Analyzes images
                 │
                 ├─► Text Analyzer (mock in local)
                 │   ✓ Detects fraud patterns
                 │
                 ├─► Price Checker (mock in local)
                 │   ✓ Checks price anomalies
                 │
                 └─► Seller Analyzer (mock in local)
                     ✓ Checks seller reputation
                 │
                 ▼
┌──────────────────────────────────────────────────┐
│  Score Aggregator                                │
│  Combines all signals                            │
└────────────────┬─────────────────────────────────┘
                 │
                 │ Returns result
                 │
                 ▼
┌──────────────────────────────────────────────────┐
│  Verification Result                             │
│  {                                               │
│    "product_trust_score": 75.5,                  │
│    "seller_trust_score": 82.3,                   │
│    "confidence": 0.85,                           │
│    "risk_level": "low",                          │
│    "explanation": "...",                         │
│    "red_flags": [...],                           │
│    "recommendations": [...]                      │
│  }                                               │
└────────────────┬─────────────────────────────────┘
                 │
                 │ Displays in UI
                 │
                 ▼
┌──────────────────────────────────────────────────┐
│  User sees:                                      │
│  ✓ Trust scores (0-100)                          │
│  ✓ Risk level (🟢 🟡 🔴)                         │
│  ✓ Confidence (%)                                │
│  ✓ Explanation                                   │
│  ✓ Red flags (if any)                            │
│  ✓ Recommendations                               │
└──────────────────────────────────────────────────┘
```

---

## 🔍 Troubleshooting Decision Tree

```
Problem?
  │
  ├─► API server won't start
  │   ├─ Port 3001 in use?
  │   │  └─► $ lsof -ti:3001 | xargs kill -9
  │   │
  │   └─ Dependencies missing?
  │      └─► $ pip install -r requirements.txt
  │
  ├─► UI won't start
  │   ├─ Port 3000 in use?
  │   │  └─► $ lsof -ti:3000 | xargs kill -9
  │   │
  │   └─ Dependencies missing?
  │      └─► $ cd ui && npm install
  │
  ├─► UI shows "No response from server"
  │   ├─ Is API server running?
  │   │  └─► Check Terminal 1
  │   │
  │   ├─ Is .env correct?
  │   │  └─► Should be http://localhost:3001
  │   │
  │   └─ CORS error?
  │      └─► Check browser console (F12)
  │
  ├─► AWS deployment fails
  │   ├─ Credentials not configured?
  │   │  └─► $ aws configure
  │   │
  │   ├─ CDK not bootstrapped?
  │   │  └─► $ cd infrastructure && cdk bootstrap
  │   │
  │   └─ Insufficient permissions?
  │      └─► Contact AWS administrator
  │
  └─► Tests fail
      ├─ Virtual env not activated?
      │  └─► $ source venv/bin/activate
      │
      └─ Dependencies outdated?
         └─► $ pip install -r requirements.txt
```

---

## 📊 What You'll See

### Initial Screen

```
┌─────────────────────────────────────────┐
│         🔒 TrustChain                   │
│   AI-Powered Product Verification       │
│                                         │
│  [English] [हिंदी]                      │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │ Enter product URL...            │   │
│  └─────────────────────────────────┘   │
│                                         │
│           [Verify]                      │
└─────────────────────────────────────────┘
```

### Loading State

```
┌─────────────────────────────────────────┐
│         🔒 TrustChain                   │
│                                         │
│           ⟳ Loading...                  │
│                                         │
│    Analyzing product...                 │
└─────────────────────────────────────────┘
```

### Results Screen

```
┌─────────────────────────────────────────┐
│         🔒 TrustChain                   │
│                                         │
│         🟢 Low Risk                      │
│                                         │
│  Product Score        Seller Score      │
│      75.5                82.3           │
│  ████████░░ 75%      █████████░ 82%    │
│                                         │
│  Confidence: 85%                        │
│                                         │
│  📝 Analysis                             │
│  Product Trust Score: 75.5/100...      │
│                                         │
│  💡 Recommendations                      │
│  ✓ Product appears legitimate           │
│                                         │
│  🚩 Red Flags                            │
│  (none)                                 │
└─────────────────────────────────────────┘
```

---

## ⏱️ Time Estimates

| Task             | Local Testing | AWS Deployment       |
| ---------------- | ------------- | -------------------- |
| Setup            | 5 minutes     | 15-20 minutes        |
| Per verification | 2-5 seconds   | 5-15 seconds         |
| First-time setup | ✓ Quick       | Requires AWS account |
| Accuracy         | Mock data     | Real analysis        |

---

## ✅ Success Checklist

```
Local Testing:
  □ Python dependencies installed
  □ API server running (Terminal 1)
  □ UI dependencies installed
  □ UI running (Terminal 2)
  □ Browser shows TrustChain UI
  □ Can verify a URL
  □ See trust scores
  □ Language switching works

AWS Deployment:
  □ AWS CLI configured
  □ CDK installed
  □ Infrastructure deployed
  □ API endpoint obtained
  □ API key obtained
  □ UI configured with endpoint
  □ Can verify a URL
  □ CloudWatch logs visible

Testing:
  □ All pytest tests pass
  □ Coverage > 80%
  □ No errors in logs
```

---

## 🎯 Quick Commands Reference

```bash
# Local Testing
python3 local_server.py          # Terminal 1: API
cd ui && npm start               # Terminal 2: UI

# AWS Deployment
./deploy.sh                      # Automated
cd infrastructure && cdk deploy  # Manual

# Testing
pytest tests/ -v                 # Run tests
pytest --cov=src                 # With coverage

# Monitoring
aws logs tail /aws/lambda/trustchain-agent-orchestrator --follow

# Cleanup
cd infrastructure && cdk destroy # Remove AWS resources
```

---

## 📞 Need Help?

Follow this order:

1. Check error message
2. Look at terminal output
3. Check browser console (F12)
4. Review [HOW_TO_TEST.md](HOW_TO_TEST.md)
5. Check [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)
6. Review [LOCAL_TESTING_GUIDE.md](LOCAL_TESTING_GUIDE.md)
