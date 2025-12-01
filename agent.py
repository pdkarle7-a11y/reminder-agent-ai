# agent.py
from tools import save_reminder, load_reminders
from llm_brain import understand_user_message
import re

DEBUG = False  # set True temporarily to print LLM debug info

# Conversation state kept in memory while the program runs.
conversation_state = {
    "waiting_for_time": False,   # we asked "when?"
    "pending_task": None,        # the task waiting for time
    "waiting_for_task": False,   # we asked "what?"
    "pending_time": None         # the time waiting for task
}

# Vague-time words we don't accept as "concrete time"
VAGUE_TIME_WORDS = {
    "later",
    "soon",
    "sometime",
    "afterwards",
    "later today",
    "in a bit",
    "whenever"
}

def _is_vague_time(t: str) -> bool:
    if not t:
        return True
    s = t.strip().lower()
    if s in VAGUE_TIME_WORDS:
        return True
    for w in VAGUE_TIME_WORDS:
        if w in s:
            return True
    return False

def _normalize_time_text(t: str) -> str:
    """Remove leading 'at'/'on' and trailing punctuation, preserve original otherwise."""
    if not t:
        return t
    s = t.strip()
    s = re.sub(r'^(at|on)\s+', '', s, flags=re.I)
    s = re.sub(r'[.?!,]+$', '', s)
    return s.strip()

def _looks_like_time_only(text: str) -> bool:
    txt = text.strip().lower()
    if re.match(r'^(at|on)?\s*\d{1,2}(:\d{2})?\s*(am|pm)?$', txt, flags=re.I):
        return True
    if re.match(r'^(at )?(tonight|tomorrow|today|this morning|this evening|morning|evening|afternoon)\b', txt, flags=re.I):
        return True
    return False

def _save_and_confirm(task: str, time_text: str) -> str:
    save_reminder(task, time_text)
    return f"Done! I will remind you to '{task}' at {time_text}."

def agent_reply(user_input: str) -> str:
    global conversation_state

    # Call LLM to interpret the current turn
    ai = understand_user_message(user_input)
    if DEBUG:
        print("DEBUG: LLM returned:", ai)

    intent = ai.get("intent")
    task = ai.get("task")
    time = ai.get("time")
    missing = ai.get("missing_info")

    raw = user_input.strip()

    # --- 1) If we were waiting for a TIME (we previously asked "when?") ---
    if conversation_state["waiting_for_time"]:
        # Try to get time from LLM output first
        resolved_time = time if time else None

        # If LLM didn't produce a time, check if user input looks like a time
        if not resolved_time and _looks_like_time_only(raw):
            resolved_time = _normalize_time_text(raw)

        # If the LLM gave a vague time, treat as missing
        if resolved_time and _is_vague_time(resolved_time):
            # still waiting for concrete time
            return f"I heard '{resolved_time}' but that's a bit vague. When exactly should I remind you to '{conversation_state['pending_task']}'?"

        if resolved_time:
            # We have the time; combine with pending task and save
            task_to_save = conversation_state["pending_task"]
            # reset state BEFORE saving to avoid re-entry if something errors
            conversation_state["waiting_for_time"] = False
            conversation_state["pending_task"] = None

            resolved_time = _normalize_time_text(resolved_time)
            return _save_and_confirm(task_to_save, resolved_time)

        # No time recognized — ask again
        return f"Okay — when should I remind you to '{conversation_state['pending_task']}'?"

    # --- 2) If we were waiting for a TASK (we previously asked "what?") ---
    if conversation_state["waiting_for_task"]:
        # Try to get task from LLM output first
        resolved_task = task if task else None

        # If LLM didn't produce a task, fall back to raw input as the task
        if not resolved_task and raw:
            resolved_task = raw

        if resolved_task:
            time_text = conversation_state["pending_time"]
            conversation_state["waiting_for_task"] = False
            conversation_state["pending_time"] = None

            time_text = _normalize_time_text(time_text)
            return _save_and_confirm(resolved_task.strip(), time_text)

        # No task recognized — ask again
        return f"Okay — what do you want me to remind you about at {conversation_state['pending_time']}?"

    # --- 3) Show reminders intent (immediate action) ---
    if intent == "show_reminders":
        reminders = load_reminders()
        if not reminders:
            return "You have no reminders yet."
        text = "Here are your reminders:\n"
        for r in reminders:
            text += f"- {r.get('task')} at {r.get('time')}\n"
        return text

    # --- 4) Add reminder: LLM gave both task and concrete time in one turn ---
    if intent == "add_reminder" and task and time and not missing and not _is_vague_time(time):
        time_norm = _normalize_time_text(time)
        return _save_and_confirm(task, time_norm)

    # --- 5) Add reminder: LLM signals missing_info but provided TASK (we should ask when) ---
    # Example: {"intent":"add_reminder","task":"call my boss","time":None,"missing_info":True}
    if intent == "add_reminder" and task and (not time or _is_vague_time(time)):
        # Store the task and ask for time
        conversation_state["waiting_for_time"] = True
        conversation_state["pending_task"] = task
        return f"Okay — when should I remind you to '{task}'?"

    # --- 6) Add reminder: LLM signals missing_info but provided TIME (time-first flow) ---
    # Example: user typed "at 5pm" and model returned intent unknown/time present
    if (intent == "add_reminder" and time and not task and missing) or (intent == "unknown" and time and not task):
        # If time is vague, ask for a concrete time
        if _is_vague_time(time):
            return "I heard a vague time — could you be more specific (e.g., 'at 5 PM' or 'tomorrow at 9 AM')?"

        # store the time and ask for the task
        time_norm = _normalize_time_text(time)
        conversation_state["waiting_for_task"] = True
        conversation_state["pending_time"] = time_norm
        return f"Sure — what do you want me to remind you about at {time_norm}?"

    # --- 7) Time-only input without LLM time (user typed "at 5pm" and LLM didn't return time) ---
    if _looks_like_time_only(raw):
        # store the normalized raw time and ask for task
        time_norm = _normalize_time_text(raw)
        conversation_state["waiting_for_task"] = True
        conversation_state["pending_time"] = time_norm
        return f"You told me the time ({time_norm}). What do you want me to remind you about at {time_norm}?"

    # --- 8) Fallback: unknown / cannot interpret ---
    return ("I can help with reminders. Try: 'Remind me to drink water at 5 PM', "
            "or say 'Show reminders'. If you say 'Remind me to <task>' I'll ask when, "
            "or say a time first like 'at 5 pm' and then tell me the task.")
