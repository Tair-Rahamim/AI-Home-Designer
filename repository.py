import os
import pandas as pd
from typing import List, Optional
import chromadb
from chromadb.utils import embedding_functions

from interfaces import IFurnitureRepository
from models import FurnitureItem

class ChromaDBRepository(IFurnitureRepository):
    def __init__(self, db_path: str = "./chroma_db", collection_name: str = "furniture"):
        # Initialize the persistent client
        self.client = chromadb.PersistentClient(path=db_path)
        
        # Use the specific sentence-transformers embedding function requested
        self.embedding_func = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        
        # Get or create the collection with the custom embedding function
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=self.embedding_func
        )

    def upsert_from_csv(self, file_path: str) -> None:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"CSV file not found: {file_path}")
            
        try:
            try:
                df = pd.read_csv(file_path, encoding='utf-8')
            except UnicodeDecodeError:
                df = pd.read_csv(file_path, encoding='latin1')
        except Exception as e:
            raise ValueError(f"Failed to parse CSV file: {e}")
            
        # Verify that all required columns are present
        required_cols = ["ID", "Name", "Category", "Description", "Price", "Image_URL"]
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"Missing required column: {col}")
                
        # Drop rows with missing essential data
        df = df.dropna(subset=["ID", "Description"])
        
        # Extract data for ChromaDB
        ids = df["ID"].astype(str).tolist()
        documents = df["Description"].astype(str).tolist()
        
        # Prepare metadata keeping types as simple primitives (int/float/str) 
        metadatas = []
        for _, row in df.iterrows():
            metadata = {
                "Name": str(row["Name"]) if pd.notna(row["Name"]) else "",
                "Category": str(row["Category"]) if pd.notna(row["Category"]) else "",
                "Price": int(row["Price"]) if pd.notna(row["Price"]) else 0,
                "Image_URL": str(row["Image_URL"]) if pd.notna(row["Image_URL"]) else ""
            }
            metadatas.append(metadata)
            
        # Upsert into ChromaDB
        # Uses idempotency automatically based on the IDs
        if ids:
            self.collection.upsert(
                ids=ids,
                documents=documents,
                metadatas=metadatas
            )

    def search(self, query: str, limit: int) -> List[FurnitureItem]:
        results = self.collection.query(
            query_texts=[query],
            n_results=limit
        )
        
        items = []
        # Check if we got any results back
        if not results['ids'] or not results['ids'][0]:
            return items
            
        for i in range(len(results['ids'][0])):
            item_id_str = results['ids'][0][i]
            description = results['documents'][0][i]
            metadata = results['metadatas'][0][i]
            
            item = FurnitureItem(
                ID=int(item_id_str),
                Name=metadata.get("Name", ""),
                Category=metadata.get("Category", ""),
                Description=description,
                Price=metadata.get("Price", 0),
                Image_URL=metadata.get("Image_URL", "")
            )
            items.append(item)
            
        return items

    def get_by_id(self, item_id: str) -> Optional[FurnitureItem]:
        results = self.collection.get(
            ids=[item_id]
        )
        
        if not results['ids']:
            return None
            
        # results['metadatas'] and results['documents'] are flat lists for get()
        metadata = results['metadatas'][0]
        description = results['documents'][0]
        
        return FurnitureItem(
            ID=int(item_id),
            Name=metadata.get("Name", ""),
            Category=metadata.get("Category", ""),
            Description=description,
            Price=metadata.get("Price", 0),
            Image_URL=metadata.get("Image_URL", "")
        )
