import requests
from bs4 import BeautifulSoup
import pdfplumber
import os

BASE = "https://www.secsomeshwar.ac.in"

# Step 1: Function to fetch HTML page
def fetch_page(path="/"):
    url = BASE + path
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    return r.text

# Step 2: Get all internal links
def gather_links():
    html = fetch_page("/")
    soup = BeautifulSoup(html, "html.parser")
    links = set()
    for a in soup.select("a"):
        href = a.get("href")
        if not href:
            continue
        if href.startswith("http") and BASE not in href:
            continue
        if href.startswith("/"):
            links.add(href)
        elif href.startswith("http") and BASE in href:
            links.add(href.replace(BASE, ""))
    return list(links)

# Step 3: Extract text from pages or PDFs
def extract_text_from_url(path):
    url = BASE + path
    if url.lower().endswith(".pdf"):
        # Download PDF & extract text
        r = requests.get(url)
        fname = "temp.pdf"
        with open(fname, "wb") as f:
            f.write(r.content)
        text = []
        with pdfplumber.open(fname) as pdf:
            for p in pdf.pages:
                text.append(p.extract_text() or "")
        os.remove(fname)
        return "\n".join(text)
    else:
        r = requests.get(url)
        soup = BeautifulSoup(r.text, "html.parser")
        # remove unwanted tags
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        return soup.get_text(separator="\n", strip=True)

# Step 4: Save extracted text to files
if __name__ == "__main__":
    links = gather_links()
    print(f"Found {len(links)} internal links!")

    os.makedirs("corpus", exist_ok=True)

    for link in links:
        if any(word in link.lower() for word in ["about", "admission", "course", "download", "contact"]):
            print(f"Extracting: {link}")
            try:
                text = extract_text_from_url(link)
                filename = link.replace("/", "_").replace(".", "_") + ".txt"
                with open(os.path.join("corpus", filename), "w", encoding="utf-8") as f:
                    f.write(text)
            except Exception as e:
                print("❌ Error on", link, ":", e)
