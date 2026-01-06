from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv
import os

from livekit.api import AccessToken, VideoGrants

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class JoinRoomRequest(BaseModel):
    room_name: str
    user_name: str

# Serve frontend
@app.get("/")
def serve_frontend():
    return FileResponse("index.html")

# Token API
@app.post("/join-room")
def join_room(data: JoinRoomRequest):
    token = (
        AccessToken(
            os.getenv("LIVEKIT_API_KEY"),
            os.getenv("LIVEKIT_API_SECRET"),
        )
        .with_identity(data.user_name)
        .with_grants(
            VideoGrants(
                room_join=True,
                room=data.room_name,
                can_publish=True,
                can_subscribe=True,
            )
        )
    )

    return {
        "token": token.to_jwt(),
        "url": os.getenv("LIVEKIT_URL"),
    }
