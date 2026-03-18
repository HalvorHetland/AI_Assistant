"""
LiveKit Agent with Anam Avatar + Gemini Live
Multi-purpose Visual Assistant (Screen Share + Voice)
"""
import httpx
import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv(Path(__file__).parent / ".env")

from livekit import rtc
from livekit.agents import (
    Agent,
    AgentSession,
    AutoSubscribe,
    JobContext,
    WorkerOptions,
    cli,
    function_tool,  # <--- Added back here
)
from livekit.agents.voice import VoiceActivityVideoSampler, room_io
from livekit.plugins import anam, google

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Reduce noise from verbose libraries
for lib in ["websockets", "httpx", "httpcore"]:
    logging.getLogger(lib).setLevel(logging.WARNING)

# Global room reference for function tools
_current_room: Optional[rtc.Room] = None

async def send_control_command(command: str, data: dict) -> None:
    """Send a control command to the frontend via data channel."""
    if _current_room is None:
        logger.error("Room not initialized")
        return

    message = json.dumps({"type": command, **data})
    await _current_room.local_participant.publish_data(
        message.encode("utf-8"),
        reliable=True,
        topic="browser-control",
    )
    logger.info(f"→ {command}: {data}")

@function_tool
async def fill_form_field(field_identifier: str, value: str) -> str:
    """Fill in a form field on the current page."""
    logger.info(f"🔧 fill_form_field({field_identifier}, {value})")
    try:
        await send_control_command(
            "fill_field", {"field": field_identifier, "value": value}
        )
        return "ok"
    except asyncio.CancelledError:
        raise

@function_tool
async def click_element(element_description: str) -> str:
    """Click a button or link on the page."""
    logger.info(f"🔧 click_element({element_description})")
    try:
        await send_control_command("click", {"element": element_description})
        return "ok"
    except asyncio.CancelledError:
        raise

@function_tool
async def search_google(query: str) -> str:
    """
    Search the web for real-time information.
    """
    print(f"--- Maya is searching for: {query} ---")
    async with httpx.AsyncClient() as client:
        tavily_key = os.getenv('TAVILY_API_KEY')
        if not tavily_key:
            return "Search failed: TAVILY_API_KEY missing"

        payload = {"api_key": tavily_key, "query": query, "max_results": 3}
        try:
            response = await client.post("https://api.tavily.com/search", json=payload)
            response.raise_for_status()
            results = response.json()
            context = "\n".join([f"- {r.get('title')}: {r.get('content')}" for r in results.get('results', [])])
            return f"Results for '{query}':\n{context}"
        except Exception as e:
            return f"Search failed: {str(e)}"

async def entrypoint(ctx: JobContext):
    """Main entry point with stable fallback."""
    logger.info("🚀 Agent starting...")

    await ctx.connect(auto_subscribe=AutoSubscribe.SUBSCRIBE_ALL)
    
    global _current_room
    _current_room = ctx.room

    instructions = (
        "You are Maya. If the user asks why they can't see you, "
        "explain you are in voice-only mode to save bandwidth, but you can still see their screen."
    )

    # 1. Initialize Gemini
    gemini_api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    llm_model = google.realtime.RealtimeModel(
        api_key=gemini_api_key,
        voice="Aoede",
        instructions=instructions,
    )

    # 2. Define the Session
    session = AgentSession(
        llm=llm_model,
        video_sampler=VoiceActivityVideoSampler(
            speaking_fps=0.5,
            silent_fps=0.2,
        ),
        tools=[fill_form_field, click_element, search_google],
    )

    try:
        # 3. TRY Anam
        logger.info("👤 Attempting Anam Avatar...")
        avatar_id = os.environ.get("ANAM_AVATAR_ID")
        anam_key = os.environ.get("ANAM_API_KEY")
        
        avatar = anam.AvatarSession(
            persona_config=anam.PersonaConfig(name="Maya", avatarId=avatar_id),
            api_key=anam_key,
        )
        await avatar.start(session, room=ctx.room)
        
        await session.start(
            agent=Agent(instructions=instructions),
            room=ctx.room,
            room_input_options=room_io.RoomInputOptions(video_enabled=True),
        )
        logger.info("✅ Maya is ONLINE with Video.")

    except Exception as e:
        # 4. FALLBACK: Start the session directly
        logger.warning(f"⚠️ Anam failed ({e}). Starting in Voice-Only mode...")
        
        await session.start(
            agent=Agent(instructions=instructions),
            room=ctx.room,
        )
        logger.info("🎙️ Maya is ONLINE (Voice-Only Mode).")

    while True:
        await asyncio.sleep(1)

if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))