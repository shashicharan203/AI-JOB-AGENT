"""
CSV export utilities for saving job data to CSV files.
"""

import csv
from pathlib import Path
from datetime import datetime
from typing import List, Optional
import pandas as pd
from src.models.job import Job
from src.models.job_collection import JobCollection
from src.logger import setup_logger
from config.config import OUTPUT_DIR, CSV_COLUMNS

logger = setup_logger(__name__)


class CSVExporter:
    """Utilities for exporting job data to CSV format."""
    
    @staticmethod
    def _generate_filename(job_title: str, timestamp: bool = True) -> str:
        """
        Generate CSV filename with optional timestamp.
        
        Args:
            job_title: Job title to include in filename
            timestamp: Whether to include timestamp
            
        Returns:
            Generated filename
        """
        # Clean job title for filename
        clean_title = "".join(c if c.isalnum() else "_" for c in job_title)
        clean_title = clean_title[:50]  # Limit length
        
        if timestamp:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"jobs_{clean_title}_{ts}.csv"
        else:
            filename = f"jobs_{clean_title}.csv"
        
        return filename
    
    @staticmethod
    def export_jobs(jobs: List[Job], output_path: Optional[Path] = None,
                   filename: Optional[str] = None, job_title: str = "search") -> Path:
        """
        Export list of jobs to CSV file.
        
        Args:
            jobs: List of Job objects to export
            output_path: Custom output path (defaults to OUTPUT_DIR)
            filename: Custom filename (auto-generated if not provided)
            job_title: Job title for filename generation
            
        Returns:
            Path to created CSV file
            
        Raises:
            IOError: If file writing fails
        """
        if output_path is None:
            output_path = OUTPUT_DIR
        
        output_path = Path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)
        
        if filename is None:
            filename = CSVExporter._generate_filename(job_title)
        
        filepath = output_path / filename
        
        try:
            # Convert jobs to list of dictionaries
            job_dicts = [job.to_dict() for job in jobs]
            
            # Write to CSV
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=CSV_COLUMNS)
                writer.writeheader()
                writer.writerows(job_dicts)
            
            logger.info(f"Successfully exported {len(jobs)} jobs to {filepath}")
            return filepath
        
        except IOError as e:
            logger.error(f"Failed to export jobs to CSV: {e}")
            raise
    
    @staticmethod
    def export_collection(collection: JobCollection, output_path: Optional[Path] = None,
                         filename: Optional[str] = None, job_title: str = "search") -> Path:
        """
        Export job collection to CSV file.
        
        Args:
            collection: JobCollection object to export
            output_path: Custom output path (defaults to OUTPUT_DIR)
            filename: Custom filename
            job_title: Job title for filename generation
            
        Returns:
            Path to created CSV file
        """
        return CSVExporter.export_jobs(
            collection.jobs,
            output_path=output_path,
            filename=filename,
            job_title=job_title
        )
    
    @staticmethod
    def export_with_pandas(jobs: List[Job], output_path: Optional[Path] = None,
                          filename: Optional[str] = None, job_title: str = "search") -> Path:
        """
        Export jobs using pandas DataFrame (alternative method).
        Useful for advanced formatting and operations.
        
        Args:
            jobs: List of Job objects to export
            output_path: Custom output path
            filename: Custom filename
            job_title: Job title for filename generation
            
        Returns:
            Path to created CSV file
        """
        if output_path is None:
            output_path = OUTPUT_DIR
        
        output_path = Path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)
        
        if filename is None:
            filename = CSVExporter._generate_filename(job_title)
        
        filepath = output_path / filename
        
        try:
            # Convert to DataFrame
            job_dicts = [job.to_dict() for job in jobs]
            df = pd.DataFrame(job_dicts)
            
            # Reorder columns to match CSV_COLUMNS
            df = df[[col for col in CSV_COLUMNS if col in df.columns]]
            
            # Export to CSV
            df.to_csv(filepath, index=False, encoding='utf-8')
            
            logger.info(f"Successfully exported {len(jobs)} jobs to {filepath} using pandas")
            return filepath
        
        except Exception as e:
            logger.error(f"Failed to export jobs using pandas: {e}")
            raise
    
    @staticmethod
    def append_to_csv(jobs: List[Job], filepath: Path) -> None:
        """
        Append jobs to existing CSV file.
        
        Args:
            jobs: List of Job objects to append
            filepath: Path to existing CSV file
            
        Raises:
            IOError: If file operations fail
        """
        filepath = Path(filepath)
        
        try:
            job_dicts = [job.to_dict() for job in jobs]
            
            # Check if file exists and has content
            file_exists = filepath.exists() and filepath.stat().st_size > 0
            
            with open(filepath, 'a', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=CSV_COLUMNS)
                
                # Write header only if file is new
                if not file_exists:
                    writer.writeheader()
                
                writer.writerows(job_dicts)
            
            logger.info(f"Successfully appended {len(jobs)} jobs to {filepath}")
        
        except IOError as e:
            logger.error(f"Failed to append jobs to CSV: {e}")
            raise
    
    @staticmethod
    def export_with_summary(collection: JobCollection, output_path: Optional[Path] = None,
                           job_title: str = "search") -> dict:
        """
        Export jobs and generate summary report.
        
        Args:
            collection: JobCollection object
            output_path: Custom output path
            job_title: Job title for filename
            
        Returns:
            Dictionary with export details and summary
        """
        csv_path = CSVExporter.export_collection(collection, output_path, job_title=job_title)
        
        summary = collection.get_summary()
        summary['csv_file'] = str(csv_path)
        summary['export_timestamp'] = datetime.now().isoformat()
        
        logger.info(f"Export summary: {summary}")
        
        return summary
