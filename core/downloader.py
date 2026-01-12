"""
File downloader for SGX data
Handles HTTP downloads with retry logic and progress tracking
"""

import logging
import requests
import time
import tempfile
import shutil
from pathlib import Path
from typing import Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)


class Downloader:
    """Handles file downloads with retry logic"""
    
    def __init__(self, config: dict, db_manager):
        """
        Initialize downloader
        
        Args:
            config: Configuration dictionary
            db_manager: Database manager instance
        """
        self.db = db_manager
        self.timeout = config['download']['timeout']
        self.max_retries = config['download']['max_retries']
        self.retry_delay_base = config['download']['retry_delay_base']
        self.chunk_size = config['download']['chunk_size']
        self.user_agent = config['download']['user_agent']
        self.downloads_dir = Path(config['directories']['downloads'])
        
        # Create downloads directory
        self.downloads_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup session
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': self.user_agent
        })
    
    def download_file(self, url: str, output_path: Path, 
                     date: str, file_type: str) -> bool:
        """
        Download a file with retry logic
        
        Args:
            url: URL to download from
            output_path: Path where file should be saved
            date: Date associated with this download (for logging)
            file_type: Type of file being downloaded
            
        Returns:
            True if successful, False otherwise
        """
        start_time = time.time()
        
        for attempt in range(self.max_retries):
            try:
                logger.info(f"[{date}] Downloading {file_type} (attempt {attempt + 1}/{self.max_retries})")
                logger.debug(f"URL: {url}")
                
                # Make request
                response = self.session.get(url, timeout=self.timeout, stream=True)
                response.raise_for_status()
                
                # Get file size if available
                file_size = int(response.headers.get('content-length', 0))
                
                # Download to temporary file first (atomic write)
                with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
                    tmp_path = Path(tmp_file.name)
                    
                    downloaded = 0
                    for chunk in response.iter_content(chunk_size=self.chunk_size):
                        if chunk:
                            tmp_file.write(chunk)
                            downloaded += len(chunk)
                    
                    # Verify size if we had content-length
                    if file_size > 0 and downloaded != file_size:
                        logger.warning(f"Size mismatch: expected {file_size}, got {downloaded}")
                
                # Move to final location
                output_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(tmp_path), str(output_path))
                
                # Calculate duration
                duration = time.time() - start_time
                
                # Update database
                self.db.update_download_status(
                    date, file_type, 'success',
                    file_path=str(output_path.relative_to(self.downloads_dir.parent)),
                    file_size=downloaded
                )
                
                # Log success
                size_mb = downloaded / (1024 * 1024)
                logger.info(f"[{date}] ✓ Downloaded {file_type} ({size_mb:.2f} MB) in {duration:.1f}s")
                
                return True
                
            except requests.exceptions.HTTPError as e:
                error_msg = f"HTTP {e.response.status_code}"
                
                if e.response.status_code == 404:
                    # File not found - don't retry
                    logger.warning(f"[{date}] File not found: {file_type}")
                    self.db.update_download_status(
                        date, file_type, 'failed',
                        error_message=f"{error_msg} - File not available"
                    )
                    return False
                
                # Other HTTP errors - retry
                logger.warning(f"[{date}] HTTP error downloading {file_type}: {error_msg}")
                self._handle_retry(attempt, date, file_type, error_msg)
                
            except requests.exceptions.Timeout:
                error_msg = "Request timeout"
                logger.warning(f"[{date}] Timeout downloading {file_type}")
                self._handle_retry(attempt, date, file_type, error_msg)
                
            except requests.exceptions.RequestException as e:
                error_msg = str(e)
                logger.warning(f"[{date}] Network error downloading {file_type}: {error_msg}")
                self._handle_retry(attempt, date, file_type, error_msg)
                
            except Exception as e:
                error_msg = str(e)
                logger.error(f"[{date}] Unexpected error downloading {file_type}: {error_msg}")
                self._handle_retry(attempt, date, file_type, error_msg)
        
        # All retries exhausted
        logger.error(f"[{date}] ✗ Failed to download {file_type} after {self.max_retries} attempts")
        self.db.update_download_status(
            date, file_type, 'failed',
            error_message=f"Max retries ({self.max_retries}) exceeded"
        )
        self.db.increment_retry_count(date, file_type)
        
        return False
    
    def _handle_retry(self, attempt: int, date: str, file_type: str, error_msg: str):
        """Handle retry logic with exponential backoff"""
        if attempt < self.max_retries - 1:
            # Exponential backoff: 5s, 10s, 20s
            wait_time = self.retry_delay_base * (2 ** attempt)
            logger.info(f"[{date}] Retrying in {wait_time}s...")
            time.sleep(wait_time)
        else:
            # Last attempt failed
            self.db.update_download_status(
                date, file_type, 'failed',
                error_message=error_msg
            )
    
    def download_all_for_date(self, date: str, url_builder, 
                             file_types: Optional[list] = None) -> Tuple[int, int]:
        """
        Download all files for a specific date
        
        Args:
            date: Date in YYYY-MM-DD format
            url_builder: URLBuilder instance
            file_types: List of file types to download (None = all)
            
        Returns:
            Tuple of (successful_count, failed_count)
        """
        if file_types is None:
            file_types = list(url_builder.file_patterns.keys())
        
        success_count = 0
        failed_count = 0
        
        logger.info(f"[{date}] Starting download for {len(file_types)} files")
        
        for file_type in file_types:
            # Build URL
            url = url_builder.build_url(date, file_type)
            
            if url is None:
                logger.warning(f"[{date}] Could not build URL for {file_type}")
                failed_count += 1
                continue
            
            # Determine output path
            date_formatted = date.replace('-', '')
            if '{date}' in url_builder.file_patterns[file_type]:
                filename = url_builder.file_patterns[file_type].format(date=date_formatted)
            else:
                filename = url_builder.file_patterns[file_type]
            
            # Organize by date folder
            output_path = self.downloads_dir / date / filename
            
            # Add to database if not exists
            self.db.add_download(date, file_type, 'pending')
            
            # Download
            if self.download_file(url, output_path, date, file_type):
                success_count += 1
            else:
                failed_count += 1
        
        logger.info(f"[{date}] Completed: {success_count} successful, {failed_count} failed")
        
        return success_count, failed_count
