from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.api.routes import auth, chat, admin, cron
from app.services.cron_service import start_cron_scheduler, stop_cron_scheduler

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: trigger and start background daily cron
    start_cron_scheduler()
    yield
    # Shutdown: clean up background worker
    await stop_cron_scheduler()


# Create FastAPI app
app = FastAPI(title="College Chatbot API", version="1.0.0", lifespan=lifespan)

# Add rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")
app.include_router(cron.router, prefix="/api/v1")


@app.get("/")
async def root():
    return {"message": "College Chatbot API is running", "status": "healthy"}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/api/v1/health")
async def versioned_health():
    return {"status": "ok"}
