import os
import json
import asyncio
from google import genai
from google.genai import types
from groq import Groq
from typing import List, Optional, Dict, Any, Union
from interfaces import IFurnitureRepository, IVisionProvider
from models import FurnitureItem
from visualizer_provider import VisualizerProvider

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
        self.visualizer = VisualizerProvider()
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

    async def generate_design_plan(self, image_bytes: bytes, user_query: str) -> Dict[str, Any]:
        """Orchestrates the full room styling workflow using Gemini for Vision and Groq for Reasoning, and Visualizer."""
        
        # Step A: Get expert room analysis from the Vision Provider (Gemini with Fallback)
        room_analysis = await self.vision_provider.analyze_image(image_bytes)
        
        # Step B: Extract 5 furniture recommendations (prioritizing replacements)
        extraction_prompt = (
            f"Room Analysis: {room_analysis}\n"
            f"User Desired Style: {user_query}\n"
            "Identify exactly 5 furniture recommendations to transform this room. "
            "PRIORITY RULE: If any existing furniture mentioned in the analysis conflicts with the 'User Desired Style', "
            "you MUST suggest replacing it. Suggest additions only for truly empty areas. "
            "ACCESSORY RULE: Ensure that at least 1 or 2 of your recommendations are small decorative accessories (e.g., rugs, plants, cushions, lighting) to complete the room's atmosphere. "
            "DE-DUPLICATION RULE: All 5 recommendations MUST be for completely different types of furniture (e.g., do not suggest two rugs or two tables). "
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
        used_categories = set() # Keep track of categories to strictly prevent duplicates
        
        for query in queries:
            # Search the IKEA catalog for candidates using the style-focused query
            raw_candidates = self.furniture_service.search_furniture(query, limit=5)
            
            if not raw_candidates:
                print(f"DEBUG: No results found in database for query: '{query}'")
                continue

            # Programmatic guardrail: Filter out candidates that belong to a category we've already used
            candidates = [c for c in raw_candidates if c.Category not in used_categories][:3]
            
            if not candidates:
                found_categories = [c.Category for c in raw_candidates]
                print(f"DEBUG: Skipping query '{query}'. Found items in categories {found_categories}, but these are already used: {used_categories}")
                continue

            candidates_text = "\n".join([
                f"- ID: {c.ID}, Name: {c.Name}, Category: {c.Category}, Description: {c.Description}"
                for c in candidates
            ])

            if design_plan:
                previously_selected_text = "\n".join([
                    f"- {item['item_name']} ({item['category']}), Color: {item.get('color', 'Unknown')}. Justification: {item['justification']}"
                    for item in design_plan
                ])
            else:
                previously_selected_text = "None yet. You are selecting the first item."

            selection_prompt = (
                "### SYSTEM INSTRUCTION\n"
                "YOU ARE A PROFESSIONAL INTERIOR DESIGNER. YOUR GOAL IS A BALANCED AND FUNCTIONAL LAYOUT.\n\n"
                "### ZONE MAP (3x3 Grid)\n"
                "- 1, 2, 3: Back wall (Left, Center, Right)\n"
                "- 4, 5, 6: Middle of the room (Left, Center/Main, Right)\n"
                "- 7, 8, 9: Front/Entrance area (Left, Center, Right)\n\n"
                f"### CONTEXT\n"
                f"Room Analysis: {room_analysis}\n"
                f"User Design Goal: {user_query}\n"
                f"Target Recommendation Query: {query}\n"
                f"Catalog Candidates:\n{candidates_text}\n"
                f"STRICTLY FORBIDDEN ZONES (Already occupied): {', '.join(placed_zones) if placed_zones else 'None'}\n"
                f"ALREADY SELECTED ITEMS (Ensure style and color coordination with these):\n{previously_selected_text}\n\n"
                "### TASK\n"
                "Pick the SINGLE best item and assign it a UNIQUE zone. \n"
                "### CONSTRAINTS\n"
                "1. PLACEMENT (Technical): Describe the position naturally but include the Zone (e.g., 'In Zone 5, centered under the coffee table'). This is for AI visualization.\n"
                "2. FRIENDLY PLACEMENT (User-facing): Provide a VERY short and simple description of the location for a human user. Use relative positions like 'To the right of the sofa', 'To the left of the table', 'In the corner', etc., when applicable. DO NOT use 'Zone' numbers. Must be in English.\n"
                "3. JUSTIFICATION: Explain why this specific item resolves a style conflict or spatial flaw.\n"
                "4. UNIQUENESS: Do not place multiple items in the same grid zone unless it is a replacement or a logical pairing (like a rug under a table).\n\n"
                "### OUTPUT FORMAT\n"
                "Return ONLY a JSON object with: item_id (int), justification (str), placement (str), and friendly_placement (str)."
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
                friendly_placement = selection_data.get('friendly_placement', "In the room.")
                
                print(f"DEBUG: Groq selected: {best_item.Name} for zone: {placement_text}")
                
                placed_zones.append(placement_text)
                used_categories.add(best_item.Category)
                
                design_plan.append({
                    "item_name": best_item.Name,
                    "category": best_item.Category,
                    "color": best_item.Color,
                    "justification": justification,
                    "placement": placement_text,
                    "friendly_placement": friendly_placement,
                    "image_url": best_item.Image_URL,
                    "product_url": best_item.Product_URL
                })
            except Exception as e:
                print(f"DEBUG Error during selection for {query}: {str(e)}")
                # Fallback labels for easier debugging
                used_categories.add(candidates[0].Category)
                design_plan.append({
                    "item_name": candidates[0].Name,
                    "category": candidates[0].Category,
                    "color": candidates[0].Color,
                    "justification": "DEBUG: Groq Failed Selection",
                    "placement": "DEBUG: Groq Failed Placement",
                    "friendly_placement": "DEBUG: Groq Failed Friendly Placement",
                    "image_url": candidates[0].Image_URL,
                    "product_url": candidates[0].Product_URL
                })

        # Return only the plan
        return {
            "items": design_plan
        }

    async def generate_visualization(self, image_bytes: bytes, design_plan: List[Dict[str, Any]]) -> str:
        """Takes the finalized design plan and original image to generate the visual render."""
        print("--- Initiating Multimodal Visualization ---")
        visualized_b64 = await self.visualizer.render_design(image_bytes, design_plan)
        return visualized_b64

