import chromadb
import os

# ✅ Step 1: Initialize ChromaDB (New API style)
client = chromadb.PersistentClient(path="college_db")

# ✅ Step 2: Create or get collection
collection = client.get_or_create_collection("college_data")

# ✅ Step 3: Add documents from corpus folder
corpus_path = "corpus"
doc_id = 1

for filename in os.listdir(corpus_path):
    if filename.endswith(".txt"):
        with open(os.path.join(corpus_path, filename), "r", encoding="utf-8") as f:
            text = f.read()
            collection.add(
                documents=[text],
                ids=[str(doc_id)],
                metadatas=[{"source": filename}]
            )
            print(f"✅ Added: {filename}")
            doc_id += 1

print("\n🎉 Database created successfully using new Chroma API!")
