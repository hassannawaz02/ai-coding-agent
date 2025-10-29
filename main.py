import chainlit as cl
import google.generativeai as genai
import os
import json

# ✅ Load Gemini API key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("⚠️ Please set GEMINI_API_KEY in your environment variables.")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-2.5-flash")

print("✅ Gemini client configured successfully.")

# ✅ File and folder handler
def file_and_folder_handler(
        action: str,
          name: str,
            content: str = ""):
    try:
        if action == "create_file":
            with open(name, "w", encoding="utf-8") as f:
                f.write(content)
            return f"✅ File '{name}' created successfully."

        elif action == "read_file":
            with open(name, "r", encoding="utf-8") as f:
                return f.read()

        elif action == "create_folder":
            os.makedirs(name, exist_ok=True)
            return f"📁 Folder '{name}' created successfully."

        elif action == "list_files":
            files = os.listdir(name)
            return f"Files in '{name}': {', '.join(files)}"

        else:
            return "⚠️ Unknown action."
    except Exception as e:
        return f"❌ Error: {str(e)}"

# ✅ Gemini Agent Logic
async def gemini_agent(user_input: str, memory: list):
    """Simple Gemini agent with short-term memory."""
    try:
        context = "\n".join([f"User: {m['user']}\nAssistant: {m['bot']}" for m in memory[-5:]])
        prompt = f"""
You are a professional AI coding assistant.
Use logical steps and tools when needed.
Respond in this JSON format only:

{{
  "thought": "Your reasoning",
  "action": "create_file/read_file/create_folder/list_files/none",
  "name": "filename_or_folder",
  "content": "file_content_or_empty",
  "reply": "Your response to the user"
}}

Conversation so far:{context}

    User: "{user_input}"
        """

        response = model.generate_content(prompt)
        reply_text = response.text.strip()

        # Parse JSON safely
        try:
            data = json.loads(reply_text)
        except json.JSONDecodeError:
            start, end = reply_text.find("{"), reply_text.rfind("}") + 1
            data = json.loads(reply_text[start:end])

        action = data.get("action", "none")
        name = data.get("name", "")
        content = data.get("content", "")
        reply = data.get("reply", "")
        thought = data.get("thought", "")

        tool_output = ""
        if action != "none":
            tool_output = file_and_folder_handler(action, name, content)

        full_reply = f"🧠 {reply}"
        if tool_output:
                full_reply += f"\n\n🛠️ {tool_output}"

        memory.append({"user": user_input,"bot": full_reply})
        return full_reply

    except Exception as e:
        return f"⚠️ Gemini Agent Error: {str(e)}"

# ✅ Chainlit Events
memory = []

@cl.on_chat_start
async def start():
    await cl.Message(content="👋 Greetings! I’m your AI Assistant, ready to assist with coding, projects, or general queries. How can I help you today?").send()

@cl.on_message
async def handle_message(message: cl.Message):
    user_input = message.content
    result = await gemini_agent(user_input, memory)
    await cl.Message(content=result).send()

@cl.on_chat_end
async def end():
    await cl.Message(content="👋 Chat ended. Have a great day!").send()
