# Proyecto de Análisis de Datos - Trabajo Final

Un proyecto profesional y escalable de análisis de datos en Python diseñado para procesar, limpiar, transformar y almacenar datos desde múltiples formatos de archivo (CSV, Excel, PDF) hacia bases de datos SQL.

## 🏗️ Estructura del Proyecto

```
trabajo-final/
├── src/data_pipeline/           # Módulos core de procesamiento
│   ├── mappers/                 # Lectores para diferentes formatos
│   │   ├── csv_mapper.py        # Procesamiento de archivos CSV
│   │   ├── excel_mapper.py      # Procesamiento de archivos Excel  
│   │   ├── pdf_mapper.py        # Extracción de tablas de PDF
│   │   └── base_mapper.py       # Clase base para mappers
│   ├── transformers/            # Limpieza y transformación
│   │   └── data_cleaner.py      # Utilidades de limpieza de datos
│   └── database/                # Operaciones de base de datos
│       └── db_manager.py        # Gestor de BD con SQLAlchemy
├── notebooks/                   # Jupyter notebooks para análisis
│   ├── exploratory/            # Análisis exploratorio de datos
│   └── reports/                # Reportes finales y visualizaciones
├── data/                       # Almacenamiento de datos
│   ├── raw/                    # Archivos originales sin procesar
│   ├── processed/              # Datos limpios y procesados
│   └── external/               # Fuentes de datos externas
├── config/                     # Archivos de configuración
│   └── settings.py             # Configuración del proyecto y BD
├── scripts/                    # Scripts utilitarios
│   └── data_processor.py       # Herramienta CLI para procesamiento batch
├── requirements.txt            # Dependencias del proyecto
├── .env.template              # Plantilla de variables de entorno
└── CLAUDE.md                  # Documentación para Claude Code
```

## 🚀 Características Principales

### Mappers Especializados
- **CSVMapper**: Lectura de archivos CSV con configuración personalizable (encoding, delimitadores, tipos de datos)
- **ExcelMapper**: Procesamiento de Excel (.xlsx/.xls) con soporte multi-hoja
- **PDFMapper**: Extracción de tablas de PDFs usando pdfplumber/tabula

### Sistema de Limpieza Avanzado
- **DataCleaner**: Limpieza automatizada con estrategias configurables
- Manejo inteligente de valores faltantes (media, mediana, moda, constante)
- Detección automática de tipos de datos
- Estandarización y normalización de texto
- Eliminación de duplicados

### Gestión de Base de Datos
- **DatabaseManager**: Conexión a PostgreSQL, MySQL, SQLite
- Operaciones CRUD optimizadas con SQLAlchemy
- Respaldo y recuperación de datos
- Inspección de metadatos de tablas
- Procesamiento por chunks para datasets grandes

### Características Adicionales
1. **Arquitectura Modular**: Separación clara de responsabilidades
2. **Configuración Flexible**: Archivos .env y configuraciones por mapper
3. **Logging Avanzado**: Seguimiento detallado con loguru
4. **Escalabilidad**: Procesamiento por chunks para archivos grandes
5. **CLI Integrado**: Script para procesamiento batch
6. **Notebooks de Ejemplo**: Plantillas para análisis y visualización

## 🔧 Instalación y Configuración

### 1. Crear entorno virtual
```bash
# Crear entorno virtual
python -m venv venv

# Activar entorno virtual
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\\Scripts\\activate
```

### 2. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 3. Configurar base de datos
```bash
# Copiar plantilla de configuración
cp .env.template .env

# Editar .env con tus credenciales de base de datos
# Ejemplo para PostgreSQL:
DB_TYPE=postgresql
DB_HOST=localhost
DB_PORT=5432
DB_NAME=data_analysis
DB_USER=tu_usuario
DB_PASSWORD=tu_contraseña
DB_URL=postgresql://tu_usuario:tu_contraseña@localhost:5432/data_analysis

# Para desarrollo local con SQLite:
DB_TYPE=sqlite
DB_URL=sqlite:///data/database.db
```

## 📊 Uso del Sistema

### Flujo de Trabajo Básico

1. **Ingesta**: Coloca archivos (CSV/Excel/PDF) en `data/raw/`
2. **Procesamiento**: Los mappers leen y extraen los datos
3. **Limpieza**: DataCleaner aplica reglas de limpieza automática
4. **Almacenamiento**: Se guarda en base de datos SQL
5. **Análisis**: Jupyter notebooks para visualización y análisis
6. **Reportes**: Exportación de resultados a `data/processed/`

### Procesamiento de Archivos Individuales

```bash
# Procesar un archivo CSV
python scripts/data_processor.py data/raw/ventas.csv --table-name ventas_2024

# Procesar archivo Excel con limpieza automática
python scripts/data_processor.py data/raw/inventario.xlsx --table-name inventario

# Procesar sin limpieza automática
python scripts/data_processor.py data/raw/datos.csv --no-clean --table-name datos_raw
```

### Procesamiento Batch de Directorios

```bash
# Procesar todos los archivos CSV en un directorio
python scripts/data_processor.py data/raw/ --pattern "*.csv"

# Procesar todos los archivos Excel
python scripts/data_processor.py data/raw/ --pattern "*.xlsx"

# Procesar con información detallada
python scripts/data_processor.py data/raw/ --verbose
```

