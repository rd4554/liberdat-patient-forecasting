# Liberdat Patient Activity Forecasting - Quick Start Guide

## 5-Minute Setup

### Option 1: Google Colab (Recommended - No Setup Required)

1. **Open the notebook in Colab:**

   - Go to https://colab.research.google.com/
   - File → Open notebook → GitHub
   - Paste: `liberdat_forecast_pipeline.ipynb`

2. **Mount your Google Drive:**

   ```python
   from google.colab import drive
   drive.mount('/content/drive')
   ```

3. **Upload data files:**

   - Create folder: `/My Drive/data/`
   - Upload `timeseries-data.json` and `categorical-data.json`

4. **Run all cells:**
   - Runtime → Run all (Ctrl+F9)
   - Notebook will execute in ~5-10 minutes

---

### Option 2: Local Jupyter Notebook (Windows/Mac/Linux)

#### Step 1: Install Python

- Download Python 3.8+ from https://www.python.org/downloads/
- **Windows:** Check "Add Python to PATH" during installation

#### Step 2: Install Requirements

```powershell
# Open PowerShell in project directory
pip install -r requirements.txt
```

#### Step 3: Verify Installation

```powershell
python -c "import pandas; print(f'Pandas {pandas.__version__} installed')"
```

#### Step 4: Run Jupyter

```powershell
jupyter notebook
```

#### Step 5: Open and Run Notebook

1. Click `notebooks/liberdat_forecast_pipeline.ipynb`
2. Kernel → Restart & Run All (or Cell → Run All)

---

### Option 3: VS Code with Jupyter Extension

1. **Install VS Code:** https://code.visualstudio.com/
2. **Install extension:** Jupyter (Microsoft)
3. **Select Python environment:** Ctrl+Shift+P → "Python: Select Interpreter"
4. **Open notebook:** File → Open → `liberdat_forecast_pipeline.ipynb`
5. **Run cells:** Shift+Enter or "Run All"

---

## Data File Format

Ensure your data files are in the correct location:

```
liberdat/
├── data/
│   ├── timeseries-data.json      ← Step count intervals
│   └── categorical-data.json     ← Clinical data
├── notebooks/
│   └── liberdat_forecast_pipeline.ipynb
└── output/                       ← Generated files go here
```

### timeseries-data.json Format

```json
[
  {
    "metric": "STEPS",
    "count": 245,
    "start": "2024-01-01T00:00:00Z",
    "end": "2024-01-01T00:15:00Z"
  },
  ...
]
```

### categorical-data.json Format

```json
{
  "demographics": {
    "gender": "M",
    "birthYear": 1985,
    "disease": "Multiple_Sclerosis"
  },
  "therapies": [...],
  "sideEffects": [...],
  "diagnoses": [...],
  "events": [...]
}
```

---

## Expected Output

After running the notebook, you'll have:

```
output/
├── forecast_365day.csv          (365 rows, 4 columns)
├── model_xgboost.pkl            (3.7 MB)
├── feature_scaler.pkl           (Serialized scaler)
├── feature_columns.json         (45 feature names)
└── model_metadata.json          (Model documentation)
```

### Sample forecast_365day.csv

```csv
Date,Predicted_Steps,Trend_Component,Exogenous_Impact
2025-12-17,4500,4200,+300
2025-12-18,4450,4180,+270
2025-12-19,4480,4210,+270
...
```

---

## Troubleshooting

### Problem: "No module named 'pandas'"

**Solution:**

```powershell
pip install pandas
```

### Problem: "ImportError: No module named 'interpret'"

**Solution:**

```powershell
pip install interpret
```

### Problem: Notebook kernel keeps crashing

**Solution:** Reduce memory usage:

```python
# In notebook, after imports:
import gc
gc.collect()
```

### Problem: Data files not found

**Solution:** Verify paths:

```python
# Check current directory
import os
print(os.getcwd())  # Should show liberdat project folder
```

### Problem: "Permission denied" error on Windows

**Solution:** Run PowerShell as Administrator

---

## Running Specific Sections

If you only want certain outputs:

```python
# Only run baseline model (skip multivariate)
# - Comment out "Section 7" cells
# - Run Sections 1-6

# Only generate 365-day forecast
# - Run Sections 1-7
# - Skip Section 10 (S3 upload)

# Only explainability analysis
# - Run Sections 1-8
# - Skip Sections 9-10
```

---

## Performance Expectations

| Step                         | Duration       | Hardware         |
| ---------------------------- | -------------- | ---------------- |
| Data Loading & Preprocessing | ~2 sec         | Any              |
| Feature Engineering          | ~5 sec         | Any              |
| SARIMA Training              | ~30 sec        | CPU              |
| XGBoost Training             | ~45 sec        | CPU or GPU       |
| SHAP Explanations            | ~2 min         | CPU              |
| Forecast Generation          | ~10 sec        | Any              |
| **Total**                    | **~4 minutes** | CPU, 2GB RAM min |

---

## AWS Credential Setup (For Production)

### Local Development

```powershell
# Set environment variables
$env:AWS_ACCESS_KEY_ID = "your-access-key"
$env:AWS_SECRET_ACCESS_KEY = "your-secret-key"
$env:AWS_DEFAULT_REGION = "us-east-1"

# Test credentials
aws sts get-caller-identity
```

### AWS Credentials File (~/.aws/credentials)

```ini
[default]
aws_access_key_id = YOUR_ACCESS_KEY
aws_secret_access_key = YOUR_SECRET_KEY

[liberdat]
aws_access_key_id = YOUR_ACCESS_KEY
aws_secret_access_key = YOUR_SECRET_KEY
```

### Production (IAM Roles)

- No local credentials needed
- Deploy on EC2/Lambda with S3:PutObject permissions
- Boto3 auto-uses role credentials

---

## Key Parameters to Customize

In the notebook, modify these if needed:

```python
# Train/test split ratio (default: 80-20)
train_size = int(len(baseline_data) * 0.8)  # Change 0.8 to desired ratio

# SARIMA order (default: (1,1,1) with seasonal (1,1,1,7))
SARIMAX(data, order=(1,1,1), seasonal_order=(1,1,1,7))

# XGBoost parameters (default: 200 trees, depth 6)
xgb.XGBRegressor(n_estimators=200, max_depth=6, ...)

# Forecast period (default: 365 days)
forecast_dates = pd.date_range(start=forecast_start_date, periods=365, freq='D')
```

---

## Next Steps

1. ✅ **Run the notebook** - Complete end-to-end execution
2. 📊 **Review forecast output** - Check `forecast_365day.csv`
3. 🔍 **Analyze feature importance** - See which factors matter most
4. 💾 **Save model artifacts** - Use for batch predictions
5. ☁️ **Deploy to cloud** - Use S3 upload function for production
6. 📈 **Monitor performance** - Track forecast accuracy quarterly

---

## Support

For issues or questions:

1. Check the README.md for detailed documentation
2. Review troubleshooting section above
3. Check notebook cells for inline comments
4. Contact: analysis@liberdat.com

---

**Ready to start? Run:** `jupyter notebook`
