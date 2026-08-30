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

    def clean_personal_column(
        self,
        df: pd.DataFrame,
        strategy: str = 'conservative',
        custom_threshold: Optional[float] = None
    ) -> pd.DataFrame:
        """
        Clean the PERSONAL column by removing or capping outliers.

        The PERSONAL column contains number of employees and often has data quality
        issues with extreme values that are clearly erroneous (e.g., values in millions
        or billions that represent data entry errors).

        Args:
            df: DataFrame with PERSONAL column
            strategy: Cleaning strategy to apply:
                - 'conservative': Remove PERSONAL > 1,000 (affects ~0.08% of records)
                - 'moderate': Cap at percentil 99.9 (~478 employees)
                - 'strict': Remove PERSONAL > 25 (percentil 99, for micro-enterprise analysis)
                - 'custom': Use custom_threshold parameter
            custom_threshold: Custom threshold when strategy='custom'

        Returns:
            DataFrame with cleaned PERSONAL column

        Example:
            >>> cleaner = BusinessRegistryCleaner()
            >>> df_clean = cleaner.clean_personal_column(df, strategy='conservative')
        """
        if 'PERSONAL' not in df.columns:
            logger.warning("PERSONAL column not found in DataFrame")
            return df

        df_clean = df.copy()
        initial_count = len(df_clean)
        initial_total = df_clean['PERSONAL'].sum()

        # Calculate thresholds
        p99 = df_clean['PERSONAL'].quantile(0.99)
        p999 = df_clean['PERSONAL'].quantile(0.999)

        if strategy == 'conservative':
            # Remove clearly erroneous values (> 1,000 employees)
            threshold = 1000
            df_clean = df_clean[df_clean['PERSONAL'] <= threshold]
            removed = initial_count - len(df_clean)
            logger.info(
                f"CONSERVATIVE strategy: {removed:,} records removed ({removed/initial_count*100:.2f}%) "
                f"with PERSONAL > {threshold:,}"
            )

        elif strategy == 'moderate':
            # Cap at percentile 99.9
            threshold = p999
            capped_count = (df_clean['PERSONAL'] > threshold).sum()
            df_clean.loc[df_clean['PERSONAL'] > threshold, 'PERSONAL'] = threshold
            logger.info(
                f"MODERATE strategy: {capped_count:,} values capped at P99.9 = {threshold:.0f}"
            )

        elif strategy == 'strict':
            # Remove outliers beyond percentile 99 (for micro-enterprise analysis)
            threshold = p99
            df_clean = df_clean[df_clean['PERSONAL'] <= threshold]
            removed = initial_count - len(df_clean)
            logger.info(
                f"STRICT strategy: {removed:,} records removed ({removed/initial_count*100:.2f}%) "
                f"with PERSONAL > P99 = {threshold:.0f}"
            )

        elif strategy == 'custom':
            if custom_threshold is None:
                raise ValueError("custom_threshold must be provided when strategy='custom'")
            df_clean = df_clean[df_clean['PERSONAL'] <= custom_threshold]
            removed = initial_count - len(df_clean)
            logger.info(
                f"CUSTOM strategy: {removed:,} records removed ({removed/initial_count*100:.2f}%) "
                f"with PERSONAL > {custom_threshold:,.0f}"
            )
        else:
            raise ValueError(
                f"Invalid strategy: {strategy}. Must be one of: "
                "'conservative', 'moderate', 'strict', 'custom'"
            )

        # Log impact on totals
        final_total = df_clean['PERSONAL'].sum()
        logger.info(
            f"PERSONAL total reduced from {initial_total:,.0f} to {final_total:,.0f} "
            f"({(initial_total - final_total)/initial_total*100:.1f}% reduction)"
        )

        return df_clean

    def identify_personal_outliers(
        self,
        df: pd.DataFrame,
        method: str = 'iqr',
        z_threshold: float = 3.0
    ) -> pd.DataFrame:
        """
        Identify outliers in the PERSONAL column using statistical methods.

        Args:
            df: DataFrame with PERSONAL column
            method: Detection method ('iqr' or 'zscore')
            z_threshold: Z-score threshold for outlier detection (default: 3.0)

        Returns:
            DataFrame containing only the outlier records with additional columns:
            - outlier_method: Method used to detect outlier
            - outlier_score: IQR distance or z-score value
        """
        if 'PERSONAL' not in df.columns:
            logger.warning("PERSONAL column not found in DataFrame")
            return pd.DataFrame()

        df_analysis = df.copy()

        if method == 'iqr':
            # IQR method
            Q1 = df_analysis['PERSONAL'].quantile(0.25)
            Q3 = df_analysis['PERSONAL'].quantile(0.75)
            IQR = Q3 - Q1

            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR

            outliers = df_analysis[
                (df_analysis['PERSONAL'] < lower_bound) |
                (df_analysis['PERSONAL'] > upper_bound)
            ].copy()

            # Calculate distance from bounds
            outliers['outlier_method'] = 'IQR'
            outliers['outlier_score'] = outliers['PERSONAL'].apply(
                lambda x: max(lower_bound - x, x - upper_bound, 0)
            )

            logger.info(
                f"IQR method detected {len(outliers):,} outliers "
                f"(bounds: {lower_bound:.0f} - {upper_bound:.0f})"
            )

        elif method == 'zscore':
            # Z-score method
            mean = df_analysis['PERSONAL'].mean()
            std = df_analysis['PERSONAL'].std()

            df_analysis['z_score'] = np.abs((df_analysis['PERSONAL'] - mean) / std)
            outliers = df_analysis[df_analysis['z_score'] > z_threshold].copy()

            outliers['outlier_method'] = 'Z-Score'
            outliers['outlier_score'] = outliers['z_score']

            logger.info(
                f"Z-Score method detected {len(outliers):,} outliers "
                f"(threshold: {z_threshold}, mean: {mean:.0f}, std: {std:.0f})"
            )
        else:
            raise ValueError(f"Invalid method: {method}. Must be 'iqr' or 'zscore'")

        return outliers.sort_values('outlier_score', ascending=False)

    def reclassify_company_size(
        self,
        df: pd.DataFrame,
        size_column: str = 'TAM-EMPRESA',
        personal_column: str = 'PERSONAL'
    ) -> pd.DataFrame:
        """
        Reclassify company size (TAM-EMPRESA) based on actual PERSONAL values.

        Uses Colombian business size classification:
        - MICRO EMPRESA: 1-10 employees
        - PEQUEÑA EMPRESA: 11-50 employees
        - MEDIANA EMPRESA: 51-200 employees
        - GRAN EMPRESA: 201+ employees

        Args:
            df: DataFrame with PERSONAL and TAM-EMPRESA columns
            size_column: Name of the size classification column (default: 'TAM-EMPRESA')
            personal_column: Name of the employees column (default: 'PERSONAL')

        Returns:
            DataFrame with corrected company size classification and inconsistency flags
        """
        if personal_column not in df.columns:
            logger.warning(f"{personal_column} column not found in DataFrame")
            return df

        df_reclassified = df.copy()

        # Define size ranges according to Colombian regulation
        def classify_by_personal(personal: float) -> str:
            """Classify company size based on number of employees."""
            if pd.isna(personal) or personal < 0:
                return 'NO ESPECIFICADO'
            elif personal == 0:
                return 'SIN PERSONAL'
            elif personal <= 10:
                return 'MICRO EMPRESA'
            elif personal <= 50:
                return 'PEQUEÑA EMPRESA'
            elif personal <= 200:
                return 'MEDIANA EMPRESA'
            else:
                return 'GRAN EMPRESA'

        # Apply reclassification
        df_reclassified[f'{size_column}_CORRECTED'] = df_reclassified[personal_column].apply(
            classify_by_personal
        )

        # Flag inconsistencies
        if size_column in df_reclassified.columns:
            df_reclassified[f'{size_column}_INCONSISTENT'] = (
                df_reclassified[size_column] != df_reclassified[f'{size_column}_CORRECTED']
            )

            inconsistent_count = df_reclassified[f'{size_column}_INCONSISTENT'].sum()
            inconsistent_pct = (inconsistent_count / len(df_reclassified)) * 100

            logger.info(
                f"Found {inconsistent_count:,} inconsistencies ({inconsistent_pct:.2f}%) "
                f"between {size_column} and {personal_column}"
            )

            # Log examples of inconsistencies
            if inconsistent_count > 0:
                logger.debug("Sample inconsistencies:")
                inconsistent_samples = df_reclassified[
                    df_reclassified[f'{size_column}_INCONSISTENT']
                ][[size_column, f'{size_column}_CORRECTED', personal_column]].head(5)
                for _, row in inconsistent_samples.iterrows():
                    logger.debug(
                        f"  Original: {row[size_column]}, "
                        f"Should be: {row[f'{size_column}_CORRECTED']}, "
                        f"PERSONAL: {row[personal_column]:.0f}"
                    )

        return df_reclassified

    def get_personal_statistics(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Generate comprehensive statistics for the PERSONAL column.

        Args:
            df: DataFrame with PERSONAL column

        Returns:
            Dictionary with statistical measures and outlier information
        """
        if 'PERSONAL' not in df.columns:
            logger.warning("PERSONAL column not found in DataFrame")
            return {}

        personal_data = df['PERSONAL'].dropna()

        stats = {
            'count': len(personal_data),
            'total': personal_data.sum(),
            'mean': personal_data.mean(),
            'median': personal_data.median(),
            'std': personal_data.std(),
            'min': personal_data.min(),
            'max': personal_data.max(),
            'percentiles': {
                'p25': personal_data.quantile(0.25),
                'p50': personal_data.quantile(0.50),
                'p75': personal_data.quantile(0.75),
                'p90': personal_data.quantile(0.90),
                'p95': personal_data.quantile(0.95),
                'p99': personal_data.quantile(0.99),
                'p999': personal_data.quantile(0.999)
            },
            'distribution': {
                'zero': (personal_data == 0).sum(),
                'one': (personal_data == 1).sum(),
                'two_to_five': ((personal_data >= 2) & (personal_data <= 5)).sum(),
                'six_to_ten': ((personal_data >= 6) & (personal_data <= 10)).sum(),
                'eleven_to_fifty': ((personal_data >= 11) & (personal_data <= 50)).sum(),
                'fifty_one_to_hundred': ((personal_data >= 51) & (personal_data <= 100)).sum(),
                'over_hundred': (personal_data > 100).sum(),
                'over_thousand': (personal_data > 1000).sum()
            },
            'outliers': {
                'over_100_count': (personal_data > 100).sum(),
                'over_100_pct': (personal_data > 100).mean() * 100,
                'over_1000_count': (personal_data > 1000).sum(),
                'over_1000_pct': (personal_data > 1000).mean() * 100
            }
        }

        # Add IQR bounds
        Q1 = stats['percentiles']['p25']
        Q3 = stats['percentiles']['p75']
        IQR = Q3 - Q1
        stats['iqr'] = {
            'value': IQR,
            'lower_bound': Q1 - 1.5 * IQR,
            'upper_bound': Q3 + 1.5 * IQR
        }

        logger.info(f"Generated PERSONAL statistics: {stats['count']:,} records analyzed")
        return stats