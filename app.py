from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pydantic import BaseModel
from rag import FAQAgent

# Keep the agent reference global so routes can access it
agent = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global agent
    # Load FAQAgent at startup
    agent = FAQAgent(verbose=False)
    yield
    # Close database connection at shutdown
    if agent:
        agent.close()

app = FastAPI(
    title="EClinic FAQ API",
    description="REST API backend for EClinic FAQ QA System using RAG.",
    version="1.0.0",
    lifespan=lifespan,
)

# Enable CORS for frontend applications (adjust allow_origins as needed in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    question: str

class QueryResponse(BaseModel):
    answer: str

@app.post("/api/ask", response_model=QueryResponse)
async def ask_faq(request: QueryRequest):
    """
    Submit a question to the FAQ RAG system and receive a clean, compiled answer.
    """
    answer = agent.get_answer(request.question)
    return QueryResponse(answer=answer)

@app.get("/health")
async def health_check():
    """
    Basic health check endpoint.
    """
    return {"status": "ok"}
