import os
import json
import requests
from openai import OpenAI
import chromadb
from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction
from assignment_chat.prompt import return_instructions_root
from dotenv import load_dotenv

load_dotenv('.secrets')

client = OpenAI(
    base_url='https://k7uffyg03f.execute-api.us-east-1.amazonaws.com/prod/openai/v1', 
    api_key='any value',
    default_headers={"x-api-key": os.getenv('API_GATEWAY_KEY')}
)


# Service 1 
def get_streaming_providers(movie_title: str):
    api_key = os.getenv("WATCHMODE_API_KEY")
    search_url = f"https://api.watchmode.com/v1/search/?apiKey={api_key}&search_field=name&search_value={movie_title}"
    try:
        res = requests.get(search_url).json()
        if not res.get("title_results"): return "Not in the archives."
        movie_id = res["title_results"][0]["id"]
        sources_url = f"https://api.watchmode.com/v1/title/{movie_id}/sources/?apiKey={api_key}"
        sources = requests.get(sources_url).json()
        providers = list(set([s['name'] for s in sources if s['type'] == 'sub']))
        return ", ".join(providers) if providers else "Nowhere for free."
    except: return "Streaming system jammed."

# Service 2
def get_similar_movies(movie_title: str):
    api_key = os.getenv("TASTEDIVE_API_KEY")
    url = f"https://tastedive.com/api/similar?q={movie_title}&type=movies&k={api_key}"
    try:
        res = requests.get(url).json()
        recs = [item['Name'] for item in res['Similar']['Results'][:3]]
        return ", ".join(recs) if recs else "Nothing else like it."
    except: return "Recommendation engine is dusty."


# Vector Search
def search_local_movies(query: str):
    emb_fn = OpenAIEmbeddingFunction(
        api_key="any value", model_name="text-embedding-3-small",
        api_base="https://k7uffyg03f.execute-api.us-east-1.amazonaws.com/prod/openai/v1",
        default_headers={"x-api-key": os.getenv('API_GATEWAY_KEY')}
    )
    chroma_client = chromadb.PersistentClient(path="assignment_chat/vibe_db")
    collection = chroma_client.get_collection(name="movie_catalog", embedding_function=emb_fn)
    results = collection.query(query_texts=[query], n_results=2)
    return "\n".join([f"<movie_record>{doc}</movie_record>" for doc in results['documents'][0]])

# Tool Schema
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_streaming_providers",
            "description": "Find which streaming platforms a movie is on.",
            "parameters": {
                "type": "object",
                "properties": {"movie_title": {"type": "string"}},
                "required": ["movie_title"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_similar_movies",
            "description": "Find movies similar to a title the user likes.",
            "parameters": {
                "type": "object",
                "properties": {"movie_title": {"type": "string"}},
                "required": ["movie_title"]
            }
        }
    }
]

# Chat
def movie_chat_logic(message: str, history: list):
    messages = [{"role": "system", "content": return_instructions_root()}]
    if history:
        messages.extend(history[-10:])
    messages.append({"role": "user", "content": message})

    response = client.chat.completions.create(
        model='gpt-4o-mini',
        messages=messages,
        tools=tools,
        tool_choice="auto"
    )
    
    response_message = response.choices[0].message
    tool_calls = response_message.tool_calls

    context_data = ""

    if tool_calls:
        for tool_call in tool_calls:
            function_name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)
            
            if function_name == "get_streaming_providers":
                context_data = f"Streaming info for {args['movie_title']}: {get_streaming_providers(args['movie_title'])}"
            elif function_name == "get_similar_movies":
                context_data = f"Recommendations for {args['movie_title']}: {get_similar_movies(args['movie_title'])}"
    
    else:
        context_data = search_local_movies(message)

    final_messages = [
        {"role": "system", "content": return_instructions_root()},
    ]
    if history: final_messages.extend(history[-10:])
    
    final_messages.append({
        "role": "user", 
        "content": f"CONTEXT FROM ARCHIVES:\n{context_data}\n\nUSER REQUEST: {message}"
    })

    final_response = client.chat.completions.create(
        model='gpt-4o-mini',
        messages=final_messages
    )
    
    return final_response.choices[0].message.content