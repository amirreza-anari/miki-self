"""Single entrypoint for deployment.

Starts the web panel immediately (setup wizard on first run), then starts
the management bot and the self as soon as setup is complete.
"""
import asyncio
import os
import threading

from . import main as self_main
from .bots import run_anon_bot, run_group_bot
from .manager import run_manager
from .panel import serve as serve_panel
from .secrets_store import is_configured


async def supervisor():
    manager_started = False
    self_task = None
    while True:
        if is_configured():
            if not manager_started:
                manager_started = True
                asyncio.create_task(run_manager())
                asyncio.create_task(run_anon_bot())
                asyncio.create_task(run_group_bot())
                print("ربات مدیریت روشن شد.")
            if self_task is None or self_task.done():
                # Retry until the owner logs the self in from the panel.
                self_task = asyncio.create_task(self_main.main())
        await asyncio.sleep(10)


def main():
    port = int(os.environ.get("PORT", "8080"))
    threading.Thread(target=serve_panel, kwargs={"port": port},
                     daemon=True).start()
    asyncio.run(supervisor())


if __name__ == "__main__":
    main()
