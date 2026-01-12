"""
Configuration loader for SGX downloader
"""

import yaml
import logging
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)


def load_config(config_path: str = 'config.yaml') -> Dict[str, Any]:
    """
    Load configuration from YAML file
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Configuration dictionary
    """
    config_file = Path(config_path)
    
    if not config_file.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(config_file, 'r') as f:
        config = yaml.safe_load(f)
    
    # Resolve relative paths
    if 'database' in config:
        db_path = config['database'].get('path', 'sgx_data.db')
        if not Path(db_path).is_absolute():
            config['database']['path'] = str(config_file.parent / db_path)
    
    if 'directories' in config:
        for key, path in config['directories'].items():
            if not Path(path).is_absolute():
                config['directories'][key] = str(config_file.parent / path)
    
    logger.debug(f"Configuration loaded from {config_path}")
    return config


def get_file_patterns(config: Dict[str, Any]) -> Dict[str, str]:
    """Get file patterns from config"""
    return {
        name: info['pattern']
        for name, info in config.get('files', {}).items()
    }


def get_download_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """Get download configuration"""
    return config.get('download', {})


def get_sgx_urls(config: Dict[str, Any]) -> Dict[str, str]:
    """Get SGX URLs from config"""
    return config.get('sgx', {})
