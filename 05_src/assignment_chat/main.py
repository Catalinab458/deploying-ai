import gradio as gr
import os
from dotenv import load_dotenv
from assignment_chat.app import movie_chat_logic

load_dotenv('.secrets')


demo = gr.ChatInterface(
    fn=movie_chat_logic,
    title="messages",
    description="I've been in this booth for 30 years. Ask me for a movie vibe or where to stream something.",
    type="messages"
)

if __name__ == "__main__":
    demo.launch()