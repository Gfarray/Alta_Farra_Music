
import asyncio
import os

from highrise import __main__
from highrise.__main__ import BotDefinition
from bot import AltaFarraBot


async def main():
    room_id = "6afe6129bbbdc2068777dffe"

    token = os.getenv("HIGHRISE_TOKEN")

    if not token:
        raise ValueError("Falta configurar HIGHRISE_TOKEN")

    bot = AltaFarraBot()
    definitions = [BotDefinition(bot, room_id, token)]

    await __main__.main(definitions)


if __name__ == "__main__":
    asyncio.run(main())


