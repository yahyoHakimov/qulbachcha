import os
import asyncio
from telethon import TelegramClient, events
from dotenv import load_dotenv
from agent import chat

load_dotenv()

api_id = int(os.getenv('TELEGRAM_API_ID'))
api_hash = os.getenv('TELEGRAM_API_HASH')
bot_token = os.getenv('TELEGRAM_BOT_TOKEN')

client = TelegramClient('bot_session', api_id, api_hash)

# Track last response time per chat to avoid spam
last_response = {}
COOLDOWN = 0  # 2 seconds between auto-replies

@client.on(events.NewMessage(pattern='/start'))
async def start_handler(event):
    await event.reply("Salom, men Yahyoning quliman. Yozing")
    print(f"✅ Sent welcome message")

@client.on(events.NewMessage(incoming=True))
async def auto_respond(event):
    # Skip /start command (already handled)
    if event.message.text and event.message.text.startswith('/start'):
        return
    
    chat_id = event.chat_id
    user_message = event.message.text
    
    # Skip if empty or media-only
    if not user_message:
        return
    
    # Cooldown check
    import time
    now = time.time()
    if chat_id in last_response and (now - last_response[chat_id]) < COOLDOWN:
        return  # Don't spam replies
    
    # Get sender info
    sender = await event.get_sender()
    sender_name = sender.first_name or "Friend"
    
    print(f"📨 Message from {sender_name}: {user_message}")
    
    # Call your agent
    try:
        response = chat(
            str(chat_id), 
            user_message, 
            thread_id=f"tg_{chat_id}",
            sender_name=sender_name  # Pass sender name to agent
        )
        reply_text = response.response
        
        # Send reply
        await event.reply(reply_text)
        last_response[chat_id] = now
        print(f"✅ Replied: {reply_text}\n")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        await event.reply("Kechirasiz, hozir javob bera olmayman. Keyinroq yozaman!")

async def main():
    await client.start(bot_token=bot_token)
    print("🤖 Yahyo Bot is running...")
    print("Press Ctrl+C to stop\n")
    await client.run_until_disconnected()

if __name__ == '__main__':
    asyncio.run(main())