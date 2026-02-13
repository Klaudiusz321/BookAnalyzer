#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Performance Optimizer - Caching, batch processing, and memory optimization
Designed to handle large books efficiently while maintaining quality.
"""

import os
import json
import pickle
import hashlib
import gc
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable, Union
from dataclasses import dataclass
from functools import lru_cache, wraps
import time
import psutil
import numpy as np


@dataclass
class CacheConfig:
    """Configuration for caching system"""
    enable_disk_cache: bool = True
    enable_memory_cache: bool = True
    cache_dir: str = "cache"
    max_memory_cache_size: int = 100  # MB
    cache_ttl: int = 86400  # 24 hours in seconds
    auto_cleanup: bool = True


@dataclass 
class BatchConfig:
    """Configuration for batch processing"""
    batch_size: int = 50
    max_memory_usage: float = 0.7  # 70% of available RAM
    enable_gc: bool = True
    gc_threshold: int = 100  # Pages processed before GC


class MemoryMonitor:
    """Monitor memory usage and trigger cleanup when needed"""
    
    def __init__(self, max_memory_ratio: float = 0.8):
        self.max_memory_ratio = max_memory_ratio
        self.process = psutil.Process()
        self.initial_memory = self.get_memory_usage()
    
    def get_memory_usage(self) -> float:
        """Get current memory usage in MB"""
        return self.process.memory_info().rss / 1024 / 1024
    
    def get_memory_percent(self) -> float:
        """Get memory usage as percentage of total system memory"""
        return psutil.virtual_memory().percent
    
    def should_cleanup(self) -> bool:
        """Check if memory cleanup is needed"""
        current_percent = self.get_memory_percent()
        return current_percent > (self.max_memory_ratio * 100)
    
    def force_cleanup(self):
        """Force garbage collection and memory cleanup"""
        gc.collect()
        
    def get_memory_stats(self) -> Dict[str, float]:
        """Get comprehensive memory statistics"""
        current_memory = self.get_memory_usage()
        return {
            'current_mb': current_memory,
            'initial_mb': self.initial_memory,
            'growth_mb': current_memory - self.initial_memory,
            'system_percent': self.get_memory_percent(),
            'available_mb': psutil.virtual_memory().available / 1024 / 1024
        }


class DiskCache:
    """Disk-based caching system"""
    
    def __init__(self, cache_dir: str = "cache", ttl: int = 86400):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.ttl = ttl
    
    def _get_cache_path(self, key: str) -> Path:
        """Get cache file path for given key"""
        return self.cache_dir / f"{key}.pkl"
    
    def _is_expired(self, cache_path: Path) -> bool:
        """Check if cache file is expired"""
        if not cache_path.exists():
            return True
        
        age = time.time() - cache_path.stat().st_mtime
        return age > self.ttl
    
    def get(self, key: str) -> Optional[Any]:
        """Get item from cache"""
        cache_path = self._get_cache_path(key)
        
        if self._is_expired(cache_path):
            return None
        
        try:
            with open(cache_path, 'rb') as f:
                return pickle.load(f)
        except Exception:
            return None
    
    def set(self, key: str, value: Any) -> bool:
        """Set item in cache"""
        try:
            cache_path = self._get_cache_path(key)
            with open(cache_path, 'wb') as f:
                pickle.dump(value, f, protocol=pickle.HIGHEST_PROTOCOL)
            return True
        except Exception:
            return False
    
    def cleanup_expired(self):
        """Remove expired cache files"""
        for cache_file in self.cache_dir.glob("*.pkl"):
            if self._is_expired(cache_file):
                try:
                    cache_file.unlink()
                except Exception:
                    pass
    
    def clear_all(self):
        """Clear all cache files"""
        for cache_file in self.cache_dir.glob("*.pkl"):
            try:
                cache_file.unlink()
            except Exception:
                pass
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        cache_files = list(self.cache_dir.glob("*.pkl"))
        total_size = sum(f.stat().st_size for f in cache_files)
        
        return {
            'file_count': len(cache_files),
            'total_size_mb': total_size / 1024 / 1024,
            'cache_dir': str(self.cache_dir)
        }


class CacheManager:
    """Combined memory and disk caching manager"""
    
    def __init__(self, config: CacheConfig):
        self.config = config
        self.memory_cache = {} if config.enable_memory_cache else None
        self.disk_cache = DiskCache(config.cache_dir, config.cache_ttl) if config.enable_disk_cache else None
        self.cache_hits = 0
        self.cache_misses = 0
    
    def _generate_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """Generate cache key from function call"""
        # Create a hash of the function name and arguments
        content = f"{func_name}:{str(args)}:{str(sorted(kwargs.items()))}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """Get item from cache (memory first, then disk)"""
        # Try memory cache first
        if self.memory_cache and key in self.memory_cache:
            self.cache_hits += 1
            return self.memory_cache[key]
        
        # Try disk cache
        if self.disk_cache:
            value = self.disk_cache.get(key)
            if value is not None:
                self.cache_hits += 1
                # Store in memory cache for faster future access
                if self.memory_cache:
                    self.memory_cache[key] = value
                return value
        
        self.cache_misses += 1
        return None
    
    def set(self, key: str, value: Any):
        """Set item in cache"""
        # Store in memory cache
        if self.memory_cache:
            self.memory_cache[key] = value
        
        # Store in disk cache
        if self.disk_cache:
            self.disk_cache.set(key, value)
    
    def cleanup(self):
        """Cleanup expired cache entries"""
        if self.disk_cache:
            self.disk_cache.cleanup_expired()
        
        # Simple memory cache cleanup (could be improved)
        if self.memory_cache and len(self.memory_cache) > 100:
            # Remove oldest 20% of entries (simplified)
            keys_to_remove = list(self.memory_cache.keys())[:len(self.memory_cache) // 5]
            for key in keys_to_remove:
                del self.memory_cache[key]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        stats = {
            'hits': self.cache_hits,
            'misses': self.cache_misses,
            'hit_rate': self.cache_hits / max(1, self.cache_hits + self.cache_misses)
        }
        
        if self.memory_cache:
            stats['memory_cache_entries'] = len(self.memory_cache)
        
        if self.disk_cache:
            stats.update(self.disk_cache.get_cache_stats())
        
        return stats


def cached_function(cache_manager: CacheManager):
    """Decorator for caching function results"""
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = cache_manager._generate_key(func.__name__, args, kwargs)
            
            # Try to get from cache
            cached_result = cache_manager.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache_manager.set(cache_key, result)
            
            return result
        return wrapper
    return decorator


class BatchProcessor:
    """Batch processing system for large documents"""
    
    def __init__(self, config: BatchConfig):
        self.config = config
        self.memory_monitor = MemoryMonitor(config.max_memory_usage)
        self.processed_count = 0
    
    def process_in_batches(self, items: List[Any], 
                          processor_func: Callable[[List[Any]], List[Any]],
                          progress_callback: Optional[Callable] = None) -> List[Any]:
        """Process items in batches with memory management"""
        results = []
        total_items = len(items)
        
        print(f"🔄 Processing {total_items} items in batches of {self.config.batch_size}")
        
        for i in range(0, total_items, self.config.batch_size):
            batch = items[i:i + self.config.batch_size]
            batch_num = i // self.config.batch_size + 1
            total_batches = (total_items + self.config.batch_size - 1) // self.config.batch_size
            
            print(f"   Processing batch {batch_num}/{total_batches} ({len(batch)} items)")
            
            # Process batch
            batch_results = processor_func(batch)
            results.extend(batch_results)
            
            self.processed_count += len(batch)
            
            # Memory management
            if self.config.enable_gc and self.processed_count % self.config.gc_threshold == 0:
                if self.memory_monitor.should_cleanup():
                    print(f"   🧹 Memory cleanup triggered (usage: {self.memory_monitor.get_memory_percent():.1f}%)")
                    self.memory_monitor.force_cleanup()
            
            # Progress callback
            if progress_callback:
                progress_callback(self.processed_count, total_items)
        
        return results
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get processing statistics"""
        memory_stats = self.memory_monitor.get_memory_stats()
        return {
            'processed_items': self.processed_count,
            'batch_size': self.config.batch_size,
            'memory_stats': memory_stats
        }


