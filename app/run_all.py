"""Single entrypoint for deployment.

Starts the web panel immediately (setup wizard on first run), then starts
the management bot and the self as soon as setup is complete.
"""
import asyncio
import os
import threading

from . import main as self_main
from .manager import run_manager
from .panel import serve as serve_panel
from .secrets_store import is_configured


async def supervisor():
    started = False
    while True:
        if is_configured() and not started:
            started = True
            asyncio.create_task(run_manager())
            asyncio.create_task(self_main.main())
            print("راه‌اندازی کامل شد؛ ربات مدیریت و سلف روشن شدن.")
        await asyncio.sleep(3)


def main():
    port = int(os.environ.get("PORT", "8080"))
    threading.Thread(target=serve_panel, kwargs={"port": port},
                     daemon=True).start()
    asyncio.run(supervisor())


if __name__ == "__main__":
    main()
