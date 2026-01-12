#!/usr/bin/env python3
"""
SGX Downloader - Download derivative data from Singapore Exchange
Main CLI script with comprehensive command-line interface
"""

import sys
import argparse
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from core import (
    load_config, setup_logging, URLBuilder, 
    IndexManager, Downloader, RecoveryManager
)
from core.config import get_file_patterns, get_download_config, get_sgx_urls
from database import DatabaseManager

logger = logging.getLogger(__name__)


class SGXDownloader:
    """Main SGX downloader application"""
    
    def __init__(self, config_path: str = 'config.yaml'):
        """Initialize the downloader with configuration"""
        # Load configuration
        self.config = load_config(config_path)
        
        # Setup logging
        setup_logging(self.config)
        
        # Initialize database
        db_path = self.config['database']['path']
        self.db = DatabaseManager(db_path)
        
        # Initialize components
        file_patterns = get_file_patterns(self.config)
        sgx_urls = get_sgx_urls(self.config)
        
        self.index_manager = IndexManager(self.db, self.config)
        self.url_builder = URLBuilder(
            sgx_urls['download_base_url'],
            file_patterns,
            self.db
        )
        self.downloader = Downloader(self.config, self.db)
        self.recovery_manager = RecoveryManager(
            self.db, self.downloader, self.url_builder, self.config
        )
        
        logger.info("SGX Downloader initialized")
    
    def download_date(self, date: str, file_types: Optional[list] = None, 
                     force: bool = False) -> bool:
        """
        Download files for a specific date
        
        Args:
            date: Date in YYYY-MM-DD format
            file_types: List of file types to download (None = all)
            force: Force download even if already successful
            
        Returns:
            True if all downloads successful
        """
        logger.info(f"Processing date: {date}")
        
        # Validate date format
        if not self.url_builder.validate_date_format(date):
            logger.error(f"Invalid date format: {date}. Use YYYY-MM-DD")
            return False
        
        # Check if we have URL ID for this date
        url_id = self.db.get_url_id(date)
        
        if url_id is None:
            logger.info(f"URL ID not found for {date}, discovering...")
            url_id = self.index_manager.discover_url_id(date)
            
            if url_id is None:
                is_trading_day = self.db.is_trading_day(date)
                if is_trading_day is False:
                    logger.warning(f"{date} is not a trading day")
                else:
                    logger.error(f"Could not find URL ID for {date}")
                return False
        
        # Download files
        success, failed = self.downloader.download_all_for_date(
            date, self.url_builder, file_types
        )
        
        return failed == 0
    
    def download_range(self, start_date: str, end_date: str, 
                      file_types: Optional[list] = None) -> dict:
        """
        Download files for a date range
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            file_types: List of file types to download
            
        Returns:
            Dictionary with summary statistics
        """
        logger.info(f"Downloading range: {start_date} to {end_date}")
        
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        
        total_dates = 0
        successful_dates = 0
        failed_dates = 0
        
        current = start
        while current <= end:
            date_str = current.strftime('%Y-%m-%d')
            total_dates += 1
            
            if self.download_date(date_str, file_types):
                successful_dates += 1
            else:
                failed_dates += 1
            
            current += timedelta(days=1)
        
        summary = {
            'total_dates': total_dates,
            'successful_dates': successful_dates,
            'failed_dates': failed_dates
        }
        
        logger.info(f"Range download complete: {successful_dates}/{total_dates} successful")
        return summary
    
    def update_index(self, start_date: Optional[str] = None, 
                    end_date: Optional[str] = None, force: bool = False):
        """Update URL index for date range"""
        logger.info("Updating URL index...")
        count = self.index_manager.update_index(start_date, end_date, force)
        logger.info(f"Index update complete: {count} dates indexed")
        return count
    
    def retry_failed(self, date: Optional[str] = None) -> dict:
        """
        Retry failed downloads
        
        Args:
            date: Specific date to retry (None = all failed)
            
        Returns:
            Dictionary with retry statistics
        """
        if date:
            logger.info(f"Retrying failed downloads for {date}")
            success, failed = self.recovery_manager.retry_date(date)
        else:
            logger.info("Retrying all failed downloads")
            success, failed = self.recovery_manager.retry_all_failed()
        
        return {'successful': success, 'failed': failed}
    
    def show_status(self, start_date: Optional[str] = None, 
                   end_date: Optional[str] = None):
        """Show download status and statistics"""
        print("\n" + "="*70)
        print("SGX Downloader Status Report")
        print("="*70)
        
        # Get download stats
        stats = self.db.get_download_stats(start_date, end_date)
        
        if stats['total_dates'] == 0:
            print("\nNo downloads found in the specified date range.")
            print("="*70 + "\n")
            return
        
        # Overall summary
        print(f"\nPeriod: {start_date or 'beginning'} to {end_date or 'now'}")
        print(f"\nTotal Dates:        {stats['total_dates']}")
        print(f"Total Files:        {stats['total_files']}")
        print(f"Successful:         {stats['successful']} ({stats['successful']/stats['total_files']*100:.1f}%)")
        print(f"Failed:             {stats['failed']} ({stats['failed']/stats['total_files']*100:.1f}%)")
        print(f"Pending:            {stats['pending']}")
        print(f"Total Size:         {stats['total_size_mb']:.2f} MB")
        
        # Get retry summary
        retry_summary = self.recovery_manager.get_retry_summary()
        
        if retry_summary['total_failed'] > 0:
            print(f"\n⚠ Failed Downloads Needing Retry: {retry_summary['total_failed']}")
            print(f"Dates Affected: {retry_summary['dates_affected']}")
            
            print("\nRecent Failures:")
            for date, file_types in list(retry_summary['by_date'].items())[:5]:
                print(f"  {date}: {', '.join(file_types)}")
        
        # Index stats
        index_stats = self.index_manager.get_index_stats()
        print(f"\nURL Index: {index_stats['total_dates']} dates indexed")
        
        print("="*70 + "\n")


