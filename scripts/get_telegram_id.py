import requests
import time
import sys

# Get token from .env or hardcoded for this interactive session
TOKEN = "7637720104:AAFGZlOCZMzPmsjQcTrei2s_Vk0G5upVY4s"

def get_chat_id():
    url = f"https://api.telegram.org/bot{TOKEN}/getUpdates"
    print(f"Waiting for you to message the bot @JagaAPI_bot...")
    print("Please open Telegram and send /start to the bot now.")
    
    while True:
        try:
            response = requests.get(url)
            data = response.json()
            
            if data['ok'] and data['result']:
                # Get the last update
                last_update = data['result'][-1]
                
                if 'message' in last_update:
                    chat = last_update['message']['chat']
                    chat_id = chat['id']
                    first_name = chat.get('first_name', 'User')
                    username = chat.get('username', 'Unknown')
                    
                    print(f"\nSUCCESS! Found message from {first_name} (@{username})")
                    print(f"Your Chat ID is: {chat_id}")
                    return chat_id
                
            time.sleep(2)
            
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(2)

if __name__ == "__main__":
    chat_id = get_chat_id()
    # Save to file so agent can read it
    with open("chat_id.txt", "w") as f:
        f.write(str(chat_id))
