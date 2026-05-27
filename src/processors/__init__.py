"""
Processor modules for Job Agent.
"""

from src.processors.normalizer import JobNormalizer
from src.processors.deduplicator import JobDeduplicator, DeduplicationStats

__all__ = [
    'JobNormalizer',
    'JobDeduplicator',
    'DeduplicationStats',
]