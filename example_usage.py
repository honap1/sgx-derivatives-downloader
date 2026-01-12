#!/usr/bin/env python3
"""
Example script showing programmatic usage of SGX Downloader
This demonstrates how to use the downloader as a Python library
"""

from datetime import datetime, timedelta
from core import load_config, setup_logging, URLBuilder, IndexManager, Downloader
from database import DatabaseManager


def main():
    """Example of programmatic usage"""
    
    # 1. Load configuration
    print("Loading configuration...")
    config = load_config('config.yaml')
    
    # 2. Setup logging
    setup_logging(config)
    print("Logging configured")
    
    # 3. Initialize database
    db = DatabaseManager(config['database']['path'])
    print(f"Database initialized: {config['database']['path']}")
    
    # 4. Initialize components
    from core.config import get_file_patterns, get_sgx_urls
    
    file_patterns = get_file_patterns(config)
    sgx_urls = get_sgx_urls(config)
    
    index_manager = IndexManager(db, config)
    url_builder = URLBuilder(sgx_urls['download_base_url'], file_patterns, db)
    downloader = Downloader(config, db)
    
    print("Components initialized")
    
    # 5. Example: Update index for last week
    print("\n=== Example 1: Update URL Index ===")
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)
    
    indexed = index_manager.update_index(
        start_date.strftime('%Y-%m-%d'),
        end_date.strftime('%Y-%m-%d')
    )
    print(f"Indexed {indexed} dates")
    
    # 6. Example: Download files for a specific date
    print("\n=== Example 2: Download Specific Date ===")
    target_date = (datetime.now() - timedelta(days=3)).strftime('%Y-%m-%d')
    print(f"Attempting to download: {target_date}")
    
    success, failed = downloader.download_all_for_date(target_date, url_builder)
    print(f"Results: {success} successful, {failed} failed")
    
    # 7. Example: Get download statistics
    print("\n=== Example 3: Download Statistics ===")
    stats = db.get_download_stats()
    
    if stats['total_dates'] > 0:
        print(f"Total dates with downloads: {stats['total_dates']}")
        print(f"Total files: {stats['total_files']}")
        print(f"Successful: {stats['successful']}")
        print(f"Failed: {stats['failed']}")
        print(f"Success rate: {stats['successful']/stats['total_files']*100:.1f}%")
    else:
        print("No downloads yet")
    
    # 8. Example: Check specific file status
    print(f"\n=== Example 4: Check File Status ===")
    status = db.get_download_status(target_date, 'WEBPXTICK')
    print(f"WEBPXTICK for {target_date}: {status}")
    
    # 9. Example: Get failed downloads
    print("\n=== Example 5: Failed Downloads ===")
    failed_downloads = db.get_failed_downloads(max_retries=3, days_back=7)
    
    if failed_downloads:
        print(f"Found {len(failed_downloads)} failed downloads:")
        for item in failed_downloads[:5]:  # Show first 5
            print(f"  {item['date']}: {item['file_type']} (retry count: {item['retry_count']})")
    else:
        print("No failed downloads")
    
    print("\n=== Example Complete ===")


if __name__ == '__main__':
    main()
