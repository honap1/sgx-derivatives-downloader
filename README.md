## Disclaimer

This project was created as part of a technical assessment. The implementation, design decisions, and documentation are my own original work. This repository is shared for portfolio and educational purposes.

# SGX Downloader

A robust Python-based tool for downloading derivative data from Singapore Exchange (SGX). This tool automates the daily download of tick data, trade cancellation files, and their structure files with comprehensive error handling, retry logic, and recovery capabilities.

## Features

**Automated Downloads** - Download files for specific dates or date ranges  
**Smart URL Discovery** - Automatically discovers date-to-urlID mappings  
**Robust Error Handling** - Exponential backoff retry with configurable attempts  
**Recovery System** - Automatic and manual retry of failed downloads  
**Database Tracking** - SQLite database tracks all downloads and statuses  
**Comprehensive Logging** - Dual output (console + file) with multiple log levels  
**Status Reporting** - View download statistics and failed items  
**Flexible CLI** - Command-line interface with multiple operation modes  

## Files Downloaded

For each trading day, the following files are downloaded:

1. **WEBPXTICK_DT-YYYYMMDD.zip** - Tick data (bid/ask quotes per second with trade cancellations)
2. **TickData_structure.dat** - Structure file for tick data
3. **TC_YYYYMMDD.txt** - Trade cancellation data
4. **TC_structure.dat** - Structure file for trade cancellation data

## Installation

### Prerequisites

- Python 3.7 or higher
- pip (Python package installer)

### Setup

1. **Extract the project**
   ```bash
   unzip sgx_downloader.zip
   cd sgx_downloader
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python3 -m venv venv
   
   # On Linux/Mac:
   source venv/bin/activate
   
   # On Windows:
   venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize the database** (first time only)
   ```bash
   python sgx_downloader.py --update-index
   ```
   
   This will discover the URL mappings for recent dates (last 30 days by default).

## Usage

### Basic Commands

#### Download Today's Files
```bash
python sgx_downloader.py --today
```

#### Download Specific Date
```bash
python sgx_downloader.py --date 2025-12-09
```

#### Download Date Range
```bash
python sgx_downloader.py --start 2025-12-01 --end 2025-12-09
```

#### Update URL Index
```bash
python sgx_downloader.py --update-index
```

Run this periodically or before downloading to ensure you have the latest date-to-urlID mappings.

#### Retry Failed Downloads
```bash
# Retry all failed downloads
python sgx_downloader.py --retry

# Retry specific date
python sgx_downloader.py --date 2025-12-09 --retry
```

#### Check Status
```bash
python sgx_downloader.py --status
```

Shows download statistics, failed items, and index status.

### Advanced Usage

#### Download Specific File Types Only
```bash
python sgx_downloader.py --date 2025-12-09 --files WEBPXTICK TC
```

Available file types:
- `WEBPXTICK` - Tick data zip file
- `TickData_structure` - Tick data structure
- `TC` - Trade cancellation text file
- `TC_structure` - Trade cancellation structure

#### Force Re-download
```bash
python sgx_downloader.py --date 2025-12-09 --force
```

Downloads files even if they were already successfully downloaded.

#### Use Custom Configuration
```bash
python sgx_downloader.py --config /path/to/config.yaml --today
```

## Configuration

Edit `config.yaml` to customize behavior:

```yaml
# Download settings
download:
  timeout: 30              # HTTP request timeout
  max_retries: 3          # Maximum retry attempts
  retry_delay_base: 5     # Base delay for exponential backoff
  
# Directories
directories:
  downloads: "downloads"  # Where files are saved
  logs: "logs"           # Where logs are saved
  
# Logging
logging:
  console_level: "INFO"   # Console log level
  file_level: "DEBUG"     # File log level
  
# Recovery
recovery:
  auto_retry_enabled: true
  retry_interval_hours: 6
  max_retry_days: 7       # How far back to look for failed downloads
```

## File Organization

Downloaded files are organized by date:

```
downloads/
├── 2025-12-09/
│   ├── WEBPXTICK_DT-20251209.zip
│   ├── TickData_structure.dat
│   ├── TC_20251209.txt
│   └── TC_structure.dat
├── 2025-12-10/
│   ├── WEBPXTICK_DT-20251210.zip
│   └── ...
```

## Logging

Logs are stored in the `logs/` directory:

- **sgx_downloader.log** - All log messages (DEBUG level and above)
- **sgx_errors.log** - Error messages only (ERROR level and above)

Console output shows INFO level and above by default.

## Database

The tool uses SQLite database (`sgx_data.db`) to track:

- **URL Index** - Mapping of dates to SGX's internal URL IDs
- **Download Status** - Status of each file download (success/failed/pending)
- **Retry Counts** - Number of retry attempts for failed downloads

You can query the database directly using any SQLite client:

```bash
sqlite3 sgx_data.db

