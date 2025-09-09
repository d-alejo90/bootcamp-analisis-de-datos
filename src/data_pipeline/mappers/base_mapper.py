from abc import ABC, abstractmethod
from pathlib import Path
import pandas as pd
from typing import Dict, Any, Optional
from loguru import logger


class BaseMapper(ABC):
    """Base class for all file mappers."""

    def __init__(self, file_path: Path, config: Optional[Dict[str, Any]] = None):
        self.file_path = Path(file_path)
        self.config = config or {}
        self._validate_file()

    def _validate_file(self) -> None:
        """Validate that the file exists and is readable."""
        if not self.file_path.exists():
            raise FileNotFoundError(f"File not found: {self.file_path}")

        if not self.file_path.is_file():
            raise ValueError(f"Path is not a file: {self.file_path}")

    @abstractmethod
    def read(self) -> pd.DataFrame:
        """Read the file and return a pandas DataFrame."""
        pass

    @abstractmethod
    def get_metadata(self) -> Dict[str, Any]:
        """Get metadata about the file."""
        pass

    def get_file_info(self) -> Dict[str, Any]:
        """Get basic file information."""
        stat = self.file_path.stat()
        return {
            "filename": self.file_path.name,
            "file_path": str(self.file_path),
            "size_bytes": stat.st_size,
            "size_mb": round(stat.st_size / (1024 * 1024), 2),
            "modified_time": stat.st_mtime,
            "extension": self.file_path.suffix.lower(),
        }

