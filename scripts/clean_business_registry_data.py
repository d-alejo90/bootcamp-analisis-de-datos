"""
Script to clean business registry data by removing PERSONAL outliers.

This script applies the CONSERVATIVE cleaning strategy:
- Removes records with PERSONAL > 1,000 employees
- Affects ~0.08% of records
- Corrects unrealistic employee totals

Usage:
    python scripts/clean_business_registry_data.py
"""

import pandas as pd
from pathlib import Path
import sys

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.data_pipeline.transformers.business_registry_cleaner import BusinessRegistryCleaner
from loguru import logger

# Configure logger
logger.add("logs/data_cleaning.log", rotation="10 MB")


def main():
    """Clean business registry data and save cleaned versions."""

    # Paths
    raw_data_dir = project_root / 'data' / 'raw'
    processed_data_dir = project_root / 'data' / 'processed'
    processed_data_dir.mkdir(parents=True, exist_ok=True)

    logger.info("=" * 80)
    logger.info("STARTING DATA CLEANING PROCESS")
    logger.info("=" * 80)

    # Initialize cleaner
    cleaner = BusinessRegistryCleaner()

    # Dataset configurations
    datasets = [
        {
            'name': 'P_NATURAL_JURIDICA',
            'input_file': 'P_NATURAL_JURIDICA.xlsx',
            'output_file': 'p_natural_juridica_clean.csv'
        },
        {
            'name': 'ESTABLECIMIENTOS',
            'input_file': 'ESTABLECIMIENTOS.xlsx',
            'output_file': 'establecimientos_clean.csv'
        },
        {
            'name': 'ESADL',
            'input_file': 'ESADL.xlsx',
            'output_file': 'esadl_clean.csv'
        }
    ]

    for dataset_config in datasets:
        logger.info(f"\n{'=' * 80}")
        logger.info(f"Processing: {dataset_config['name']}")
        logger.info(f"{'=' * 80}")

        # Load data
        input_path = raw_data_dir / dataset_config['input_file']
        logger.info(f"Loading: {input_path}")

        try:
            df = pd.read_excel(input_path)
            logger.info(f"Loaded {len(df):,} records")

            # Show statistics before cleaning
            if 'PERSONAL' in df.columns:
                stats_before = cleaner.get_personal_statistics(df)
                logger.info(f"PERSONAL stats before cleaning:")
                logger.info(f"  Total: {stats_before['total']:,}")
                logger.info(f"  Mean: {stats_before['mean']:,.2f}")
                logger.info(f"  Median: {stats_before['median']:,.0f}")
                logger.info(f"  Max: {stats_before['max']:,.0f}")
                logger.info(f"  Over 1000: {stats_before['outliers']['over_1000_count']:,} "
                           f"({stats_before['outliers']['over_1000_pct']:.2f}%)")

            # Apply PERSONAL cleaning
            df_clean = cleaner.clean_personal_column(df, strategy='conservative')

            # Show statistics after cleaning
            if 'PERSONAL' in df_clean.columns:
                stats_after = cleaner.get_personal_statistics(df_clean)
                logger.info(f"PERSONAL stats after cleaning:")
                logger.info(f"  Total: {stats_after['total']:,}")
                logger.info(f"  Mean: {stats_after['mean']:,.2f}")
                logger.info(f"  Median: {stats_after['median']:,.0f}")
                logger.info(f"  Max: {stats_after['max']:,.0f}")

            # Save cleaned data
            output_path = processed_data_dir / dataset_config['output_file']
            df_clean.to_csv(output_path, index=False)
            logger.success(f"Saved cleaned data to: {output_path}")
            logger.info(f"Cleaned dataset: {len(df_clean):,} records")
            logger.info(f"Records removed: {len(df) - len(df_clean):,} "
                       f"({(len(df) - len(df_clean))/len(df)*100:.2f}%)")

        except Exception as e:
            logger.error(f"Error processing {dataset_config['name']}: {str(e)}")
            continue

    logger.info("\n" + "=" * 80)
    logger.info("DATA CLEANING COMPLETED")
    logger.info("=" * 80)
    logger.info(f"Cleaned files saved to: {processed_data_dir}")
    logger.info("\nNext steps:")
    logger.info("  1. Review cleaned data quality in: business_registry_data_quality_analysis.ipynb")
    logger.info("  2. Re-run visualization notebook with cleaned data")
    logger.info("  3. Compare results before/after cleaning")


if __name__ == "__main__":
    main()
