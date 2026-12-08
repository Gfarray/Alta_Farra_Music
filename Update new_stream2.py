
from highrise import BaseBot
from highrise.models import User
from urllib.parse import quote


class AltaFarraBot(BaseBot):

    def __init__(self):
        self.queue = []
        self.current_song = None

    async def on_start(self, session_metadata):
        print("Alta_Farra_Music está conectado.")

    async def on_chat(self, user: User, message: str):
        command = message.strip()
        lower = command.lower()

        if lower == "!help":
            await self.highrise.chat(
                "🎧 ALTA FARRA MUSIC\n"
                "!play nombre - Solicitar música\n"
                "!skip - Pasar a la siguiente\n"
                "!queue - Ver la cola\n"
                "!now - Canción actual\n"
                "!help - Ver comandos"
            )

        elif lower.startswith("!play "):
            song = command[6:].strip()

            if not song:
                await self.highrise.chat(
                    "🎵 Escribe el nombre: !play nombre de canción"
                )
                return

            self.queue.append({
                "song": song,
                "user": user.username
            })

            if self.current_song is None:
                self.current_song = self.queue.pop(0)

            link = "https://www.youtube.com/results?search_query=" + quote(song)

            await self.highrise.chat(
                f"🎶 {song} fue añadida a la cola por @{user.username}."
            )
            await self.highrise.chat(f"🔗 Búscala aquí: {link}")

        elif lower == "!now":
            if self.current_song:
                await self.highrise.chat(
                    f"🎵 Ahora: {self.current_song['song']} "
                    f"- solicitada por @{self.current_song['user']}"
                )
            else:
                await self.highrise.chat("🎵 No hay música seleccionada.")

        elif lower == "!queue":
            if not self.queue:
                await self.highrise.chat("📭 No hay canciones pendientes.")
            else:
                songs = "\n".join(
                    f"{i + 1}. {item['song']} - @{item['user']}"
                    for i, item in enumerate(self.queue[:5])
                )
                await self.highrise.chat("🎶 PRÓXIMAS CANCIONES:\n" + songs)

        elif lower == "!skip":
            if self.queue:
                self.current_song = self.queue.pop(0)
                await self.highrise.chat(
                    f"⏭️ Siguiente canción: {self.current_song['song']}"
                )
            else:
                self.current_song = None
                await self.highrise.chat(
                    "⏭️ No quedan canciones en la cola."
                )


