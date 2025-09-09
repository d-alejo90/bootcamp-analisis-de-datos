import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Callable
from loguru import logger


class DataCleaner:
    """Data cleaning utilities for common data quality issues."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.cleaning_report = {}
    
    def clean_dataframe(self, df: pd.DataFrame, 
                       cleaning_steps: List[str] = None) -> pd.DataFrame:
        """Apply multiple cleaning steps to a DataFrame."""
        logger.info(f"Starting data cleaning for DataFrame with {len(df)} rows")
        
        original_rows = len(df)
        cleaned_df = df.copy()
        
        # Default cleaning steps if none provided
        if cleaning_steps is None:
            cleaning_steps = [
                'remove_duplicates',
                'handle_missing_values',
                'standardize_text',
                'fix_data_types'
            ]
        
        # Apply each cleaning step
        for step in cleaning_steps:
            if hasattr(self, step):
                logger.info(f"Applying cleaning step: {step}")
                cleaned_df = getattr(self, step)(cleaned_df)
            else:
                logger.warning(f"Unknown cleaning step: {step}")
        
        final_rows = len(cleaned_df)
        self.cleaning_report['original_rows'] = original_rows
        self.cleaning_report['final_rows'] = final_rows
        self.cleaning_report['rows_removed'] = original_rows - final_rows
        
        logger.success(f"Cleaning completed. {final_rows} rows remaining "
                      f"({original_rows - final_rows} rows removed)")
        
        return cleaned_df
    
    def remove_duplicates(self, df: pd.DataFrame, 
                         subset: Optional[List[str]] = None,
                         keep: str = 'first') -> pd.DataFrame:
        """Remove duplicate rows."""
        initial_count = len(df)
        df_clean = df.drop_duplicates(subset=subset, keep=keep)
        duplicates_removed = initial_count - len(df_clean)
        
        logger.info(f"Removed {duplicates_removed} duplicate rows")
        return df_clean
    
    def handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle missing values based on column type and configuration."""
        df_clean = df.copy()
        
        for column in df_clean.columns:
            missing_count = df_clean[column].isnull().sum()
            if missing_count > 0:
                logger.info(f"Handling {missing_count} missing values in column '{column}'")
                
                # Get column-specific config or use defaults
                column_config = self.config.get('missing_values', {}).get(column, {})
                strategy = column_config.get('strategy', 'auto')
                
                if strategy == 'auto':
                    strategy = self._determine_missing_strategy(df_clean[column])
                
                df_clean[column] = self._apply_missing_strategy(
                    df_clean[column], strategy, column_config
                )
        
        return df_clean
    
    def _determine_missing_strategy(self, series: pd.Series) -> str:
        """Automatically determine the best strategy for missing values."""
        if pd.api.types.is_numeric_dtype(series):
            return 'mean'
        elif pd.api.types.is_datetime64_any_dtype(series):
            return 'forward_fill'
        else:
            return 'mode'
    
    def _apply_missing_strategy(self, series: pd.Series, strategy: str, 
                              config: Dict[str, Any]) -> pd.Series:
        """Apply the specified missing value strategy."""
        if strategy == 'drop':
            return series.dropna()
        elif strategy == 'mean':
            return series.fillna(series.mean())
        elif strategy == 'median':
            return series.fillna(series.median())
        elif strategy == 'mode':
            mode_value = series.mode()
            fill_value = mode_value.iloc[0] if not mode_value.empty else 'Unknown'
            return series.fillna(fill_value)
        elif strategy == 'constant':
            fill_value = config.get('fill_value', 0)
            return series.fillna(fill_value)
        elif strategy == 'forward_fill':
            return series.fillna(method='ffill')
        elif strategy == 'backward_fill':
            return series.fillna(method='bfill')
        else:
            logger.warning(f"Unknown strategy '{strategy}', using forward fill")
            return series.fillna(method='ffill')
    
    def standardize_text(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize text columns."""
        df_clean = df.copy()
        text_columns = df_clean.select_dtypes(include=['object']).columns
        
        for column in text_columns:
            logger.info(f"Standardizing text in column '{column}'")
            
            # Basic text standardization
            df_clean[column] = (df_clean[column]
                              .astype(str)
                              .str.strip()  # Remove leading/trailing whitespace
                              .str.replace(r'\s+', ' ', regex=True)  # Multiple spaces to single
                              .replace('nan', np.nan))  # Convert string 'nan' back to NaN
        
        return df_clean
    
    def fix_data_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """Attempt to fix data types automatically."""
        df_clean = df.copy()
        
        for column in df_clean.columns:
            logger.info(f"Checking data type for column '{column}'")
            
            # Skip if already numeric or datetime
            if pd.api.types.is_numeric_dtype(df_clean[column]) or \
               pd.api.types.is_datetime64_any_dtype(df_clean[column]):
                continue
            
            # Try to convert to numeric
            if self._should_be_numeric(df_clean[column]):
                try:
                    df_clean[column] = pd.to_numeric(df_clean[column], errors='coerce')
                    logger.info(f"Converted '{column}' to numeric")
                    continue
                except:
                    pass
            
            # Try to convert to datetime
            if self._should_be_datetime(df_clean[column]):
                try:
                    df_clean[column] = pd.to_datetime(df_clean[column], errors='coerce')
                    logger.info(f"Converted '{column}' to datetime")
                    continue
                except:
                    pass
        
        return df_clean
    
    def _should_be_numeric(self, series: pd.Series, threshold: float = 0.8) -> bool:
        """Check if a series should be converted to numeric."""
        # Remove NaN values for testing
        non_null_series = series.dropna().astype(str)
        
        if len(non_null_series) == 0:
            return False
        
        # Count how many values can be converted to numeric
        numeric_count = 0
        for value in non_null_series:
            try:
                float(value.replace(',', '').replace('$', '').replace('%', ''))
                numeric_count += 1
            except:
                pass
        
        return (numeric_count / len(non_null_series)) >= threshold
    
    def _should_be_datetime(self, series: pd.Series, threshold: float = 0.8) -> bool:
        """Check if a series should be converted to datetime."""
        non_null_series = series.dropna().astype(str)
        
        if len(non_null_series) == 0:
            return False
        
        # Sample some values to test
        sample_size = min(100, len(non_null_series))
        sample = non_null_series.sample(sample_size)
        
        datetime_count = 0
        for value in sample:
            try:
                pd.to_datetime(value)
                datetime_count += 1
            except:
                pass
        
        return (datetime_count / sample_size) >= threshold
    
    def get_cleaning_report(self) -> Dict[str, Any]:
        """Get a report of the cleaning operations performed."""
        return self.cleaning_report.copy()