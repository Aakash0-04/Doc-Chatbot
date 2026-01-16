# 🆓 FreeDocChatbot – Zero-Cost RAG Chatbot

Build an AI chatbot that reads any **public Google Doc** and answers questions with **inline citations**.  
Entire stack is **100 % free**: no OpenAI, no Google Cloud, no credit card – just **Flask + TensorFlow + Groq + BeautifulSoup**.

---

## ✨ What You Get
| Feature | Included |
|---------|----------|
| **Ingest** public Google Docs **automatically** | ✅ |
| **Chunk & embed** (500-1 000 tokens) with **TensorFlow CPU** | ✅ |
| **Vector search** top-3 chunks (cosine similarity, in-memory) | ✅ |
| **Generate answers** via **Groq Llama-3.1-8b-instant** (free tier) | ✅ |
| **Inline citations** (“Based on Section 2…”) | ✅ |
| **Multi-turn chat** history (last 10 msgs) | ✅ |
| **Dark-mode business UI** (CSS included) | ✅ |
| **Graceful edge cases** – private links, empty docs, rate limits | ✅ |
| **Deploy free** (Render, Railway, Hugging Face Spaces) | ✅ |

---

## 🚀 Quick Start (Local)
```bash
# 1. Clone
git clone https://github.com/YOUR_USERNAME/free-doc-chatbot.git
cd free-doc-chatbot

# 2. Backend
cd backend
python -m venv venv
source venv/bin/activate          # Windows: .\venv\Scripts\activate
pip install -r requirements.txt
# Create .env from .env.example and add GROQ_API_KEY
python app.py                     # http://localhost:5000

# 3. Frontend (new terminal)
cd ../frontend
python -m http.server 8000        # http://localhost:8000
Open localhost:8000, paste a public Google Docs URL, start chatting!

📁 Repo Structure

free-doc-chatbot/
├── backend/
│   ├── app.py                 # Flask + RAG pipeline
│   ├── requirements.txt       # All dependencies
│   └── .env.example           # Template env file
├── frontend/
│   ├── index.html             # Chat UI
│   ├── style.css              # Dark-mode friendly CSS
│   └── script.js              # Fetch API calls
├── .gitignore                 # Ignores venv, .env, videos
└── README.md                  # This file

🔑 Environment Variables

| Variable       | Purpose                       | Get It                                                 |
| -------------- | ----------------------------- | ------------------------------------------------------ |
| `GROQ_API_KEY` | Free LLM calls (28 k tok/day) | [console.groq.com/keys](https://console.groq.com/keys) |

Create backend/.env:
GROQ_API_KEY=gsk_your_key_here

🧪 Test Queries (copy-paste)

“What is this document about?”
“Which section explains hosting?”
“What embedding model is used?”
“Summarise in 3 bullet points.”

🌍 Free Deployment Options

| Platform         | Build Command                     | Start Command      | Env Vars       |
| ---------------- | --------------------------------- | ------------------ | -------------- |
| **Render**       | `pip install -r requirements.txt` | `gunicorn app:app` | `GROQ_API_KEY` |
| **Railway**      | auto-detected                     | `gunicorn app:app` | same           |
| **Hugging Face** | auto-detected                     | `python app.py`    | same           |

Push repo → connect → deploy → https://your-app.onrender.com (free).

🛠️ Tech Breakdown

| Layer          | Tech                                     | Reason                         |
| -------------- | ---------------------------------------- | ------------------------------ |
| **Scraper**    | BeautifulSoup                            | No Google Cloud auth needed    |
| **Embeddings** | `sentence-transformers/all-MiniLM-L6-v2` | CPU-friendly, Apache-2.0       |
| **Vector DB**  | In-memory cosine                         | Zero infra cost                |
| **LLM**        | `llama-3.1-8b-instant` via Groq          | 28 k free tokens/day           |
| **Backend**    | Flask                                    | Lightweight, deploy-anywhere   |
| **Frontend**   | Vanilla JS/CSS                           | No build step, dark-mode ready |

📜 License
MIT — do whatever you want.
