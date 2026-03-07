# TrustChain Quick Start Guide

Choose your path based on what you want to do:

## 🎯 I Want To...

### Test Locally (No AWS Required) ⚡

**Time: 5 minutes**

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Start API server (Terminal 1)
python3 local_server.py

# 3. Start UI (Terminal 2)
cd ui
npm install
npm start

# 4. Open http://localhost:3000
```

✅ Perfect for: First-time testing, development, demos
❌ Limitations: Uses mock data, no real AWS services

---

### Deploy to AWS (Full Functionality) 🚀

**Time: 15-20 minutes**

```bash
# Automated deployment
./deploy.sh

# Then start UI
cd ui
npm start
```

✅ Perfect for: Production use, full testing, real verification
❌ Requirements: AWS account, AWS CLI configured

---

### Just Run Tests 🧪

**Time: 2 minutes**

```bash
source venv/bin/activate
python3 -m pytest tests/ -v
```

---

## 📖 Detailed Guides

| Guide                                                | When to Use                 |
| ---------------------------------------------------- | --------------------------- |
| [LOCAL_TESTING_GUIDE.md](LOCAL_TESTING_GUIDE.md)     | Testing without AWS         |
| [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)           | Step-by-step AWS deployment |
| [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) | See what's implemented      |

---

## 🆘 Common Issues

### "Command not found: python3"

```bash
# Use python instead
python local_server.py
```

### "Port 3001 already in use"

```bash
# Kill the process
lsof -ti:3001 | xargs kill -9
```

### "AWS credentials not configured"

```bash
aws configure
# Enter your AWS credentials
```

### "npm install fails"

```bash
# Clear cache and retry
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

---

## 🎬 Demo URLs for Testing

Try these URLs in the UI:

**Amazon India:**

```
https://www.amazon.in/dp/B08L5TNJHG
```

**Flipkart:**

```
https://www.flipkart.com/samsung-galaxy-m32/p/itm123456789
```

**Invalid URL (should show error):**

```
https://invalid-website.com/product
```

---

## 📊 What You'll See

After verification, you'll get:

- **Trust Scores**: Product (0-100) and Seller (0-100)
- **Risk Level**: 🟢 Low, 🟡 Medium, or 🔴 High
- **Confidence**: How confident the system is (0-100%)
- **Explanation**: What was analyzed
- **Red Flags**: Issues found (if any)
- **Recommendations**: What to do next

---

## 🔄 Quick Commands

```bash
# Local testing
python3 local_server.py          # Start API
cd ui && npm start               # Start UI

# AWS deployment
./deploy.sh                      # Deploy everything
cd infrastructure && cdk destroy # Remove everything

# Testing
python3 -m pytest tests/ -v     # Run tests
python3 -m pytest --cov=src     # With coverage

# Monitoring
aws logs tail /aws/lambda/trustchain-agent-orchestrator --follow
```

---

## 💡 Tips

1. **Start with local testing** - It's faster and doesn't require AWS
2. **Check the logs** - If something fails, logs tell you why
3. **Use the automated script** - `./deploy.sh` handles most setup
4. **Test language switching** - Try both English and Hindi
5. **Monitor costs** - AWS free tier covers most testing

---

## 🎯 Success Checklist

- [ ] Local server starts without errors
- [ ] UI opens in browser
- [ ] Can enter a product URL
- [ ] Verification completes (5-15 seconds)
- [ ] See trust scores and risk level
- [ ] Language switching works
- [ ] Tests pass (`pytest tests/`)

---

## 📞 Need Help?

1. Check error messages in terminal
2. Look at browser console (F12)
3. Review the detailed guides
4. Check CloudWatch logs (AWS deployment)

---

## ⏭️ Next Steps

After successful testing:

1. ✅ Add sample data to DynamoDB
2. ✅ Configure monitoring and alarms
3. ✅ Deploy UI to S3 + CloudFront
4. ✅ Set up custom domain
5. ✅ Enable production logging
