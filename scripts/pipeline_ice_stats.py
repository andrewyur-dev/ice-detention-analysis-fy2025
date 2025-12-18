import os
import re
import requests
from urllib.parse import urljoin
from bs4 import BeautifulSoup

base_dir = os.path.expanduser("~/Desktop/ICE_Analysis")
data_dir = os.path.join(base_dir, "data")
os.makedirs(data_dir, exist_ok=True)

page_url = "https://www.ice.gov/detain/detention-management"
resp = requests.get(page_url)
resp.raise_for_status()

soup = BeautifulSoup(resp.text, "html.parser")

# find link to Excel file – looks for .xlsx
link = None
for a in soup.find_all("a", href=True):
    if re.search(r"\.xlsx$", a["href"]):
        link = urljoin(page_url, a["href"])
        break

if not link:
    raise Exception("Could not find the .xlsx link on ICE page")

print("Downloading:", link)
filename = os.path.basename(link)
local_path = os.path.join(data_dir, filename)
with requests.get(link, stream=True) as r:
    r.raise_for_status()
    with open(local_path, "wb") as f:
        for chunk in r.iter_content(chunk_size=8192):
            f.write(chunk)

print("Saved to", local_path)
