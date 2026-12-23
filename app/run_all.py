"""Single entrypoint: panel immediately, then manager/self/bots.

Supervisor keeps references to every task and restarts any that finish,
logging exceptions instead of silently losing them.
"""
import asyncio
import os
import threading
import traceback

from . import main as self_main
from .bots import run_anon_bot, run_group_bot
from .manager import run_manager
from .panel import serve as serve_panel
from .secrets_store import is_configured, load_secrets


def _spawn(coro, name):
    task = asyncio.create_task(coro, name=name)

    def done(t):
        if t.cancelled():
            print(f"[{name}] لغو شد.")
        elif t.exception():
            print(f"[{name}] خطا:")
            traceback.print_exception(t.exception())
        else:
            print(f"[{name}] تمام شد.")
    task.add_done_callback(done)
    return task


async def supervisor():
    tasks = {}
    factories = {
        "manager": run_manager,
        "anon": run_anon_bot,
        "group": run_group_bot,
        "self": self_main.main,
    }
    while True:
        if is_configured():
            secrets = load_secrets() or {}
            active = {"manager", "self"}
            if secrets.get("anon_bot_token"):
                active.add("anon")
            if secrets.get("group_bot_token"):
                active.add("group")
            for name, factory in factories.items():
                if name not in active:
                    continue
                task = tasks.get(name)
                if task is None or task.done():
                    tasks[name] = _spawn(factory(), name)
        await asyncio.sleep(10)


def main():
    port = int(os.environ.get("PORT", "8080"))
    threading.Thread(target=serve_panel, kwargs={"port": port},
                     daemon=True).start()
    asyncio.run(supervisor())


if __name__ == "__main__":
    main()
