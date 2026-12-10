import asyncio
import json
import os
import random
import time
from pathlib import Path

from highrise import BaseBot
from highrise.models import User

DATA_FILE = Path("alta_farra_data.json")
DEFAULT_OWNER = "_.ghi0oo"
GOLD_PER_REWARD = 10
CREDITS_PER_REWARD = 3
ROULETTE_COOLDOWN = 24 * 60 * 60


def clean_username(value):
    return str(value).strip().lstrip("@").lower()


class AltaFarraBot(BaseBot):
    """Bot social y de administración de HIGHRISE. No incluye funciones musicales."""

    def __init__(self):
        self.data = {"users": {}, "vip": {}}
        self.bot_id = None
        self.admins = {
            clean_username(name)
            for name in os.getenv("ADMIN_USERNAMES", DEFAULT_OWNER).split(",")
            if name.strip()
        }
        self.load_data()

    def load_data(self):
        if DATA_FILE.exists():
            try:
                with DATA_FILE.open("r", encoding="utf-8") as file:
                    loaded = json.load(file)
                if isinstance(loaded, dict):
                    self.data.update(loaded)
            except (OSError, json.JSONDecodeError) as error:
                print(f"No se pudieron cargar los datos: {error}")

        # Migración de saldos del bot anterior, si existe el archivo.
        old_file = Path("music_wallet.json")
        if old_file.exists() and not self.data.get("users"):
            try:
                with old_file.open("r", encoding="utf-8") as file:
                    old_wallet = json.load(file)
                for username, old_account in old_wallet.items():
                    self.data["users"][clean_username(username)] = {
                        "credits": int(old_account.get("credits", 0)),
                        "last_spin": float(old_account.get("last_spin", 0)),
                        "gold_remainder": int(old_account.get("gold_remainder", 0)),
                    }
            except (OSError, ValueError, json.JSONDecodeError) as error:
                print(f"No se pudo migrar el saldo anterior: {error}")
        self.save_data()

    def save_data(self):
        temporary = DATA_FILE.with_suffix(".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(self.data, file, ensure_ascii=False, indent=2)
        temporary.replace(DATA_FILE)

    def account(self, username):
        key = clean_username(username)
        return self.data.setdefault("users", {}).setdefault(
            key, {"credits": 0, "last_spin": 0, "gold_remainder": 0}
        )

    def is_admin(self, user):
        return clean_username(user.username) in self.admins

    def vip_active(self, username):
        expires = self.data.setdefault("vip", {}).get(clean_username(username), 0)
        return float(expires) > time.time()

    async def say(self, message):
        await self.highrise.chat(message)

    async def whisper(self, user_id, message):
        await self.highrise.send_whisper(user_id, message)

    async def on_start(self, session_metadata):
        self.bot_id = session_metadata.user_id
        print("Alta_Farra_Music está conectado (modo social, sin música).")
        await self.say("✨ ¡Alta_Farra_Music está en línea! Escribe !help para ver los comandos.")

    async def on_tip(self, sender: User, receiver: User, tip):
        try:
            if receiver.id != session_metadata_user_id(self):
                return
            amount = int(tip.amount)
            if amount <= 0:
                return
            account = self.account(sender.username)
            total = int(account.get("gold_remainder", 0)) + amount
            earned = (total // GOLD_PER_REWARD) * CREDITS_PER_REWARD
            account["gold_remainder"] = total % GOLD_PER_REWARD
            account["credits"] = int(account.get("credits", 0)) + earned
            self.save_data()
            await self.whisper(
                sender.id,
                f"🎁 ¡Gracias por {amount}g! Recibiste {earned} créditos. "
                f"Saldo actual: {account['credits']}."
            )
        except Exception as error:
            print(f"Error procesando propina: {error}")

    async def on_chat(self, user: User, message: str):
        text = message.strip()
        if not text.startswith("!"):
            return

        parts = text.split()
        command = parts[0].lower()
        args = parts[1:]
        username = clean_username(user.username)

        if command == "!help":
            await self.say(
                "📘 COMANDOS ALTA FARRA\n"
                "!wallet - Consultar tus créditos\n"
                "!give @usuario cantidad - Regalar créditos\n"
                "!ruleta - Ganar créditos cada 24 horas\n"
                "!rules - Ver las reglas de la sala\n"
                "!ping - Comprobar el bot\n"
                "!ahelp - Comandos de administración"
            )

        elif command == "!wallet":
            account = self.account(username)
            vip_text = " | ⭐ VIP activo" if self.vip_active(username) else ""
            await self.whisper(
                user.id,
                f"💰 Tu saldo: {account['credits']} créditos{vip_text}."
            )

        elif command == "!ruleta":
            account = self.account(username)
            now = time.time()
            remaining = ROULETTE_COOLDOWN - (now - float(account.get("last_spin", 0)))
            if remaining > 0:
                hours = int(remaining // 3600)
                minutes = int((remaining % 3600) // 60)
                await self.whisper(user.id, f"🎡 Ya jugaste. Vuelve en {hours}h {minutes}min.")
                return
            prize = random.randint(1, 5)
            account["credits"] = int(account.get("credits", 0)) + prize
            account["last_spin"] = now
            self.save_data()
            await self.say(f"🎡 ¡{user.username} ganó {prize} créditos en la ruleta! 🍀")
            await self.whisper(user.id, f"🎁 Ganaste {prize} créditos. Saldo: {account['credits']}.")

        elif command == "!give":
            if len(args) != 2:
                await self.whisper(user.id, "Uso correcto: !give @usuario cantidad")
                return
            target = clean_username(args[0])
            try:
                amount = int(args[1])
            except ValueError:
                await self.whisper(user.id, "La cantidad debe ser un número entero.")
                return
            if not target or target == username or amount <= 0:
                await self.whisper(user.id, "Indica otro usuario y una cantidad mayor que cero.")
                return
            sender_account = self.account(username)
            if sender_account["credits"] < amount:
                await self.whisper(user.id, "No tienes suficientes créditos.")
                return
            sender_account["credits"] -= amount
            receiver_account = self.account(target)
            receiver_account["credits"] += amount
            self.save_data()
            await self.whisper(user.id, f"✅ Enviaste {amount} créditos a @{target}.")
            await self.say(f"🎁 @{username} regaló {amount} créditos a @{target}.")

        elif command == "!rules":
            await self.say(
                "📜 REGLAS DE ALTA FARRA\n"
                "1. Respeta a todos los usuarios.\n"
                "2. No hagas spam ni publicidad sin permiso.\n"
                "3. Sigue las indicaciones del equipo de moderación.\n"
                "4. Mantén un ambiente divertido y seguro."
            )

        elif command == "!ping":
            await self.say("🏓 ¡Estoy activo y funcionando!")

        elif command == "!ahelp":
            if not self.is_admin(user):
                await self.whisper(user.id, "⛔ No tienes permiso para usar ese comando.")
                return
            await self.whisper(
                user.id,
                "🛠️ ADMINISTRACIÓN\n"
                "!add @usuario cantidad - Añadir créditos\n"
                "!rem @usuario cantidad - Quitar créditos\n"
                "!vip @usuario [días] - Activar VIP\n"
                "!unvip @usuario - Quitar VIP\n"
                "!viplist - Ver usuarios VIP activos"
            )

        elif command in ("!add", "!rem"):
            if not self.is_admin(user):
                await self.whisper(user.id, "⛔ No tienes permiso para usar ese comando.")
                return
            if len(args) != 2:
                await self.whisper(user.id, f"Uso: {command} @usuario cantidad")
                return
            target = clean_username(args[0])
            try:
                amount = int(args[1])
            except ValueError:
                await self.whisper(user.id, "La cantidad debe ser un número entero.")
                return
            if not target or amount <= 0:
                await self.whisper(user.id, "Indica un usuario y una cantidad mayor que cero.")
                return
            account = self.account(target)
            if command == "!add":
                account["credits"] += amount
                action = "añadidos"
            else:
                account["credits"] = max(0, account["credits"] - amount)
                action = "retirados"
            self.save_data()
            await self.whisper(user.id, f"✅ {amount} créditos {action} a @{target}.")
            await self.say(f"🛠️ Se actualizaron los créditos de @{target}.")

        elif command == "!vip":
            if not self.is_admin(user):
                await self.whisper(user.id, "⛔ No tienes permiso para usar ese comando.")
                return
            if len(args) not in (1, 2):
                await self.whisper(user.id, "Uso: !vip @usuario [días]")
                return
            target = clean_username(args[0])
            try:
                days = int(args[1]) if len(args) == 2 else 30
            except ValueError:
                await self.whisper(user.id, "Los días deben ser un número entero.")
                return
            if not target or days < 1 or days > 365:
                await self.whisper(user.id, "Elige un usuario y entre 1 y 365 días.")
                return
            current_expiry = float(self.data.setdefault("vip", {}).get(target, 0))
            start = max(time.time(), current_expiry)
            self.data["vip"][target] = start + days * 86400
            self.save_data()
            await self.say(f"⭐ @{target} ahora tiene VIP por {days} días.")

        elif command == "!unvip":
            if not self.is_admin(user):
                await self.whisper(user.id, "⛔ No tienes permiso para usar ese comando.")
                return
            if len(args) != 1:
                await self.whisper(user.id, "Uso: !unvip @usuario")
                return
            target = clean_username(args[0])
            self.data.setdefault("vip", {}).pop(target, None)
            self.save_data()
            await self.say(f"⭐ Se retiró el VIP de @{target}.")

        elif command == "!viplist":
            if not self.is_admin(user):
                await self.whisper(user.id, "⛔ No tienes permiso para usar ese comando.")
                return
            active = [
                f"@{name}"
                for name, expiry in self.data.setdefault("vip", {}).items()
                if float(expiry) > time.time()
            ]
            await self.whisper(user.id, "⭐ VIP activos: " + (", ".join(active) if active else "ninguno"))

        elif command.startswith("!play") or command in {"!skip", "!queue", "!now", "!fallo"}:
            await self.whisper(user.id, "ℹ️ Los comandos de música están desactivados en esta versión.")

        else:
            await self.whisper(user.id, "No reconozco ese comando. Escribe !help.")
        

def session_metadata_user_id(bot):
    return getattr(bot, "bot_id", None)
