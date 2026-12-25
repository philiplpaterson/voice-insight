import logging

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings

from app.core.config import settings

logger = logging.getLogger(__name__)

# Global redis pool for enqueueing jobs
_redis_pool: ArqRedis | None = None


async def get_redis_pool() -> ArqRedis:
    """Get or create the Redis connection pool."""
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = await create_pool(
            RedisSettings.from_dsn(settings.REDIS_URL)
        )
    return _redis_pool


async def close_redis_pool() -> None:
    """Close the Redis connection pool."""
    global _redis_pool
    if _redis_pool is not None:
        _redis_pool.aclose()
        _redis_pool = None


async def enqueue_call_processing(call_id: int) -> str | None:
    """
    Enqueue a call for background processing.
    """
    try:
        pool = await get_redis_pool()
        job = await pool.enqueue_job("process_call", call_id)
        if job:
            logger.info(f"Enqueued job {job.job_id} for call_id={call_id}")
            return job.job_id
        return None
    except Exception as e:
        logger.error(f"Failed to enqueue job for call_id={call_id}: {e}")
        return None
