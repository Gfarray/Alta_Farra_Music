import asyncio
import os
from dotenv import load_dotenv

from highrise import __main__
from highrise.__main__ import BotDefinition
from bot import AltaFarraBot

load_dotenv("/home/container/.env")


async def main():
    room_id = os.getenv("HIGHRISE_ROOM_ID", "6afe6129bbbdc2068777dffe")
    token = os.getenv("HIGHRISE_TOKEN")

    if not token:
        raise ValueError("Falta configurar HIGHRISE_TOKEN en las variables privadas.")

    bot = AltaFarraBot()
    definitions = [BotDefinition(bot, room_id, token)]
    await __main__.main(definitions)


if __name__ == "__main__":
    asyncio.run(main())
