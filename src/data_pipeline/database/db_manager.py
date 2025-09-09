import pandas as pd
from sqlalchemy import create_engine, text, MetaData, Table, inspect
from sqlalchemy.exc import SQLAlchemyError
from typing import Dict, Any, List, Optional
from pathlib import Path
from loguru import logger
from config.settings import DATABASE_CONFIG


class DatabaseManager:
    """Database operations manager supporting multiple database types."""

    def __init__(
        self, db_url: Optional[str] = None, config: Optional[Dict[str, Any]] = None
    ):
        self.config = config or DATABASE_CONFIG
        self.db_url = db_url or self.config["url"]
        self.engine = None
        self._connect()

    def _connect(self):
        """Establish database connection."""
        try:
            self.engine = create_engine(self.db_url, echo=False)
            # Test connection
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.success(f"Connected to database: {self.config['type']}")
        except Exception as e:
            logger.error(f"Failed to connect to database: {str(e)}")
            raise

    def save_dataframe(
        self,
        df: pd.DataFrame,
        table_name: str,
        if_exists: str = "replace",
        index: bool = False,
        method: Optional[str] = None,
        chunksize: Optional[int] = None,
    ) -> bool:
        """Save DataFrame to database table."""
        try:
            logger.info(f"Saving DataFrame to table '{table_name}' ({len(df)} rows)")

            # Set default chunksize for large datasets
            if chunksize is None and len(df) > 10000:
                chunksize = 10000

            df.to_sql(
                name=table_name,
                con=self.engine,
                if_exists=if_exists,
                index=index,
                method=method,
                chunksize=chunksize,
            )

            logger.success(f"Successfully saved {len(df)} rows to '{table_name}'")
            return True

        except Exception as e:
            logger.error(f"Error saving DataFrame to database: {str(e)}")
            raise

    def read_table(
        self,
        table_name: str,
        columns: Optional[List[str]] = None,
        where_clause: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> pd.DataFrame:
        """Read data from database table."""
        try:
            # Build query
            select_columns = "*" if columns is None else ", ".join(columns)
            query = f"SELECT {select_columns} FROM {table_name}"

            if where_clause:
                query += f" WHERE {where_clause}"

            if limit:
                query += f" LIMIT {limit}"

            logger.info(f"Reading from table '{table_name}'")
            df = pd.read_sql(query, self.engine)

            logger.success(f"Successfully read {len(df)} rows from '{table_name}'")
            return df

        except Exception as e:
            logger.error(f"Error reading from database: {str(e)}")
            raise

    def execute_query(self, query: str, params: Optional[Dict] = None) -> pd.DataFrame:
        """Execute custom SQL query."""
        try:
            logger.info("Executing custom query")
            df = pd.read_sql(query, self.engine, params=params)
            logger.success(f"Query executed successfully, returned {len(df)} rows")
            return df

        except Exception as e:
            logger.error(f"Error executing query: {str(e)}")
            raise

    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """Get information about a table."""
        try:
            inspector = inspect(self.engine)

            if not inspector.has_table(table_name):
                raise ValueError(f"Table '{table_name}' does not exist")

            columns = inspector.get_columns(table_name)
            pk_constraint = inspector.get_pk_constraint(table_name)
            foreign_keys = inspector.get_foreign_keys(table_name)
            indexes = inspector.get_indexes(table_name)

            # Get row count
            with self.engine.connect() as conn:
                result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                row_count = result.scalar()

            table_info = {
                "table_name": table_name,
                "columns": [
                    {
                        "name": col["name"],
                        "type": str(col["type"]),
                        "nullable": col["nullable"],
                        "default": col.get("default"),
                    }
                    for col in columns
                ],
                "primary_key": pk_constraint["constrained_columns"],
                "foreign_keys": [
                    {
                        "columns": fk["constrained_columns"],
                        "referred_table": fk["referred_table"],
                        "referred_columns": fk["referred_columns"],
                    }
                    for fk in foreign_keys
                ],
                "indexes": [
                    {
                        "name": idx["name"],
                        "columns": idx["column_names"],
                        "unique": idx["unique"],
                    }
                    for idx in indexes
                ],
                "row_count": row_count,
            }

            return table_info

        except Exception as e:
            logger.error(f"Error getting table info: {str(e)}")
            raise

    def list_tables(self) -> List[str]:
        """Get list of all tables in the database."""
        try:
            inspector = inspect(self.engine)
            tables = inspector.get_table_names()
            logger.info(f"Found {len(tables)} tables in database")
            return tables

        except Exception as e:
            logger.error(f"Error listing tables: {str(e)}")
            raise

    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists."""
        try:
            inspector = inspect(self.engine)
            return inspector.has_table(table_name)
        except Exception as e:
            logger.error(f"Error checking table existence: {str(e)}")
            return False

    def drop_table(self, table_name: str) -> bool:
        """Drop a table from the database."""
        try:
            if not self.table_exists(table_name):
                logger.warning(f"Table '{table_name}' does not exist")
                return False

            with self.engine.connect() as conn:
                conn.execute(text(f"DROP TABLE {table_name}"))
                conn.commit()

            logger.success(f"Successfully dropped table '{table_name}'")
            return True

        except Exception as e:
            logger.error(f"Error dropping table: {str(e)}")
            raise

    def create_backup(
        self, backup_path: str, tables: Optional[List[str]] = None
    ) -> bool:
        """Create a backup of specified tables or entire database."""
        try:
            backup_path = Path(backup_path)
            backup_path.parent.mkdir(parents=True, exist_ok=True)

            if tables is None:
                tables = self.list_tables()

            logger.info(f"Creating backup of {len(tables)} tables")

            with pd.ExcelWriter(backup_path, engine="openpyxl") as writer:
                for table in tables:
                    df = self.read_table(table)
                    # Truncate sheet name to Excel limit
                    sheet_name = table[:31] if len(table) > 31 else table
                    df.to_excel(writer, sheet_name=sheet_name, index=False)

            logger.success(f"Backup created successfully at {backup_path}")
            return True

        except Exception as e:
            logger.error(f"Error creating backup: {str(e)}")
            raise

    def close(self):
        """Close database connection."""
        if self.engine:
            self.engine.dispose()
            logger.info("Database connection closed")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

