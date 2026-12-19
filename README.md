# AI Home Designer

Upload a photo of your room, describe the style you want, and get an AI-curated interior design plan built from real IKEA products — then see the furniture rendered into your own room.

🎬 **[Watch the demo video](https://drive.google.com/file/d/1T2bGRee7AYkXtdu3SjTtalEaWc72cyhr/view?usp=sharing)** · 📄 **[Project presentation (PDF)](docs/AI_Home_Designer_Presentation.pdf)**

## Demo

One full run, style: *"warm and modern"*.

**1. The AI recommends IKEA products**, each with a placement and a designer note:

![Design plan: furniture cards with placement and designer notes](docs/design-plan.png)

**2. The user approves the plan** before the image is generated:

![Visualization step: the user approves the plan before rendering](docs/visualization-step.png)

**3. The chosen furniture is rendered into the original room:**

![Before and after of the demo room](docs/demo-before-after.jpg)

### More examples

A different room, redesigned in a separate run:

![Before and after: another room redesigned with IKEA furniture](docs/before-after.jpg)

## How it works

1. **Room analysis** — Google Gemini (vision) analyzes the uploaded photo: current style, color palette, lighting, and the furniture layout on a 3×3 grid.
2. **Recommendations** — Groq (Llama 3.3 70B) turns the analysis and the requested style into 5 furniture needs, preferring to replace items that clash with the target style.
3. **Catalog search (RAG)** — each need is matched against a local IKEA catalog using semantic search in ChromaDB (`all-MiniLM-L6-v2` embeddings).
4. **Selection & placement** — the LLM picks the best candidate for each need, assigns it a unique zone in the room, and writes a short designer note. Duplicate categories are filtered out.
5. **Visualization (on approval)** — after the user approves the plan, Gemini's image model composites the selected furniture into the original photo.

## Tech stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js, React, TypeScript, Tailwind CSS, shadcn/ui, Framer Motion |
| Backend | Python, FastAPI |
| AI | Google Gemini (vision + image generation), Groq (Llama 3.3 70B) |
| Retrieval | ChromaDB, sentence-transformers |
| Data | IKEA catalog scraped with Requests + BeautifulSoup |

## Project structure

```
backend/
  main.py                 # FastAPI app and API endpoints
  service.py              # Furniture, vision and reasoning services (orchestration)
  repository.py           # ChromaDB repository (semantic search)
  vision_provider.py      # Gemini room analysis (with model fallback)
  visualizer_provider.py  # Gemini image rendering of the final design
  interfaces.py, models.py
  catalog.csv             # IKEA furniture catalog
  chroma_db/              # Pre-built vector database
  load_data.py            # Rebuilds chroma_db from catalog.csv
  scraper.py              # Scrapes IKEA category pages into catalog.csv
frontend/
  src/app/page.tsx        # Main page: upload, results, visualization
  src/components/         # UploadSection, FurnitureCard, UI components
```

## Getting started

### Prerequisites

- Python 3.10+
- Node.js 20+
- A [Google AI Studio](https://aistudio.google.com/) API key
- A [Groq](https://console.groq.com/) API key

### 1. Backend

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate    macOS/Linux: source venv/bin/activate

pip install fastapi uvicorn python-multipart python-dotenv pydantic chromadb sentence-transformers pandas google-genai groq pillow httpx requests beautifulsoup4
```

Create `backend/.env`:

```env
GOOGLE_API_KEY=your_google_api_key
GROQ_API_KEY=your_groq_api_key
```

Run the server:

```bash
uvicorn main:app --reload
```

The API runs on `http://localhost:8000`, with interactive docs at `http://localhost:8000/docs`.

The vector database in `backend/chroma_db` is included. To rebuild it from `catalog.csv`, run `python load_data.py`.

### 2. Frontend

```bash
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Run the app:

```bash
npm run dev
```

Open `http://localhost:3000`.

## API

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/search?query=...&limit=5` | Semantic search in the furniture catalog |
| `POST` | `/analyze-room` | Analyze a room photo (`file`) |
| `POST` | `/design` | Generate a design plan from a room photo (`file`) and a style (`style`) |
| `POST` | `/visualize` | Render an approved plan (`plan`, JSON) onto the room photo (`file`) |

## Notes

- API keys are read from `.env` files, which are excluded from Git. Never commit your keys.
- Product data and images belong to IKEA. This is an independent student project and is not affiliated with Inter IKEA Systems B.V.