class PerformanceOptimizer:
    """Main performance optimization coordinator"""
    
    def __init__(self, cache_config: Optional[CacheConfig] = None, 
                 batch_config: Optional[BatchConfig] = None):
        self.cache_config = cache_config or CacheConfig()
        self.batch_config = batch_config or BatchConfig()
        
        self.cache_manager = CacheManager(self.cache_config)
        self.batch_processor = BatchProcessor(self.batch_config)
        
        self.start_time = time.time()
        self.stage_times = {}
    
    def start_stage(self, stage_name: str):
        """Start timing a processing stage"""
        self.stage_times[stage_name] = time.time()
    
    def end_stage(self, stage_name: str) -> float:
        """End timing a processing stage and return duration"""
        if stage_name in self.stage_times:
            duration = time.time() - self.stage_times[stage_name]
            self.stage_times[stage_name] = duration
            return duration
        return 0.0
    
    def create_cached_function(self, func: Callable) -> Callable:
        """Create a cached version of a function"""
        return cached_function(self.cache_manager)(func)
    
    def process_large_batch(self, items: List[Any], 
                           processor_func: Callable,
                           progress_callback: Optional[Callable] = None) -> List[Any]:
        """Process large batch with optimization"""
        return self.batch_processor.process_in_batches(
            items, processor_func, progress_callback
        )
    
    def optimize_numpy_operations(self):
        """Optimize NumPy operations"""
        # Set NumPy to use multiple threads
        try:
            import numpy as np
            # Use all available cores for NumPy operations
            num_cores = os.cpu_count()
            os.environ['OMP_NUM_THREADS'] = str(num_cores)
            os.environ['MKL_NUM_THREADS'] = str(num_cores)
        except Exception:
            pass
    
    def cleanup_and_stats(self) -> Dict[str, Any]:
        """Cleanup and return performance statistics"""
        # Cleanup caches
        if self.cache_config.auto_cleanup:
            self.cache_manager.cleanup()
        
        # Calculate total processing time
        total_time = time.time() - self.start_time
        
        # Compile statistics
        stats = {
            'total_processing_time': total_time,
            'stage_times': dict(self.stage_times),
            'cache_stats': self.cache_manager.get_stats(),
            'batch_stats': self.batch_processor.get_processing_stats()
        }
        
        return stats
    
    def print_performance_report(self):
        """Print a comprehensive performance report"""
        stats = self.cleanup_and_stats()
        
        print("\n" + "="*60)
        print("🚀 PERFORMANCE REPORT")
        print("="*60)
        
        print(f"⏱️  Total processing time: {stats['total_processing_time']:.2f}s")
        
        if stats['stage_times']:
            print("\n📊 Stage breakdown:")
            for stage, time_taken in stats['stage_times'].items():
                print(f"   {stage}: {time_taken:.2f}s")
        
        cache_stats = stats['cache_stats']
        print(f"\n💾 Cache performance:")
        print(f"   Hit rate: {cache_stats['hit_rate']:.1%}")
        print(f"   Hits: {cache_stats['hits']}, Misses: {cache_stats['misses']}")
        
        if 'memory_cache_entries' in cache_stats:
            print(f"   Memory cache entries: {cache_stats['memory_cache_entries']}")
        
        if 'file_count' in cache_stats:
            print(f"   Disk cache files: {cache_stats['file_count']}")
            print(f"   Disk cache size: {cache_stats['total_size_mb']:.1f} MB")
        
        batch_stats = stats['batch_stats']
        memory_stats = batch_stats['memory_stats']
        
        print(f"\n🧠 Memory usage:")
        print(f"   Current: {memory_stats['current_mb']:.1f} MB")
        print(f"   Growth: {memory_stats['growth_mb']:.1f} MB")
        print(f"   System usage: {memory_stats['system_percent']:.1f}%")
        print(f"   Available: {memory_stats['available_mb']:.1f} MB")
        
        print(f"\n📦 Batch processing:")
        print(f"   Items processed: {batch_stats['processed_items']}")
        print(f"   Batch size: {batch_stats['batch_size']}")
        
        print("="*60)


