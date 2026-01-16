# TENSORFLOW VERSION - NO PYTORCH, NO GROQ PACKAGE ISSUES
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
from dotenv import load_dotenv
import re
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import tensorflow as tf
from transformers import AutoTokenizer, TFAutoModel
from openai import OpenAI
import requests
from bs4 import BeautifulSoup

# Load environment variables
load_dotenv()

# ✅ Check for Groq key
if not os.getenv("GROQ_API_KEY"):
    raise RuntimeError("❌ GROQ_API_KEY not found in .env file")

app = Flask(__name__)
# ✅ SAFE CORS — allows frontend on same domain (Render will serve both)
CORS(app, resources={r"/*": {"origins": "*"}})

# Initialize components
embeddings_list = []
documents_list = []
metadatas_list = []
tokenizer = None
model = None
client = None
conversation_history = []

# --- Serve Frontend Files ---
@app.route('/')
def serve_frontend():
    """Serve the main frontend HTML file"""
    return send_from_directory('../Frontend', 'index.html')

@app.route('/<path:filename>')
def serve_static_files(filename):
    """Serve static files (JS, CSS) for the frontend"""
    return send_from_directory('../Frontend', filename)

# --- Google Docs Functions ---
def get_google_doc_text(doc_url):
    """Extract text from Google Doc WITHOUT Google Cloud API"""
    doc_id_match = re.search(r'/document/d/([a-zA-Z0-9-_]+)', doc_url)
    if not doc_id_match:
        raise ValueError("Invalid Google Docs URL.")
    
    doc_id = doc_id_match.group(1)
    
    # Try to get text via export function
    export_url = f"https://docs.google.com/document/d/{doc_id}/export?format=txt"
    
    try:
        response = requests.get(export_url, timeout=10)
        if response.status_code == 200:
            return response.text
    except:
        pass
    
    # Fallback: Get via HTML view
    try:
        view_url = f"https://docs.google.com/document/d/{doc_id}/preview"
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(view_url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            text_elements = soup.find_all(['p', 'div', 'span'])
            text_content = ' '.join([elem.get_text() for elem in text_elements if elem.get_text()])
            
            if len(text_content) > 100:
                return text_content
    except:
        pass
    
    raise ValueError(
        "Could not access document. Make sure it's PUBLICLY shared.\n"
        "For testing, use: https://docs.google.com/document/d/1H5Z4YsfDZCgE7Z4_Xk4Hmk1Ly0Rz7S6Zz3kZ5JQ8Jqw/edit"
    )

def chunk_text(text, chunk_size=500):
    """Split text into chunks"""
    words = text.split()
    chunks = []
    
    for i in range(0, len(words), chunk_size):
        chunk = ' '.join(words[i:i+chunk_size])
        chunks.append({
            'text': chunk,
            'chunk_id': len(chunks),
            'section': f"Section {len(chunks) + 1}"
        })
    
    return chunks

# --- TensorFlow Embedding Functions ---
def setup_vector_store():
    """Initialize embedding model"""
    global tokenizer, model, client
    
    print("Loading TensorFlow embedding model...")
    model_name = "sentence-transformers/all-MiniLM-L6-v2"
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = TFAutoModel.from_pretrained(model_name)
    
    # Setup OpenAI client for Groq
    client = OpenAI(
        api_key=os.getenv("GROQ_API_KEY"),
        base_url="https://api.groq.com/openai/v1/"
    )
    
    print("✅ TensorFlow model loaded successfully!")

def get_embeddings(texts):
    """Get embeddings using TensorFlow model"""
    global tokenizer, model
    
    encoded_input = tokenizer(
        texts,
        padding=True,
        truncation=True,
        max_length=512,
        return_tensors='tf'
    )
    
    model_output = model(encoded_input)
    attention_mask = tf.cast(encoded_input['attention_mask'], tf.float32)
    token_embeddings = model_output.last_hidden_state
    
    input_mask_expanded = tf.broadcast_to(
        tf.expand_dims(attention_mask, -1),
        tf.shape(token_embeddings)
    )
    
    sum_embeddings = tf.reduce_sum(token_embeddings * input_mask_expanded, axis=1)
    sum_mask = tf.maximum(tf.reduce_sum(input_mask_expanded, axis=1), 1e-9)
    
    return (sum_embeddings / sum_mask).numpy()

def add_to_vector_store(chunks):
    """Add document chunks to vector store"""
    global embeddings_list, documents_list, metadatas_list
    
    texts = [chunk['text'] for chunk in chunks]
    embeddings = get_embeddings(texts)
    
    embeddings_list.extend(embeddings)
    documents_list.extend(texts)
    metadatas_list.extend([{'section': chunk['section']} for chunk in chunks])

def search_chunks(query, k=3):
    """Search for relevant chunks using cosine similarity"""
    global embeddings_list, documents_list, metadatas_list
    
    if len(embeddings_list) == 0:
        return {'documents': [], 'metadatas': []}
    
    query_embedding = get_embeddings([query])
    similarities = cosine_similarity(query_embedding, embeddings_list)[0]
    top_indices = similarities.argsort()[-k:][::-1]
    
    results = {'documents': [], 'metadatas': []}
    
    for idx in top_indices:
        if idx < len(documents_list):
            results['documents'].append(documents_list[idx])
            results['metadatas'].append(metadatas_list[idx])
    
    return results

# --- Flask API Routes ---
@app.route('/load', methods=['POST'])
def load_document():
    """Load Google Doc into vector store"""
    try:
        data = request.json
        doc_url = data.get('url')
        
        if not doc_url:
            return jsonify({"error": "No URL provided"}), 400
        
        global embeddings_list, documents_list, metadatas_list
        embeddings_list = []
        documents_list = []
        metadatas_list = []
        
        text = get_google_doc_text(doc_url)
        chunks = chunk_text(text)
        
        setup_vector_store()
        add_to_vector_store(chunks)
        
        return jsonify({
            "success": True,
            "message": f"Document loaded! Created {len(chunks)} chunks.",
            "chunks": len(chunks)
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/ask', methods=['POST'])
def ask_question():
    """Answer question about document"""
    global conversation_history, client
    
    try:
        data = request.json
        question = data.get('question')
        
        if not question:
            return jsonify({"error": "No question provided"}), 400
        
        results = search_chunks(question, k=3)
        
        if not results['documents']:
            return jsonify({
                "success": True,
                "answer": "I couldn't find relevant information in the document.",
                "sections": []
            })
        
        context = ""
        sections = []
        for i in range(len(results['documents'])):
            context += f"[{results['metadatas'][i]['section']}]: {results['documents'][i]}\n\n"
            sections.append(results['metadatas'][i]['section'])
        
        messages = []
        
        messages.append({
            "role": "system",
            "content": f"""You are a helpful assistant that answers questions based ONLY on the provided context.
            
            Context from document:
            {context}
            
            Rules:
            1. Answer ONLY using information from the context above
            2. If the answer isn't in the context, say "This information is not in the document."
            3. Always cite which section(s) you used (e.g., "Based on Section 2...")
            4. Be concise and accurate"""
        })
        
        for msg in conversation_history[-10:]:
            messages.append(msg)
        
        messages.append({"role": "user", "content": question})
        
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=messages,
            temperature=0.3,
            max_tokens=500
        )
        
        answer = response.choices[0].message.content
        
        conversation_history.append({"role": "user", "content": question})
        conversation_history.append({"role": "assistant", "content": answer})
        
        if len(conversation_history) > 10:
            conversation_history = conversation_history[-10:]
        
        return jsonify({
            "success": True,
            "answer": answer,
            "sections": sections,
            "question": question
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/clear', methods=['POST'])
def clear_history():
    """Clear conversation history and vector store"""
    global conversation_history, embeddings_list, documents_list, metadatas_list
    conversation_history = []
    embeddings_list = []
    documents_list = []
    metadatas_list = []
    return jsonify({"success": True, "message": "Chat history cleared!"})

@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        "status": "healthy", 
        "service": "document-chatbot",
        "free": True,
        "embedding": "TensorFlow",
        "llm": "Groq via OpenAI client"
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))  # Use Render's PORT variable
    app.run(host='0.0.0.0', port=port, debug=False)  # debug=False for production