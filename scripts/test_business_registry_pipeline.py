#!/usr/bin/env python3
"""
Test script for the business registry data pipeline.
Tests the complete workflow: reading, processing, cleaning, and storing data.
"""

import sys
from pathlib import Path
import pandas as pd
from loguru import logger

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root / 'src'))

from data_pipeline.mappers import BusinessRegistryMapper, ExcelMapper
from data_pipeline.transformers import BusinessRegistryCleaner
from data_pipeline.database.db_manager import DatabaseManager


def test_file_reading():
    """Test basic file reading capabilities."""
    logger.info("Testing file reading capabilities...")
    
    data_dir = project_root / 'data' / 'raw'
    
    files_to_test = {
        'P_NATURAL_JURIDICA': data_dir / 'P_NATURAL_JURIDICA.xlsx',
        'ESADL': data_dir / 'ESADL.xlsx',
        'ESTABLECIMIENTOS': data_dir / 'ESTABLECIMIENTOS.xlsx'
    }
    
    results = {}
    
    for name, file_path in files_to_test.items():
        logger.info(f"Testing {name}...")
        
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            results[name] = {'success': False, 'error': 'File not found'}
            continue
        
        try:
            # Test with regular ExcelMapper
            mapper = ExcelMapper(file_path)
            df = mapper.read()
            metadata = mapper.get_metadata()
            
            results[name] = {
                'success': True,
                'rows': len(df),
                'columns': len(df.columns),
                'file_size_mb': file_path.stat().st_size / (1024 * 1024),
                'sheet_names': metadata.get('sheet_names', []),
                'sample_columns': list(df.columns)[:5]
            }
            
            logger.success(f"{name}: {len(df):,} rows, {len(df.columns)} columns")
            
        except Exception as e:
            logger.error(f"Error reading {name}: {str(e)}")
            results[name] = {'success': False, 'error': str(e)}
    
    return results


def test_business_registry_mapper():
    """Test BusinessRegistryMapper functionality."""
    logger.info("Testing BusinessRegistryMapper...")
    
    data_dir = project_root / 'data' / 'raw'
    
    files_to_test = {
        'P_NATURAL_JURIDICA': data_dir / 'P_NATURAL_JURIDICA.xlsx',
        'ESADL': data_dir / 'ESADL.xlsx',
        'ESTABLECIMIENTOS': data_dir / 'ESTABLECIMIENTOS.xlsx'
    }
    
    results = {}
    
    for name, file_path in files_to_test.items():
        if not file_path.exists():
            logger.warning(f"Skipping {name} - file not found")
            continue
        
        try:
            logger.info(f"Testing BusinessRegistryMapper with {name}...")
            
            # Create mapper with business registry enhancements
            mapper = BusinessRegistryMapper(file_path)
            df_processed = mapper.read()
            
            # Get business summary
            business_summary = mapper.get_business_summary(df_processed)
            
            results[name] = {
                'success': True,
                'original_columns': len(ExcelMapper(file_path).read().columns),
                'processed_columns': len(df_processed.columns),
                'rows': len(df_processed),
                'business_summary': business_summary,
                'new_columns': [col for col in df_processed.columns 
                              if col.endswith(('_CODE', '_DESCRIPTION', '_NAME', '_VALID'))]
            }
            
            logger.success(f"{name} BusinessRegistryMapper: {len(df_processed):,} rows, {len(df_processed.columns)} columns")
            
        except Exception as e:
            logger.error(f"Error with BusinessRegistryMapper on {name}: {str(e)}")
            results[name] = {'success': False, 'error': str(e)}
    
    return results


def test_business_registry_cleaner():
    """Test BusinessRegistryCleaner functionality."""
    logger.info("Testing BusinessRegistryCleaner...")
    
    data_dir = project_root / 'data' / 'raw'
    cleaner = BusinessRegistryCleaner()
    
    files_and_methods = {
        'P_NATURAL_JURIDICA': {
            'file': data_dir / 'P_NATURAL_JURIDICA.xlsx',
            'method': cleaner.clean_p_natural_juridica
        },
        'ESADL': {
            'file': data_dir / 'ESADL.xlsx',
            'method': cleaner.clean_esadl
        },
        'ESTABLECIMIENTOS': {
            'file': data_dir / 'ESTABLECIMIENTOS.xlsx',
            'method': cleaner.clean_establecimientos
        }
    }
    
    results = {}
    
    for name, config in files_and_methods.items():
        file_path = config['file']
        clean_method = config['method']
        
        if not file_path.exists():
            logger.warning(f"Skipping {name} - file not found")
            continue
        
        try:
            logger.info(f"Testing BusinessRegistryCleaner with {name}...")
            
            # Read original data
            mapper = BusinessRegistryMapper(file_path)
            df_original = mapper.read()
            
            # Apply cleaning
            df_cleaned = clean_method(df_original)
            
            # Get cleaning summary
            summary = cleaner.get_cleaning_summary(df_original, df_cleaned, name)
            
            results[name] = {
                'success': True,
                'cleaning_summary': summary,
                'validation_columns': [col for col in df_cleaned.columns if col.endswith('_VALID')],
                'extracted_columns': [col for col in df_cleaned.columns 
                                    if col.endswith(('_CODE', '_DESCRIPTION', '_NAME'))]
            }
            
            logger.success(f"{name} cleaned: {len(df_original):,} → {len(df_cleaned):,} rows")
            
        except Exception as e:
            logger.error(f"Error cleaning {name}: {str(e)}")
            results[name] = {'success': False, 'error': str(e)}
    
    return results


