from pydantic import BaseModel
from typing import Optional

class FurnitureItem(BaseModel):
    ID: int
    Name: str
    Category: str
    Description: str
    Color: Optional[str] = None
    Price: int
    Image_URL: str
    Product_URL: Optional[str] = None
