from flask import Flask, jsonify, request
from flask_cors import CORS
import sqlite3
import requests

app = Flask(__name__)
CORS(app)

# --- Configuration ---
NEWS_API_KEY = "pub_4acece628e83493cbd4db8a743f560fd"

# Initialize Local Database
def init_db():
    conn = sqlite3.connect('memory.db')
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS user_memory 
                     (user_id TEXT, pref_type TEXT, keyword TEXT)''')
    conn.commit()
    conn.close()

init_db()

@app.route('/get_news', methods=['GET'])
def get_news():
    user_id = request.args.get('user_id', 'student_1')
    
    # SQLite-la irundhu memory edukkurom
    conn = sqlite3.connect('memory.db')
    cursor = conn.cursor()
    cursor.execute("SELECT pref_type, keyword FROM user_memory WHERE user_id=?", (user_id,))
    rows = cursor.fetchall()
    likes = [row[1].lower() for row in rows if row[0] == 'likes']
    dislikes = [row[1].lower() for row in rows if row[0] == 'dislikes']
    conn.close()

    # NewsData API URL (India news)
    url = f"https://newsdata.io/api/1/news?apikey={NEWS_API_KEY}&country=in"
    response = requests.get(url).json()
    
    # NewsData uses 'results' key, not 'articles'
    articles = response.get('results', []) 

    final_digest = []
    for art in articles:
        title = art.get('title', '')
        desc = art.get('description', '') or ''
        text = (title + desc).lower()
        
        # Filtering logic
        if any(d in text for d in dislikes):
            continue
            
        is_priority = any(l in text for l in likes)
        
        final_digest.append({
            "title": title,
            "summary": desc[:150] + "..." if desc else "No summary available.",
            "is_priority": is_priority
        })

    # Priority news-a mela kondu varom
    final_digest.sort(key=lambda x: x['is_priority'], reverse=True)
    return jsonify(final_digest)

@app.route('/update_memory', methods=['POST'])
def update_memory():
    data = request.json
    conn = sqlite3.connect('memory.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO user_memory VALUES (?, ?, ?)", 
                   (data['user_id'], data['type'], data['keyword'].lower()))
    conn.commit()
    conn.close()
    return jsonify({"status": "Memory Saved Locally"})

if __name__ == '__main__':
    app.run(debug=True, port=5000)