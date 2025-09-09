import pandas as pd
from typing import Dict, Any, List, Optional
from .base_mapper import BaseMapper
from loguru import logger
import openpyxl


class ExcelMapper(BaseMapper):
    """Mapper for Excel files (.xlsx, .xls)."""

    def __init__(self, file_path, config=None):
        default_config = {
            "sheet_name": 0,  # First sheet by default
            "header": 0,
            "skiprows": None,
            "na_values": ["", "N/A", "NULL", "null", "NaN"],
            "dtype": None,
            "parse_dates": None,
            "engine": "openpyxl",  # Default engine
        }

        if config:
            default_config.update(config)

        super().__init__(file_path, default_config)

    def read(self) -> pd.DataFrame:
        """Read Excel file and return DataFrame."""
        try:
            logger.info(f"Reading Excel file: {self.file_path}")

            df = pd.read_excel(
                self.file_path,
                sheet_name=self.config["sheet_name"],
                header=self.config["header"],
                skiprows=self.config["skiprows"],
                na_values=self.config["na_values"],
                dtype=self.config["dtype"],
                parse_dates=self.config["parse_dates"],
                engine=self.config["engine"],
            )

            logger.success(f"Successfully read {len(df)} rows from Excel")
            return df

        except Exception as e:
            logger.error(f"Error reading Excel file {self.file_path}: {str(e)}")
            raise

    def read_all_sheets(self) -> Dict[str, pd.DataFrame]:
        """Read all sheets from Excel file."""
        try:
            logger.info(f"Reading all sheets from Excel file: {self.file_path}")

            all_sheets = pd.read_excel(
                self.file_path,
                sheet_name=None,  # Read all sheets
                header=self.config["header"],
                skiprows=self.config["skiprows"],
                na_values=self.config["na_values"],
                dtype=self.config["dtype"],
                parse_dates=self.config["parse_dates"],
                engine=self.config["engine"],
            )

            logger.success(f"Successfully read {len(all_sheets)} sheets from Excel")
            return all_sheets

        except Exception as e:
            logger.error(f"Error reading Excel sheets: {str(e)}")
            raise

    def get_sheet_names(self) -> List[str]:
        """Get list of sheet names in the Excel file."""
        try:
            if self.file_path.suffix.lower() == ".xlsx":
                wb = openpyxl.load_workbook(self.file_path, read_only=True)
                sheet_names = wb.sheetnames
                wb.close()
            else:
                # For .xls files
                xl_file = pd.ExcelFile(self.file_path)
                sheet_names = xl_file.sheet_names
                xl_file.close()

            return sheet_names

        except Exception as e:
            logger.error(f"Error getting sheet names: {str(e)}")
            raise

    def get_metadata(self) -> Dict[str, Any]:
        """Get metadata about the Excel file."""
        try:
            sheet_names = self.get_sheet_names()

            # Read first few rows from the specified sheet
            sample_df = pd.read_excel(
                self.file_path,
                sheet_name=self.config["sheet_name"],
                nrows=5,
                engine=self.config["engine"],
            )

            metadata = self.get_file_info()
            metadata.update(
                {
                    "file_type": "Excel",
                    "sheet_names": sheet_names,
                    "total_sheets": len(sheet_names),
                    "active_sheet": (
                        sheet_names[self.config["sheet_name"]]
                        if isinstance(self.config["sheet_name"], int)
                        else self.config["sheet_name"]
                    ),
                    "columns": list(sample_df.columns),
                    "column_count": len(sample_df.columns),
                    "sample_data": sample_df.to_dict("records")[:3],
                    "engine": self.config["engine"],
                }
            )

            return metadata

        except Exception as e:
            logger.error(f"Error getting Excel metadata: {str(e)}")
            raise

