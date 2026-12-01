"""LaHave Ferry: the FastAPI app.

The routes live in app/routes/. This module puts them together and runs the
background task that checks 511 Nova Scotia every five minutes.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from app import official
from app.routes import admin, alerts, site, status


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    poller = asyncio.create_task(official.poll_forever())
    yield
    poller.cancel()
    with suppress(asyncio.CancelledError):
        await poller


app = FastAPI(title="LaHave Ferry", version="1.0.0", lifespan=lifespan)
app.include_router(status.router)
app.include_router(alerts.router)
app.include_router(admin.router)
# Last, because it answers every path the others do not.
app.include_router(site.router)
