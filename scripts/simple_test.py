#!/usr/bin/env python3
"""
Simple test script for the business registry data pipeline.
Tests the mappers and cleaners without database dependencies.
"""

import sys
import os
from pathlib import Path

# Add project root and src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / 'src'))

# Now import our modules
from data_pipeline.mappers.excel_mapper import ExcelMapper
from data_pipeline.mappers.business_registry_mapper import BusinessRegistryMapper
from data_pipeline.transformers.business_registry_cleaner import BusinessRegistryCleaner

def test_simple_pipeline():
    """Test the basic pipeline without database."""
    print("🧪 Testing Business Registry Pipeline")
    print("=" * 50)
    
    data_dir = project_root / 'data' / 'raw'
    
    # Test files
    files_to_test = {
        'P_NATURAL_JURIDICA': data_dir / 'P_NATURAL_JURIDICA.xlsx',
        'ESADL': data_dir / 'ESADL.xlsx', 
        'ESTABLECIMIENTOS': data_dir / 'ESTABLECIMIENTOS.xlsx'
    }
    
    cleaner = BusinessRegistryCleaner()
    
    cleaning_methods = {
        'P_NATURAL_JURIDICA': cleaner.clean_p_natural_juridica,
        'ESADL': cleaner.clean_esadl,
        'ESTABLECIMIENTOS': cleaner.clean_establecimientos
    }
    
    results = {}
    
    for name, file_path in files_to_test.items():
        print(f"\n📊 Testing {name}")
        print("-" * 30)
        
        if not file_path.exists():
            print(f"❌ File not found: {file_path}")
            continue
        
        try:
            # Test 1: Basic reading with ExcelMapper
            print("1️⃣ Testing ExcelMapper...")
            basic_mapper = ExcelMapper(file_path)
            df_basic = basic_mapper.read()
            print(f"   ✅ Read {len(df_basic):,} rows, {len(df_basic.columns)} columns")
            
            # Test 2: Enhanced reading with BusinessRegistryMapper
            print("2️⃣ Testing BusinessRegistryMapper...")
            business_mapper = BusinessRegistryMapper(file_path)
            df_enhanced = business_mapper.read()
            new_columns = len(df_enhanced.columns) - len(df_basic.columns)
            print(f"   ✅ Enhanced to {len(df_enhanced.columns)} columns (+{new_columns} new)")
            
            # Test 3: Data cleaning
            print("3️⃣ Testing BusinessRegistryCleaner...")
            clean_method = cleaning_methods[name]
            df_cleaned = clean_method(df_enhanced)
            
            # Calculate cleaning stats
            rows_before = len(df_enhanced)
            rows_after = len(df_cleaned)
            rows_removed = rows_before - rows_after
            
            print(f"   ✅ Cleaned: {rows_before:,} → {rows_after:,} rows ({rows_removed} removed)")
            
            # Test 4: Check data quality improvements
            print("4️⃣ Checking data quality...")
            
            # Count validation columns
            validation_cols = [col for col in df_cleaned.columns if col.endswith('_VALID')]
            extracted_cols = [col for col in df_cleaned.columns if '_CODE' in col or '_NAME' in col]
            
            print(f"   ✅ Added {len(validation_cols)} validation columns")
            print(f"   ✅ Added {len(extracted_cols)} extracted/standardized columns")
            
            # Sample some extracted data
            if 'FEC-MATRICULA' in df_cleaned.columns:
                date_sample = df_cleaned['FEC-MATRICULA'].dropna().head(1)
                if not date_sample.empty:
                    print(f"   📅 Date parsing: {date_sample.iloc[0]}")
            
            ciiu_code_cols = [col for col in df_cleaned.columns if 'CIIU' in col and 'CODE' in col]
            if ciiu_code_cols:
                code_col = ciiu_code_cols[0]
                sample_codes = df_cleaned[code_col].dropna().head(3).tolist()
                print(f"   🏭 CIIU codes: {sample_codes}")
            
            municipio_name_cols = [col for col in df_cleaned.columns if 'MUNICIPIO' in col and 'NAME' in col]
            if municipio_name_cols:
                name_col = municipio_name_cols[0]
                sample_munis = df_cleaned[name_col].dropna().value_counts().head(3)
                print(f"   🏘️ Top municipalities: {list(sample_munis.index)}")
            
            results[name] = {
                'success': True,
                'original_rows': len(df_basic),
                'final_rows': rows_after,
                'columns_added': new_columns + len(extracted_cols),
                'validation_columns': len(validation_cols)
            }
            
            print(f"   ✅ {name} pipeline test PASSED")
            
        except Exception as e:
            print(f"   ❌ Error: {str(e)}")
            results[name] = {'success': False, 'error': str(e)}
    
    # Summary
    print(f"\n🎯 PIPELINE TEST SUMMARY")
    print("=" * 50)
    
    successful = sum(1 for r in results.values() if r.get('success', False))
    total = len(results)
    
    print(f"📊 Tests passed: {successful}/{total}")
    
    if successful > 0:
        total_rows = sum(r.get('final_rows', 0) for r in results.values() if r.get('success'))
        total_columns_added = sum(r.get('columns_added', 0) for r in results.values() if r.get('success'))
        
        print(f"📊 Total records processed: {total_rows:,}")
        print(f"📊 Total columns added: {total_columns_added}")
    
    if successful == total and total > 0:
        print(f"\n✅ ALL TESTS PASSED! Pipeline is working correctly.")
        print(f"💡 Next steps:")
        print(f"   1. Run the Jupyter notebook: notebooks/business_registry_analysis.ipynb")
        print(f"   2. Configure database settings if needed")
        print(f"   3. Process data for production use")
    else:
        print(f"\n⚠️ Some tests failed. Check the errors above.")
    
    return results

if __name__ == "__main__":
    test_simple_pipeline()