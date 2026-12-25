import logging
from datetime import timedelta

from arq import cron
from arq.connections import RedisSettings

from app.core.config import settings
from app.core.db import async_session_maker
from app.crud import call_crud, insight_crud, transcript_crud
from app.models import CallStatus
from app.services.analysis import analysis_service
from app.services.transcription import transcription_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def process_call(ctx: dict, call_id: int) -> dict:
    """
    Main job function that processes a call through the full pipeline of:

    1. Transcribe call
    2. Analyze call
    3. Store insights

    Args:
        ctx: ARQ context
        call_id: ID of the call to process

    Returns:
        dict with processing result
    """
    logger.info(f"Starting processing for call_id={call_id}")

    async with async_session_maker() as session:
        # Get the call record
        call = await call_crud.get(session, id=call_id)

        if call is None:
            logger.error(f"Call not found: {call_id}")
            return {"status": "error", "message": "Call not found"}

        try:
            ### Transcription
            logger.info(f"[Call {call_id}] Starting transcription")
            await call_crud.update_status(
                session, call=call, status=CallStatus.TRANSCRIBING
            )

            result = await transcription_service.transcribe(call.file_path)

            # Store transcripts in database
            utterances = [
                {
                    "speaker": seg.speaker,
                    "text": seg.text,
                    "start_time": seg.start_time,
                    "end_time": seg.end_time,
                    "confidence": seg.confidence,
                }
                for seg in result.segments
            ]

            await transcript_crud.create_many(
                session, call_id=call_id, utterances=utterances
            )

            # Update call with duration
            await call_crud.update_status(
                session,
                call=call,
                status=CallStatus.TRANSCRIBED,
                duration_seconds=result.duration_seconds,
            )
            logger.info(
                f"[Call {call_id}] Transcription complete: {len(result.segments)} segments"
            )

            ### Analysis
            logger.info(f"[Call {call_id}] Starting analysis")
            await call_crud.update_status(
                session, call=call, status=CallStatus.ANALYZING
            )

            analysis_result = await analysis_service.analyze(result.full_text)

            # Store insights in database
            insights_data = [
                {
                    "insight_type": insight.insight_type,
                    "content": insight.content,
                    "confidence": insight.confidence,
                    "extra_data": insight.extra_data,
                }
                for insight in analysis_result.insights
            ]

            await insight_crud.create_many(
                session, call_id=call_id, insights=insights_data
            )

            # Mark as completed
            await call_crud.update_status(
                session, call=call, status=CallStatus.COMPLETED
            )
            logger.info(
                f"[Call {call_id}] Analysis complete: {len(analysis_result.insights)} insights"
            )

            return {
                "status": "success",
                "call_id": call_id,
                "transcripts": len(result.segments),
                "insights": len(analysis_result.insights),
            }

        except Exception as e:
            logger.exception(f"[Call {call_id}] Processing failed: {e}")

            # Update call status to failed
            await call_crud.update_status(
                session,
                call=call,
                status=CallStatus.FAILED,
                error_message=str(e),
            )

            return {
                "status": "error",
                "call_id": call_id,
                "message": str(e),
            }


async def startup(ctx: dict) -> None:
    """Called when worker starts up."""
    logger.info("Worker starting up...")


async def shutdown(ctx: dict) -> None:
    """Called when worker shuts down."""
    logger.info("Worker shutting down...")


class WorkerSettings:
    """ARQ worker settings."""

    functions = [process_call]
    on_startup = startup
    on_shutdown = shutdown

    redis_settings = RedisSettings.from_dsn(settings.REDIS_URL)

    # Job settings
    max_jobs = 5  # Max concurrent jobs
    job_timeout = timedelta(minutes=30)  # Max time for a single job
    keep_result = timedelta(hours=24)  # How long to keep job results
    health_check_interval = timedelta(seconds=30)

    # Retry settings
    max_tries = 3
    retry_jobs = True
