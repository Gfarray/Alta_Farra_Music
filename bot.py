
from highrise import BaseBot
from highrise.models import User


class AltaFarraBot(BaseBot):

    async def on_start(self, session_metadata):
        print("Alta_Farra_Music está conectado.")

    async def on_chat(self, user: User, message: str):
        command = message.strip().lower()

        if command == "/hola":
            await self.highrise.chat(
                f"¡Hola, {user.username}! 🎶 Bienvenido a Alta_Farra_Music."
            )

        elif command in ["/help", "/comandos"]:
            await self.highrise.chat(
                "🎧 ALTA_FARRA_MUSIC\n"
                "/hola - Saludar\n"
                "/info - Información del bot\n"
                "/ping - Comprobar conexión\n"
                "/comandos - Ver comandos"
            )

        elif command == "/info":
            await self.highrise.chat(
                "🎵 Soy Alta_Farra_Music, tu bot musical de HIGHRISE."
            )

        elif command == "/ping":
            await self.highrise.chat(
                "🏓 ¡PONG! Alta_Farra_Music está activo."
            )

