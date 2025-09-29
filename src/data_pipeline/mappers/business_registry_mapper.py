"""Business Registry Mapper for Excel files containing business registry data."""

import pandas as pd
from typing import Dict, Any, Optional
from .excel_mapper import ExcelMapper
from loguru import logger
import re


class BusinessRegistryMapper(ExcelMapper):
    """Specialized mapper for business registry Excel files."""

    def __init__(self, file_path, config=None):
        """Initialize Business Registry Mapper with default configurations."""
        default_config = {
            "sheet_name": 0,
            "header": 0,
            "dtype": {
                "MATRICULA": "str",
                "NIT": "str",
                "CIIU": "str",
                "CIIU-1": "str",
                "IDENTIFICACION": "str"
            },
            "standardize_columns": True,
            "validate_business_data": True,
            "parse_dates_custom": True,
            "clean_encoding": True
        }
        
        if config:
            default_config.update(config)
        
        super().__init__(file_path, default_config)
    
    def read(self) -> pd.DataFrame:
        """Read Excel file with business registry specific processing."""
        try:
            logger.info(f"Reading business registry file: {self.file_path}")
            
            # Read the Excel file
            df = super().read()
            
            # Apply business registry specific processing
            if self.config.get("parse_dates_custom", True):
                df = self._parse_business_dates(df)
            
            if self.config.get("standardize_columns", True):
                df = self._standardize_columns(df)
            
            if self.config.get("clean_encoding", True):
                df = self._clean_encoding_issues(df)
            
            if self.config.get("validate_business_data", True):
                df = self._validate_business_data(df)
            
            logger.success(f"Successfully processed business registry data: {len(df)} rows")
            return df
            
        except Exception as e:
            logger.error(f"Error processing business registry file: {str(e)}")
            raise
    
    def _parse_business_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Parse business registration dates in YYYYMMDD format."""
        date_columns = ['FEC-MATRICULA', 'FEC_MATRICULA']
        
        for col in date_columns:
            if col in df.columns:
                try:
                    # Convert integer dates to datetime
                    df[col] = pd.to_datetime(df[col].astype(str), format='%Y%m%d', errors='coerce')
                    logger.info(f"Parsed {col} as datetime")
                except Exception as e:
                    logger.warning(f"Could not parse {col} as date: {str(e)}")
        
        return df
    
    def _standardize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize column names and text fields."""
        # Standardize text columns
        text_columns = ['RAZON SOCIAL', 'DIRECCION', 'DIR-COMERCIAL', 'ACTIVIDAD', 'REPRESENTANTE_LEGAL', 'PROPIETARIO']
        
        for col in text_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.upper().str.strip()
        
        # Extract and standardize CIIU codes
        ciiu_columns = ['CIIU', 'CIIU-1']
        for col in ciiu_columns:
            if col in df.columns:
                df[f'{col}_CODE'] = self._extract_ciiu_code(df[col])
                df[f'{col}_DESCRIPTION'] = self._extract_ciiu_description(df[col])
        
        # Extract municipality information
        municipio_columns = ['MUNICIPIO', 'MUN-COMERCIAL']
        for col in municipio_columns:
            if col in df.columns:
                df[f'{col}_CODE'] = self._extract_municipio_code(df[col])
                df[f'{col}_NAME'] = self._extract_municipio_name(df[col])
        
        return df
    
    def _clean_encoding_issues(self, df: pd.DataFrame) -> pd.DataFrame:
        """Fix common encoding issues in business registry data."""
        # Fix specific encoding issues found in the data
        encoding_fixes = {
            'PEQUEÃ±A': 'PEQUEÑA',
            'MUÃ±OZ': 'MUÑOZ',
            'Ã±': 'ñ',
            'Ã©': 'é',
            'Ã­': 'í',
            'Ã³': 'ó',
            'Ãº': 'ú'
        }
        
        # Apply fixes to all string columns
        for col in df.select_dtypes(include=['object']).columns:
            for wrong, correct in encoding_fixes.items():
                df[col] = df[col].astype(str).str.replace(wrong, correct)
        
        return df
    
    def _validate_business_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Validate business registry data quality."""
        # Add validation flags
        if 'EMAIL' in df.columns or 'EMAIL-COMERCIAL' in df.columns:
            email_col = 'EMAIL' if 'EMAIL' in df.columns else 'EMAIL-COMERCIAL'
            df['EMAIL_VALID'] = df[email_col].astype(str).str.contains('@', na=False)
        
        # Validate MATRICULA format
        if 'MATRICULA' in df.columns:
            df['MATRICULA_VALID'] = df['MATRICULA'].astype(str).str.len() > 0
        
        # Validate PERSONAL (employee count) as positive integer
        if 'PERSONAL' in df.columns:
            df['PERSONAL_VALID'] = (df['PERSONAL'] >= 0) & (df['PERSONAL'].notna())
        
        return df
    
    def _extract_ciiu_code(self, ciiu_series: pd.Series) -> pd.Series:
        """Extract CIIU code from CIIU description."""
        return ciiu_series.astype(str).str.extract(r'^([A-Z]\d{4})', expand=False)
    
    def _extract_ciiu_description(self, ciiu_series: pd.Series) -> pd.Series:
        """Extract CIIU description from CIIU field."""
        return ciiu_series.astype(str).str.extract(r'\*\*\s*(.+)$', expand=False)
    
    def _extract_municipio_code(self, municipio_series: pd.Series) -> pd.Series:
        """Extract municipality code from municipality field."""
        return municipio_series.astype(str).str.extract(r'^(\d+)', expand=False)
    
    def _extract_municipio_name(self, municipio_series: pd.Series) -> pd.Series:
        """Extract municipality name from municipality field."""
        return municipio_series.astype(str).str.extract(r'-\s*(.+)$', expand=False)
    
    def get_business_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Get summary statistics for business registry data."""
        summary = {
            'total_records': len(df),
            'unique_businesses': len(df['MATRICULA'].unique()) if 'MATRICULA' in df.columns else None,
            'date_range': {},
            'municipalities': {},
            'business_sizes': {},
            'missing_data_summary': {}
        }
        
        # Date range analysis
        date_cols = ['FEC-MATRICULA', 'FEC_MATRICULA']
        for col in date_cols:
            if col in df.columns and df[col].notna().any():
                summary['date_range'][col] = {
                    'earliest': df[col].min(),
                    'latest': df[col].max()
                }
        
        # Municipality distribution
        municipio_cols = ['MUNICIPIO', 'MUN-COMERCIAL']
        for col in municipio_cols:
            name_col = f'{col}_NAME'
            if name_col in df.columns:
                summary['municipalities'][col] = df[name_col].value_counts().head(10).to_dict()
        
        # Business size distribution
        if 'TAM-EMPRESA' in df.columns:
            summary['business_sizes'] = df['TAM-EMPRESA'].value_counts().to_dict()
        
        # Missing data summary
        summary['missing_data_summary'] = df.isnull().sum().to_dict()
        
        return summary
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get enhanced metadata for business registry files."""
        metadata = super().get_metadata()
        
        # Add business registry specific metadata
        metadata.update({
            'file_category': 'Business Registry',
            'mapper_type': 'BusinessRegistryMapper',
            'supported_formats': ['P_NATURAL_JURIDICA', 'ESADL', 'ESTABLECIMIENTOS']
        })
        
        return metadata