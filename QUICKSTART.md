# Quick Start Guide

## First Time Setup

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Test the installation**
   ```bash
   python sgx_downloader.py --help
   ```

3. **Initialize the URL index**
   ```bash
   python sgx_downloader.py --update-index
   ```
   
   This will discover date-to-urlID mappings for the last 30 days.

## Daily Usage

### Option 1: Download Today's Files
```bash
python sgx_downloader.py --today
```

**Note**: SGX data is typically published the next trading day after 2 PM Singapore Time (SGT). So "today's" data might not be available until tomorrow.

### Option 2: Download Yesterday's Files
```bash
# Calculate yesterday's date or specify directly
python sgx_downloader.py --date 2025-12-08
```

### Option 3: Download a Date Range
```bash
python sgx_downloader.py --start 2025-12-01 --end 2025-12-08
```

## Monitoring and Recovery

### Check Status
```bash
python sgx_downloader.py --status
```

This shows:
- Total downloads and success rate
- Failed downloads needing retry
- Index statistics

### Retry Failed Downloads
```bash
python sgx_downloader.py --retry
```

## Common Scenarios

### Scenario 1: Regular Daily Download

Run this every evening (e.g., 8 PM):
```bash
# Try today first
python sgx_downloader.py --today

# If that fails (data not ready), it will be marked for retry
# The retry command will attempt it again later
```

### Scenario 2: Catch Up on Missed Days

If you missed several days:
```bash
# Download the range
python sgx_downloader.py --start 2025-11-01 --end 2025-12-08

# Then retry any failures
python sgx_downloader.py --retry
```

### Scenario 3: Download Specific Files Only

If you only need tick data:
```bash
python sgx_downloader.py --date 2025-12-08 --files WEBPXTICK TickData_structure
```

## Understanding Output

### Successful Download
```
[2025-12-08] Starting download: WEBPXTICK
[2025-12-08] ✓ Downloaded WEBPXTICK (2.34 MB) in 3.2s
```

### Failed Download (Will Retry)
```
[2025-12-09] HTTP error downloading TC: HTTP 404
[2025-12-09] ✗ Failed to download TC after 3 attempts
```
This will be added to the retry queue automatically.

### Non-Trading Day
```
2025-12-09 is not a trading day
```
Weekends and holidays don't have data.

## Important Notes

### Data Availability
- **Tick data**: Only last 5 trading days available on SGX
- **Settlement data**: Only last 60 trading days available on SGX
- **Recommendation**: Download daily to maintain a complete archive

### Best Practices
1. **Run daily** - Set up automated scheduling
2. **Check status weekly** - Monitor for failures
3. **Update index monthly** - Keep URL mappings fresh
4. **Keep your archive** - SGX removes old data

### Troubleshooting

**"No URL ID found"**
- Run: `python sgx_downloader.py --update-index`
- The date might not be indexed yet

**"404 File not found"**
- Check if it's a trading day (not weekend/holiday)
- Data might not be published yet (wait until next day)
- Historical data might be expired (>60 days old)

**"Network timeout"**
- Check internet connection
- Increase timeout in config.yaml
- Try again later

## Need Help?

1. Check the full README.md
2. View logs in `logs/` directory
3. Check database: `sqlite3 sgx_data.db`
4. Run status: `python sgx_downloader.py --status`

## Files Structure After Download

```
sgx_downloader/
├── downloads/
│   ├── 2025-12-08/
│   │   ├── WEBPXTICK_DT-20251208.zip
│   │   ├── TickData_structure.dat
│   │   ├── TC_20251208.txt
│   │   └── TC_structure.dat
│   └── 2025-12-09/
│       └── ...
├── logs/
│   ├── sgx_downloader.log
│   └── sgx_errors.log
└── sgx_data.db
```

## Pro Tips

- **Automate it**: Set up a cron job (see README.md)
- **Monitor logs**: Check `logs/sgx_downloader.log` regularly
- **Backup database**: `sgx_data.db` contains all your tracking info
- **Archive downloads**: Move old files to separate storage if needed
