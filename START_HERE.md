# SGX Downloader - Complete Solution

### 1. Install Dependencies
```bash
cd sgx_downloader
pip install -r requirements.txt
```

### 2. Test It Works
```bash
python sgx_downloader.py --help
```

You should see the help menu with all options.

### 3. Initialize the System
```bash
python sgx_downloader.py --update-index
```

This discovers the date-to-urlID mappings for recent dates.

### 4. Try Your First Download
```bash
# (Replace with an actual recent trading day date)
python sgx_downloader.py --date 2025-12-06
```

### 5. Check Status
```bash
python sgx_downloader.py --status
```

## Documentation
1. **README.md** - Comprehensive guide with all features
2. **QUICKSTART.md** - Quick start guide for daily use
3. **PROJECT_SUMMARY.md** - Technical overview for assignment submission
4. **example_usage.py** - Python code examples

## Key Features

### Command-Line Interface
```bash
# All the ways you can use it:
python sgx_downloader.py --today                    # Today's files
python sgx_downloader.py --date 2025-12-09          # Specific date
python sgx_downloader.py --start 2025-12-01 --end 2025-12-09  # Range
python sgx_downloader.py --retry                    # Retry failures
python sgx_downloader.py --status                   # View statistics
python sgx_downloader.py --update-index             # Update mappings
```

### Logging System
- **Console**: INFO level and above (what you need to see)
- **File (sgx_downloader.log)**: DEBUG level and above (everything)
- **Error file (sgx_errors.log)**: ERROR level only (just problems)
- **Rotating logs**: Automatically manages file sizes

### Recovery System
- **Automatic tracking**: All downloads tracked in database
- **Smart retry**: Failed downloads auto-identified
- **Manual recovery**: `--retry` command
- **Status monitoring**: See what failed and why

## Project Structure

```
sgx_downloader/
├── sgx_downloader.py       # Main CLI (run this!)
├── config.yaml             # Configuration
├── requirements.txt        # Dependencies
├── README.md              # Full documentation
├── QUICKSTART.md          # Quick reference
├── PROJECT_SUMMARY.md     # Assignment summary
├── example_usage.py       # Code examples
├── LICENSE                # MIT License
├── core/                  # Core modules
│   ├── config.py
│   ├── url_builder.py
│   ├── index_manager.py
│   ├── downloader.py
│   ├── recovery.py
│   └── logger_config.py
├── database/              # Database code
│   ├── db.py
│   └── schema.sql
├── downloads/            # Downloaded files go here
└── logs/                # Log files go here
```

## Pro Tips

### Daily Usage
Set it to run automatically every evening:
```bash
# Linux crontab
0 20 * * * cd /path/to/sgx_downloader && python sgx_downloader.py --today
```

### Monitoring
Check status weekly:
```bash
python sgx_downloader.py --status
```

### Recovery
If downloads fail:
```bash
python sgx_downloader.py --retry
```

### Customization
Edit `config.yaml` to change:
- Download timeout
- Retry attempts
- Log levels
- Directory locations

## Troubleshooting

### "ModuleNotFoundError"
Install dependencies:
```bash
pip install -r requirements.txt
```

### "No URL ID found"
Update the index:
```bash
python sgx_downloader.py --update-index
```

### "404 File not found"
- Check if it's a trading day (not weekend/holiday)
- Data might not be published yet (wait 1 day)
- Historical data might be expired (>60 days)
