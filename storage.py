#!/usr/bin/env python3

# File: storage.py
# Author: Hadi Cahyadi <cumulus13@gmail.com>
# Date: 2026-01-17
# Description: 
# License: MIT

import json
import pickle
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
import hashlib
# from loguru import logger
from richcolorlog import setup_logging  # type: ignore
logger = setup_logging()


try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available, using file storage")

from config import settings

class ArticleStorage:
    """Persistent storage for article tracking."""
    
    def __init__(self):
        self.storage_file = settings.DATA_DIR / "articles.json"
        self.redis_client = None
        
        if REDIS_AVAILABLE and settings.REDIS_URL:
            try:
                self.redis_client = redis.from_url(
                    settings.REDIS_URL,
                    decode_responses=False  # Keep as False to handle binary data
                )
                self.redis_client.ping()
                logger.info("Connected to Redis storage")
            except Exception as e:
                logger.error(f"Redis connection failed: {e}")
                self.redis_client = None
        
        self._load_from_file()
    
    def _load_from_file(self):
        """Load articles from JSON file."""
        if self.storage_file.exists():
            try:
                with open(self.storage_file, 'r') as f:
                    self.articles = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load storage file: {e}")
                self.articles = {}
        else:
            self.articles = {}
    
    def _save_to_file(self):
        """Save articles to JSON file."""
        try:
            with open(self.storage_file, 'w') as f:
                json.dump(self.articles, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save storage file: {e}")
    
    def _generate_key(self, article: Dict) -> str:
        """Generate unique key for article."""
        content = f"{article.get('title', '')}{article.get('link', '')}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _serialize_for_redis(self, data: Dict) -> Dict:
        """Serialize complex data types for Redis storage."""
        serialized = {}
        for key, value in data.items():
            if isinstance(value, (list, dict)):
                # Serialize lists/dicts as JSON strings
                serialized[key] = json.dumps(value, ensure_ascii=False)
            elif isinstance(value, datetime):
                serialized[key] = value.isoformat()
            else:
                serialized[key] = str(value) if value is not None else ""
        return serialized
    
    def _deserialize_from_redis(self, data: Dict) -> Dict:
        """Deserialize data from Redis storage."""
        deserialized = {}
        for key, value in data.items():
            if isinstance(value, bytes):
                value = value.decode('utf-8')
            
            # Try to deserialize JSON fields
            if key in ['categories', 'added_at'] or (isinstance(value, str) and value.startswith('[') or value.startswith('{')):
                try:
                    deserialized[key] = json.loads(value)
                except (json.JSONDecodeError, TypeError):
                    deserialized[key] = value
            else:
                deserialized[key] = value
        return deserialized
    
    def article_exists(self, article: Dict) -> bool:
        """Check if article already exists in storage."""
        article_id = self._generate_key(article)
        
        if self.redis_client:
            try:
                return self.redis_client.exists(f"article:{article_id}") > 0
            except Exception as e:
                logger.error(f"Redis exists check failed: {e}")
                return False
        else:
            return article_id in self.articles
    
    def add_article(self, article: Dict) -> bool:
        """Add new article to storage."""
        article_id = self._generate_key(article)
        article_data = {
            **article,
            'added_at': datetime.now().isoformat(),
            'id': article_id
        }
        
        if self.redis_client:
            try:
                # Serialize data for Redis
                serialized_data = self._serialize_for_redis(article_data)
                
                # Store in Redis hash
                self.redis_client.hset(
                    f"article:{article_id}",
                    mapping=serialized_data
                )
                
                # Add to article index with timestamp
                self.redis_client.zadd(
                    "article_index",
                    {article_id: datetime.now().timestamp()}
                )
                
                logger.debug(f"Article stored in Redis: {article_id}")
                return True
                
            except Exception as e:
                logger.error(f"Redis storage failed: {e}")
                # Fall back to file storage
                return self._add_to_file(article_id, article_data)
        else:
            return self._add_to_file(article_id, article_data)
    
    def _add_to_file(self, article_id: str, article_data: Dict) -> bool:
        """Add article to file storage."""
        try:
            self.articles[article_id] = article_data
            self._save_to_file()
            logger.debug(f"Article stored in file: {article_id}")
            return True
        except Exception as e:
            logger.error(f"File storage failed: {e}")
            return False
    
    def get_article(self, article_id: str) -> Optional[Dict]:
        """Retrieve article from storage."""
        if self.redis_client:
            try:
                data = self.redis_client.hgetall(f"article:{article_id}")
                if data:
                    return self._deserialize_from_redis(data)
            except Exception as e:
                logger.error(f"Redis retrieval failed: {e}")
        
        return self.articles.get(article_id)
    
    def get_new_articles(self, articles: List[Dict]) -> List[Dict]:
        """Filter out articles that are already in storage."""
        new_articles = []
        for article in articles:
            if not self.article_exists(article):
                new_articles.append(article)
        
        logger.debug(f"Found {len(new_articles)} new articles out of {len(articles)} total")
        return new_articles
    
    def get_recent_articles(self, limit: int = 50) -> List[Dict]:
        """Get most recent articles from storage."""
        articles = []
        
        if self.redis_client:
            try:
                # Get recent article IDs from sorted set
                article_ids = self.redis_client.zrevrange(
                    "article_index",
                    0,
                    limit - 1
                )
                
                for article_id in article_ids:
                    if isinstance(article_id, bytes):
                        article_id = article_id.decode('utf-8')
                    
                    data = self.redis_client.hgetall(f"article:{article_id}")
                    if data:
                        articles.append(self._deserialize_from_redis(data))
            except Exception as e:
                logger.error(f"Redis recent articles failed: {e}")
                # Fall back to file storage
                pass
        
        if not articles:
            # Get from file storage
            sorted_articles = sorted(
                self.articles.values(),
                key=lambda x: x.get('added_at', ''),
                reverse=True
            )
            articles = sorted_articles[:limit]
        
        return articles
    
    def cleanup_old_articles(self, days_old: int = 30):
        """Remove articles older than specified days."""
        cutoff = datetime.now() - timedelta(days=days_old)
        cutoff_timestamp = cutoff.timestamp()
        
        if self.redis_client:
            try:
                # Get old article IDs from sorted set
                old_article_ids = self.redis_client.zrangebyscore(
                    "article_index",
                    0,
                    cutoff_timestamp
                )
                
                # Remove old articles
                for article_id in old_article_ids:
                    if isinstance(article_id, bytes):
                        article_id = article_id.decode('utf-8')
                    
                    self.redis_client.delete(f"article:{article_id}")
                    self.redis_client.zrem("article_index", article_id)
                
                if old_article_ids:
                    logger.info(f"Cleaned up {len(old_article_ids)} old articles from Redis")
                    
            except Exception as e:
                logger.error(f"Redis cleanup failed: {e}")
        else:
            # File storage cleanup
            to_delete = []
            for article_id, article_data in self.articles.items():
                added_at_str = article_data.get('added_at', '')
                try:
                    added_at = datetime.fromisoformat(added_at_str)
                    if added_at < cutoff:
                        to_delete.append(article_id)
                except (ValueError, TypeError):
                    # If date is invalid, keep it for now
                    pass
            
            for article_id in to_delete:
                del self.articles[article_id]
            
            if to_delete:
                self._save_to_file()
                logger.info(f"Cleaned up {len(to_delete)} old articles from file")
    
    def get_stats(self) -> Dict:
        """Get storage statistics."""
        if self.redis_client:
            try:
                total_articles = self.redis_client.zcard("article_index")
                return {
                    "total_articles": total_articles,
                    "storage_type": "redis",
                    "status": "connected"
                }
            except Exception as e:
                logger.error(f"Redis stats failed: {e}")
        
        return {
            "total_articles": len(self.articles),
            "storage_type": "file",
            "status": "active"
        }

storage = ArticleStorage()