def main():
    """Main entry point with CLI argument parsing"""
    parser = argparse.ArgumentParser(
        description='SGX Downloader - Download derivative data from Singapore Exchange',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download today's files
  %(prog)s --today
  
  # Download specific date
  %(prog)s --date 2025-12-09
  
  # Download date range
  %(prog)s --start 2025-12-01 --end 2025-12-09
  
  # Update URL index first (recommended for first run)
  %(prog)s --update-index
  
  # Retry failed downloads
  %(prog)s --retry
  
  # Show status
  %(prog)s --status
  
  # Download specific file types only
  %(prog)s --date 2025-12-09 --files WEBPXTICK TC
        """
    )
    
    # Main operation modes
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--today', action='store_true',
                      help='Download today\'s files')
    group.add_argument('--date', type=str, metavar='YYYY-MM-DD',
                      help='Download files for specific date')
    group.add_argument('--start', type=str, metavar='YYYY-MM-DD',
                      help='Start date for range download (use with --end)')
    group.add_argument('--update-index', action='store_true',
                      help='Update URL index (discover date-to-urlID mappings)')
    group.add_argument('--retry', action='store_true',
                      help='Retry failed downloads')
    group.add_argument('--status', action='store_true',
                      help='Show download status and statistics')
    
    # Additional options
    parser.add_argument('--end', type=str, metavar='YYYY-MM-DD',
                       help='End date for range download (use with --start)')
    parser.add_argument('--files', nargs='+', 
                       choices=['WEBPXTICK', 'TickData_structure', 'TC', 'TC_structure'],
                       help='Specific file types to download')
    parser.add_argument('--force', action='store_true',
                       help='Force download even if already successful')
    parser.add_argument('--config', type=str, default='config.yaml',
                       help='Path to configuration file (default: config.yaml)')
    parser.add_argument('--version', action='version', version='SGX Downloader 1.0.0')
    
    args = parser.parse_args()
    
    # Validate arguments
    if args.start and not args.end:
        parser.error("--start requires --end")
    if args.end and not args.start:
        parser.error("--end requires --start")
    
    try:
        # Initialize downloader
        downloader = SGXDownloader(args.config)
        
        # Execute command
        if args.update_index:
            downloader.update_index()
        
        elif args.today:
            today = datetime.now().strftime('%Y-%m-%d')
            downloader.download_date(today, args.files, args.force)
        
        elif args.date:
            downloader.download_date(args.date, args.files, args.force)
        
        elif args.start and args.end:
            downloader.download_range(args.start, args.end, args.files)
        
        elif args.retry:
            result = downloader.retry_failed()
            logger.info(f"Retry complete: {result['successful']} successful, {result['failed']} failed")
        
        elif args.status:
            downloader.show_status()
        
        else:
            parser.print_help()
            return 1
        
        logger.info("Operation completed successfully")
        return 0
        
    except KeyboardInterrupt:
        logger.info("\nOperation cancelled by user")
        return 130
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