# Example usage functions
def create_optimized_pdf_processor(pdf_processor_class):
    """Create an optimized version of PDF processor"""
    optimizer = PerformanceOptimizer()
    
    # Cache the page extraction
    @cached_function(optimizer.cache_manager)
    def cached_extract_pages(pdf_path: str):
        processor = pdf_processor_class()
        return processor.extract_pages(pdf_path)
    
    return cached_extract_pages, optimizer


def create_optimized_vectorizer(vectorizer_class, config):
    """Create an optimized version of text vectorizer"""
    optimizer = PerformanceOptimizer(
        batch_config=BatchConfig(batch_size=32)  # Smaller batches for vectorization
    )
    
    vectorizer = vectorizer_class(config)
    
    def optimized_vectorize_sentences(sentences: List[str]):
        def batch_vectorize(sentence_batch: List[str]):
            return vectorizer.vectorize_sentences(sentence_batch)
        
        return optimizer.process_large_batch(sentences, batch_vectorize)
    
    return optimized_vectorize_sentences, optimizer


# Usage example
if __name__ == "__main__":
    # Example: Optimized text processing
    optimizer = PerformanceOptimizer(
        cache_config=CacheConfig(enable_disk_cache=True, cache_ttl=3600),
        batch_config=BatchConfig(batch_size=100)
    )
    
    # Enable NumPy optimizations
    optimizer.optimize_numpy_operations()
    
    # Simulate processing large dataset
    def dummy_processor(items):
        # Simulate some processing
        time.sleep(0.1)  
        return [f"processed_{item}" for item in items]
    
    # Create cached version
    cached_processor = optimizer.create_cached_function(dummy_processor)
    
    # Process in batches
    large_dataset = list(range(1000))
    
    optimizer.start_stage("processing")
    results = optimizer.process_large_batch(large_dataset, cached_processor)
    optimizer.end_stage("processing")
    
    # Print performance report
    optimizer.print_performance_report()
    
    print(f"\n✅ Processed {len(results)} items")