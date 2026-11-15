from fastapi import FastAPI

from src.api.admin import admin
from src.api.routers import router

app = FastAPI()
app.include_router(router)

admin.mount_to(app)
