# Agentic Voice + Chat Bot (LangGraph Multi-Agent)

## Overview
This project implements a voice-friendly, multi-agent conversational bot using **LangGraph**. It manages user verification, product recommendation, scheduling, and notifications via a modular agent architecture.

## Agents Used (Total: 7 plus 1 Supervisor)
1. **DOB Verification Agent**
2. **Conversational Benefit Agent**
3. **Card Recommendation Agent**
4. **Selection Agent**
5. **Scheduler Agent**
6. **Notification Agent**
7. **Follow-Up Agent**
- **Supervisor Agent** (orchestrator)

## Architecture
- **LangGraph** multi-agent graph with a central Supervisor managing routing.
- Voice interface using STT/TTS (e.g., Whisper, synthetic voice).
- External integrations for scheduling and notifications (email, WhatsApp).
