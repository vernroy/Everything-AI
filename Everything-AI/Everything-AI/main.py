import os
from dotenv import load_dotenv

env_path = os.path.join(os.path.dirname(__file__), '.env')
print("Trying to load .env from:", env_path)
load_dotenv(dotenv_path=env_path)
print("Loaded Cohere API key:", os.getenv('COHERE_API_KEY'))

from flask import Flask, render_template, request, jsonify
import requests
import json

app = Flask(__name__)

# Configure Cohere API
api_key = os.getenv('COHERE_API_KEY')
if not api_key:
    raise RuntimeError("COHERE_API_KEY not found in environment variables. Please set it in your .env file.")

COHERE_API_URL = "https://api.cohere.ai/v1/chat"

# Store chat history in memory (in production, use a database)
chat_sessions = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.get_json()
        message = data.get('message', '')
        session_id = data.get('session_id', 'default')
        
        if not message:
            return jsonify({'error': 'No message provided'}), 400
        
        # Get or create chat session
        if session_id not in chat_sessions:
            chat_sessions[session_id] = []
        
        chat_sessions[session_id].append({"role": "USER", "message": message})

        payload = {
            "model": "command-r",
            "chat_history": chat_sessions[session_id],
            "message": message
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        response = requests.post(COHERE_API_URL, headers=headers, json=payload)
        result = response.json()
        print("Cohere response:", result)  # Debug print

        if "text" in result:
            ai_message = result["text"]
            chat_sessions[session_id].append({"role": "CHATBOT", "message": ai_message})
            return jsonify({
                'response': ai_message,
                'session_id': session_id
            })
        else:
            return jsonify({'error': 'Cohere API error', 'details': result}), 500
        
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(error_details)  # Print full error to console for debugging
        return jsonify({'error': f'Cohere API error: {str(e)}', 'details': error_details}), 500

@app.route('/new_chat', methods=['POST'])
def new_chat():
    import uuid
    session_id = str(uuid.uuid4())
    return jsonify({'session_id': session_id})

@app.route('/get_chats', methods=['GET'])
def get_chats():
    # Return list of chat sessions with their first message as title
    chats = []
    for session_id, history in chat_sessions.items():
        title = "New Chat"
        for msg in history:
            if msg["role"] == "USER":
                title = msg["message"][:50] + "..." if len(msg["message"]) > 50 else msg["message"]
                break
        chats.append({
            'session_id': session_id,
            'title': title
        })
    return jsonify({'chats': chats})

@app.route('/delete_chat/<session_id>', methods=['DELETE'])
def delete_chat(session_id):
    if session_id in chat_sessions:
        del chat_sessions[session_id]
        return jsonify({'success': True})
    return jsonify({'error': 'Chat not found'}), 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
