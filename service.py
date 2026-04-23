from typing import List, Optional
from interfaces import IFurnitureRepository, IVisionProvider
from models import FurnitureItem

class FurnitureService:
    def __init__(self, repository: IFurnitureRepository):
        # The service layer relies on the abstract repository interface (Dependency Injection)
        self.repository = repository

    def load_catalog(self, file_path: str) -> None:
        """Loads furniture catalog from a CSV file into the repository."""
        self.repository.upsert_from_csv(file_path)

    def search_furniture(self, query: str, limit: int = 5) -> List[FurnitureItem]:
        """Searches for furniture items matching the query."""
        return self.repository.search(query, limit)

    def get_furniture_by_id(self, item_id: str) -> Optional[FurnitureItem]:
        """Retrieves a specific furniture item by its ID."""
        return self.repository.get_by_id(item_id)

class VisionService:
    def __init__(self, provider: IVisionProvider):
        # Service layer relies on abstract vision provider
        self.provider = provider

    async def analyze_room_image(self, image_bytes: bytes) -> str:
        """Analyzes an uploaded room image to describe layout, colors, and spaces."""
        return await self.provider.analyze_image(image_bytes)
