-- SGX Downloader Database Schema

-- URL Index Table: Maps dates to SGX urlIDs
CREATE TABLE IF NOT EXISTS url_index (
    date TEXT PRIMARY KEY,              -- YYYY-MM-DD format
    url_id INTEGER NOT NULL,            -- SGX's internal ID for the date
    is_trading_day INTEGER DEFAULT 1,   -- 1 = trading day, 0 = holiday/weekend
    last_verified TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT                          -- Any special notes about this date
);

CREATE INDEX IF NOT EXISTS idx_url_index_trading_day ON url_index(is_trading_day);
CREATE INDEX IF NOT EXISTS idx_url_index_verified ON url_index(last_verified);

-- Download Status Table: Tracks all file downloads
CREATE TABLE IF NOT EXISTS downloads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,                 -- YYYY-MM-DD format
    file_type TEXT NOT NULL,            -- WEBPXTICK, TickData_structure, TC, TC_structure
    status TEXT NOT NULL,               -- pending, success, failed, permanently_unavailable
    retry_count INTEGER DEFAULT 0,
    file_path TEXT,                     -- Relative path to downloaded file
    file_size INTEGER,                  -- Size in bytes
    error_message TEXT,                 -- Last error message if failed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    downloaded_at TIMESTAMP,
    UNIQUE(date, file_type)
);

CREATE INDEX IF NOT EXISTS idx_downloads_status ON downloads(status, date);
CREATE INDEX IF NOT EXISTS idx_downloads_date ON downloads(date);
CREATE INDEX IF NOT EXISTS idx_downloads_file_type ON downloads(file_type);

-- Trigger to auto-update updated_at timestamp
CREATE TRIGGER IF NOT EXISTS update_downloads_timestamp 
AFTER UPDATE ON downloads
BEGIN
    UPDATE downloads SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- View for failed downloads that need retry
CREATE VIEW IF NOT EXISTS retry_queue AS
SELECT 
    date,
    file_type,
    status,
    retry_count,
    error_message,
    updated_at
FROM downloads
WHERE status = 'failed' 
  AND retry_count < 3
  AND date >= date('now', '-7 days')
ORDER BY date DESC;

-- View for download statistics
CREATE VIEW IF NOT EXISTS download_stats AS
SELECT 
    date,
    COUNT(*) as total_files,
    SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as successful,
    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
    SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending,
    SUM(file_size) as total_size
FROM downloads
GROUP BY date
ORDER BY date DESC;
