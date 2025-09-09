# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python data analysis project designed for processing, cleaning, transforming, and storing data from multiple file formats (CSV, Excel, PDF) into SQL databases. The project includes Jupyter notebooks for data visualization and analysis.

## Project Structure

```
trabajo-final/
├── src/data_pipeline/           # Core data processing modules
│   ├── mappers/                 # File readers for different formats
│   │   ├── csv_mapper.py        # CSV file processing
│   │   ├── excel_mapper.py      # Excel file processing  
│   │   ├── pdf_mapper.py        # PDF table extraction
│   │   └── base_mapper.py       # Base mapper class
│   ├── transformers/            # Data cleaning and transformation
│   │   ├── data_cleaner.py      # Data cleaning utilities
│   │   ├── data_transformer.py  # Data transformation tools
│   │   └── data_validator.py    # Data validation
│   └── database/                # Database operations
│       └── db_manager.py        # Database manager with SQLAlchemy
├── notebooks/                   # Jupyter notebooks for analysis
│   ├── exploratory/            # Exploratory data analysis
│   └── reports/                # Final reports and visualizations
├── data/                       # Data storage
│   ├── raw/                    # Original, unprocessed files
│   ├── processed/              # Cleaned and processed data
│   └── external/               # External data sources
├── config/                     # Configuration files
│   └── settings.py             # Project settings and database config
└── scripts/                    # Utility scripts
    └── data_processor.py       # CLI tool for batch processing
```

## Development Setup

### Installation
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\\Scripts\\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Create environment file
cp .env.template .env
# Edit .env with your database credentials
```

### Database Configuration
The project supports multiple database types configured in `config/settings.py`:
- PostgreSQL (production)
- MySQL 
- SQLite (development/testing)

Set database connection in `.env` file:
```
DB_TYPE=postgresql
DB_URL=postgresql://username:password@localhost:5432/database_name
```

## Core Components

### Mappers (`src/data_pipeline/mappers/`)
File readers that extract data from different formats:
- **CSVMapper**: Handles CSV files with custom encoding/delimiter support
- **ExcelMapper**: Reads Excel files (.xlsx/.xls), supports multiple sheets
- **PDFMapper**: Extracts tables from PDFs using pdfplumber or tabula

Usage pattern:
```python
from data_pipeline.mappers import CSVMapper
mapper = CSVMapper(file_path, config={'encoding': 'utf-8'})
df = mapper.read()
metadata = mapper.get_metadata()
```

### Data Cleaning (`src/data_pipeline/transformers/data_cleaner.py`)
Automated data cleaning with configurable strategies:
- Duplicate removal
- Missing value handling (mean/median/mode/drop)
- Text standardization
- Automatic data type detection/conversion

### Database Manager (`src/data_pipeline/database/db_manager.py`)
SQLAlchemy-based database operations:
- Save DataFrames to SQL tables
- Read data with custom queries
- Table metadata inspection
- Database backup functionality

## Common Commands

### Running Jupyter Notebooks
```bash
jupyter lab notebooks/
```

### Batch Data Processing
```bash
# Process single file
python scripts/data_processor.py data/raw/file.csv --table-name my_table

# Process entire directory
python scripts/data_processor.py data/raw/ --pattern "*.xlsx"

# Process without cleaning
python scripts/data_processor.py data/raw/file.csv --no-clean
```

### Database Operations
```bash
# Connect to database (use Python)
from data_pipeline.database.db_manager import DatabaseManager
with DatabaseManager() as db:
    tables = db.list_tables()
    df = db.read_table('table_name')
```

## Data Flow Architecture

1. **Ingestion**: Mappers read raw files from `data/raw/`
2. **Cleaning**: DataCleaner applies configurable cleaning rules
3. **Storage**: DatabaseManager saves processed data to SQL
4. **Analysis**: Jupyter notebooks read from database for visualization
5. **Reporting**: Results saved to `data/processed/`

## File Processing Patterns

### CSV Processing
- Automatic encoding detection
- Custom delimiter support  
- Date parsing configuration
- Large file chunking support

### Excel Processing
- Multi-sheet reading
- Sheet name enumeration
- Header row configuration
- Engine selection (openpyxl/xlrd)

### PDF Processing  
- Table extraction with pdfplumber/tabula
- Multi-page support
- Area-specific extraction
- Text content extraction fallback

## Configuration Management

### Environment Variables (.env)
- Database connections
- File paths
- Logging levels
- API keys for external data sources

### Mapper Configurations
Each mapper accepts config dict for customization:
```python
csv_config = {
    'encoding': 'utf-8',
    'separator': ',',
    'parse_dates': ['date_column']
}
```

### Cleaning Configurations
```python
cleaning_config = {
    'missing_values': {
        'column_name': {'strategy': 'mean'},
        'text_column': {'strategy': 'mode'}
    }
}
```

## Testing and Development

### Running Tests
```bash
pytest tests/
```

### Code Quality
```bash
# Formatting
black src/ scripts/ notebooks/

# Linting  
flake8 src/ scripts/

# Type checking
mypy src/
```

## Logging

The project uses `loguru` for structured logging:
- File operations logged with progress tracking
- Database operations with row counts
- Error handling with stack traces
- Configurable log levels via environment