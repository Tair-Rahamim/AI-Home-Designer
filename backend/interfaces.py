from abc import ABC, abstractmethod
from typing import List, Optional
from models import FurnitureItem

class IFurnitureRepository(ABC):
    @abstractmethod
    def upsert_from_csv(self, file_path: str) -> None:
        """Parses a CSV file and upserts the data into the storage."""
        pass

    @abstractmethod
    def search(self, query: str, limit: int) -> List[FurnitureItem]:
        """Searches for items matching the query."""
        pass

    @abstractmethod
    def get_by_id(self, item_id: str) -> Optional[FurnitureItem]:
        """Retrieves a single item by its ID."""
        pass

class IVisionProvider(ABC):
    @abstractmethod
    async def analyze_image(self, image_bytes: bytes) -> str:
        """Analyzes an image and returns a description."""
        pass
