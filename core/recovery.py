"""
Recovery system for failed downloads
Handles automatic and manual retry of failed downloads
"""

import logging
from typing import List, Dict, Tuple
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class RecoveryManager:
    """Manages recovery of failed downloads"""
    
    def __init__(self, db_manager, downloader, url_builder, config: dict):
        """
        Initialize recovery manager
        
        Args:
            db_manager: Database manager instance
            downloader: Downloader instance
            url_builder: URLBuilder instance
            config: Configuration dictionary
        """
        self.db = db_manager
        self.downloader = downloader
        self.url_builder = url_builder
        self.max_retries = config['download']['max_retries']
        self.retry_days = config['recovery']['max_retry_days']
    
    def get_failed_downloads(self) -> List[Dict]:
        """
        Get all failed downloads that need retry
        
        Returns:
            List of failed download records
        """
        failed = self.db.get_failed_downloads(
            max_retries=self.max_retries,
            days_back=self.retry_days
        )
        
        logger.info(f"Found {len(failed)} failed downloads needing retry")
        return failed
    
    def retry_failed_download(self, date: str, file_type: str) -> bool:
        """
        Retry a single failed download
        
        Args:
            date: Date in YYYY-MM-DD format
            file_type: Type of file to retry
            
        Returns:
            True if successful, False otherwise
        """
        logger.info(f"[{date}] Retrying failed download: {file_type}")
        
        # Build URL
        url = self.url_builder.build_url(date, file_type)
        if url is None:
            logger.error(f"[{date}] Could not build URL for {file_type}")
            return False
        
        # Determine output path
        date_formatted = date.replace('-', '')
        if '{date}' in self.url_builder.file_patterns[file_type]:
            filename = self.url_builder.file_patterns[file_type].format(date=date_formatted)
        else:
            filename = self.url_builder.file_patterns[file_type]
        
        output_path = self.downloader.downloads_dir / date / filename
        
        # Update status to pending
        self.db.update_download_status(date, file_type, 'pending')
        
        # Attempt download
        success = self.downloader.download_file(url, output_path, date, file_type)
        
        if not success:
            # Increment retry count
            self.db.increment_retry_count(date, file_type)
        
        return success
    
    def retry_all_failed(self) -> Tuple[int, int]:
        """
        Retry all failed downloads
        
        Returns:
            Tuple of (successful_count, failed_count)
        """
        failed_downloads = self.get_failed_downloads()
        
        if not failed_downloads:
            logger.info("No failed downloads to retry")
            return 0, 0
        
        logger.info(f"Starting retry for {len(failed_downloads)} failed downloads")
        
        success_count = 0
        failed_count = 0
        
        for record in failed_downloads:
            date = record['date']
            file_type = record['file_type']
            retry_count = record['retry_count']
            
            logger.info(f"[{date}] Retrying {file_type} (previous attempts: {retry_count})")
            
            if self.retry_failed_download(date, file_type):
                success_count += 1
            else:
                failed_count += 1
        
        logger.info(f"Retry completed: {success_count} successful, {failed_count} still failed")
        
        return success_count, failed_count
    
    def retry_date(self, date: str) -> Tuple[int, int]:
        """
        Retry all failed downloads for a specific date
        
        Args:
            date: Date in YYYY-MM-DD format
            
        Returns:
            Tuple of (successful_count, failed_count)
        """
        # Get all failed downloads for this date
        all_failed = self.db.get_failed_downloads(
            max_retries=self.max_retries,
            days_back=365  # Look back further for manual retry
        )
        
        date_failed = [f for f in all_failed if f['date'] == date]
        
        if not date_failed:
            logger.info(f"[{date}] No failed downloads to retry")
            return 0, 0
        
        logger.info(f"[{date}] Retrying {len(date_failed)} failed downloads")
        
        success_count = 0
        failed_count = 0
        
        for record in date_failed:
            if self.retry_failed_download(date, record['file_type']):
                success_count += 1
            else:
                failed_count += 1
        
        return success_count, failed_count
    
    def mark_permanently_unavailable(self, date: str, file_type: str):
        """
        Mark a download as permanently unavailable (stop retrying)
        
        Args:
            date: Date in YYYY-MM-DD format
            file_type: Type of file
        """
        logger.warning(f"[{date}] Marking {file_type} as permanently unavailable")
        self.db.update_download_status(
            date, file_type, 'permanently_unavailable',
            error_message="File not available on SGX website"
        )
    
    def get_retry_summary(self) -> Dict:
        """
        Get summary of items needing retry
        
        Returns:
            Dictionary with retry statistics
        """
        failed = self.get_failed_downloads()
        
        # Group by date
        by_date = {}
        for record in failed:
            date = record['date']
            if date not in by_date:
                by_date[date] = []
            by_date[date].append(record['file_type'])
        
        return {
            'total_failed': len(failed),
            'dates_affected': len(by_date),
            'by_date': by_date
        }
