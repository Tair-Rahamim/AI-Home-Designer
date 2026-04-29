import os
import requests
from PIL import Image
import torch
from diffusers import StableDiffusionImg2ImgPipeline
from dotenv import load_dotenv
import numpy as np

load_dotenv()

INPUT_IMAGE_PATH = r"C:\Users\Noy\Desktop\Ai Home Designer\AI-Home-Designer\my_living_room.jpg"
FURNITURE_URL = "https://www.ikea.com/il/he/images/products/stockholm-coffee-table-walnut-veneer__0181245_pe332924_s5.jpg"
OUTPUT_PATH = "final_design.png"
MODEL_ID = "runwayml/stable-diffusion-v1-5"

PROMPT = (
    "A photorealistic interior design photo of a modern living room, "
    "with a STOCKHOLM walnut coffee table placed naturally in the center, "
    "high-end lighting, clean and elegant, 8k resolution, professional photography"
)

NEGATIVE_PROMPT = (
    "ugly, blurry, distorted, low quality, cartoon, drawing, "
    "extra furniture, cluttered, dark, bad anatomy"
)


def load_image_from_url(url: str) -> Image.Image:
    print("Downloading furniture image...")
    res = requests.get(url, timeout=10)
    res.raise_for_status()
    from io import BytesIO
    img = Image.open(BytesIO(res.content)).convert("RGB")
    print("✅ Furniture image loaded.")
    return img


def load_image_from_path(path: str) -> Image.Image:
    if not os.path.exists(path):
        raise FileNotFoundError(f"❌ Error: File {path} not found.")
    img = Image.open(path).convert("RGB")
    print("✅ Room image loaded.")
    return img


def resize_image(img: Image.Image, size=(768, 512)) -> Image.Image:
    """Stable Diffusion works best with multiples of 64"""
    return img.resize(size, Image.LANCZOS)


def blend_images(room: Image.Image, furniture: Image.Image, alpha=0.15) -> Image.Image:
    """
    Subtle blending of the furniture image into the room image as a 'hint' for the model.
    The higher the alpha, the more the furniture influences the result.
    """
    furniture_resized = furniture.resize(room.size, Image.LANCZOS)
    room_array = np.array(room, dtype=np.float32)
    furniture_array = np.array(furniture_resized, dtype=np.float32)
    blended = (1 - alpha) * room_array + alpha * furniture_array
    return Image.fromarray(blended.astype(np.uint8))


def run_pipeline():
    print("\n--- AI Home Designer | Stable Diffusion Pipeline ---\n")

    # 1. Load images
    room_img = load_image_from_path(INPUT_IMAGE_PATH)
    furniture_img = load_image_from_url(FURNITURE_URL)

    # 2. Resize + Blend
    room_img = resize_image(room_img)
    furniture_img = resize_image(furniture_img)
    init_image = blend_images(room_img, furniture_img, alpha=0.15)

    # 3. Detect device (GPU / CPU)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32
    print(f"🖥️  Running on: {device.upper()}")
    if device == "cpu":
        print("⚠️  No GPU detected - processing will take a few minutes. Sit back ☕")

    # 4. Load the model
    print(f"\nLoading model {MODEL_ID}...")
    print("(First time download is ~4GB - it will be cached afterwards)")
    pipe = StableDiffusionImg2ImgPipeline.from_pretrained(
        MODEL_ID,
        torch_dtype=dtype,
        safety_checker=None,       # For speed
        requires_safety_checker=False
    )
    pipe = pipe.to(device)

    # Memory optimization (important for CPU)
    pipe.enable_attention_slicing()
    print("✅ Model loaded successfully.\n")

    # 5. Generate image
    print("Generating image...")
    result = pipe(
        prompt=PROMPT,
        negative_prompt=NEGATIVE_PROMPT,
        image=init_image,
        strength=0.65,        # How much to change the original image (0=none, 1=everything)
        guidance_scale=7.5,   # How closely to follow the prompt
        num_inference_steps=30 if device == "cuda" else 20,  # Fewer steps on CPU
    ).images[0]

    # 6. Save
    result.save(OUTPUT_PATH)
    print(f"\n✅ Success! Image saved as {OUTPUT_PATH}")
    print(f"📁 Full path: {os.path.abspath(OUTPUT_PATH)}")


if __name__ == "__main__":
    run_pipeline()