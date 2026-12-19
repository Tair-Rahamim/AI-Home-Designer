import os
import io
import base64
import asyncio
import httpx
from PIL import Image
from google import genai
from google.genai import types
from typing import List, Dict, Any

class VisualizerProvider:
    def __init__(self):
        self.api_key = os.getenv("GOOGLE_API_KEY")
        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)
        else:
            self.client = None
            
        # Using Gemini 3.1 Flash Image Preview for multimodal image-to-image synthesis
        self.model_name = "gemini-3.1-flash-image-preview"
        
        # When True, calculates token cost without sending the actual generation request
        self.debug_mode = False

    def _resize_image(self, img: Image.Image, max_size: int = 1024) -> Image.Image:
        """Resize image while maintaining aspect ratio, if it exceeds max_size."""
        width, height = img.size
        if width <= max_size and height <= max_size:
            return img
            
        if width > height:
            new_width = max_size
            new_height = int(height * (max_size / width))
        else:
            new_height = max_size
            new_width = int(width * (max_size / height))
            
        print(f"Resizing image from {width}x{height} to {new_width}x{new_height}")
        return img.resize((new_width, new_height), Image.LANCZOS)

    async def _fetch_image(self, url: str) -> bytes:
        """Asynchronously fetch an image from a URL."""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, timeout=10.0)
                response.raise_for_status()
                return response.content
            except Exception as e:
                # Resilience: Log the error and return None so the item is skipped
                print(f"Visualizer Error fetching {url}: {e}")
                return None

    def _generate_sync(self, contents: list) -> str:
        """Helper to call generate_content synchronously."""
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=contents
        )
        
        # Extract the image from the response parts
        for part in response.candidates[0].content.parts:
            if part.inline_data and part.inline_data.data:
                return base64.b64encode(part.inline_data.data).decode('utf-8')
            elif hasattr(part, 'image') and part.image and hasattr(part.image, 'image_bytes'):
                return base64.b64encode(part.image.image_bytes).decode('utf-8')
                
        raise ValueError("Model responded, but no image part was found in the response.")

    async def render_design(self, original_image_bytes: bytes, design_plan: List[Dict[str, Any]]) -> str:
        """
        Takes the original room image and the design plan, and orchestrates them into a multimodal payload
        for Gemini 3.1 Flash Image. Returns a Base64 encoded string of the visualized image.
        """
        if not self.client:
            print("Visualizer Error: GOOGLE_API_KEY is not set.")
            return None

        # 1. Fetch all furniture images concurrently
        fetch_tasks = []
        valid_items = []
        for item in design_plan:
            img_url = item.get('image_url')
            if img_url:
                fetch_tasks.append(self._fetch_image(img_url))
                valid_items.append(item)
        
        fetched_images = await asyncio.gather(*fetch_tasks)

        # 2. Prepare the multimodal contents
        contents = []
        instructions = (
            "You are an expert visual interior design engine. Your task is to take the original empty room photo "
            "and composite the provided reference furniture images into it.\n"
            "CRITICAL INSTRUCTIONS:\n"
            "1. Maintain the structural layout, walls, flooring, and windows of the 'Original Room Photo'.\n"
            "2. Seamlessly place each piece of furniture from the references into the exact 'Placement Zone' described.\n"
            "3. Match the lighting, shadows, and perspective of the original room so the result looks completely photorealistic.\n"
            "4. OUTPUT ONLY THE FINAL GENERATED IMAGE. Do not include any introductory or explanatory text."
        )
        contents.append(types.Part.from_text(text=instructions))
        
        # Add original room image as structural anchor
        try:
            orig_img = Image.open(io.BytesIO(original_image_bytes)).convert("RGB")
            orig_img = self._resize_image(orig_img)
            
            img_byte_arr = io.BytesIO()
            orig_img.save(img_byte_arr, format='JPEG')
            
            contents.append(types.Part.from_text(text="Original Room Photo:"))
            contents.append(types.Part.from_bytes(data=img_byte_arr.getvalue(), mime_type="image/jpeg"))
        except Exception as e:
            print(f"Visualizer Error parsing original image: {e}")
            return None
        
        # Add furniture images as visual references
        for item, img_bytes in zip(valid_items, fetched_images):
            if img_bytes:
                try:
                    furn_img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
                    furn_img = self._resize_image(furn_img)
                    
                    img_byte_arr = io.BytesIO()
                    furn_img.save(img_byte_arr, format='JPEG')
                    
                    placement_text = f"\nReference Furniture: {item['item_name']}\nPlacement Zone: {item['placement']}"
                    contents.append(types.Part.from_text(text=placement_text))
                    contents.append(types.Part.from_bytes(data=img_byte_arr.getvalue(), mime_type="image/jpeg"))
                except Exception as e:
                    print(f"Visualizer Error parsing furniture image for {item['item_name']}: {e}")

        # Check debug mode before sending
        if self.debug_mode:
            try:
                # Calculate token usage without incurring generation costs
                token_response = self.client.models.count_tokens(
                    model=self.model_name,
                    contents=contents
                )
                tokens = token_response.total_tokens
                # Flash is roughly $0.075 per 1M input tokens
                cost_estimate = (tokens / 1_000_000) * 0.075
                
                print("\n" + "="*50)
                print("🚨 DEBUG MODE ENABLED: REQUEST BLOCKED TO SAVE COSTS 🚨")
                print(f"Items included in request: {len(valid_items)} furniture pieces + original room")
                print(f"Total Input Tokens: {tokens}")
                print(f"Estimated Input Cost: ${cost_estimate:.6f}")
                print("="*50 + "\n")
                
                return None
            except Exception as e:
                print(f"Error calculating tokens in debug mode: {e}")
                return None

        # 3. Call Gemini API with Retry Logic
        attempts = 3
        for i in range(attempts):
            try:
                print(f"--- Sending Multimodal Visualizer Request to Gemini (Attempt {i+1}/{attempts}) ---")
                b64_image = await asyncio.to_thread(self._generate_sync, contents)
                print("--- Visualizer Image Generation Successful ---")
                return b64_image
            except Exception as e:
                error_str = str(e).lower()
                if "429" in error_str and i < attempts - 1:
                    print("Quota Limit (429) hit. Retrying in 5 seconds...")
                    await asyncio.sleep(5)
                else:
                    print(f"Visualizer AI Error: {e}")
                    return None

        return None