"""
Database manager for SGX downloader
Handles all database operations with proper connection management
"""

import sqlite3
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import contextmanager
from datetime import datetime

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages SQLite database operations for SGX downloader"""
    
    def __init__(self, db_path: str):
        """
        Initialize database manager
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._ensure_database_exists()
    
    def _ensure_database_exists(self):
        """Create database and tables if they don't exist"""
        db_file = Path(self.db_path)
        schema_file = Path(__file__).parent / 'schema.sql'
        
        # Create database directory if needed
        db_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Read and execute schema
        with open(schema_file, 'r') as f:
            schema_sql = f.read()
        
        with self.get_connection() as conn:
            conn.executescript(schema_sql)
            conn.commit()
        
        logger.info(f"Database initialized at {self.db_path}")
    
    @contextmanager
    def get_connection(self):
        """
        Context manager for database connections
        Ensures proper connection handling and cleanup
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Allow dict-like access to rows
        try:
            yield conn
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()
    
    # ==================== URL Index Operations ====================
    
    def add_url_index(self, date: str, url_id: int, is_trading_day: bool = True):
        """Add or update URL index mapping"""
        with self.get_connection() as conn:
            conn.execute('''
                INSERT OR REPLACE INTO url_index (date, url_id, is_trading_day, last_verified)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ''', (date, url_id, 1 if is_trading_day else 0))
            conn.commit()
        logger.debug(f"Added URL index: {date} -> {url_id}")
    
    def get_url_id(self, date: str) -> Optional[int]:
        """Get URL ID for a specific date"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                'SELECT url_id FROM url_index WHERE date = ?',
                (date,)
            )
            row = cursor.fetchone()
            return row['url_id'] if row else None
    
    def is_trading_day(self, date: str) -> Optional[bool]:
        """Check if a date is a trading day"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                'SELECT is_trading_day FROM url_index WHERE date = ?',
                (date,)
            )
            row = cursor.fetchone()
            return bool(row['is_trading_day']) if row else None
    
    def get_url_index_count(self) -> int:
        """Get total number of indexed dates"""
        with self.get_connection() as conn:
            cursor = conn.execute('SELECT COUNT(*) as count FROM url_index')
            return cursor.fetchone()['count']
    
    # ==================== Download Operations ====================
    
    def add_download(self, date: str, file_type: str, status: str = 'pending'):
        """Add a new download record"""
        with self.get_connection() as conn:
            try:
                conn.execute('''
                    INSERT INTO downloads (date, file_type, status)
                    VALUES (?, ?, ?)
                ''', (date, file_type, status))
                conn.commit()
                logger.debug(f"Added download record: {date} - {file_type}")
            except sqlite3.IntegrityError:
                # Record already exists, update it
                conn.execute('''
                    UPDATE downloads 
                    SET status = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE date = ? AND file_type = ?
                ''', (status, date, file_type))
                conn.commit()
    
    def update_download_status(self, date: str, file_type: str, 
                               status: str, file_path: Optional[str] = None,
                               file_size: Optional[int] = None,
                               error_message: Optional[str] = None):
        """Update download status"""
        with self.get_connection() as conn:
            downloaded_at = datetime.now().isoformat() if status == 'success' else None
            
            conn.execute('''
                UPDATE downloads
                SET status = ?,
                    file_path = ?,
                    file_size = ?,
                    error_message = ?,
                    downloaded_at = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE date = ? AND file_type = ?
            ''', (status, file_path, file_size, error_message, 
                  downloaded_at, date, file_type))
            conn.commit()
        
        logger.debug(f"Updated download: {date} - {file_type} -> {status}")
    
    def increment_retry_count(self, date: str, file_type: str):
        """Increment retry count for a failed download"""
        with self.get_connection() as conn:
            conn.execute('''
                UPDATE downloads
                SET retry_count = retry_count + 1,
                    updated_at = CURRENT_TIMESTAMP
                WHERE date = ? AND file_type = ?
            ''', (date, file_type))
            conn.commit()
    
    def get_download_status(self, date: str, file_type: str) -> Optional[str]:
        """Get current status of a download"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                'SELECT status FROM downloads WHERE date = ? AND file_type = ?',
                (date, file_type)
            )
            row = cursor.fetchone()
            return row['status'] if row else None
    
    def get_failed_downloads(self, max_retries: int = 3, 
                            days_back: int = 7) -> List[Dict[str, Any]]:
        """Get all failed downloads that need retry"""
        with self.get_connection() as conn:
            cursor = conn.execute('''
                SELECT date, file_type, retry_count, error_message
                FROM downloads
                WHERE status = 'failed'
                  AND retry_count < ?
                  AND date >= date('now', ? || ' days')
                ORDER BY date DESC
            ''', (max_retries, -days_back))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_download_stats(self, start_date: Optional[str] = None,
                          end_date: Optional[str] = None) -> Dict[str, Any]:
        """Get download statistics for a date range"""
        with self.get_connection() as conn:
            query = 'SELECT * FROM download_stats WHERE 1=1'
            params = []
            
            if start_date:
                query += ' AND date >= ?'
                params.append(start_date)
            if end_date:
                query += ' AND date <= ?'
                params.append(end_date)
            
            cursor = conn.execute(query, params)
            stats = [dict(row) for row in cursor.fetchall()]
            
            # Calculate totals
            if stats:
                total = {
                    'total_dates': len(stats),
                    'total_files': sum(s['total_files'] for s in stats),
                    'successful': sum(s['successful'] for s in stats),
                    'failed': sum(s['failed'] for s in stats),
                    'pending': sum(s['pending'] for s in stats),
                    'total_size_mb': sum(s['total_size'] or 0 for s in stats) / (1024 * 1024),
                    'details': stats
                }
                return total
            return {'total_dates': 0, 'total_files': 0}
    
    def cleanup_old_records(self, days_to_keep: int = 90):
        """Remove old download records (keeps recent ones)"""
        with self.get_connection() as conn:
            cursor = conn.execute('''
                DELETE FROM downloads
                WHERE date < date('now', ? || ' days')
                  AND status = 'success'
            ''', (-days_to_keep,))
            deleted = cursor.rowcount
            conn.commit()
        
        logger.info(f"Cleaned up {deleted} old download records")
        return deleted
