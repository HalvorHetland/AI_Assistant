# Maya: General-Purpose Visual AI Assistant (Anam + LiveKit + Gemini)

## Overview
This project is an evolution of the [Anam LiveKit Onboarding Demo](https://github.com/anam-org/anam-livekit-demo). While the original was designed for form-filling onboarding, this version has been transformed into a **General-Purpose Visual Assistant**.

Maya is an AI companion that doesn't just talk—she **sees**. By combining Anam's high-fidelity digital humans with Gemini's multimodal vision capabilities, Maya can provide real-time feedback on your screen, help you debug code, assist with creative tasks, or simply act as a conversational partner who understands your visual context.

## 🧠 What's New in This Version
- **Full-Screen Immersive UI**: Removed the split-screen onboarding form to provide a 100% focused experience with the avatar.
- **General Intelligence**: The agent logic has been detached from specific forms. Maya now uses Gemini 2.0/2.5 Flash to react to *any* visual input.
- **Multi-Source Vision**: Supports both **Screen Sharing** (for technical help) and **Webcam** (for face-to-face interaction).
- **Streamlined UX**: A simplified "one-click" entry point that bypasses the complex onboarding flow.

## ✨ Key Features
- 👤 **Anam Avatar**: Photorealistic visual presence with low-latency lip-sync.
- 👁️ **Multimodal Vision**: Powered by Gemini Live, allowing the AI to "watch" your screen or camera.
- 🎙️ **Natural Turn-Taking**: Advanced Voice Activity Detection (VAD) for fluid, human-like interruption handling.
- 🛠️ **Functional Tools**: Maya can still interact with the browser (clicking elements, scrolling) if integrated with the proper frontend hooks.

## 🚀 Getting Started

### 1. Prerequisites
- **LiveKit Cloud**: API Key, Secret, and URL ([Sign up here](https://livekit.io))
- **Anam AI**: API Key and a Persona ID ([Dashboard](https://dashboard.anam.dev))
- **Google AI Studio**: Gemini API Key ([Get it here](https://aistudio.google.com/))

### 2. Frontend Setup (Next.js)
```bash
pnpm install
pnpm dev
```
The frontend is configured to run at `http://localhost:3000`. It provides a minimalist interface focused entirely on the LiveKit room and the Anam video stream.

### 3. Agent Setup (Python)
The "brain" of the assistant runs in Python.
```bash
cd agent
python -m venv venv
source venv/bin/activate # Windows: venv\Scripts\activate
pip install -r requirements.txt
python agent.py dev
```

### 4. Configuration
Customize your assistant's personality and UI in `app-config.ts`:
```ts
export const APP_CONFIG_DEFAULTS = {
  pageTitle: 'Maya Visual Assistant',
  agentName: 'Maya',
  supportsScreenShare: true,
  supportsVideoInput: true,
  startButtonText: 'Start Session',
};
```

## 🏗️ Architecture
- **Frontend**: Next.js 15, Tailwind CSS, LiveKit Components.
- **Backend Agent**: Python LiveKit Agents SDK.
- **Avatar**: Anam AI (Persona streaming via LiveKit).
- **Reasoning/Vision**: Google Gemini 2.0/2.5 Flash.

## 🙏 Credits & Inspiration
This project was inspired by and built upon the [Anam LiveKit Onboarding Demo](https://github.com/anam-org/anam-livekit-demo). We have modified the original's structured onboarding flow into a flexible, open-ended visual assistant to showcase the broader potential of Anam and Gemini working together.

---
Built with [LiveKit](https://livekit.io), [Anam](https://anam.ai), and [Gemini](https://deepmind.google/technologies/gemini/).
```