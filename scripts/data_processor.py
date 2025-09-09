#!/usr/bin/env python3
"""
Script principal para procesar archivos de datos.
Permite procesar múltiples archivos y guardarlos en base de datos.
"""

import argparse
import sys
from pathlib import Path
from typing import List, Dict, Any
import pandas as pd
from loguru import logger

# Añadir src al path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from data_pipeline.mappers import CSVMapper, ExcelMapper, PDFMapper
from data_pipeline.transformers import DataCleaner
from data_pipeline.database.db_manager import DatabaseManager
from config.settings import DATABASE_CONFIG


class DataProcessor:
    """Procesador principal de datos."""
    
    def __init__(self, db_url: str = None):
        self.db_url = db_url or DATABASE_CONFIG['url']
        self.cleaner = DataCleaner()
        self.processed_files = []
    
    def process_file(self, file_path: Path, table_name: str = None, 
                    clean_data: bool = True) -> Dict[str, Any]:
        """Procesar un archivo individual."""
        logger.info(f"Procesando archivo: {file_path}")
        
        # Determinar el mapper apropiado según la extensión
        extension = file_path.suffix.lower()
        
        if extension == '.csv':
            mapper = CSVMapper(file_path)
        elif extension in ['.xlsx', '.xls']:
            mapper = ExcelMapper(file_path)
        elif extension == '.pdf':
            mapper = PDFMapper(file_path)
        else:
            raise ValueError(f"Tipo de archivo no soportado: {extension}")
        
        # Leer los datos
        df = mapper.read()
        original_rows = len(df)
        
        # Limpiar datos si se solicita
        if clean_data:
            df = self.cleaner.clean_dataframe(df)
            cleaned_rows = len(df)
        else:
            cleaned_rows = original_rows
        
        # Generar nombre de tabla si no se especifica
        if not table_name:
            table_name = file_path.stem.replace(' ', '_').replace('-', '_')
        
        # Guardar en base de datos
        with DatabaseManager(db_url=self.db_url) as db:
            db.save_dataframe(df, table_name, if_exists='replace')
        
        result = {
            'file_path': str(file_path),
            'table_name': table_name,
            'original_rows': original_rows,
            'final_rows': cleaned_rows,
            'columns': list(df.columns),
            'success': True
        }
        
        self.processed_files.append(result)
        logger.success(f"Archivo procesado exitosamente: {file_path}")
        
        return result
    
    def process_directory(self, directory: Path, pattern: str = "*.*",
                         clean_data: bool = True) -> List[Dict[str, Any]]:
        """Procesar todos los archivos en un directorio."""
        logger.info(f"Procesando directorio: {directory}")
        
        results = []
        files = list(directory.glob(pattern))
        
        for file_path in files:
            if file_path.suffix.lower() in ['.csv', '.xlsx', '.xls', '.pdf']:
                try:
                    result = self.process_file(file_path, clean_data=clean_data)
                    results.append(result)
                except Exception as e:
                    logger.error(f"Error procesando {file_path}: {str(e)}")
                    results.append({
                        'file_path': str(file_path),
                        'error': str(e),
                        'success': False
                    })
        
        return results
    
    def get_processing_summary(self) -> Dict[str, Any]:
        """Obtener resumen del procesamiento."""
        successful = [f for f in self.processed_files if f.get('success', False)]
        failed = [f for f in self.processed_files if not f.get('success', False)]
        
        return {
            'total_files': len(self.processed_files),
            'successful': len(successful),
            'failed': len(failed),
            'files_processed': successful,
            'files_failed': failed
        }


def main():
    """Función principal."""
    parser = argparse.ArgumentParser(description="Procesador de archivos de datos")
    parser.add_argument('input', help='Archivo o directorio a procesar')
    parser.add_argument('--table-name', help='Nombre de la tabla en BD (solo para archivos)')
    parser.add_argument('--no-clean', action='store_true', 
                       help='No limpiar los datos automáticamente')
    parser.add_argument('--pattern', default='*.*', 
                       help='Patrón de archivos para directorios (default: *.*)')
    parser.add_argument('--db-url', help='URL de la base de datos')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Mostrar información detallada')
    
    args = parser.parse_args()
    
    # Configurar logging
    if args.verbose:
        logger.remove()
        logger.add(sys.stderr, level="DEBUG")
    
    input_path = Path(args.input)
    
    if not input_path.exists():
        logger.error(f"La ruta no existe: {input_path}")
        sys.exit(1)
    
    processor = DataProcessor(db_url=args.db_url)
    clean_data = not args.no_clean
    
    try:
        if input_path.is_file():
            # Procesar archivo individual
            result = processor.process_file(input_path, args.table_name, clean_data)
            print(f"Archivo procesado: {result['table_name']} ({result['final_rows']} filas)")
        
        elif input_path.is_dir():
            # Procesar directorio
            results = processor.process_directory(input_path, args.pattern, clean_data)
            summary = processor.get_processing_summary()
            
            print(f"Procesamiento completado:")
            print(f"- Total de archivos: {summary['total_files']}")
            print(f"- Exitosos: {summary['successful']}")
            print(f"- Fallidos: {summary['failed']}")
            
            if args.verbose:
                for file_result in summary['files_processed']:
                    print(f"  ✓ {file_result['file_path']} -> {file_result['table_name']}")
                
                for file_result in summary['files_failed']:
                    print(f"  ✗ {file_result['file_path']}: {file_result['error']}")
        
    except Exception as e:
        logger.error(f"Error durante el procesamiento: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()