### Uso Programático

```python
# Ejemplo básico de procesamiento
from pathlib import Path
from src.data_pipeline.mappers import CSVMapper, ExcelMapper
from src.data_pipeline.transformers import DataCleaner
from src.data_pipeline.database.db_manager import DatabaseManager

# Leer archivo CSV
csv_mapper = CSVMapper('data/raw/ventas.csv')
df = csv_mapper.read()

# Limpiar datos
cleaner = DataCleaner()
df_clean = cleaner.clean_dataframe(df)

# Guardar en base de datos
with DatabaseManager() as db:
    db.save_dataframe(df_clean, 'ventas_procesadas')
```

## 📈 Análisis con Jupyter Notebooks

### Iniciar Jupyter Lab
```bash
jupyter lab notebooks/
```

### Notebooks Incluidos
- `01_data_ingestion_example.ipynb`: Ejemplo completo de ingesta y procesamiento
- Plantillas para análisis exploratorio en `notebooks/exploratory/`
- Plantillas para reportes en `notebooks/reports/`

### Ejemplo de Análisis

```python
# En un notebook Jupyter
import sys
sys.path.append('../src')

from data_pipeline.database.db_manager import DatabaseManager
import matplotlib.pyplot as plt
import seaborn as sns

# Leer datos desde la base de datos
with DatabaseManager() as db:
    df = db.read_table('ventas_procesadas')

# Crear visualizaciones
plt.figure(figsize=(12, 6))
df['monto'].hist(bins=30)
plt.title('Distribución de Montos de Venta')
plt.show()
```

## ⚙️ Configuraciones Avanzadas

### Configuración de Mappers

```python
# Configuración personalizada para CSV
csv_config = {
    'encoding': 'latin-1',
    'separator': ';',
    'decimal': ',',
    'parse_dates': ['fecha_venta'],
    'na_values': ['N/A', 'NULL', '']
}

# Configuración para Excel
excel_config = {
    'sheet_name': 'Hoja2',
    'header': 1,  # Segunda fila como encabezados
    'skiprows': [0]  # Saltar primera fila
}

# Configuración para PDF
pdf_config = {
    'method': 'tabula',  # o 'pdfplumber'
    'pages': [1, 2, 3],  # Páginas específicas
    'area': [0, 0, 500, 500]  # Área específica
}
```

### Configuración de Limpieza

```python
cleaning_config = {
    'missing_values': {
        'edad': {'strategy': 'median'},
        'nombre': {'strategy': 'drop'},
        'salario': {'strategy': 'mean'},
        'categoria': {'strategy': 'mode'}
    }
}

cleaner = DataCleaner(config=cleaning_config)
```

## 🗃️ Gestión de Base de Datos

### Operaciones Básicas

```python
from src.data_pipeline.database.db_manager import DatabaseManager

with DatabaseManager() as db:
    # Listar todas las tablas
    tables = db.list_tables()
    
    # Obtener información de una tabla
    info = db.get_table_info('mi_tabla')
    
    # Leer con filtros
    df = db.read_table('ventas', 
                       columns=['fecha', 'monto'],
                       where_clause="monto > 1000",
                       limit=100)
    
    # Ejecutar consulta personalizada
    df = db.execute_query("""
        SELECT categoria, AVG(monto) as promedio
        FROM ventas 
        GROUP BY categoria
    """)
    
    # Crear respaldo
    db.create_backup('backups/backup_2024.xlsx', ['ventas', 'clientes'])
```

## 🧪 Testing y Calidad de Código

### Ejecutar Tests
```bash
pytest tests/ -v
```

### Formateo y Linting
```bash
# Formatear código
black src/ scripts/

# Linting
flake8 src/ scripts/

# Type checking
mypy src/
```

## 📝 Logging

El proyecto utiliza `loguru` para logging estructurado:
- Operaciones de archivos con seguimiento de progreso
- Operaciones de BD con conteo de filas
- Manejo de errores con stack traces
- Niveles de log configurables via environment

```python
from loguru import logger

# Los logs se configuran automáticamente
# Nivel de log configurable en .env
LOG_LEVEL=INFO
LOG_FILE=logs/app.log
```

## 🔍 Soporte para Diferentes Formatos

### CSV
- Detección automática de encoding
- Soporte para delimitadores personalizados
- Configuración de parseo de fechas
- Procesamiento por chunks para archivos grandes

### Excel
- Lectura de múltiples hojas
- Enumeración de nombres de hojas
- Configuración de filas de encabezado
- Selección de engine (openpyxl/xlrd)

### PDF
- Extracción de tablas con pdfplumber/tabula
- Soporte multi-página
- Extracción de áreas específicas
- Fallback a extracción de texto

## 🤝 Contribución

1. Fork el repositorio
2. Crear rama para feature (`git checkout -b feature/nueva-funcionalidad`)
3. Commit cambios (`git commit -am 'Agregar nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Crear Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT - ver archivo `LICENSE` para detalles.

## 📞 Soporte

Para preguntas o problemas:
- Crear un issue en GitHub
- Revisar la documentación en `CLAUDE.md`
- Consultar los notebooks de ejemplo en `notebooks/`