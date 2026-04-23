import os
import io
import asyncio
from PIL import Image
import google.generativeai as genai
from interfaces import IVisionProvider

class GeminiVisionProvider(IVisionProvider):
    def __init__(self):
        self.api_key = os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            print(
                "WARNING: GOOGLE_API_KEY environment variable not found. "
                "To use the Vision service, please set it as the GOOGLE_API_KEY environment variable."
            )
        else:
            genai.configure(api_key=self.api_key)
            
            # Temporary snippet to list available models for debugging
            try:
                print("--- Discovering available Google models ---")
                for m in genai.list_models():
                    if 'generateContent' in m.supported_generation_methods:
                        print(f"Available model: {m.name}")
                print("--- Discovery complete ---")
            except Exception as e:
                print(f"Warning: Could not list models: {e}")
            
        # List of Flash models to try in order (Fallback mechanism)
        self.model_names = [
            'gemini-2.5-flash',
            'gemini-2.0-flash',
            'gemini-flash-latest'
        ]
        
        self.prompt = (
            "You are an expert interior designer and spatial analyst. Analyze the provided image and provide a structured response with the following sections:\n\n"
            "Style & Atmosphere: Describe the current style and color palette.\n\n"
            "Spatial Layout (Technical): Imagine a 3x3 grid over the image. Identify the coordinates of the main furniture (e.g., 'Sofa: Bottom-Center to Middle-Left'). "
            "Identify exactly where the 'empty' or 'cluttered' zones are using grid terms.\n\n"
            "Lighting Analysis: Identify light sources and shadows.\n\n"
            "Furniture Recommendations: For each recommended item, provide:\n"
            "1. Item Name/Type\n"
            "2. Reason for Choice (based on the room's current flaws)\n"
            "3. Exact Placement: Be very specific (e.g., 'On the floor, in the Bottom-Right area, 20cm away from the sofa edge').\n"
            "4. Search Keywords: 3-4 keywords to find this item in a catalog (e.g., 'minimalist cream rug')."
        )

    async def analyze_image(self, image_bytes: bytes) -> str:
        if not self.api_key:
            return "Error: GOOGLE_API_KEY is missing. Please set your Google API token to enable vision analysis."
            
        def _analyze():
            last_error = None
            # Try each model in the list until one succeeds or we run out of models
            for model_name in self.model_names:
                try:
                    print(f"Attempting analysis with model: {model_name}")
                    model = genai.GenerativeModel(model_name)
                    
                    # Convert the raw image bytes to a PIL Image
                    image = Image.open(io.BytesIO(image_bytes))
                    
                    # Send the text prompt and the PIL image directly to the Gemini model
                    response = model.generate_content([self.prompt, image])
                    
                    if not response.text:
                        continue # Try next model if response is empty
                        
                    return response.text
                except Exception as e:
                    last_error = str(e)
                    # If it's a quota error (429), try the next model
                    if "429" in last_error or "quota" in last_error.lower():
                        print(f"Quota exceeded for {model_name}. Trying fallback...")
                        continue
                    else:
                        # For other types of errors, stop and report it
                        break
            
            return f"Google Gemini Error: All fallback models failed. Last error: {last_error}"
            
        # Execute the blocking request in a separate thread
        return await asyncio.to_thread(_analyze)


