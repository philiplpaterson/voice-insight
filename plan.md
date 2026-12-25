# Project: "VoiceInsight" - Voice-First Sales Call Intelligence **
Goal: Build a working prototype that demonstrates mastery of Rilla's core technical challenges using their actual tech stack.

## The Demo Flow
1. User uploads audio file of a sales call (or records one)
2. System transcribes with speaker diarization
3. Real-time processing pipeline extracts insights
4. Voice-first interface - user can ask questions about the call via voice
5. Search across multiple calls
6. Display insights in clean UI

## Why this works

* Touches almost every piece of Rilla's stack
* Solves their actual problems (noisy audio, speaker separation, voice interface)
* Shows you can ship end-to-end
* Demonstrates AI/ML chops, not just API integration


## Tech Stack (Matching Rilla's)
### Backend:
* Python + FastAPI (their primary stack)
* PostgreSQL (their DB)
* Redis (for caching, task queue)
* S3/local storage (audio files)

### AI/ML:

* OpenAI Whisper API or AssemblyAI (transcription + diarization)
* OpenAI GPT-4 or Claude API (analysis + voice interface)
* LiteLLM (abstraction layer - they use this!)

### Frontend:

* TypeScript + React (their stack)
* Simple, clean UI (don't overinvest here)

### Infrastructure:

* Docker (containerization)