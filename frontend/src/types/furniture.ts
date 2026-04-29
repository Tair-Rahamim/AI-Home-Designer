export interface FurnitureItem {
  item_name: string;
  category: string;
  justification: string;
  placement: string;
  image_url: string;
  price?: number; // Optional as it might not be in all responses, but user requested mock data with price
}
