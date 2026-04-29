import asyncio
import os
import base64
from dotenv import load_dotenv
# Import the provider we just built
from visualizer_provider import VisualizerProvider

# Load environment variables from .env file
load_dotenv()

async def run_isolated_test():
    print("--- Starting Isolated Visualizer Test (Gemini 3.1 Flash Image) ---")
    
    # 1. Initialize the Provider
    # Ensure GOOGLE_API_KEY is set in your .env or environment variables
    provider = VisualizerProvider()
    
    # 2. Prepare Mock Data
    # Path to your local room photo
    image_path = r"C:\Users\Noy\Desktop\Ai Home Designer\AI-Home-Designer\my_living_room.jpg" 
    
    if not os.path.exists(image_path):
        print(f"Error: {image_path} not found. Please place the image in the directory.")
        return

    with open(image_path, "rb") as f:
        original_image_bytes = f.read()

    # Mocking the output that usually comes from the Reasoning/RAG stage
    mock_design_plan = [
        {
            "item_name": "STOCKHOLM Coffee table",
            "placement": "Center of the room (Zone 5)",
            "image_url": "https://www.ikea.com/il/he/images/products/stockholm-coffee-table-walnut-veneer__0181245_pe332924_s5.jpg"
        },
        {
            "item_name": "STRÖG Rug",
            "placement": "On the floor under the coffee table",
            "image_url": "https://www.ikea.com/il/he/images/products/stroeg-rug-flatwoven-natural__1062489_pe850843_s5.jpg?f=xl%22},"
        }
    ]

    try:
        print("Sending request to Gemini 3.1 Flash Image...")
        print(f"Plan includes {len(mock_design_plan)} items. This may take 10-20 seconds.")
        
        # 3. Execute the Visualizer logic only
        base64_result = await provider.render_design(original_image_bytes, mock_design_plan)

        if base64_result:
            # 4. Save the result to an HTML file for easy viewing
            output_filename = "visualizer_result.html"
            html_content = f"""
            <html>
                <body>
                    <h1>Visualizer Test Result</h1>
                    <p>Model: Gemini 3.1 Flash Image</p>
                    <img src="data:image/png;base64,{base64_result}" style="max-width: 100%; height: auto;"/>
                </body>
            </html>
            """
            with open(output_filename, "w") as f:
                f.write(html_content)
            
            print(f"--- SUCCESS! ---")
            print(f"Result saved to: {os.path.abspath(output_filename)}")
            print("Open this file in your browser to see the generated design.")
        else:
            print("Visualizer returned None. Check the logs/console for errors.")

    except Exception as e:
        print(f"An unexpected error occurred during the test: {e}")

if __name__ == "__main__":
    asyncio.run(run_isolated_test())