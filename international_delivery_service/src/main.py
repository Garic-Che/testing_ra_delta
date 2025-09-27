import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import ORJSONResponse
from fastapi_limiter import FastAPILimiter

from api.v1 import deliveries, health
from core.config import settings
from db.redis import init_redis, init_limiter_redis
from db.rabbitmq import init_rabbitmq


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        # Код, выполняемый при запуске приложения
        app.state.cache_engine = await init_redis()
        app.state.rabbitmq_engine = await init_rabbitmq()

        limiter_redis = await init_limiter_redis()
        await FastAPILimiter.init(limiter_redis)
        yield
    except Exception as e:
        logging.error(f"Lifespan error: {e}")
        raise
    finally:
        await FastAPILimiter.close()
        # Код, выполняемый при завершении работы приложения
        if hasattr(app.state, "cache_engine"):
            await app.state.cache_engine.close()
        if hasattr(app.state, "rabbitmq_engine"):
            await app.state.rabbitmq_engine.close()


app = FastAPI(
    title=settings.project_name,
    description=settings.project_description,
    version=settings.project_version,
    docs_url="/api/v1/delivery/openapi",
    openapi_url="/api/v1/delivery/openapi.json",
    default_response_class=ORJSONResponse,
    lifespan=lifespan,
)


app.include_router(
    deliveries.router, prefix="/api/v1/delivery", tags=["deliveries"]
)
app.include_router(
    health.router, prefix="/api/v1/delivery/health", tags=["health"]
)
