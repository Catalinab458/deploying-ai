import pandas as pd
import ast
import os
import chromadb
from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction
from dotenv import load_dotenv


load_dotenv('.secrets')

api_key = os.getenv("API_GATEWAY_KEY")

# Setup ChromaDB with Persistent Storage
chroma_client = chromadb.PersistentClient(path="assignment_chat/vibe_db")

# Define Embedding Function 
emb_fn = OpenAIEmbeddingFunction(
    api_key="any value", 
    model_name="text-embedding-3-small",
    api_base="https://k7uffyg03f.execute-api.us-east-1.amazonaws.com/prod/openai/v1",
    default_headers={"x-api-key": api_key}
)

collection = chroma_client.get_or_create_collection(
    name="movie_catalog", 
    embedding_function=emb_fn
)

def prepare_data(file_path):
    df = pd.read_csv(file_path)
    
    df = df.drop_duplicates(subset=['id'])
    # Cleaning genres 
    def clean_genres(x):
        try:
            return ", ".join([g['name'] for g in ast.literal_eval(x)])
        except:
            return "Unknown"

    df['clean_genres'] = df['genres'].apply(clean_genres)
    
    # Enrichment
    df['enriched_text'] = (
        "Title: " + df['title'].fillna('Unknown') + 
        ". Genres: " + df['clean_genres'] + 
        ". Budget: $" + df['budget'].astype(str) + 
        ". Plot: " + df['overview'].fillna('')
    )
    return df

if __name__ == "__main__":
    print("🎬 Starting ingestion...")
    df = prepare_data("assignment_chat/movies_metadata.csv")

    # Using all exceeds the size limit to upload to GitHub
    df = df.head(10000) 
   
    # Process in batches of 100 
    batch_size = 100
    for i in range(0, len(df), batch_size):
        batch_df = df.iloc[i : i + batch_size]
        
        collection.add(
            ids=batch_df['id'].astype(str).tolist(),
            documents=batch_df['enriched_text'].tolist(),
            metadatas=[{"title": str(t)} for t in batch_df['title'].tolist()]
        )
  
  