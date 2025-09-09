import pandas as pd
from typing import Dict, Any, List, Optional
from .base_mapper import BaseMapper
from loguru import logger
import pdfplumber
import tabula
from pathlib import Path


class PDFMapper(BaseMapper):
    """Mapper for PDF files with table extraction capabilities."""

    def __init__(self, file_path, config=None):
        default_config = {
            "method": "pdfplumber",  # 'pdfplumber' or 'tabula'
            "pages": "all",  # 'all', specific page number, or list of pages
            "table_settings": {},  # Additional settings for table extraction
            "area": None,  # Specific area to extract from (for tabula)
            "columns": None,  # Column boundaries (for tabula)
            "multiple_tables": True,  # Whether to expect multiple tables
        }

        if config:
            default_config.update(config)

        super().__init__(file_path, default_config)

    def read(self) -> pd.DataFrame:
        """Read PDF file and extract tables as DataFrame."""
        try:
            logger.info(f"Reading PDF file: {self.file_path}")

            if self.config["method"] == "pdfplumber":
                df = self._read_with_pdfplumber()
            elif self.config["method"] == "tabula":
                df = self._read_with_tabula()
            else:
                raise ValueError(f"Unsupported method: {self.config['method']}")

            logger.success(f"Successfully extracted {len(df)} rows from PDF")
            return df

        except Exception as e:
            logger.error(f"Error reading PDF file {self.file_path}: {str(e)}")
            raise

    def _read_with_pdfplumber(self) -> pd.DataFrame:
        """Extract tables using pdfplumber."""
        all_tables = []

        with pdfplumber.open(self.file_path) as pdf:
            pages_to_process = self._get_pages_to_process(len(pdf.pages))

            for page_num in pages_to_process:
                page = pdf.pages[page_num - 1]  # pdfplumber uses 0-based indexing
                tables = page.extract_tables()

                for table in tables:
                    if table and len(table) > 1:  # Skip empty tables
                        df_table = pd.DataFrame(table[1:], columns=table[0])
                        all_tables.append(df_table)

        if all_tables:
            return pd.concat(all_tables, ignore_index=True)
        else:
            logger.warning("No tables found in PDF")
            return pd.DataFrame()

    def _read_with_tabula(self) -> pd.DataFrame:
        """Extract tables using tabula-py."""
        tabula_kwargs = {
            "input_path": str(self.file_path),
            "pages": self.config["pages"],
            "multiple_tables": self.config["multiple_tables"],
            "pandas_options": {"header": 0},
        }

        if self.config["area"]:
            tabula_kwargs["area"] = self.config["area"]
        if self.config["columns"]:
            tabula_kwargs["columns"] = self.config["columns"]

        # Add any additional table settings
        tabula_kwargs.update(self.config["table_settings"])

        tables = tabula.read_pdf(**tabula_kwargs)

        if isinstance(tables, list) and tables:
            return pd.concat(tables, ignore_index=True)
        elif isinstance(tables, pd.DataFrame):
            return tables
        else:
            logger.warning("No tables found in PDF")
            return pd.DataFrame()

    def _get_pages_to_process(self, total_pages: int) -> List[int]:
        """Get list of page numbers to process."""
        if self.config["pages"] == "all":
            return list(range(1, total_pages + 1))
        elif isinstance(self.config["pages"], int):
            return [self.config["pages"]]
        elif isinstance(self.config["pages"], list):
            return self.config["pages"]
        else:
            return list(range(1, total_pages + 1))

    def get_text_content(self) -> Dict[int, str]:
        """Extract text content from all pages."""
        text_content = {}

        try:
            with pdfplumber.open(self.file_path) as pdf:
                for i, page in enumerate(pdf.pages, 1):
                    text_content[i] = page.extract_text() or ""

            return text_content

        except Exception as e:
            logger.error(f"Error extracting text from PDF: {str(e)}")
            raise

    def get_metadata(self) -> Dict[str, Any]:
        """Get metadata about the PDF file."""
        try:
            with pdfplumber.open(self.file_path) as pdf:
                total_pages = len(pdf.pages)

                # Try to get PDF metadata
                pdf_metadata = pdf.metadata or {}

                # Count tables in first few pages for sampling
                sample_pages = min(3, total_pages)
                table_count = 0
                for i in range(sample_pages):
                    tables = pdf.pages[i].extract_tables()
                    table_count += len(tables) if tables else 0

            metadata = self.get_file_info()
            metadata.update(
                {
                    "file_type": "PDF",
                    "total_pages": total_pages,
                    "extraction_method": self.config["method"],
                    "pages_to_process": self.config["pages"],
                    "estimated_tables": table_count,
                    "pdf_metadata": {
                        "title": pdf_metadata.get("Title", ""),
                        "author": pdf_metadata.get("Author", ""),
                        "subject": pdf_metadata.get("Subject", ""),
                        "creator": pdf_metadata.get("Creator", ""),
                        "producer": pdf_metadata.get("Producer", ""),
                        "creation_date": str(pdf_metadata.get("CreationDate", "")),
                        "modification_date": str(pdf_metadata.get("ModDate", "")),
                    },
                }
            )

            return metadata

        except Exception as e:
            logger.error(f"Error getting PDF metadata: {str(e)}")
            raise

