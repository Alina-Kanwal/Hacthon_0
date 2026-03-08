# Gold Tier AI Employee - Quick Start (Simple)

> **Autonomous Digital FTE - Gold Tier** | Ollama-Powered | Local-First

---

## 🚀 Quick Start (3 Steps - Like Silver Tier!)

### **Step 1: Install Ollama (One Time)**

Download from: https://ollama.com

### **Step 2: Start Gold Tier (Single Command!)**

```bash
# Windows: Just double-click this file
start_gold_tier.bat

# OR run from command line:
start_gold_tier.bat
```

**That's it!** Gold Tier will:
- ✅ Auto-start Ollama if needed
- ✅ Check for the model
- ✅ Start processing tasks

---

## 📋 Test It (Optional)

```bash
# Run a test task
start_gold_tier.bat --test
```

This will create a test task and process it automatically.

---

## 📁 How to Use

### **Option A: One-Time Processing**
```bash
start_gold_tier.bat --once
```
Processes all tasks once, then exits.

### **Option B: Continuous Mode (Like Silver Tier's watcher.py)**
```bash
start_gold_tier.bat
```
Keeps running and processes tasks automatically as they appear.

---

## 📝 Drop Tasks Here

Just create `.md` files in:
```
memory/Needs_Action/
```

They will be processed automatically!

---

## ✅ Verify It's Working

```bash
# Check for processed tasks
dir memory\Done\

# Check the dashboard
type memory\Dashboard.md
```

---

## 🛑 Stop It

Press `Ctrl+C` in the command window.

---

## 🔧 Troubleshooting

### "Ollama not responding"
```bash
# Check if Ollama is installed
ollama --version

# If not, install from https://ollama.com
```

### "Model not found"
```bash
# Pull the model
ollama pull llama3.2
```

### "Tasks not processing"
```bash
# Check if files are in the right folder
dir memory\Needs_Action\

# File must be .md extension
```

---

## 📚 Full Documentation

See `README.md` for complete documentation.

---

**That's it! As simple as Silver Tier was.** 🎉
