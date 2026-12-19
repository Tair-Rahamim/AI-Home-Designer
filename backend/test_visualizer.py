import os
import httpx
import asyncio
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# יצירת קליינט
client = genai.Client(api_key=GOOGLE_API_KEY)

async def test_generation():
    # השם המלא כפי שהוא מופיע ב-API Docs
    model_id = "models/gemini-1.5-flash" 

    room_url = "https://i.ibb.co/98b2d8/room-original.jpg"
    sofa_url = "https://www.ikea.com/il/he/images/products/stockholm-2025-4-seat-sofa-alhamn-beige__1362840_pe955335_s5.jpg?f=xl"
    lamp_url = "https://www.ikea.com/il/he/images/products/blaenkfyr-floor-lamp-nickel-plated__1342648_pe949079_s5.jpg?f=xl"

    print("--- Fetching images... ---")
    async with httpx.AsyncClient() as http_client:
        try:
            room_data = (await http_client.get(room_url)).content
            sofa_data = (await http_client.get(sofa_url)).content
            lamp_data = (await http_client.get(lamp_url)).content
        except Exception as e:
            print(f"Error fetching images: {e}")
            return

    prompt_text = """
    Task: Create a single, realistic photograph of the provided room, but with new specific furniture integrated.
    Instructions: Replace the original sofa with the exact Beige Sofa provided. Place the exact Lamp provided in the back-right corner.
    """

    print(f"--- Sending to {model_id}... ---")
    
    try:
        response = client.models.generate_content(
            model=model_id,
            contents=[
                prompt_text,
                types.Part.from_bytes(data=room_data, mime_type='image/jpeg'),
                types.Part.from_bytes(data=sofa_data, mime_type='image/jpeg'),
                types.Part.from_bytes(data=lamp_data, mime_type='image/jpeg'),
            ]
        )

        # אם המודל מחזיר טקסט (כמו שקורה בדרך כלל ב-1.5 Flash)
        if response.text:
            print("--- Received Text Response ---")
            print(response.text)
            print("\nNote: Gemini 1.5 Flash usually describes the image. To get an actual file, we will need to use Imagen 3.")
        
    except Exception as e:
        print(f"An error occurred during API call: {e}")

if __name__ == "__main__":
    asyncio.run(test_generation())