from dotenv import load_dotenv
import os
import openai

load_dotenv()  # loads the .env file

api_key = os.getenv("OPENAI_API_KEY")

client = openai.OpenAI(api_key=api_key)

response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "Hello, can you read this?"}]
)

print(response.choices[0].message.content)
