from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Depends, HTTPException, Query, UploadFile, File
from typing import List

from models import FurnitureItem
from repository import ChromaDBRepository
from service import FurnitureService, VisionService
from vision_provider import GeminiVisionProvider

# Initialize the FastAPI app with metadata for Swagger UI documentation
app = FastAPI(
    title="Room Stylist MVP API",
    description="REST API for the Room Stylist MVP to search for furniture items using semantic search.",
    version="1.0.0"
)

# Initialize the repository once (Singleton pattern)
_repository = ChromaDBRepository(db_path="./chroma_db", collection_name="ikea_furniture")
# Initialize the service with the repository instance
_service = FurnitureService(_repository)

# Initialize Vision components (Singleton pattern)
_vision_provider = GeminiVisionProvider()
_vision_service = VisionService(_vision_provider)

def get_furniture_service() -> FurnitureService:
    """Dependency provider for FurnitureService to be injected into endpoints."""
    return _service

def get_vision_service() -> VisionService:
    """Dependency provider for VisionService to be injected into endpoints."""
    return _vision_service

@app.get(
    "/search",
    response_model=List[FurnitureItem],
    summary="Search Furniture Catalog",
    description="Searches the furniture catalog using semantic search (RAG) based on the provided query. Returns a list of matching FurnitureItem objects."
)
def search_furniture(
    query: str = Query(..., description="The search query text (e.g., 'comfortable sofa')"),
    limit: int = Query(5, description="Maximum number of results to return", ge=1),
    service: FurnitureService = Depends(get_furniture_service)
):
    try:
        # Perform the search using the injected service
        results = service.search_furniture(query=query, limit=limit)
        return results
    except Exception as e:
        # Basic exception handler returning a 500 error if search fails
        raise HTTPException(status_code=500, detail=f"An internal error occurred during the search operation: {str(e)}")

@app.post(
    "/analyze-room",
    summary="Analyze Room Image",
    description="Analyzes an uploaded image of a living room to describe layout, colors, and empty spaces."
)
async def analyze_room(
    file: UploadFile = File(..., description="The image file of the room to analyze"),
    service: VisionService = Depends(get_vision_service)
):
    try:
        contents = await file.read()
        description = await service.analyze_room_image(contents)
        return {"description": description}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred during image analysis: {str(e)}")
