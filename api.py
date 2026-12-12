
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent.workflow import pharma_app

app = FastAPI(
    title="Pharma AI Agent API",
    description="Educational pharmaceutical information assistant",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str


@app.get("/")
def home():
    return {
        "status": "running",
        "message": "Pharma AI Agent API is working"
    }


@app.post("/chat")
def chat(request: ChatRequest):

    initial_state = {
        "user_query": request.message,
        "condition_name": None,
        "condition_information": None,
        "complications": None,
        "medicines": None,
        "safety_information": None,
        "emergency_information": None,
        "database_context": {},
        "query_intent": None,
        "emergency_detected": False,
        "information_found": False,
        "final_response": None
    }

    result = pharma_app.invoke(initial_state)

    return {
        "response": result.get("final_response")
    }
