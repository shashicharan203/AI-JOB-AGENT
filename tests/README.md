# Phase 1 Test Suite

Comprehensive unit tests for Job Agent Phase 1 components.

## Test Coverage

### 1. **Job Model Tests** ([test_job_model.py](test_job_model.py))
Tests the `Job` data class with 15+ test cases:

**Fixtures:**
- Valid job creation with all fields
- Optional fields handling

**Validation Tests:**
- Missing title validation
- Missing company validation
- Missing application link validation
- Invalid URL format detection
- Invalid source detection

**Method Tests:**
- `to_dict()` conversion
- `get_unique_id()` generation
- Unique ID consistency across identical jobs
- String representation

**Test Count:** 13 tests

---

### 2. **JobCollection Model Tests** ([test_job_collection.py](test_job_collection.py))
Tests the `JobCollection` class with 20+ test cases:

**Basic Operations:**
- Create empty collection
- Add single job
- Add multiple jobs
- Type validation

**Filtering Methods:**
- Get all jobs
- Filter by source
- Filter by company
- Filter by location
- Filter by job type

**Deduplication:**
- Remove exact duplicates

**Sorting:**
- Sort by company
- Sort by location
- Sort by date

**Utility Methods:**
- Summary generation
- List-of-dict conversion
- Iteration and indexing
- Length operations

**Test Count:** 20 tests

---

### 3. **DataCleaner Utility Tests** ([test_data_cleaner.py](test_data_cleaner.py))
Tests the `DataCleaner` utility class with 25+ test cases:

**Text Cleaning:**
- Basic whitespace removal
- Empty/None text handling
- HTML tag removal
- HTML entity decoding

**Field-Specific Cleaning:**
- Job title standardization
- Company name suffix removal
- Location standardization (Bangalore, Remote, etc.)
- Salary cleaning (remove symbols, units)
- Job type standardization
- Experience requirement extraction
- URL protocol addition
- Job description truncation

**Complete Data Cleaning:**
- Full job data dictionary cleaning
- Handling missing optional fields

**Test Count:** 25 tests

---

### 4. **Deduplicator Utility Tests** ([test_deduplicator.py](test_deduplicator.py))
Tests the `Deduplicator` utility class with 20+ test cases:

**Similarity Calculation:**
- Identical strings (score: 1.0)
- Different strings (score < 0.5)
- Case insensitivity

**Exact Duplicate Detection:**
- Same application link detection
- Different links detection
- Case-insensitive URL comparison

**Fuzzy Matching:**
- Similar jobs detection (same company+title)
- Different jobs detection

**Exact Duplicate Removal:**
- Single duplicate removal
- Multiple duplicates removal
- No duplicates scenario

**Similar Duplicate Removal:**
- Similar jobs removal

**Complete Deduplication:**
- Mixed exact and similar duplicates
- Statistics tracking

**Test Count:** 20 tests

---

### 5. **CSVExporter Utility Tests** ([test_csv_exporter.py](test_csv_exporter.py))
Tests the `CSVExporter` utility class with 15+ test cases:

**Filename Generation:**
- With timestamp
- Without timestamp
- Special characters handling

**Job Export:**
- File creation
- Content verification
- CSV format validation

**Collection Export:**
- Export complete collections

**Pandas Export:**
- Export using pandas DataFrame

**CSV Append:**
- Append to new file
- Append to existing file

**Export with Summary:**
- Summary generation with export

**Test Count:** 15 tests

---

### 6. **ErrorHandler Utility Tests** ([test_error_handler.py](test_error_handler.py))
Tests the `ErrorHandler` utility class with 20+ test cases:

**Custom Exceptions:**
- JobAgentException
- ScraperException
- DataValidationException
- ExportException
- ConfigurationException
- APIException

**Error Handling:**
- Basic error handling
- Error handling with context
- Exception reraising

**Retry Decorator:**
- Success on first attempt
- Success after failures
- All attempts fail scenario

**Validation Methods:**
- validate_not_none() - valid/invalid cases
- validate_not_empty() - valid/invalid cases

**Safe Dictionary Access:**
- Existing key retrieval
- Missing key with default
- Type checking (valid/invalid)
- Non-dict input handling

**Filepath Sanitization:**
- Normal path sanitization
- Directory traversal prevention
- Backslash handling

**Test Count:** 20 tests

---

## Running Tests

### Install Test Dependencies
```bash
pip install -r requirements.txt
pytest>=7.4.3
pytest-cov>=4.1.0
```

### Run All Tests
```bash
pytest
```

### Run with Verbose Output
```bash
pytest -v
```

### Run Specific Test File
```bash
pytest tests/unit/test_job_model.py -v
```

### Run Specific Test Class
```bash
pytest tests/unit/test_job_model.py::TestJobValidation -v
```

### Run Specific Test
```bash
pytest tests/unit/test_job_model.py::TestJobValidation::test_validation_fails_without_title -v
```

### Run with Coverage Report
```bash
pytest --cov=src --cov-report=html
# Opens htmlcov/index.html in browser
```

### Run Only Marked Tests
```bash
pytest -m unit
pytest -m integration
```

### Run Tests in Parallel (optional - requires pytest-xdist)
```bash
pip install pytest-xdist
pytest -n auto
```

---

## Test Statistics

| Component | Tests | Coverage |
|-----------|-------|----------|
| Job Model | 13 | Validation, Methods, Edge Cases |
| JobCollection | 20 | CRUD, Filtering, Sorting, Dedup |
| DataCleaner | 25 | All field types, HTML, entities |
| Deduplicator | 20 | Exact/Fuzzy matching, Removal |
| CSVExporter | 15 | Filename, Export, Append, Summary |
| ErrorHandler | 20 | Exceptions, Retry, Validation |
| **TOTAL** | **113** | **Comprehensive** |

---

## Test Organization

```
tests/
├── conftest.py                    # Pytest configuration and fixtures
├── unit/
│   ├── test_job_model.py         # 13 tests
│   ├── test_job_collection.py    # 20 tests
│   ├── test_data_cleaner.py      # 25 tests
│   ├── test_deduplicator.py      # 20 tests
│   ├── test_csv_exporter.py      # 15 tests
│   └── test_error_handler.py     # 20 tests
└── integration/
    └── (Phase 5+)
```

---

## What Gets Tested

✅ **Data Model Validation** - All required fields, format validation  
✅ **Data Cleaning** - Text normalization, HTML removal, entity decoding  
✅ **Deduplication** - Exact and fuzzy matching  
✅ **CSV Export** - File creation, content verification, appending  
✅ **Error Handling** - Custom exceptions, retry logic, validation  
✅ **Collection Operations** - Filtering, sorting, summarization  

---

## Integration Tests (Phase 6)

Integration tests will be added in Phase 6 to test:
- Complete pipeline (scrape → clean → deduplicate → export)
- Multi-source aggregation
- Error recovery scenarios

---

## Notes

- All tests use fixtures for sample data
- Temporary directories used for file operations (no pollution)
- Tests are isolated and can run in any order
- Mock data included for all scenarios
- Tests follow pytest best practices and conventions
