export interface FurnitureItem {
  item_name: string;
  category: string;
  justification: string;
  placement: string;
  friendly_placement: string;
  image_url: string;
  product_url?: string;
  price?: number; // Optional as it might not be in all responses, but user requested mock data with price
}
