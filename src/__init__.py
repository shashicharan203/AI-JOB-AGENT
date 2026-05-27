"""Job Agent - Multi-source job aggregation system."""

__version__ = "1.0.0"
__author__ = "Job Agent Team"

from src.models.job import Job
from src.models.job_collection import JobCollection
from src.logger import setup_logger
from src.validators.job_validator import JobValidator, ValidationResult
from src.processors.normalizer import JobNormalizer
from src.processors.deduplicator import JobDeduplicator, DeduplicationStats
from src.aggregator import DataAggregator, AggregationStats, SortCriterion
from src.exporters.csv_exporter import CSVExporter
from src.exporters.report_generator import ReportGenerator
from src.job_agent import JobAgent, ScrapeResult

__all__ = [
    'Job',
    'JobCollection',
    'setup_logger',
    'JobValidator',
    'ValidationResult',
    'JobNormalizer',
    'JobDeduplicator',
    'DeduplicationStats',
    'DataAggregator',
    'AggregationStats',
    'SortCriterion',
    'CSVExporter',
    'ReportGenerator',
    'JobAgent',
    'ScrapeResult',
]
