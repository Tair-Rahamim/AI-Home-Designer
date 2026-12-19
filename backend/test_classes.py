import requests
from bs4 import BeautifulSoup
import re

url = 'https://www.ikea.com/jo/en/p/-40573285/'
response = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'})
html = response.text
soup = BeautifulSoup(html, 'html.parser')

print("Trying classes:")
for el in soup.find_all(class_=re.compile("summary.*description")):
    print("Class:", el.get("class"))
    print("Text:", el.text.strip())

for el in soup.find_all(class_=re.compile("pip.*description")):
    print("Class:", el.get("class"))
    print("Text:", el.text.strip())
