import asyncio
import os
import threading
from dotenv import load_dotenv

from highrise import __main__
from highrise.__main__ import BotDefinition
from youtubezeno import SEA, start_streaming

load_dotenv("/home/container/.env")


async def main():
    room_id = "6afe6129bbbdc2068777dffe"
    token = os.getenv("HIGHRISE_TOKEN")

    if not token:
        raise ValueError("Falta HIGHRISE_TOKEN en las variables de entorno privadas.")

    bot = SEA()
    threading.Thread(target=start_streaming, args=(bot,), daemon=True).start()
    definitions = [BotDefinition(bot, room_id, token)]

    await __main__.main(definitions)


if __name__ == "__main__":
    asyncio.run(main())
