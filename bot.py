
import asyncio
import json
import os
import random
import time
from urllib.parse import quote

from highrise import BaseBot
from highrise.models import User


OWNER_USERNAME = "_.ghi0oo"
DATA_FILE = "music_wallet.json"
COOLDOWN = 24 * 60 * 60


class AltaFarraBot(BaseBot):

    def __init__(self):
        self.queue = []
        self.current_song = None
        self.bot_id = None
        self.wallet = {}
        self.promo_task = None
        self.load_wallet()

    def load_wallet(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    self.wallet = json.load(f)
            except Exception:
                self.wallet = {}

    def save_wallet(self):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(
                self.wallet,
                f,
                ensure_ascii=False,
                indent=2
            )

    def get_account(self, username):
        return self.wallet.setdefault(username, {
            "gold_remainder": 0,
            "credits": 0,
            "last_spin": 0
        })

    def is_owner(self, user):
        return user.username.lower().lstrip("@") == OWNER_USERNAME

    async def promo_loop(self):
        while True:
            try:
                await self.highrise.chat(
                    "🎶 ¿Quieres oír tu música favorita? "
                    "Dame 10g y recibes 3 solicitudes🎶 "
                    "!play [nombre de la canción]"
                )

                await asyncio.sleep(20)

                await self.highrise.chat(
                    "🎡 ¿Sin tikets? Usa !ruleta y gana de 1-5 "
                    "¡Buena Suerte🍀!"
                )

            except Exception as error:
                print("Error en anuncios:", error)

            await asyncio.sleep(20)

    async def on_start(self, session_metadata):
        self.bot_id = session_metadata.user_id
        print("Alta_Farra_Music está conectado.")

        if self.promo_task is None or self.promo_task.done():
            self.promo_task = asyncio.create_task(
                self.promo_loop()
            )

    async def on_tip(self, sender: User, receiver: User, tip):
        try:
            if receiver.id != self.bot_id:
                return

            amount = tip.amount

            if amount <= 0:
                return

            account = self.get_account(sender.username)

            total_gold = account["gold_remainder"] + amount
            new_credits = (total_gold // 10) * 3

            account["gold_remainder"] = total_gold % 10
            account["credits"] += new_credits

            self.save_wallet()

            await self.highrise.send_whisper(
                sender.id,
                f"🎁 ¡Gracias por enviar {amount}g! "
                f"Recibiste {new_credits} solicitudes. "
                f"Saldo: {account['credits']} solicitudes."
            )

        except Exception as error:
            print("Error procesando propina:", error)

    async def on_chat(self, user: User, message: str):
        command = message.strip()
        lower = command.lower()
        username = user.username

        if lower == "!help":
            await self.highrise.chat(
                "🎧 ALTA FARRA MUSIC\n"
                "!play nombre - Solicitar música\n"
                "!skip - Saltar canción\n"
                "!queue - Ver canciones pendientes\n"
                "!now - Ver solicitud actual\n"
                "!ruleta - Ganar tickets gratis cada 24h\n"
                "!help - Mostrar ayuda"
            )

        elif lower == "!ruleta":
            account = self.get_account(username)
            now = time.time()

            remaining = COOLDOWN - (
                now - account.get("last_spin", 0)
            )

            if remaining > 0:
                hours = int(remaining // 3600)
                minutes = int((remaining % 3600) // 60)

                await self.highrise.send_whisper(
                    user.id,
                    f"🎡 Ya jugaste. Vuelve en "
                    f"{hours}h y {minutes}min."
                )
                return

            prize = random.randint(1, 5)

            account["credits"] += prize
            account["last_spin"] = now

            self.save_wallet()

            await self.highrise.chat(
                f"🎡 ¡RULETA ALTA FARRA! "
                f"@{username} ganó {prize} tickets gratis. "
                f"¡Felicidades! 🍀"
            )

            await self.highrise.send_whisper(
                user.id,
                f"🎁 Ganaste {prize} tickets. "
                f"Saldo: {account['credits']} solicitudes."
            )

        elif lower.startswith("!play "):
            song = command[6:].strip()

            if not song:
                await self.highrise.chat(
                    "🎵 Escribe: !play nombre de canción"
                )
                return

            if not self.is_owner(user):
                account = self.get_account(username)

                if account["credits"] < 1:
                    await self.highrise.send_whisper(
                        user.id,
                        "❌ No tienes solicitudes. "
                        "Envía 10g al bot para recibir 3."
                    )
                    return

                account["credits"] -= 1
                self.save_wallet()

            self.queue.append({
                "song": song,
                "user": username
            })

            if self.current_song is None:
                self.current_song = self.queue.pop(0)

            link = (
                "https://www.youtube.com/results?search_query="
                + quote(song)
            )

            await self.highrise.chat(
                f"🎶 {song} añadida a la cola "
                f"por @{username}."
            )

            await self.highrise.chat(f"🔗 {link}")

        elif lower == "!now":
            if self.current_song:
                await self.highrise.chat(
                    f"🎵 Solicitud actual: "
                    f"{self.current_song['song']} "
                    f"- @{self.current_song['user']}"
                )
            else:
                await self.highrise.chat(
                    "🎵 No hay solicitudes actuales."
                )

        elif lower == "!queue":
            if not self.queue:
                await self.highrise.chat(
                    "📭 No hay canciones pendientes."
                )
            else:
                songs = "\n".join(
                    f"{i + 1}. {item['song']} - @{item['user']}"
                    for i, item in enumerate(self.queue[:5])
                )

                await self.highrise.chat(
                    "🎶 PRÓXIMAS CANCIONES:\n" + songs
                )

        elif lower == "!skip":
            if self.queue:
                self.current_song = self.queue.pop(0)

                await self.highrise.chat(
                    f"⏭️ Siguiente solicitud: "
                    f"{self.current_song['song']}"
                )
            else:
                self.current_song = None

                await self.highrise.chat(
                    "⏭️ No quedan canciones pendientes."
                )
