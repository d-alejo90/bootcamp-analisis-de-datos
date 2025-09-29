"""
GEIH Armenia Mapper - Specialized mapper for extracting Armenia data from GEIH Excel files.

This module extends the ExcelMapper to handle the specific structure of GEIH files
and extract data for Armenia city specifically.
"""

import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
from .excel_mapper import ExcelMapper
from loguru import logger


class GEIHArmeniaMapper(ExcelMapper):
    """Specialized mapper for extracting Armenia data from GEIH Excel files."""
    
    def __init__(self, file_path, config=None):
        """
        Initialize GEIH Armenia mapper.
        
        Args:
            file_path: Path to the GEIH Excel file
            config: Configuration dict for processing
        """
        default_config = {
            "target_city": "armenia",
            "target_sheets": [
                "Total 23 ciudades A.M. Trim",
                "Año_móvil_32_ciudades"
            ],
            "indicator_mapping": {
                "% población en edad de trabajar": "Porcentaje_PET",
                "Tasa Global de Participación (TGP)": "TGP",
                "Tasa de Ocupación (TO)": "TO", 
                "Tasa de Desocupación (TD)": "TD",
                "Tasa de Subocupación (TS)": "TS",
                "Población total": "Poblacion_Total",
                "Población en edad de trabajar (PET)": "PET",
                "Fuerza de trabajo": "Fuerza_Trabajo",
                "Población ocupada": "Poblacion_Ocupada",
                "Población desocupada": "Poblacion_Desocupada",
                "Población fuera de la fuerza de trabajo": "Poblacion_Fuera_FT",
                "Población subocupada": "Poblacion_Subocupada",
                "Fuerza de trabajo potencial": "Fuerza_Trabajo_Potencial"
            }
        }
        
        if config:
            default_config.update(config)
        
        super().__init__(file_path, default_config)
    
    def find_city_data_location(self, sheet_name: str, city: str = None) -> Optional[Tuple[int, int]]:
        """
        Find the location of city data in a specific sheet.
        
        Args:
            sheet_name: Name of the sheet to search
            city: City name to search for (defaults to config target_city)
            
        Returns:
            Tuple of (city_row, time_periods_row) or None if not found
        """
        if city is None:
            city = self.config["target_city"]
            
        try:
            df_raw = pd.read_excel(self.file_path, sheet_name=sheet_name, header=None)
            
            # Find city row
            city_row = None
            for i, row in df_raw.iterrows():
                if isinstance(row[0], str) and city.lower() in row[0].lower():
                    city_row = i
                    logger.info(f"{city.title()} found at row {city_row} in sheet {sheet_name}")
                    break
            
            if city_row is None:
                logger.warning(f"{city.title()} not found in sheet {sheet_name}")
                return None
            
            # Find time periods row
            time_periods_row = None
            for i in range(city_row, city_row + 10):
                if i < len(df_raw):
                    row = df_raw.iloc[i]
                    for j, cell in enumerate(row):
                        if isinstance(cell, str) and ('-' in cell and 
                            any(month in cell for month in ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 
                                                           'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'])):
                            time_periods_row = i
                            break
                    if time_periods_row:
                        break
            
            if time_periods_row is None:
                logger.warning(f"Time periods not found after {city.title()} in sheet {sheet_name}")
                return None
                
            return (city_row, time_periods_row)
            
        except Exception as e:
            logger.error(f"Error finding {city} data location in {sheet_name}: {str(e)}")
            return None
    
    def extract_city_data(self, sheet_name: str, city: str = None) -> pd.DataFrame:
        """
        Extract city data from a specific sheet.
        
        Args:
            sheet_name: Name of the sheet to process
            city: City name to extract (defaults to config target_city)
            
        Returns:
            DataFrame with city data in wide format
        """
        if city is None:
            city = self.config["target_city"]
            
        try:
            location = self.find_city_data_location(sheet_name, city)
            if location is None:
                return pd.DataFrame()
            
            city_row, time_periods_row = location
            
            # Read raw data
            df_raw = pd.read_excel(self.file_path, sheet_name=sheet_name, header=None)
            
            # Find years in rows before time periods (handling merged cells with changing years)
            years_by_column = {}
            for i in range(max(0, time_periods_row - 5), time_periods_row):
                row = df_raw.iloc[i]
                current_year = None
                
                for j, cell in enumerate(row):
                    if isinstance(cell, (str, int, float)) and str(cell).strip().isdigit():
                        potential_year = str(cell).strip()
                        if len(potential_year) == 4 and potential_year.startswith('20'):
                            current_year = potential_year
                            logger.info(f"Found year {current_year} at row {i}, column {j} in {sheet_name}")
                    
                    # If we have a current year and the cell is not NaN, assign this year to this column
                    if current_year and j >= 1:  # Skip first column (indicators)
                        if j not in years_by_column:
                            years_by_column[j] = current_year
                        # If cell is empty/NaN, it might be part of a merged cell, keep the current year
                        elif pd.isna(cell) or str(cell).strip() == '':
                            years_by_column[j] = current_year
            
            # Extract raw periods and combine with corresponding years
            raw_periods = df_raw.iloc[time_periods_row, 1:].dropna().tolist()
            periods = []
            
            for i, period in enumerate(raw_periods):
                column_index = i + 1  # +1 because we start from column 1 (skipping indicators column)
                
                if isinstance(period, str):
                    # Find the appropriate year for this column
                    year_for_period = None
                    
                    # Look for exact column match first
                    if column_index in years_by_column:
                        year_for_period = years_by_column[column_index]
                    else:
                        # Find the closest preceding year
                        for col in sorted(years_by_column.keys(), reverse=True):
                            if col <= column_index:
                                year_for_period = years_by_column[col]
                                break
                    
                    if year_for_period:
                        periods.append(f"{year_for_period}_{period}")
                    else:
                        periods.append(str(period))
                else:
                    periods.append(str(period))
            
            logger.info(f"Found {len(periods)} time periods with years mapped: {len(years_by_column)} year positions detected in {sheet_name}")
            
            # Extract data rows
            data_start = time_periods_row + 1
            data_end = data_start + 20  # Get more rows to ensure we capture all indicators
            
            city_data = df_raw.iloc[data_start:data_end, :len(periods)+1]
            
            # Create structured DataFrame
            result_df = pd.DataFrame()
            result_df['Indicador'] = city_data.iloc[:, 0]
            
            # Add data for each period
            for i, period in enumerate(periods):
                if i + 1 < city_data.shape[1]:
                    result_df[period] = city_data.iloc[:, i + 1]
            
            # Clean up
            result_df = result_df.dropna(subset=['Indicador'])
            result_df = result_df[result_df['Indicador'].notna()]
            result_df = result_df[result_df['Indicador'].astype(str) != 'nan']
            
            # Add metadata
            result_df.attrs['ciudad'] = city.title()
            result_df.attrs['hoja_origen'] = sheet_name
            result_df.attrs['fila_origen'] = city_row
            
            logger.success(f"Extracted {len(result_df)} indicators for {city.title()} from {sheet_name}")
            return result_df
            
        except Exception as e:
            logger.error(f"Error extracting {city} data from {sheet_name}: {str(e)}")
            return pd.DataFrame()
    
    def clean_and_standardize(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and standardize GEIH data.
        
        Args:
            df: Raw DataFrame with city data
            
        Returns:
            Cleaned and standardized DataFrame
        """
        if df.empty:
            return df
            
        df_clean = df.copy()
        
        # Clean indicators
        df_clean['Indicador'] = df_clean['Indicador'].astype(str).str.strip()
        
        # Remove empty or invalid indicators
        df_clean = df_clean[df_clean['Indicador'] != 'nan']
        df_clean = df_clean[df_clean['Indicador'] != '']
        df_clean = df_clean[~df_clean['Indicador'].str.contains('NaN', na=False)]
        
        # Convert numeric columns
        numeric_columns = df_clean.columns[1:]
        for col in numeric_columns:
            df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce')
        
        # Standardize indicator names
        indicator_mapping = self.config["indicator_mapping"]
        df_clean['Indicador_Estandarizado'] = df_clean['Indicador'].map(indicator_mapping)
        df_clean['Indicador_Estandarizado'] = df_clean['Indicador_Estandarizado'].fillna(df_clean['Indicador'])
        
        # Remove rows with all NaN values in numeric columns
        df_clean = df_clean.dropna(subset=numeric_columns, how='all')
        df_clean = df_clean.reset_index(drop=True)
        
        logger.info(f"Cleaned data: {len(df_clean)} valid indicators")
        return df_clean
    
    def transform_to_long(self, df: pd.DataFrame, dataset_name: str) -> pd.DataFrame:
        """
        Transform DataFrame from wide to long format.
        
        Args:
            df: DataFrame in wide format
            dataset_name: Name of the dataset for identification
            
        Returns:
            DataFrame in long format
        """
        if df.empty:
            return df
            
        # Prepare for melting
        id_vars = ['Indicador_Estandarizado'] if 'Indicador_Estandarizado' in df.columns else ['Indicador']
        value_vars = [col for col in df.columns if col not in ['Indicador', 'Indicador_Estandarizado']]
        
        # Melt to long format
        df_long = pd.melt(
            df,
            id_vars=id_vars,
            value_vars=value_vars,
            var_name='Periodo',
            value_name='Valor'
        )
        
        # Add metadata
        df_long['Ciudad'] = self.config["target_city"].title()
        df_long['Dataset'] = dataset_name
        
        # Remove null values
        df_long = df_long.dropna(subset=['Valor'])
        
        # Reorder columns
        column_order = ['Ciudad', 'Dataset', id_vars[0], 'Periodo', 'Valor']
        df_long = df_long[column_order]
        
        logger.info(f"Transformed to long format: {len(df_long)} records")
        return df_long
    
    def read(self) -> pd.DataFrame:
        """
        Main method to read and process Armenia GEIH data.
        
        Returns:
            Combined DataFrame with all Armenia data in long format
        """
        logger.info(f"Processing GEIH data for {self.config['target_city'].title()}")
        
        all_datasets = []
        target_sheets = self.config["target_sheets"]
        
        for sheet_name in target_sheets:
            logger.info(f"Processing sheet: {sheet_name}")
            
            # Extract raw data
            raw_data = self.extract_city_data(sheet_name)
            
            if not raw_data.empty:
                # Clean and standardize
                clean_data = self.clean_and_standardize(raw_data)
                
                # Transform to long format
                long_data = self.transform_to_long(clean_data, sheet_name)
                
                if not long_data.empty:
                    all_datasets.append(long_data)
        
        # Combine all datasets
        if all_datasets:
            combined_data = pd.concat(all_datasets, ignore_index=True)
            logger.success(f"Successfully processed GEIH data: {len(combined_data)} total records")
            return combined_data
        else:
            logger.warning("No data could be extracted")
            return pd.DataFrame()
    
    def get_metadata(self) -> Dict[str, Any]:
        """
        Get metadata about the GEIH file and processing.
        
        Returns:
            Dictionary with metadata information
        """
        base_metadata = super().get_metadata()
        
        # Add GEIH-specific metadata
        geih_metadata = {
            "target_city": self.config["target_city"],
            "target_sheets": self.config["target_sheets"],
            "indicator_count": len(self.config["indicator_mapping"]),
            "mapper_type": "GEIH Armenia Specialized"
        }
        
        base_metadata.update(geih_metadata)
        return base_metadata
    
    def process_and_save(self, output_path: str) -> pd.DataFrame:
        """
        Process data and save to file.
        
        Args:
            output_path: Path where to save the processed data
            
        Returns:
            Processed DataFrame
        """
        try:
            processed_data = self.read()
            
            if not processed_data.empty:
                processed_data.to_csv(output_path, index=False, encoding='utf-8')
                logger.success(f"Data saved to: {output_path}")
            else:
                logger.warning("No data to save")
                
            return processed_data
            
        except Exception as e:
            logger.error(f"Error processing and saving data: {str(e)}")
            raise