"""
Index manager for SGX downloader
Scrapes the SGX website to discover date-to-urlID mappings
"""

import logging
import requests
import re
from typing import Optional, List, Tuple
from datetime import datetime, timedelta
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class IndexManager:
    """Manages the date-to-urlID index by scraping SGX website"""
    
    def __init__(self, db_manager, config: dict):
        """
        Initialize index manager
        
        Args:
            db_manager: Database manager instance
            config: Configuration dictionary
        """
        self.db = db_manager
        self.sgx_base_url = config['sgx']['base_url']
        self.download_base_url = config['sgx']['download_base_url']
        self.earliest_date = config['index']['earliest_date']
        self.user_agent = config['download']['user_agent']
        
        # Session for requests
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': self.user_agent
        })
    
    def discover_url_id(self, date: str) -> Optional[int]:
        """
        Discover the URL ID for a specific date by trying to download
        
        The SGX website doesn't provide a direct API to get urlIDs,
        so we need to search through possible IDs or scrape the page.
        
        This is a simplified version - in production, you'd want to:
        1. Scrape the actual derivatives page dropdown
        2. Build a comprehensive index
        3. Cache results
        
        Args:
            date: Date in YYYY-MM-DD format
            
        Returns:
            URL ID if found, None otherwise
        """
        # For now, we'll use a heuristic approach
        # The earliest known date is 2013-04-05 with urlID 2755
        # URL IDs increment by 1 for each trading day
        
        # Calculate approximate URL ID based on trading days since earliest date
        earliest = datetime.strptime(self.earliest_date, '%Y-%m-%d')
        target = datetime.strptime(date, '%Y-%m-%d')
        
        if target < earliest:
            logger.warning(f"Date {date} is before earliest available data")
            return None
        
        # Rough estimate: ~252 trading days per year, starting from urlID 2755
        days_diff = (target - earliest).days
        # Approximate trading days (roughly 5/7 of total days)
        estimated_trading_days = int(days_diff * 5 / 7)
        estimated_url_id = 2755 + estimated_trading_days
        
        # Try a range around the estimate
        logger.info(f"Searching for URL ID for {date} (estimated: {estimated_url_id})")
        
        for offset in range(-10, 11):
            url_id = estimated_url_id + offset
            if self._verify_url_id(date, url_id):
                logger.info(f"Found URL ID for {date}: {url_id}")
                self.db.add_url_index(date, url_id, is_trading_day=True)
                return url_id
        
        logger.warning(f"Could not find URL ID for {date}")
        # Mark as non-trading day
        self.db.add_url_index(date, -1, is_trading_day=False)
        return None
    
    def _verify_url_id(self, date: str, url_id: int) -> bool:
        """
        Verify if a URL ID corresponds to the given date
        by attempting a HEAD request
        
        Args:
            date: Date in YYYY-MM-DD format
            url_id: URL ID to verify
            
        Returns:
            True if valid, False otherwise
        """
        # Try with a known file pattern (TickData_structure.dat)
        # This file is date-independent so should exist
        test_url = f"{self.download_base_url}/{url_id}/TickData_structure.dat"
        
        try:
            response = self.session.head(test_url, timeout=10, allow_redirects=True)
            if response.status_code == 200:
                # Verify the date matches by trying a date-specific file
                date_formatted = date.replace('-', '')
                date_url = f"{self.download_base_url}/{url_id}/TC_{date_formatted}.txt"
                date_response = self.session.head(date_url, timeout=10, allow_redirects=True)
                
                # If we get 200, this is the right URL ID
                # If we get 404, the URL ID exists but this date isn't available
                return date_response.status_code == 200
            return False
        except requests.exceptions.RequestException as e:
            logger.debug(f"Error verifying URL ID {url_id}: {e}")
            return False
    
    def update_index(self, start_date: Optional[str] = None, 
                    end_date: Optional[str] = None,
                    force: bool = False) -> int:
        """
        Update the URL index for a date range
        
        Args:
            start_date: Start date (YYYY-MM-DD), defaults to today - 30 days
            end_date: End date (YYYY-MM-DD), defaults to today
            force: Force update even if already indexed
            
        Returns:
            Number of dates indexed
        """
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        if start_date is None:
            # Default to 30 days lookback
            start = datetime.now() - timedelta(days=30)
            start_date = start.strftime('%Y-%m-%d')
        
        logger.info(f"Updating index from {start_date} to {end_date}")
        
        # Generate date range
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        
        indexed_count = 0
        current = start
        
        while current <= end:
            date_str = current.strftime('%Y-%m-%d')
            
            # Skip if already indexed and not forcing update
            if not force and self.db.get_url_id(date_str) is not None:
                logger.debug(f"Skipping {date_str} (already indexed)")
                current += timedelta(days=1)
                continue
            
            # Skip weekends (rough filter)
            if current.weekday() >= 5:  # Saturday or Sunday
                self.db.add_url_index(date_str, -1, is_trading_day=False)
                logger.debug(f"Skipping {date_str} (weekend)")
                current += timedelta(days=1)
                continue
            
            # Try to discover URL ID
            url_id = self.discover_url_id(date_str)
            if url_id:
                indexed_count += 1
            
            current += timedelta(days=1)
        
        logger.info(f"Indexed {indexed_count} dates")
        return indexed_count
    
    def get_index_stats(self) -> dict:
        """Get statistics about the current index"""
        total = self.db.get_url_index_count()
        
        return {
            'total_dates': total,
            'earliest_date': self.earliest_date
        }
