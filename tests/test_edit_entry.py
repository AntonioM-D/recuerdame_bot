"""Entradas alternativas a la edicion: boton al crear y menu Organizar."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.config import Settings
from app.db import Database
from app.handlers import bot as handlers

USER_ID = 341907520
CHAT_ID = 341907520
KEY = (USER_ID, CHAT_ID)


class FakeBot:
    def __init__(self):
        self.sent = []
        self._id = 700

    async def send_message(self, chat_id, text, reply_markup=None):
        self.sent.append({"text": text, "markup": reply_markup})
        self._id += 1
        return SimpleNamespace(message_id=self._id)

    async def edit_message_text(self, chat_id, message_id, text, reply_markup=None):
        self.sent.append({"text": text, "markup": reply_markup})
        return True


class FakeMessage:
    def __init__(self, bot, text=""):
        self.bot = bot
        self.text = text
        self.from_user = SimpleNamespace(id=USER_ID)
        self.chat = SimpleNamespace(id=CHAT_ID)
        self.message_id = 100
        self.answers = []
        self.markups = []

    async def answer(self, text, reply_markup=None, **kwargs):
        self.answers.append(text)
        self.markups.append(reply_markup)
        return SimpleNamespace(message_id=999)

    async def edit_text(self, text, reply_markup=None, **kwargs):
        self.answers.append(text)
        self.markups.append(reply_markup)
        return True


class FakeCallback:
    def __init__(self, bot, data):
        self.bot = bot
        self.data = data
        self.from_user = SimpleNamespace(id=USER_ID)
        self.message = FakeMessage(bot)
        self.message.message_id = 701

    async def answer(self, text=None, show_alert=False):
        return None


def _settings():
    return Settings(
        bot_token="123:AAA",
        allowed_user_ids={USER_ID},
        alert_api_token="x" * 32,
        timezone="Europe/Madrid",
        db_path=":memory:",
        log_level="INFO",
        api_host="127.0.0.1",
        api_port=8080,
        reminder_repeat_minutes=30,
        reminder_max_retries=3,
    )


def _botones(markup):
    if markup is None:
        return []
    return [b.callback_data for fila in markup.inline_keyboard for b in fila]


@pytest.mark.asyncio
async def test_al_crear_aparece_boton_editar(tmp_path):
    db = Database(str(tmp_path / "t.db"))
    await db.initialize()
    bot = FakeBot()
    msg = FakeMessage(bot, "Recuérdame comprar leche mañana a las 18:00")

    await handlers.create_reminder(msg, msg.text, db, _settings())

    assert msg.markups, "el mensaje de creacion no lleva teclado"
    datos = _botones(msg.markups[0])
    assert any(d.startswith("edit:") for d in datos), datos


@pytest.mark.asyncio
async def test_el_menu_principal_ofrece_editar():
    from app.keyboards import menu_main_keyboard

    datos = _botones(menu_main_keyboard())
    assert "menu:detail:edit" in datos, datos


@pytest.mark.asyncio
async def test_menu_organizar_editar_pide_id_y_abre_el_panel(tmp_path):
    db = Database(str(tmp_path / "t.db"))
    await db.initialize()
    due = datetime.now(timezone.utc) + timedelta(days=2)
    rid = await db.create_reminder(USER_ID, CHAT_ID, "Pagar la luz", due)
    handlers._edit_drafts.clear()
    handlers._edit_waiting.clear()

    bot = FakeBot()
    cb = FakeCallback(bot, "menu:detail:edit")
    await handlers.interactive_menu(cb, db, _settings())

    assert handlers._edit_waiting[KEY] == "id"
    assert any("número del recordatorio" in a for a in cb.message.answers)

    msg = FakeMessage(bot, str(rid))
    await handlers.receive_edit_value(msg, db, _settings())
    assert KEY in handlers._edit_drafts
    assert handlers._edit_drafts[KEY]["id"] == rid
    # El panel se ha enviado con el teclado de edicion.
    assert any(
        "Editando el recordatorio" in s["text"] for s in bot.sent
    )


@pytest.mark.asyncio
async def test_menu_editar_rechaza_id_inexistente(tmp_path):
    db = Database(str(tmp_path / "t.db"))
    await db.initialize()
    handlers._edit_drafts.clear()
    handlers._edit_waiting.clear()

    bot = FakeBot()
    await handlers.interactive_menu(FakeCallback(bot, "menu:detail:edit"), db, _settings())

    msg = FakeMessage(bot, "999")
    await handlers.receive_edit_value(msg, db, _settings())
    assert any("No encuentro" in a for a in msg.answers)
    assert KEY not in handlers._edit_drafts