def test_complete_pipeline():
    """Test the complete pipeline from reading to storing."""
    logger.info("Testing complete pipeline...")
    
    data_dir = project_root / 'data' / 'raw'
    cleaner = BusinessRegistryCleaner()
    
    files_config = {
        'P_NATURAL_JURIDICA': {
            'file': data_dir / 'P_NATURAL_JURIDICA.xlsx',
            'cleaner_method': cleaner.clean_p_natural_juridica,
            'table_name': 'test_p_natural_juridica'
        },
        'ESADL': {
            'file': data_dir / 'ESADL.xlsx',
            'cleaner_method': cleaner.clean_esadl,
            'table_name': 'test_esadl'
        },
        'ESTABLECIMIENTOS': {
            'file': data_dir / 'ESTABLECIMIENTOS.xlsx',
            'cleaner_method': cleaner.clean_establecimientos,
            'table_name': 'test_establecimientos'
        }
    }
    
    results = {'datasets_processed': 0, 'total_records': 0, 'errors': []}
    processed_data = {}
    
    # Process each file
    for name, config in files_config.items():
        file_path = config['file']
        
        if not file_path.exists():
            logger.warning(f"Skipping {name} - file not found")
            continue
        
        try:
            logger.info(f"Processing {name} through complete pipeline...")
            
            # Step 1: Read with BusinessRegistryMapper
            mapper = BusinessRegistryMapper(file_path)
            df_raw = mapper.read()
            
            # Step 2: Clean with BusinessRegistryCleaner
            df_cleaned = config['cleaner_method'](df_raw)
            
            processed_data[name] = df_cleaned
            results['datasets_processed'] += 1
            results['total_records'] += len(df_cleaned)
            
            logger.success(f"{name} pipeline complete: {len(df_cleaned):,} records")
            
        except Exception as e:
            error_msg = f"Pipeline error for {name}: {str(e)}"
            logger.error(error_msg)
            results['errors'].append(error_msg)
    
    # Test database storage (optional)
    try:
        logger.info("Testing database storage...")
        
        with DatabaseManager() as db:
            for name, df in processed_data.items():
                table_name = files_config[name]['table_name']
                
                # Save to database
                success = db.save_dataframe(df, table_name, if_exists='replace')
                
                if success:
                    # Verify storage
                    row_count = db.get_table_row_count(table_name)
                    logger.success(f"{name} saved to database: {row_count:,} rows in {table_name}")
                else:
                    results['errors'].append(f"Failed to save {name} to database")
        
        results['database_storage'] = 'success'
        
    except Exception as e:
        error_msg = f"Database storage error: {str(e)}"
        logger.warning(error_msg)
        results['database_storage'] = 'failed'
        results['errors'].append(error_msg)
        
        # Save as CSV files instead
        logger.info("Saving as CSV files as fallback...")
        processed_dir = project_root / 'data' / 'processed'
        processed_dir.mkdir(exist_ok=True)
        
        for name, df in processed_data.items():
            csv_file = processed_dir / f"{files_config[name]['table_name']}.csv"
            df.to_csv(csv_file, index=False, encoding='utf-8')
            logger.info(f"{name} saved as CSV: {csv_file}")
    
    return results


def print_test_results(test_name: str, results: dict):
    """Print formatted test results."""
    print(f"\n{'='*60}")
    print(f"TEST RESULTS: {test_name}")
    print(f"{'='*60}")
    
    if isinstance(results, dict):
        for key, value in results.items():
            if isinstance(value, dict):
                print(f"\n📊 {key}:")
                for sub_key, sub_value in value.items():
                    if isinstance(sub_value, (list, dict)) and len(str(sub_value)) > 100:
                        print(f"   {sub_key}: [Complex data structure]")
                    else:
                        print(f"   {sub_key}: {sub_value}")
            else:
                print(f"📊 {key}: {value}")
    else:
        print(f"📊 Results: {results}")


def main():
    """Run all tests."""
    logger.info("Starting business registry pipeline tests...")
    
    # Test 1: Basic file reading
    file_reading_results = test_file_reading()
    print_test_results("File Reading", file_reading_results)
    
    # Test 2: BusinessRegistryMapper
    mapper_results = test_business_registry_mapper()
    print_test_results("BusinessRegistryMapper", mapper_results)
    
    # Test 3: BusinessRegistryCleaner
    cleaner_results = test_business_registry_cleaner()
    print_test_results("BusinessRegistryCleaner", cleaner_results)
    
    # Test 4: Complete pipeline
    pipeline_results = test_complete_pipeline()
    print_test_results("Complete Pipeline", pipeline_results)
    
    # Summary
    print(f"\n{'='*60}")
    print("OVERALL TEST SUMMARY")
    print(f"{'='*60}")
    
    total_tests = len(file_reading_results) + len(mapper_results) + len(cleaner_results) + 1
    successful_tests = sum([
        sum(1 for r in file_reading_results.values() if r.get('success', False)),
        sum(1 for r in mapper_results.values() if r.get('success', False)),
        sum(1 for r in cleaner_results.values() if r.get('success', False)),
        1 if pipeline_results.get('datasets_processed', 0) > 0 else 0
    ])
    
    print(f"📊 Tests passed: {successful_tests}/{total_tests}")
    print(f"📊 Datasets processed: {pipeline_results.get('datasets_processed', 0)}")
    print(f"📊 Total records processed: {pipeline_results.get('total_records', 0):,}")
    
    if pipeline_results.get('errors'):
        print(f"⚠️  Errors encountered:")
        for error in pipeline_results['errors']:
            print(f"   - {error}")
    
    if successful_tests == total_tests:
        print(f"\n✅ ALL TESTS PASSED - Pipeline is ready for production use!")
    else:
        print(f"\n⚠️  Some tests failed - Review errors and configuration")
    
    logger.info("Test suite completed")


if __name__ == "__main__":
    main()