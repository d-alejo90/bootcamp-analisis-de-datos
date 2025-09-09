import pandas as pd
from typing import Dict, Any
from .base_mapper import BaseMapper
from loguru import logger


class CSVMapper(BaseMapper):
    """Mapper for CSV files."""

    def __init__(self, file_path, config=None):
        default_config = {
            "encoding": "utf-8",
            "separator": ",",
            "decimal": ".",
            "thousands": None,
            "header": 0,
            "skiprows": None,
            "na_values": ["", "N/A", "NULL", "null", "NaN"],
            "dtype": None,
            "parse_dates": None,
            "date_parser": None,
        }

        if config:
            default_config.update(config)

        super().__init__(file_path, default_config)

    def read(self) -> pd.DataFrame:
        """Read CSV file and return DataFrame."""
        try:
            logger.info(f"Reading CSV file: {self.file_path}")

            df = pd.read_csv(
                self.file_path,
                encoding=self.config["encoding"],
                sep=self.config["separator"],
                decimal=self.config["decimal"],
                thousands=self.config["thousands"],
                header=self.config["header"],
                skiprows=self.config["skiprows"],
                na_values=self.config["na_values"],
                dtype=self.config["dtype"],
                parse_dates=self.config["parse_dates"],
                date_parser=self.config["date_parser"],
            )

            logger.success(f"Successfully read {len(df)} rows from CSV")
            return df

        except Exception as e:
            logger.error(f"Error reading CSV file {self.file_path}: {str(e)}")
            raise

    def get_metadata(self) -> Dict[str, Any]:
        """Get metadata about the CSV file."""
        try:
            # Read first few rows to get column info
            sample_df = pd.read_csv(
                self.file_path, nrows=5, encoding=self.config["encoding"]
            )

            # Get line count efficiently
            with open(self.file_path, "r", encoding=self.config["encoding"]) as f:
                line_count = sum(1 for _ in f)

            metadata = self.get_file_info()
            metadata.update(
                {
                    "file_type": "CSV",
                    "columns": list(sample_df.columns),
                    "column_count": len(sample_df.columns),
                    "estimated_rows": line_count - 1
                    if self.config["header"] is not None
                    else line_count,
                    "encoding": self.config["encoding"],
                    "separator": self.config["separator"],
                    "sample_data": sample_df.to_dict("records")[:3],
                }
            )

            return metadata

        except Exception as e:
            logger.error(f"Error getting CSV metadata: {str(e)}")
            raise

