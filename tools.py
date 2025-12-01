import json
import os

FILE = "reminders.json"

def save_reminder(task, time):
    """Save a new reminder to reminders.json"""
    reminder = {"task": task, "time": time}

    # Load old reminders
    if os.path.exists(FILE):
        with open(FILE, "r") as f:
            data = json.load(f)
    else:
        data = []

    # Add new reminder
    data.append(reminder)

    # Save back to file
    with open(FILE, "w") as f:
        json.dump(data, f, indent=2)

    return "Reminder saved."

def load_reminders():
    """Return all saved reminders."""
    if not os.path.exists(FILE):
        return []

    with open(FILE, "r") as f:
        data = json.load(f)

    return data
