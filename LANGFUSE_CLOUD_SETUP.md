# Langfuse Cloud Setup - Simple Web UI (No Docker Needed!)

**5-minute setup using Langfuse's hosted web UI**

## Step 1: Sign Up (2 minutes)

1. Go to: **https://cloud.langfuse.com**
2. Click **"Sign Up"**
3. Create account with email or GitHub
4. Verify email

## Step 2: Get API Keys (1 minute)

1. After login, click **"Settings"** (gear icon)
2. Click **"API Keys"** in sidebar
3. Click **"Create new API key"**
4. Copy both keys:
   - **Public Key** (starts with `pk-lf-`)
   - **Secret Key** (starts with `sk-lf-`)

## Step 3: Configure Your Project (1 minute)

```bash
cd "/home/priyanshsrivastava/Office/Programs/Agentic ai/langraph/lego resume"

# Add to .env file
cat >> .env << 'EOF'

# Langfuse Cloud Configuration
LANGFUSE_ENABLED=true
LANGFUSE_PUBLIC_KEY=pk-lf-paste-your-public-key-here
LANGFUSE_SECRET_KEY=sk-lf-paste-your-secret-key-here
LANGFUSE_HOST=https://cloud.langfuse.com
EOF
```

## Step 4: Install Python Package (1 minute)

```bash
pip3 install langfuse>=2.0.0 --break-system-packages
```

## Step 5: Test It! (1 minute)

```bash
# Run a test query
python3 run_with_planner.py "Search for Python news"
```

## Step 6: View Traces in Web UI

1. Go back to: **https://cloud.langfuse.com**
2. Click **"Traces"** in sidebar
3. You'll see your trace appear!
4. Click on it to see the full hierarchy

---

## That's It! 🎉

**No Docker needed!**
- ✅ Everything runs in the cloud
- ✅ Access from any browser
- ✅ No local setup required
- ✅ Automatic backups
- ✅ Always available

---

## Using the Web UI

### View Traces
- **Traces** tab → See all your requests
- Click any trace → See full details
- Expand spans → See agent execution

### Analyze Performance
- **Dashboard** → Overview metrics
- **Sessions** → Group by user session
- **Users** → Track by user

### Debug Issues
- Filter by error status
- Search by session ID
- View full input/output

---

## Quick Commands

```bash
# Test the integration
python3 run_with_planner.py "Your query here"

# Then open browser
# https://cloud.langfuse.com → Traces tab

# That's it!
```

---

## Free Tier Limits

- ✅ 50,000 traces/month
- ✅ 30 days retention
- ✅ Full features

Perfect for development and small production!

---

## Summary

**Total setup time: 5 minutes**
**Total cost: FREE (for most use cases)**
**Infrastructure needed: ZERO**

Just sign up, get keys, update `.env`, and you're done! 🚀
