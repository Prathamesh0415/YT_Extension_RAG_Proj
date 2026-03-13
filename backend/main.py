from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from youtube_transcript_api import YouTubeTranscriptApi
from dotenv import load_dotenv
import os

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    video_id: str
    question: str

processed_videos = set()
vector_store = Chroma(embedding_function=OpenAIEmbeddings(), persist_directory="./chroma_db")

def process_video(video_id: str):
    try:
        fetched_transcript = YouTubeTranscriptApi().fetch(video_id)
        transcript_list = fetched_transcript.to_raw_data()
        full_text = " ".join([item['text'] for item in transcript_list])

        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        chunks = text_splitter.split_text(full_text)

        metadatas = [{"video_id": video_id} for _ in chunks]
        vector_store.add_texts(texts=chunks, metadatas=metadatas)
        
        processed_videos.add(video_id)
        print(f"Successfully processed video: {video_id}")
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not process transcript: {str(e)}")


@app.post("/chat")
async def chat_with_video(request: ChatRequest):
    if request.video_id not in processed_videos:
        process_video(request.video_id)

    retriever = vector_store.as_retriever(
        search_kwargs={'filter': {'video_id': request.video_id}, 'k': 4}
    )

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)
    prompt = PromptTemplate.from_template(
        "You are a helpful assistant answering questions about a YouTube video. "
        "Use the following transcript excerpts to answer the user's question. "
        "If the answer isn't in the transcript, say you don't know.\n\n"
        "Transcript Excerpts: {context}\n\n"
        "Question: {question}\n\n"
        "Answer:"
    )

    def format_docs(docs):
        return "\n\n".join(doc.page_content for doc in docs)
        
    rag_chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )

    try:
        answer = rag_chain.invoke(request.question)
        return {"answer": answer}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))