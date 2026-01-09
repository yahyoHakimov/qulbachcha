import sqlite3
import json
import glob

def create_database():
    conn = sqlite3.connect('telegram_chat.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            name TEXT,
            username TEXT,
            message_count INTEGER
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id INTEGER,
            from_user_id TEXT,
            from_name TEXT,
            text TEXT,
            date TEXT,
            reply_to_message_id INTEGER,
            chat_name TEXT,
            FOREIGN KEY (from_user_id) REFERENCES users(user_id)
        )
    ''')
    
    conn.commit()
    return conn

def insert_messages_from_json(json_file):
    conn = sqlite3.connect('telegram_chat.db')
    cursor = conn.cursor()
    
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    chat_name = data.get('name', json_file.replace('.json', ''))
    
    users = {}
    msg_count = 0
    
    for msg in data.get('messages', []):
        if msg.get('type') != 'message':
            continue
            
        # Extract text
        text = ""
        if isinstance(msg.get('text'), str):
            text = msg['text']
        elif isinstance(msg.get('text'), list):
            text = " ".join([t.get('text', '') if isinstance(t, dict) else str(t) for t in msg['text']])
        
        if not text:
            continue
        
        # Track users
        user_id = msg.get('from_id', '').replace('user', '')
        user_name = msg.get('from', 'Unknown')
        
        if user_id:
            users[user_id] = user_name
            
            # Insert message
            cursor.execute('''
                INSERT INTO messages 
                (message_id, from_user_id, from_name, text, date, reply_to_message_id, chat_name)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                msg.get('id'),
                user_id,
                user_name,
                text,
                msg.get('date', ''),
                msg.get('reply_to_message_id'),
                chat_name
            ))
            msg_count += 1
    
    # Insert/update users
    for user_id, name in users.items():
        cursor.execute('''
            INSERT OR REPLACE INTO users (user_id, name, message_count)
            VALUES (?, ?, (SELECT COUNT(*) FROM messages WHERE from_user_id = ?))
        ''', (user_id, name, user_id))
    
    conn.commit()
    conn.close()
    print(f"✅ Imported {msg_count} messages from '{chat_name}'")

if __name__ == '__main__':
    create_database()
    
    # Import all JSON files
    json_files = glob.glob('*.json')
    
    for file in json_files:
        if file in ['package.json']:  # Skip non-chat files
            continue
        print(f"📥 Processing {file}...")
        try:
            insert_messages_from_json(file)
        except Exception as e:
            print(f"❌ Error with {file}: {e}")
    
    # Show summary
    conn = sqlite3.connect('telegram_chat.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM messages")
    total_messages = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]
    
    print(f"\n📊 Database Summary:")
    print(f"   Total messages: {total_messages}")
    print(f"   Total users: {total_users}")
    
    conn.close()