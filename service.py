import os
import json
import asyncio
import google.generativeai as genai
from groq import Groq
from typing import List, Optional, Dict, Any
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

class ReasoningService:
    def __init__(self, furniture_service: FurnitureService, vision_provider: IVisionProvider):
        self.furniture_service = furniture_service
        self.vision_provider = vision_provider
        # Initialize Groq client for text-based reasoning
        self.groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        self.text_model = "llama-3.3-70b-versatile"

    async def _groq_json_completion(self, prompt: str) -> str:
        """Helper to get JSON completion from Groq."""
        completion = self.groq_client.chat.completions.create(
            model=self.text_model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        return completion.choices[0].message.content

    async def generate_design_plan(self, image_bytes: bytes, user_query: str) -> List[Dict[str, Any]]:
        """Orchestrates the full room styling workflow using Gemini for Vision and Groq for Reasoning."""
        
        # Step A: Get expert room analysis from the Vision Provider (Gemini with Fallback)
        room_analysis = await self.vision_provider.analyze_image(image_bytes)
        
        # Step B: Extract 5 furniture recommendations (prioritizing replacements)
        extraction_prompt = (
            f"Room Analysis: {room_analysis}\n"
            f"User Desired Style: {user_query}\n"
            "Identify exactly 5 furniture recommendations to transform this room. "
            "PRIORITY RULE: If any existing furniture mentioned in the analysis conflicts with the 'User Desired Style', "
            "you MUST suggest replacing it. Suggest additions only for truly empty areas. "
            "Return a JSON object with a 'recommendations' key. Each recommendation should be a search query "
            "that includes the target style (e.g., 'Minimalist modern sofa to replace old one', 'Cozy jute rug').\n"
            "Example: {\"recommendations\": [\"Search Query 1\", \"Search Query 2\", \"Search Query 3\", \"Search Query 4\", \"Search Query 5\"]}"
        )
        
        try:
            extraction_res = await self._groq_json_completion(extraction_prompt)
            queries = json.loads(extraction_res).get("recommendations", ["Rug", "Table", "Lamp", "Chair", "Sofa"])
        except Exception as e:
            print(f"DEBUG Error during extraction: {e}")
            queries = ["Rug", "Table", "Lamp", "Chair", "Sofa"]

        # Step C & D: Search RAG for each and pick the Best Match using Groq
        design_plan = []
        placed_zones = [] # Keep track of zones to avoid overlaps
        
        for query in queries:
            # Search the IKEA catalog for candidates using the style-focused query
            candidates = self.furniture_service.search_furniture(query, limit=3)
            
            if not candidates:
                continue

            candidates_text = "\n".join([
                f"- ID: {c.ID}, Name: {c.Name}, Category: {c.Category}, Description: {c.Description}"
                for c in candidates
            ])

            selection_prompt = (
                "### SYSTEM INSTRUCTION\n"
                "YOU ARE A PROFESSIONAL INTERIOR DESIGNER. YOUR GOAL IS A COMPLETE STYLE TRANSFORMATION.\n\n"
                f"### CONTEXT\n"
                f"Room Analysis: {room_analysis}\n"
                f"User Design Goal: {user_query}\n"
                f"Target Recommendation Query: {query}\n"
                f"Catalog Candidates:\n{candidates_text}\n"
                f"Zones already occupied in this plan: {', '.join(placed_zones)}\n\n"
                "### TASK\n"
                "Pick the SINGLE best item. If this is a replacement, be explicit.\n\n"
                "### CONSTRAINTS\n"
                "1. PLACEMENT: Use 3x3 grid zones. For replacements, start with 'REPLACE the existing [item] in [Zone]'.\n"
                "2. JUSTIFICATION: Explain why this specific item resolves a style conflict or spatial flaw mentioned in the analysis.\n"
                "3. UNIQUENESS: Do not place multiple items in the same grid zone.\n"
                "4. ITEM NAME: Use the exact Name from the catalog candidates.\n\n"
                "### OUTPUT FORMAT\n"
                "Return ONLY a JSON object with: item_id (int), justification (str), and placement (str)."
            )

            try:
                # Logging the final prompt for debugging
                print(f"\n--- Sending Selection Prompt for {query} ---\n{selection_prompt}\n")
                
                selection_res = await self._groq_json_completion(selection_prompt)
                
                # Logging the raw response for debugging
                print(f"--- Raw Response from Groq ---\n{selection_res}\n")
                
                selection_data = json.loads(selection_res)
                
                # Find the actual FurnitureItem object
                item_id = selection_data.get('item_id')
                best_item = next((item for item in candidates if str(item.ID) == str(item_id)), candidates[0])
                
                # Extract specific data from Groq
                justification = selection_data.get('justification', f"Fits the {user_query} style.")
                placement_text = selection_data.get('placement', "Place in an empty zone.")
                
                print(f"DEBUG: Groq selected: {best_item.Name} for zone: {placement_text}")
                
                placed_zones.append(placement_text)
                
                design_plan.append({
                    "item_name": best_item.Name,
                    "category": best_item.Category,
                    "justification": justification,
                    "placement": placement_text,
                    "image_url": best_item.Image_URL
                })
            except Exception as e:
                print(f"DEBUG Error during selection for {query}: {str(e)}")
                # Fallback labels for easier debugging
                design_plan.append({
                    "item_name": candidates[0].Name,
                    "category": candidates[0].Category,
                    "justification": "DEBUG: Groq Failed Selection",
                    "placement": "DEBUG: Groq Failed Placement",
                    "image_url": candidates[0].Image_URL
                })

        return design_plan

        return design_plan
