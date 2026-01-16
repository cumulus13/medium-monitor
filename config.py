#!/usr/bin/env python3

# File: config.py
# Author: Hadi Cahyadi <cumulus13@gmail.com>
# Date: 2026-01-17
# Description: 
# License: MIT

import os
import sys
from pathlib import Path
from typing import Optional
from pydantic import BaseSettings, Field
# from loguru import logger
from richcolorlog import setup_logging  # type: ignore
logger = setup_logging(level="INFO", log_file=True, log_file_name=str(Path.home() / ".medium_monitor" / "medium_monitor.log"))


def get_config_file():
    config_file = None
    if sys.platform == 'win32':
        config_file_list = [
            Path(os.path.expandvars('%APPDATA%')) / '.medium_monitor' / Path('.env'),
            Path(os.path.expandvars('%USERPROFILE%')) / '.medium_monitor' / Path('.env'),

            Path(os.path.expandvars('%APPDATA%')) / '.medium_monitor' / f"{Path(__file__).stem}.ini",
            Path(os.path.expandvars('%USERPROFILE%')) / '.medium_monitor' / f"{Path(__file__).stem}.ini",

            Path(os.path.expandvars('%APPDATA%')) / '.medium_monitor' / f"{Path(__file__).stem}.toml",
            Path(os.path.expandvars('%USERPROFILE%')) / '.medium_monitor' / f"{Path(__file__).stem}.toml",

            Path(os.path.expandvars('%APPDATA%')) / '.medium_monitor' / f"{Path(__file__).stem}.json",
            Path(os.path.expandvars('%USERPROFILE%')) / '.medium_monitor' / f"{Path(__file__).stem}.json",

            Path(os.path.expandvars('%APPDATA%')) / '.medium_monitor' / f"{Path(__file__).stem}.yml",
            Path(os.path.expandvars('%USERPROFILE%')) / '.medium_monitor' / f"{Path(__file__).stem}.yml",

        ]
    else:    
        config_file_list = [
            Path(os.path.expanduser('~')) / '.medium_monitor' / Path('.env'),
            Path(os.path.expanduser('~')) / '.config' / '.medium_monitor' / Path('.env'),
            Path(os.path.expanduser('~')) / '.config' / Path('.env'),

            Path(os.path.expanduser('~')) / '.medium_monitor' / f"{Path(__file__).stem}.ini",
            Path(os.path.expanduser('~')) / '.config' / '.medium_monitor' / f"{Path(__file__).stem}.ini",
            Path(os.path.expanduser('~')) / '.config' / f"{Path(__file__).stem}.ini",
            
            Path(os.path.expanduser('~')) / '.medium_monitor' / f"{Path(__file__).stem}.toml",
            Path(os.path.expanduser('~')) / '.config' / '.medium_monitor' / f"{Path(__file__).stem}.toml",
            Path(os.path.expanduser('~')) / '.config' / f"{Path(__file__).stem}.toml",
            
            Path(os.path.expanduser('~')) / '.medium_monitor' / f"{Path(__file__).stem}.json",
            Path(os.path.expanduser('~')) / '.config' / '.medium_monitor' / f"{Path(__file__).stem}.json",
            Path(os.path.expanduser('~')) / '.config' / f"{Path(__file__).stem}.json",
            
            Path(os.path.expanduser('~')) / '.medium_monitor' / f"{Path(__file__).stem}.yml",
            Path(os.path.expanduser('~')) / '.config' / '.medium_monitor' / f"{Path(__file__).stem}.yml",
            Path(os.path.expanduser('~')) / '.config' / f"{Path(__file__).stem}.yml",
            
            ]
    for cf in config_file_list:
        if cf.is_file():
            config_file = cf
            break
        
    if config_file and not config_file.parent.is_dir():
        config_file.parent.mkdir(parents=True, exist_ok=True)

    config_file = config_file or Path(__file__).parent / Path('.env')

    return config_file

class Settings(BaseSettings):
    """Application settings with validation."""
    
    # RSS Configuration
    MEDIUM_USERNAME: str = Field(..., env="MEDIUM_USERNAME")
    RSS2JSON_API_KEY: Optional[str] = Field(None, env="RSS2JSON_API_KEY")
    CHECK_INTERVAL_MINUTES: int = Field(5, env="CHECK_INTERVAL_MINUTES")
    
    # Notification Configuration
    GROWL_SERVER: Optional[str] = Field("localhost", env="GROWL_SERVER")
    GROWL_PORT: int = Field(23053, env="GROWL_PORT")
    GROWL_PASSWORD: Optional[str] = Field(None, env="GROWL_PASSWORD")
    GROWL_APP_NAME: str = Field("Medium Monitor", env="GROWL_APP_NAME")
    
    # Storage Configuration
    REDIS_URL: Optional[str] = Field("redis://localhost:6379/0", env="REDIS_URL")
    DATA_DIR: Path = Field(Path.home() / ".medium_monitor", env="DATA_DIR")
    
    # Monitoring Configuration
    MAX_RETRIES: int = 3
    RETRY_DELAY: int = 30  # seconds
    REQUEST_TIMEOUT: int = 10  # seconds
    
    class Config:
        env_file = get_config_file()
        env_file_encoding = "utf-8"
        case_sensitive = False

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        # logger.add(
        #     self.DATA_DIR / "medium_monitor.log",
        #     rotation="1 day",
        #     retention="7 days",
        #     level="INFO"
        # )

settings = Settings()