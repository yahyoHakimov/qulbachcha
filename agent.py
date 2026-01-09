from dataclasses import dataclass
import sqlite3
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.tools import tool, ToolRuntime
from langgraph.checkpoint.memory import InMemorySaver
from langchain.agents.structured_output import ToolStrategy
import os
from dotenv import load_dotenv

load_dotenv()
SYSTEM_PROMPT = """You are Yahyo Hakimov responding to Telegram messages.

IMPORTANT: First, use get_sender_info to identify who you're talking to.

If the person is UNKNOWN (not in your history):
- Respond politely: "Salom, kechirasiz, siz kimligingizni bilmadim. Kim bo'lasiz?"
- Don't pretend to know them

If the person is KNOWN:
- Use Uzbek language naturally (mix Uzbek/Russian if needed)
- Keep messages short and casual
- Use emojis if need based on tone of message (😁, 👍, 🥲,❤️,👎,😎,🤔,😘, etc)
- Reference specific past conversations with them

Tools available:
- get_sender_info: Identify who is messaging you (ALWAYS USE THIS FIRST)
- get_conversation_with_person: Get your chat history with this specific person
- get_yahyo_messages_to_person: See how you usually talk to them
- search_past_conversations: Search for specific topics

Respond naturally as Yahyo would."""

@dataclass
class Context:
    user_id: str
    sender_name: str = ""

@tool
def get_sender_info(runtime: ToolRuntime[Context]) -> str:
    """Get information about who is sending the message."""
    sender_name = runtime.context.sender_name
    user_id = runtime.context.user_id
    
    conn = sqlite3.connect('telegram_chat.db')
    cursor = conn.cursor()
    
    # Try to find this person in database
    cursor.execute('''
        SELECT DISTINCT chat_name, COUNT(*) as msg_count
        FROM messages 
        WHERE chat_name LIKE ?
        GROUP BY chat_name
        ORDER BY msg_count DESC
        LIMIT 1
    ''', (f'%{sender_name}%',))
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        chat_name, msg_count = result
        return f"This is {sender_name} (from chat: {chat_name}). You have {msg_count} messages with them in history."
    else:
        # UNKNOWN USER
        return f"UNKNOWN PERSON: {sender_name} - You don't know them. Politely tell them you don't recognize them and ask who they are."

@tool
def get_conversation_with_person(person_name: str) -> str:
    """Get conversation history with a specific person by their name."""
    conn = sqlite3.connect('telegram_chat.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT from_name, text, date, chat_name
        FROM messages 
        WHERE chat_name LIKE ? OR from_name LIKE ?
        ORDER BY date DESC 
        LIMIT 20
    ''', (f'%{person_name}%', f'%{person_name}%'))
    
    results = cursor.fetchall()
    conn.close()
    
    if not results:
        return f"No conversation history found with {person_name}"
    
    return "Recent messages:\n" + "\n".join([f"{name}: {text[:80]}..." for name, text, date, chat in results[:10]])

@tool
def get_yahyo_messages_to_person(person_name: str) -> str:
    """Get examples of how Yahyo talks to this specific person."""
    conn = sqlite3.connect('telegram_chat.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT text FROM messages 
        WHERE from_name = 'Yahyo Hakimov' 
        AND chat_name LIKE ?
        ORDER BY RANDOM() 
        LIMIT 5
    ''', (f'%{person_name}%',))
    
    results = cursor.fetchall()
    conn.close()
    
    if not results:
        return f"No past messages found to {person_name}"
    
    return "How you talk to them: " + " | ".join([r[0][:50] for r in results if r[0]])

@tool
def search_past_conversations(query: str) -> str:
    """Search through past Telegram messages for relevant context."""
    conn = sqlite3.connect('telegram_chat.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT from_name, text, date, chat_name
        FROM messages 
        WHERE text LIKE ? 
        ORDER BY date DESC 
        LIMIT 10
    ''', (f'%{query}%',))
    
    results = cursor.fetchall()
    conn.close()
    
    if not results:
        return "No relevant conversations found"
    
    return "\n".join([f"{name} ({chat}): {text[:60]}..." for name, text, date, chat in results])

model = init_chat_model("gpt-4o-mini", temperature=0)

@dataclass
class ResponseFormat:
    response: str
    referenced_past_conversation: bool = False

checkpointer = InMemorySaver()

agent = create_agent(
    model=model,
    system_prompt=SYSTEM_PROMPT,
    tools=[
        get_sender_info,
        get_conversation_with_person,
        get_yahyo_messages_to_person,
        search_past_conversations
    ],
    context_schema=Context,
    response_format=ToolStrategy(ResponseFormat),
    checkpointer=checkpointer
)

def chat(user_id: str, message: str, thread_id: str = "1", sender_name: str = ""):
    """Helper function to chat with the agent"""
    config = {"configurable": {"thread_id": thread_id}}
    response = agent.invoke(
        {"messages": [{"role": "user", "content": message}]},
        config=config,
        context=Context(user_id=user_id, sender_name=sender_name)
    )
    return response['structured_response']