import os
import json
import httpx

API_BASE = "http://localhost:8000"
OUT_DIR = "../frontend/public/data"

def fetch_and_save(path, filename):
    url = f"{API_BASE}{path}"
    print(f"Fetching {url}...")
    try:
        res = httpx.get(url, timeout=10.0)
        res.raise_for_status()
        data = res.json()
        
        filepath = os.path.join(OUT_DIR, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"  -> Saved {filepath}")
    except Exception as e:
        print(f"  -> Failed to fetch {url}: {e}")

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    
    # 1. Sections
    fetch_and_save("/sections", "sections.json")
    
    # 2. Graph, Diff, Stats for 1-5
    for i in range(1, 6):
        fetch_and_save(f"/graph/{i}", f"graph_{i}.json")
        fetch_and_save(f"/diff/{i}", f"diff_{i}.json")
        fetch_and_save(f"/stats/{i}", f"stats_{i}.json")
        
    print("\nStatic export complete! You can now use these JSON files without Neo4j.")

if __name__ == "__main__":
    main()
