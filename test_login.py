from telethon import TelegramClient
import os
from dotenv import load_dotenv
import time

load_dotenv()

api_id = int(os.getenv('TELEGRAM_API_ID'))
api_hash = os.getenv('TELEGRAM_API_HASH')

client = TelegramClient('test_session', api_id, api_hash)

async def main():
    await client.start(phone='+998996999026')
    print("Waiting for code...")
    time.sleep(180)  # Wait 3 minutes - Telegram will call you
    me = await client.get_me()
    print(f"Logged in as: {me.first_name}")

with client:
    client.loop.run_until_complete(main())