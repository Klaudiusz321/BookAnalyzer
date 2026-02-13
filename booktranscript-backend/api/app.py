from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from configs import settings

from api.endpoint import ingest
from api.endpoint import jobs
from  api.endpoint import health
from api.endpoint import activities
from api.endpoint import chat
from api.endpoint import books
from api.endpoint import chapters
from api.endpoint import account

app = FastAPI(title=settings.APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: w PROD podmień na domenę frontu
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ingest.router)
app.include_router(jobs.router)
app.include_router(health.router)
app.include_router(activities.router)
app.include_router(chat.router)
app.include_router(books.router)
app.include_router(chapters.router)
app.include_router(account.router)
