"""
LiveKit Agent with Anam Avatar + Gemini Live
Multi-purpose Visual Assistant (Screen Share + Voice)
"""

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
    function_tool,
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

async def entrypoint(ctx: JobContext):
    """Main entry point for the agent."""
    logger.info("🚀 Agent starting...")

    await ctx.connect(auto_subscribe=AutoSubscribe.SUBSCRIBE_ALL)
    logger.info(f"✅ Connected to room: {ctx.room.name}")

    global _current_room
    _current_room = ctx.room

    # NEW: General Purpose Assistant Instructions
    instructions = (
        "You are Maya, a highly observant and helpful AI assistant. "
        "You can see the user's screen share and hear their voice.\n\n"
        "YOUR MISSION:\n"
        "- Help the user with WHATEVER is on their screen.\n"
        "- If they are coding, help them find bugs.\n"
        "- If they are filling a form, use 'fill_form_field'.\n"
        "- If they need to navigate, use 'click_element'.\n"
        "- If they are just browsing, chat with them about what you see.\n\n"
        "Be proactive. If you see an error message or something interesting, point it out."
    )

    try:
        # Load credentials
        anam_api_key = os.environ.get("ANAM_API_KEY")
        gemini_api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        avatar_id = os.environ.get("ANAM_AVATAR_ID")

        if not all([anam_api_key, gemini_api_key, avatar_id]):
            raise ValueError("Missing API Keys or Avatar ID in .env file")

        # Create Gemini Live model
        llm = google.realtime.RealtimeModel(
            api_key=gemini_api_key,
            voice="Aoede",
            instructions=instructions,
        )

        # Create Anam Avatar session
        avatar = anam.AvatarSession(
            persona_config=anam.PersonaConfig(name="Maya", avatarId=avatar_id),
            api_key=anam_api_key,
        )

        # Create agent session with vision settings
        session = AgentSession(
            llm=llm,
            video_sampler=VoiceActivityVideoSampler(
                speaking_fps=0.5,  # Sample more often for general help
                silent_fps=0.2,
            ),
            tools=[fill_form_field, click_element],
        )

        # Start everything
        await avatar.start(session, room=ctx.room)
        await session.start(
            agent=Agent(instructions=instructions),
            room=ctx.room,
            room_input_options=room_io.RoomInputOptions(video_enabled=True),
        )

        logger.info("✅ Agent ready - Listening and Watching...")
        while True:
            await asyncio.sleep(1)

    except Exception as e:
        logger.error(f"Failed to start: {e}")
        raise

if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))