
This application is a specialized Movie Discovery agent with the persona of a weary, 30-year cinema professional. 

The 3 services used in this project are:
    1- Watchmode API to help the user find where the movie is streamed.
    2- Vibe_db, this helps suggest movies based on 'vibes' (Give me a movie for a rainy Sunday afternoon.)
    3- TASTEDIVE to suggest movies that are similar (Recommend a movie that is like Interstellar.)


I processed the movie dataset by creating a combined metadata string for each movie (Title + Genre + Plot + Budget). Using OpenAI's text-embedding-3-small model, I generated embeddings for these strings and stored them in a local ChromaDB collection named vibe_db.

For both APIs a key is needed. Key will be provided through slack pivate message to graders.