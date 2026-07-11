import asyncio
import threading
import json
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
from loguru import logger

# ---------------------------------------------------------
# HTTP Schemas
# ---------------------------------------------------------
class PromptRequest(BaseModel):
    text: str


# ---------------------------------------------------------
# WebSocket Connection Manager
# ---------------------------------------------------------
class ConnectionManager:
    """
    Manages active loopback WebSocket connections.
    """

    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.debug(f"New WebSocket client connected. Active count: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.debug(f"WebSocket client disconnected. Active count: {len(self.active_connections)}")

    async def broadcast(self, message: str) -> None:
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"WebSocket broadcast error: {e}")


manager = ConnectionManager()

# ---------------------------------------------------------
# FastAPI App Setup
# ---------------------------------------------------------
app = FastAPI(title="NOVA Local API Server", version="0.1.0")

# Restrict CORS to localhost to protect OS interfaces from malicious web scripts
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost", "http://127.0.0.1", "http://localhost:*", "http://127.0.0.1:*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Reference to the main CLI/Core application instance for routing queries
_core_app: Any = None

@app.post("/api/prompt")
async def process_prompt(request: PromptRequest) -> Dict[str, Any]:
    """
    Process natural language command prompts.
    """
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Prompt text cannot be empty.")

    logger.info(f"API Prompt Request received: '{request.text}'")

    if _core_app and hasattr(_core_app, "router"):
        try:
            # Synchronously or asynchronously execute command routing
            response = _core_app.router.route(request.text)
            
            # Broadcast prompt event to active UI clients
            event = {"topic": "ui.console_log", "data": {"user": request.text, "assistant": response}}
            await manager.broadcast(json.dumps(event))
            
            return {"success": True, "response": response}
        except Exception as e:
            logger.error(f"Core app failed to route API prompt: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    return {"success": False, "response": "Core application routing context is not active."}

@app.get("/api/status")
async def get_status() -> Dict[str, Any]:
    """
    Query active system status metrics.
    """
    return {
        "status": "online",
        "core_active": _core_app is not None,
        "active_socket_clients": len(manager.active_connections)
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    """
    WebSocket endpoint for real-time status and console streams.
    """
    await manager.connect(websocket)
    try:
        # Hello handshake
        await websocket.send_text(json.dumps({"topic": "system.status", "data": {"state": "connected"}}))
        while True:
            # Maintain connection, wait for client messages
            data = await websocket.receive_text()
            logger.debug(f"WS client sent data: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WS connection error: {e}")
        manager.disconnect(websocket)


# ---------------------------------------------------------
# Background Uvicorn Thread Controller
# ---------------------------------------------------------
class APIServerThread(threading.Thread):
    """
    Background Thread executing the Uvicorn/FastAPI server loop.
    Decoupled to run alongside Tkinter main loops.
    """

    def __init__(self, host: str = "127.0.0.1", port: int = 8000, core_app: Any = None) -> None:
        super().__init__(daemon=True, name="APIServerThread")
        self.host = host
        self.port = port
        global _core_app
        _core_app = core_app
        self.server: Optional[uvicorn.Server] = None

    def run(self) -> None:
        # Create a new asyncio loop for this background thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        config = uvicorn.Config(
            app=app,
            host=self.host,
            port=self.port,
            log_level="warning",
            loop="asyncio"
        )
        self.server = uvicorn.Server(config)
        logger.info(f"Starting API local server on http://{self.host}:{self.port}...")
        loop.run_until_complete(self.server.serve())

    def stop(self) -> None:
        """
        Signal the uvicorn server to stop.
        """
        if self.server:
            self.server.should_exit = True
            logger.info("Signaled API local server to stop.")
