"""
URL builder for SGX downloads
Constructs download URLs using date-to-urlID mappings
"""

import logging
from typing import Optional, Dict
from datetime import datetime

logger = logging.getLogger(__name__)


class URLBuilder:
    """Builds download URLs for SGX files"""
    
    def __init__(self, base_url: str, file_patterns: Dict[str, str], db_manager):
        """
        Initialize URL builder
        
        Args:
            base_url: Base URL for SGX downloads
            file_patterns: Dictionary of file type to pattern mappings
            db_manager: Database manager instance
        """
        self.base_url = base_url.rstrip('/')
        self.file_patterns = file_patterns
        self.db = db_manager
    
    def build_url(self, date: str, file_type: str) -> Optional[str]:
        """
        Build download URL for a specific file
        
        Args:
            date: Date in YYYY-MM-DD format
            file_type: One of WEBPXTICK, TickData_structure, TC, TC_structure
            
        Returns:
            Complete download URL or None if date not indexed
        """
        # Get URL ID from database
        url_id = self.db.get_url_id(date)
        
        if url_id is None:
            logger.warning(f"No URL ID found for date {date}")
            return None
        
        # Get file pattern
        if file_type not in self.file_patterns:
            logger.error(f"Unknown file type: {file_type}")
            return None
        
        pattern = self.file_patterns[file_type]
        
        # Format filename
        # Remove hyphens from date for filename (YYYYMMDD format)
        date_formatted = date.replace('-', '')
        filename = pattern.format(date=date_formatted)
        
        # Build complete URL
        url = f"{self.base_url}/{url_id}/{filename}"
        
        logger.debug(f"Built URL: {url}")
        return url
    
    def build_all_urls(self, date: str) -> Dict[str, Optional[str]]:
        """
        Build URLs for all file types for a given date
        
        Args:
            date: Date in YYYY-MM-DD format
            
        Returns:
            Dictionary mapping file types to URLs
        """
        urls = {}
        for file_type in self.file_patterns.keys():
            urls[file_type] = self.build_url(date, file_type)
        return urls
    
    def validate_date_format(self, date: str) -> bool:
        """
        Validate date format (YYYY-MM-DD)
        
        Args:
            date: Date string to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            datetime.strptime(date, '%Y-%m-%d')
            return True
        except ValueError:
            return False
