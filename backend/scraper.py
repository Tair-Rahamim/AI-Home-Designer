import requests
from bs4 import BeautifulSoup
import csv
import os
import re

def scrape_ikea_category(url, category_name):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
    }
    
    print(f"Fetching URL: {url}...")
    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        print(f"Failed to fetch page: {response.status_code}")
        return
    
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # IKEA's product cards are usually inside div with class 'plp-fragment-wrapper'
    product_cards = soup.select('.plp-fragment-wrapper')
    print(f"Found {len(product_cards)} potential products.")
    
    if not product_cards:
        # Fallback for different layouts
        product_cards = soup.select('.pip-product-compact')
        print(f"Fallback search found {len(product_cards)} products.")

    results = []
    
    # Get last ID to continue numbering
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(script_dir, "catalog.csv")
    last_id = 0
    if os.path.exists(csv_path):
        with open(csv_path, 'r', encoding='utf-8-sig') as f:
            lines = f.readlines()
            if len(lines) > 1:
                last_line = lines[-1]
                try:
                    last_id = int(last_line.split(',')[0].replace('"', ''))
                except:
                    pass

    for card in product_cards:
        try:
            # Extract Name
            name_el = card.select_one('.plp-price-module__product-name, .pip-product-compact__name')
            name = name_el.get_text(strip=True) if name_el else "Unknown"
            
            # Extract Description/Type and Color
            desc_el = card.select_one('.plp-price-module__description, .pip-product-compact__description')
            raw_desc = desc_el.get_text(strip=True) if desc_el else ""
            
            # Simple heuristic for color: often comes after a comma in IKEA descriptions
            color = ""
            if "," in raw_desc:
                parts = raw_desc.split(',')
                color = parts[-1].strip()
                short_description = raw_desc
            else:
                short_description = raw_desc
            
            # Extract Price
            price_el = card.select_one('.plp-price__integer, .pip-price__integer')
            price_text = price_el.get_text(strip=True) if price_el else "0"
            price = int(re.sub(r'[^\d]', '', price_text)) if price_text else 0
            
            # Extract Product URL
            # Extract Product URL (look for the first link with an href)
            link_el = card.select_one('a[href]')
            product_url = link_el['href'] if link_el else ""
            if product_url and not product_url.startswith('http'):
                product_url = "https://www.ikea.com" + product_url
                
            # Extract Image URL (look for the first image)
            img_el = card.select_one('img')
            image_url = ""
            if img_el:
                image_url = img_el.get('src') or img_el.get('data-src') or ""
                
            # Fetch detailed description from the product page in English
            full_description = short_description
            if product_url:
                english_url = product_url.replace('/il/he/', '/jo/en/')
                try:
                    prod_response = requests.get(english_url, headers=headers, timeout=5)
                    if prod_response.status_code == 200:
                        prod_soup = BeautifulSoup(prod_response.content, 'html.parser')
                        
                        desc_div = prod_soup.select_one('.pipf-product-summary__description')
                        if desc_div:
                            full_description = desc_div.get_text(strip=True)
                        else:
                            meta_desc = prod_soup.find('meta', property='og:description')
                            if meta_desc and meta_desc.get('content'):
                                full_description = meta_desc['content'].strip()
                                
                        en_desc_el = prod_soup.select_one('.pipcom-price-module__description, .pip-product-compact__description')
                        if en_desc_el:
                            en_raw_desc = en_desc_el.get_text(strip=True)
                            if "," in en_raw_desc:
                                color = en_raw_desc.split(',')[-1].strip()
                            else:
                                color = en_raw_desc
                                
                except Exception as e:
                    print(f"Warning: Could not fetch detailed description for {name}: {e}")
            
            # Generate ID
            last_id += 1
            
            results.append({
                "ID": last_id,
                "Name": name,
                "Category": category_name,
                "Description": full_description,
                "Color": color,
                "Price": price,
                "Image_URL": image_url,
                "Product_URL": product_url
            })
            print(f"Scraped: {name} - {price} ILS")
            
        except Exception as e:
            print(f"Error parsing product card: {e}")
            continue

    if results:
        file_exists = os.path.isfile(csv_path)
        with open(csv_path, 'a', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, 
                                   fieldnames=["ID", "Name", "Category", "Description", "Color", "Price", "Image_URL", "Product_URL"],
                                   quoting=csv.QUOTE_ALL)
            if not file_exists:
                writer.writeheader()
            for row in results:
                # Clean name and description from extra quotes or problematic chars
                row["Name"] = row["Name"].replace('"', "'")
                row["Description"] = row["Description"].replace('"', "'")
                writer.writerow(row)
        print(f"Successfully added {len(results)} items to {csv_path}")
    else:
        print("No products extracted.")

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("Usage: python scraper.py <URL> <CategoryName>")
        print("Example: python scraper.py https://www.ikea.com/il/he/cat/3-seat-sofas-10661/ Sofa")
    else:
        url = sys.argv[1]
        cat = sys.argv[2]
        scrape_ikea_category(url, cat)
