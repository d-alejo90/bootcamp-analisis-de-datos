"""Specialized data cleaning functions for business registry datasets."""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional
from loguru import logger
import re


class BusinessRegistryCleaner:
    """Specialized cleaner for business registry data with common patterns."""
    
    def __init__(self):
        """Initialize the business registry cleaner."""
        self.encoding_fixes = {
            'PEQUEÃ±A': 'PEQUEÑA',
            'MUÃ±OZ': 'MUÑOZ',
            'Ã±': 'ñ',
            'Ã©': 'é',
            'Ã­': 'í',
            'Ã³': 'ó',
            'Ãº': 'ú',
            'Ã±': 'Ñ'
        }
        
        self.municipality_standardization = {
            'ARMENIA': 'ARMENIA',
            'CALARCA': 'CALARCÁ',
            'CIRCASIA': 'CIRCASIA',
            'CORDOBA': 'CÓRDOBA',
            'FILANDIA': 'FILANDIA',
            'GENOVA': 'GÉNOVA',
            'LA TEBAIDA': 'LA TEBAIDA',
            'MONTENEGRO': 'MONTENEGRO',
            'PIJAO': 'PIJAO',
            'QUIMBAYA': 'QUIMBAYA',
            'SALENTO': 'SALENTO',
            'BUENAVISTA': 'BUENAVISTA'
        }
    
    def clean_p_natural_juridica(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean P_NATURAL_JURIDICA dataset specifically."""
        logger.info("Cleaning P_NATURAL_JURIDICA dataset")
        
        df_clean = df.copy()
        
        # Fix encoding issues
        df_clean = self._fix_encoding_issues(df_clean)
        
        # Parse registration dates
        df_clean = self._parse_registration_dates(df_clean)
        
        # Clean business names and addresses
        df_clean = self._standardize_text_fields(df_clean, [
            'RAZON SOCIAL', 'DIRECCION', 'ACTIVIDAD'
        ])
        
        # Handle missing values specific to this dataset
        missing_strategies = {
            'NIT': 'drop',  # NIT is critical for legal entities
            'ACTIVIDAD': 'NO ESPECIFICADA',
            'TAM-EMPRESA': self._get_mode_value(df_clean, 'TAM-EMPRESA', 'MICRO EMPRESA'),
            'EMAIL': 'NO REGISTRADO'
        }
        df_clean = self._handle_missing_values(df_clean, missing_strategies)
        
        # Extract and clean CIIU codes
        df_clean = self._extract_ciiu_information(df_clean, 'CIIU-1')
        
        # Extract municipality information
        df_clean = self._extract_municipality_information(df_clean, 'MUNICIPIO')
        
        # Validate business data
        df_clean = self._validate_business_fields(df_clean)
        
        # Fix company size encoding
        if 'TAM-EMPRESA' in df_clean.columns:
            df_clean['TAM-EMPRESA'] = df_clean['TAM-EMPRESA'].replace(self.encoding_fixes)
        
        logger.success(f"P_NATURAL_JURIDICA cleaned: {len(df_clean)} records")
        return df_clean
    
    def clean_esadl(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean ESADL (solidarity economy entities) dataset specifically."""
        logger.info("Cleaning ESADL dataset")
        
        df_clean = df.copy()
        
        # Fix encoding issues
        df_clean = self._fix_encoding_issues(df_clean)
        
        # Parse registration dates
        df_clean = self._parse_registration_dates(df_clean)
        
        # Clean business names and addresses
        df_clean = self._standardize_text_fields(df_clean, [
            'RAZON SOCIAL', 'DIR-COMERCIAL', 'REPRESENTANTE_LEGAL'
        ])
        
        # Handle missing values specific to this dataset
        missing_strategies = {
            'REPRESENTANTE_LEGAL': 'NO REGISTRADO',
            'EMAIL-COMERCIAL': 'NO REGISTRADO'
        }
        df_clean = self._handle_missing_values(df_clean, missing_strategies)
        
        # Extract CIIU information
        df_clean = self._extract_ciiu_information(df_clean, 'CIIU-1')
        
        # Extract municipality information
        df_clean = self._extract_municipality_information(df_clean, 'MUN-COMERCIAL')
        
        # Validate business data
        df_clean = self._validate_business_fields(df_clean)
        
        # Add solidarity economy flags
        df_clean['ES_ECONOMIA_SOLIDARIA'] = True
        df_clean['TIPO_ENTIDAD'] = 'ECONOMIA_SOLIDARIA'
        
        logger.success(f"ESADL cleaned: {len(df_clean)} records")
        return df_clean
    
    def clean_establecimientos(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean ESTABLECIMIENTOS (commercial establishments) dataset specifically."""
        logger.info("Cleaning ESTABLECIMIENTOS dataset")
        
        df_clean = df.copy()
        
        # Fix encoding issues
        df_clean = self._fix_encoding_issues(df_clean)
        
        # Parse registration dates
        df_clean = self._parse_registration_dates(df_clean)
        
        # Clean business names and addresses
        df_clean = self._standardize_text_fields(df_clean, [
            'RAZON SOCIAL', 'DIRECCION', 'PROPIETARIO', 'ACTIVIDAD'
        ])
        
        # Handle missing values specific to this dataset
        missing_strategies = {
            'EMAIL': 'NO REGISTRADO',
            'ACTIVIDAD': 'NO ESPECIFICADA',
            'PROPIETARIO': 'NO REGISTRADO'
        }
        df_clean = self._handle_missing_values(df_clean, missing_strategies)
        
        # Extract CIIU information (note: column name is 'CIIU' not 'CIIU-1')
        df_clean = self._extract_ciiu_information(df_clean, 'CIIU')
        
        # Extract municipality information
        df_clean = self._extract_municipality_information(df_clean, 'MUNICIPIO')
        
        # Validate business data
        df_clean = self._validate_business_fields(df_clean)
        
        # Add establishment flags
        df_clean['ES_ESTABLECIMIENTO'] = True
        df_clean['TIPO_ENTIDAD'] = 'ESTABLECIMIENTO'
        
        logger.success(f"ESTABLECIMIENTOS cleaned: {len(df_clean)} records")
        return df_clean
    
    def _fix_encoding_issues(self, df: pd.DataFrame) -> pd.DataFrame:
        """Fix common encoding issues in business registry data."""
        df_fixed = df.copy()
        
        # Apply encoding fixes to all string columns
        for col in df_fixed.select_dtypes(include=['object']).columns:
            for wrong, correct in self.encoding_fixes.items():
                df_fixed[col] = df_fixed[col].astype(str).str.replace(wrong, correct, regex=False)
        
        return df_fixed
    
    def _parse_registration_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Parse registration dates from YYYYMMDD integer format."""
        df_parsed = df.copy()
        
        date_columns = ['FEC-MATRICULA', 'FEC_MATRICULA']
        for col in date_columns:
            if col in df_parsed.columns:
                try:
                    # Convert integer dates to datetime
                    df_parsed[col] = pd.to_datetime(
                        df_parsed[col].astype(str), 
                        format='%Y%m%d', 
                        errors='coerce'
                    )
                    
                    # Add derived date fields
                    df_parsed[f'{col}_YEAR'] = df_parsed[col].dt.year
                    df_parsed[f'{col}_MONTH'] = df_parsed[col].dt.month
                    df_parsed[f'{col}_QUARTER'] = df_parsed[col].dt.quarter
                    
                    logger.info(f"Parsed {col} dates successfully")
                except Exception as e:
                    logger.warning(f"Could not parse {col} dates: {str(e)}")
        
        return df_parsed
    
    def _standardize_text_fields(self, df: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
        """Standardize text fields by cleaning and formatting."""
        df_standardized = df.copy()
        
        for col in columns:
            if col in df_standardized.columns:
                # Convert to string, remove extra spaces, and standardize case
                df_standardized[col] = (
                    df_standardized[col]
                    .astype(str)
                    .str.strip()
                    .str.replace(r'\s+', ' ', regex=True)  # Multiple spaces to single
                    .str.upper()
                )
                
                # Replace common abbreviations
                abbreviations = {
                    'LTDA': 'LIMITADA',
                    'S.A.S': 'SOCIEDAD POR ACCIONES SIMPLIFICADA',
                    'S.A': 'SOCIEDAD ANONIMA',
                    'CIA': 'COMPAÑIA',
                    'E.U': 'EMPRESA UNIPERSONAL'
                }
                
                for abbrev, full in abbreviations.items():
                    df_standardized[col] = df_standardized[col].str.replace(
                        f' {abbrev}', f' {full}', regex=False
                    )
        
        return df_standardized
    
    def _handle_missing_values(self, df: pd.DataFrame, strategies: Dict[str, str]) -> pd.DataFrame:
        """Handle missing values according to specified strategies."""
        df_filled = df.copy()
        
        for col, strategy in strategies.items():
            if col in df_filled.columns:
                if strategy == 'drop':
                    initial_rows = len(df_filled)
                    df_filled = df_filled.dropna(subset=[col])
                    dropped_rows = initial_rows - len(df_filled)
                    logger.info(f"Dropped {dropped_rows} rows due to missing {col}")
                
                elif isinstance(strategy, str):
                    # Fill with constant value
                    missing_count = df_filled[col].isnull().sum()
                    df_filled[col] = df_filled[col].fillna(strategy)
                    logger.info(f"Filled {missing_count} missing {col} with '{strategy}'")
        
        return df_filled
    
    def _extract_ciiu_information(self, df: pd.DataFrame, ciiu_column: str) -> pd.DataFrame:
        """Extract CIIU code and description from CIIU field."""
        if ciiu_column not in df.columns:
            return df
        
        df_extracted = df.copy()
        
        # Extract CIIU code (pattern: letter + 4 digits)
        df_extracted[f'{ciiu_column}_CODE'] = (
            df_extracted[ciiu_column]
            .astype(str)
            .str.extract(r'^([A-Z]\d{4})', expand=False)
        )
        
        # Extract CIIU description (after ** or similar pattern)
        df_extracted[f'{ciiu_column}_DESCRIPTION'] = (
            df_extracted[ciiu_column]
            .astype(str)
            .str.extract(r'\*\*\s*(.+)$', expand=False)
        )
        
        # Extract sector letter
        df_extracted[f'{ciiu_column}_SECTOR'] = (
            df_extracted[f'{ciiu_column}_CODE']
            .astype(str)
            .str.extract(r'^([A-Z])', expand=False)
        )
        
        # Create sector descriptions
        sector_descriptions = {
            'A': 'AGRICULTURA, GANADERÍA, SILVICULTURA Y PESCA',
            'B': 'EXPLOTACIÓN DE MINAS Y CANTERAS',
            'C': 'INDUSTRIAS MANUFACTURERAS',
            'D': 'SUMINISTRO DE ELECTRICIDAD, GAS, VAPOR',
            'E': 'DISTRIBUCIÓN DE AGUA; EVACUACIÓN DE AGUAS RESIDUALES',
            'F': 'CONSTRUCCIÓN',
            'G': 'COMERCIO AL POR MAYOR Y AL POR MENOR',
            'H': 'TRANSPORTE Y ALMACENAMIENTO',
            'I': 'ALOJAMIENTO Y SERVICIOS DE COMIDA',
            'J': 'INFORMACIÓN Y COMUNICACIONES',
            'K': 'ACTIVIDADES FINANCIERAS Y DE SEGUROS',
            'L': 'ACTIVIDADES INMOBILIARIAS',
            'M': 'ACTIVIDADES PROFESIONALES, CIENTÍFICAS Y TÉCNICAS',
            'N': 'ACTIVIDADES DE SERVICIOS ADMINISTRATIVOS',
            'O': 'ADMINISTRACIÓN PÚBLICA Y DEFENSA',
            'P': 'EDUCACIÓN',
            'Q': 'ACTIVIDADES DE ATENCIÓN DE LA SALUD HUMANA',
            'R': 'ACTIVIDADES ARTÍSTICAS, DE ENTRETENIMIENTO',
            'S': 'OTRAS ACTIVIDADES DE SERVICIOS',
            'T': 'ACTIVIDADES DE LOS HOGARES',
            'U': 'ACTIVIDADES DE ORGANIZACIONES EXTRATERRITORIALES'
        }
        
        df_extracted[f'{ciiu_column}_SECTOR_DESC'] = (
            df_extracted[f'{ciiu_column}_SECTOR'].map(sector_descriptions)
        )
        
        logger.info(f"Extracted CIIU information from {ciiu_column}")
        return df_extracted
    
    def _extract_municipality_information(self, df: pd.DataFrame, municipio_column: str) -> pd.DataFrame:
        """Extract municipality code and name from municipality field."""
        if municipio_column not in df.columns:
            return df
        
        df_extracted = df.copy()
        
        # Extract municipality code (numbers at the beginning)
        df_extracted[f'{municipio_column}_CODE'] = (
            df_extracted[municipio_column]
            .astype(str)
            .str.extract(r'^(\d+)', expand=False)
        )
        
        # Extract municipality name (after dash)
        df_extracted[f'{municipio_column}_NAME'] = (
            df_extracted[municipio_column]
            .astype(str)
            .str.extract(r'-\s*(.+)$', expand=False)
        )
        
        # Standardize municipality names
        if f'{municipio_column}_NAME' in df_extracted.columns:
            df_extracted[f'{municipio_column}_NAME'] = (
                df_extracted[f'{municipio_column}_NAME']
                .str.upper()
                .str.strip()
                .replace(self.municipality_standardization)
            )
        
        logger.info(f"Extracted municipality information from {municipio_column}")
        return df_extracted
    
    def _validate_business_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add validation flags for business data quality."""
        df_validated = df.copy()
        
        # Email validation
        email_columns = ['EMAIL', 'EMAIL-COMERCIAL']
        for col in email_columns:
            if col in df_validated.columns:
                df_validated[f'{col}_VALID'] = (
                    df_validated[col].astype(str).str.contains('@', na=False) &
                    ~df_validated[col].astype(str).str.contains('NO REGISTRADO', na=False)
                )
        
        # MATRICULA validation (not empty)
        if 'MATRICULA' in df_validated.columns:
            df_validated['MATRICULA_VALID'] = (
                df_validated['MATRICULA'].astype(str).str.len() > 0
            )
        
        # PERSONAL validation (positive integer)
        if 'PERSONAL' in df_validated.columns:
            df_validated['PERSONAL_VALID'] = (
                (df_validated['PERSONAL'] >= 0) & 
                (df_validated['PERSONAL'].notna())
            )
        
        # NIT validation (numeric and reasonable length)
        if 'NIT' in df_validated.columns:
            df_validated['NIT_VALID'] = (
                df_validated['NIT'].astype(str).str.match(r'^\d{7,15}$', na=False)
            )
        
        # Business name validation (not empty and not generic)
        business_name_cols = ['RAZON SOCIAL']
        for col in business_name_cols:
            if col in df_validated.columns:
                df_validated[f'{col}_VALID'] = (
                    (df_validated[col].astype(str).str.len() > 2) &
                    (~df_validated[col].astype(str).str.contains('SIN NOMBRE|NO ESPECIFICADO', na=False))
                )
        
        logger.info("Added validation flags for business data")
        return df_validated
    
    def _get_mode_value(self, df: pd.DataFrame, column: str, default: str) -> str:
        """Get the mode value for a column, with fallback to default."""
        if column in df.columns and not df[column].empty:
            mode_values = df[column].mode()
            if len(mode_values) > 0:
                return mode_values.iloc[0]
        return default
    
    def get_cleaning_summary(self, original_df: pd.DataFrame, cleaned_df: pd.DataFrame, dataset_name: str) -> Dict[str, Any]:
        """Generate a summary of the cleaning process."""
        summary = {
            'dataset_name': dataset_name,
            'original_records': len(original_df),
            'cleaned_records': len(cleaned_df),
            'records_removed': len(original_df) - len(cleaned_df),
            'removal_percentage': ((len(original_df) - len(cleaned_df)) / len(original_df)) * 100,
            'original_columns': len(original_df.columns),
            'cleaned_columns': len(cleaned_df.columns),
            'columns_added': len(cleaned_df.columns) - len(original_df.columns),
            'missing_values_before': original_df.isnull().sum().sum(),
            'missing_values_after': cleaned_df.isnull().sum().sum(),
            'validation_summary': {}
        }
        
        # Add validation summary
        validation_cols = [col for col in cleaned_df.columns if col.endswith('_VALID')]
        for col in validation_cols:
            valid_count = cleaned_df[col].sum()
            total_count = len(cleaned_df)
            summary['validation_summary'][col] = {
                'valid_records': valid_count,
                'total_records': total_count,
                'validation_percentage': (valid_count / total_count) * 100 if total_count > 0 else 0
            }
        
        return summary