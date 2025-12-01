import os
import json
from dotenv import load_dotenv
import openai

# Load API key from .env
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

client = openai.OpenAI(api_key=api_key)

def understand_user_message(message):
    """
    Uses OpenAI to interpret user intent and extract structured meaning.
    Returns a dict like:
      {
        "intent": "add_reminder" or "show_reminders" or "unknown",
        "task": "...",
        "time": "...",
        "missing_info": true/false
      }
    """

    system_prompt = """
    You are an AI assistant that extracts structured meaning from user input.
    You must ALWAYS respond in JSON ONLY.

    Your job is to determine:
    - intent: "add_reminder", "show_reminders", or "unknown"
    - task: what the user wants to be reminded about (null if missing)
    - time: when the user wants the reminder (null if missing)
    - missing_info: true if ANY required info is missing or unclear

    VERY IMPORTANT:
    If the time is vague or ambiguous (examples: "later", "soon", "sometime", 
    "afterwards", "later today", "in a bit"), then:
      - time must be null
      - missing_info must be true

    If the user expresses intent to show reminders, missing_info is false.

    EXAMPLES of valid output:
    {
      "intent": "add_reminder",
      "task": "drink water",
      "time": "5 pm",
      "missing_info": false
    }

    {
      "intent": "add_reminder",
      "task": "call mom",
      "time": null,
      "missing_info": true
    }

    {
      "intent": "show_reminders",
      "task": null,
      "time": null,
      "missing_info": false
    }
    """

    user_prompt = f"User message: {message}"

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0
    )

    text = response.choices[0].message.content

    # Return parsed JSON
    return json.loads(text)