# View all downloads
SELECT * FROM downloads ORDER BY date DESC LIMIT 10;

# View failed downloads
SELECT * FROM retry_queue;

# View download statistics
SELECT * FROM download_stats;
```

## Recovery Plan

### Automatic Recovery

The tool tracks all download attempts in the database and failed downloads are automatically identified for retry:

1. **Failed downloads** are marked with status = 'failed'
2. **Retry queue** contains all failed downloads within the last 7 days
3. Use `--retry` command to attempt downloading them again
4. Each file can be retried up to 3 times before being marked as permanently failed

### Manual Recovery

If a download fails on a specific day:

```bash
# Option 1: Retry all failed downloads
python sgx_downloader.py --retry

# Option 2: Re-download specific date
python sgx_downloader.py --date 2025-12-09 --force
```

### Best Practices

1. **Run daily** - Set up a cron job or scheduled task
2. **Update index regularly** - Run `--update-index` weekly
3. **Monitor failures** - Check `--status` periodically
4. **Maintain your archive** - Once downloaded, files are yours to keep

## Scheduling (Optional)

### Linux/Mac - Cron

Add to crontab (`crontab -e`):

```bash
# Download daily at 8 PM (SGX data is usually available after 2 PM SGT)
0 20 * * * cd /path/to/sgx_downloader && ./venv/bin/python sgx_downloader.py --today >> logs/cron.log 2>&1

# Retry failed downloads every 6 hours
0 */6 * * * cd /path/to/sgx_downloader && ./venv/bin/python sgx_downloader.py --retry >> logs/cron.log 2>&1

# Update index weekly
0 3 * * 0 cd /path/to/sgx_downloader && ./venv/bin/python sgx_downloader.py --update-index >> logs/cron.log 2>&1
```

### Windows - Task Scheduler

Create a batch file (`run_downloader.bat`):

```batch
@echo off
cd C:\path\to\sgx_downloader
venv\Scripts\python.exe sgx_downloader.py --today
```

Then schedule it in Task Scheduler to run daily.

## Troubleshooting

### "No URL ID found for date"

This means the date-to-urlID mapping hasn't been discovered yet. Run:
```bash
python sgx_downloader.py --update-index
```

### "File not found (404)"

The file may not be available on SGX's website:
- Check if it's a trading day (weekends/holidays don't have data)
- Data might be published with a delay (usually available next day after 2 PM SGT)
- Historical data older than 60 days may no longer be available

### Database locked error

If you get "database is locked" error:
- Make sure no other instance of the downloader is running
- Check if any database browser is accessing the file
- The database file is in the project root: `sgx_data.db`

### Network timeouts

If you're experiencing frequent timeouts:
1. Edit `config.yaml` and increase `timeout` value
2. Check your internet connection
3. Try again during off-peak hours

## Project Structure

```
sgx_downloader/
├── sgx_downloader.py       # Main CLI script
├── config.yaml             # Configuration file
├── requirements.txt        # Python dependencies
├── README.md               # This file
├── core/                   # Core functionality
│   ├── __init__.py
│   ├── config.py           # Configuration loader
│   ├── url_builder.py      # URL construction
│   ├── index_manager.py    # URL index management
│   ├── downloader.py       # File download logic
│   ├── recovery.py         # Recovery system
│   └── logger_config.py    # Logging setup
├── database/               # Database management
│   ├── __init__.py
│   ├── db.py               # Database operations
│   └── schema.sql          # Database schema
├── downloads/              # Downloaded files (created automatically)
├── logs/                   # Log files (created automatically)
└── sgx_data.db             # SQLite database (created automatically)
```

## Technical Details

### URL Discovery Algorithm

Since SGX doesn't provide a direct API for date-to-urlID mappings, the tool uses a discovery algorithm:

1. Start with a known reference point (2013-04-05 = urlID 2755)
2. Estimate the urlID based on trading days since reference
3. Verify by attempting to download a test file
4. Store verified mappings in the database

### Retry Logic

Downloads use exponential backoff:
- Attempt 1: Immediate
- Attempt 2: After 5 seconds
- Attempt 3: After 10 seconds
- Attempt 4: After 20 seconds (if max_retries > 3)

### Database Schema

The tool uses SQLite with three main tables:
- `url_index` - Date to urlID mappings
- `downloads` - Download status tracking
- Views for statistics and retry queue

## Requirements

- Python 3.7+
- requests >= 2.31.0
- beautifulsoup4 >= 4.12.0
- lxml >= 4.9.0
- pyyaml >= 6.0
- python-dateutil >= 2.8.0

## Support

For issues or questions:
1. Check this README
2. Review log files in `logs/` directory
3. Check database status: `python sgx_downloader.py --status`

## License

This tool is provided as-is for educational and research purposes.

## Acknowledgments

Data source: Singapore Exchange (SGX)  
Website: https://www.sgx.com/research-education/derivatives
