from pydantic import BaseModel

class FurnitureItem(BaseModel):
    ID: int
    Name: str
    Category: str
    Description: str
    Price: int
    Image_URL: str
