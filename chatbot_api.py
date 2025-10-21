import os
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import chromadb
import requests

# ---------------------------
# Load environment variables
# ---------------------------
load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")

if groq_api_key:
    print("✅ Loaded GROQ key successfully.")
else:
    print("❌ GROQ_API_KEY not found in .env file. Please check your setup.")
    raise SystemExit("Missing GROQ_API_KEY — fix your .env and restart.")

# ---------------------------
# Initialize FastAPI
# ---------------------------
app = FastAPI(title="College Chatbot API", version="1.0")

# ✅ Enable CORS (allow frontend access)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # or ["http://localhost:3000"] if using React
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------
# Connect to ChromaDB
# ---------------------------
chroma_client = chromadb.PersistentClient(path="college_db")

try:
    collection = chroma_client.get_collection("college_data")
    print("✅ Connected to existing Chroma collection.")
except Exception:
    collection = chroma_client.create_collection("college_data")
    print("🆕 Created new Chroma collection (college_data).")

# ---------------------------
# Prompt Template
# ---------------------------
PROMPT_TEMPLATE = """You are a helpful college enquiry assistant for Someshwar College of Engineering.
Use the context below to answer the user's question accurately and concisely.

Context:
{context}

Question:
{question}
"""

# ---------------------------
# Root Endpoint
# ---------------------------
@app.get("/")
def home():
    return {"message": "🎓 College Chatbot API (Groq + Chroma) is running successfully!"}

# ---------------------------
# Ask Endpoint
# ---------------------------
@app.post("/ask")
async def ask_question(request: Request):
    data = await request.json()
    user_question = data.get("question", "").strip()

    if not user_question:
        return JSONResponse({"error": "Question cannot be empty."}, status_code=400)

    # Step 1: Retrieve context from Chroma
    try:
        results = collection.query(query_texts=[user_question], n_results=3)
        documents = results.get("documents", [[]])[0]
        context_text = " ".join(documents) if documents else "No relevant data found in the database."
    except Exception as e:
        context_text = "No context available (ChromaDB error)."
        print(f"⚠️ ChromaDB error: {e}")

    # Step 2: Build prompt
    prompt = PROMPT_TEMPLATE.format(context=context_text, question=user_question)

    # Step 3: Call Groq API
    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {groq_api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "llama-3.1-8b-instant",
                "messages": [{"role": "user", "content": prompt}]
            },
            timeout=30
        )

        if response.status_code == 200:
            data = response.json()
            answer = data["choices"][0]["message"]["content"]
        else:
            print(f"⚠️ Groq API Error ({response.status_code}): {response.text}")
            answer = f"⚠️ Groq API error: {response.status_code}\nDetails: {response.text}"

    except Exception as e:
        print(f"❌ Exception during Groq request: {e}")
        answer = f"Error connecting to Groq API: {str(e)}"

    # Step 4: Return response to frontend
    return JSONResponse({"answer": answer})
