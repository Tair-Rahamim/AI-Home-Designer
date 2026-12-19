from dotenv import load_dotenv
import os
import json
# Load environment variables from .env file in the same directory as this file
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(dotenv_path=env_path)

from fastapi import FastAPI, Depends, HTTPException, Query, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any, Optional

from models import FurnitureItem
from repository import ChromaDBRepository
from service import FurnitureService, VisionService, ReasoningService
from vision_provider import GeminiVisionProvider

# Initialize the FastAPI app with metadata for Swagger UI documentation
app = FastAPI(
    title="Room Stylist MVP API",
    description="REST API for the Room Stylist MVP to generate automated interior design plans.",
    version="1.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the repository once (Singleton pattern)
db_path = os.path.join(os.path.dirname(__file__), "chroma_db")
_repository = ChromaDBRepository(db_path=db_path, collection_name="ikea_furniture")
# Initialize services
_furniture_service = FurnitureService(_repository)

# Initialize Vision components
_vision_provider = GeminiVisionProvider()
_vision_service = VisionService(_vision_provider)

# Initialize Reasoning service
_reasoning_service = ReasoningService(_furniture_service, _vision_provider)

def get_furniture_service() -> FurnitureService:
    """Dependency provider for FurnitureService."""
    return _furniture_service

def get_vision_service() -> VisionService:
    """Dependency provider for VisionService."""
    return _vision_service

def get_reasoning_service() -> ReasoningService:
    """Dependency provider for ReasoningService."""
    return _reasoning_service

@app.get(
    "/search",
    response_model=List[FurnitureItem],
    summary="Search Furniture Catalog",
    description="Searches the furniture catalog using semantic search (RAG) based on the provided query."
)
def search_furniture(
    query: str = Query(..., description="The search query text (e.g., 'comfortable sofa')"),
    limit: int = Query(5, description="Maximum number of results to return", ge=1),
    service: FurnitureService = Depends(get_furniture_service)
):
    try:
        results = service.search_furniture(query=query, limit=limit)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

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
        raise HTTPException(status_code=500, detail=f"Image analysis failed: {str(e)}")

@app.post(
    "/design",
    summary="Generate Design Plan",
    description="Orchestrates a full design plan including room analysis, furniture RAG search, and AI-driven selection."
)
async def create_design_plan(
    file: UploadFile = File(..., description="The image of the room to style"),
    style: str = Form("Cozy and modern", description="User's design preference"),
    service: ReasoningService = Depends(get_reasoning_service)
):
    try:
        contents = await file.read()
        plan = await service.generate_design_plan(contents, style)
        return {"design_plan": plan}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate design plan: {str(e)}")

@app.post(
    "/visualize",
    summary="Generate Visual Room Render",
    description="Takes the approved furniture plan and composites it onto the room image."
)
async def create_visualization(
    file: UploadFile = File(..., description="The original room image"),
    plan: str = Form(..., description="JSON string of the approved furniture items"),
    service: ReasoningService = Depends(get_reasoning_service)
):
    try:
        contents = await file.read()
        design_plan = json.loads(plan)
        visualized_b64 = await service.generate_visualization(contents, design_plan)
        return {"visualized_image": visualized_b64}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate visualization: {str(e)}")
