"""Edicion de nota y etiquetas desde el panel (v1.1.2)."""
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
        self._id = 800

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

    async def answer(self, text, reply_markup=None, **kwargs):
        self.answers.append(text)
        return SimpleNamespace(message_id=999)

    async def edit_text(self, text, reply_markup=None, **kwargs):
        self.answers.append(text)
        return True


class FakeCallback:
    def __init__(self, bot, data):
        self.bot = bot
        self.data = data
        self.from_user = SimpleNamespace(id=USER_ID)
        self.message = FakeMessage(bot)
        self.message.message_id = 801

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


async def _preparar(tmp_path):
    db = Database(str(tmp_path / "t.db"))
    await db.initialize()
    due = datetime.now(timezone.utc) + timedelta(days=3)
    rid = await db.create_reminder(
        USER_ID, CHAT_ID, "Pagar la luz", due,
        recurrence="monthly", note="domiciliado", tags=["casa"],
    )
    handlers._edit_drafts.clear()
    handlers._edit_waiting.clear()
    return db, rid


@pytest.mark.asyncio
async def test_cambiar_nota_desde_el_panel(tmp_path):
    db, rid = await _preparar(tmp_path)
    settings = _settings()
    bot = FakeBot()

    await handlers.edit_command(FakeMessage(bot, f"/editar {rid}"), db, settings)
    await handlers.callback_edit(FakeCallback(bot, f"edit:note:{rid}"), db, settings)
    assert handlers._edit_waiting[KEY] == "note"

    await handlers.receive_edit_value(FakeMessage(bot, "nueva nota de prueba"), db, settings)
    assert handlers._edit_drafts[KEY]["note"] == "nueva nota de prueba"

    await handlers.callback_edit(FakeCallback(bot, f"edit:save:{rid}"), db, settings)
    fila = await db.get_reminder(rid, USER_ID)
    assert fila["note"] == "nueva nota de prueba"
    assert fila["tags"] == "casa"
    assert fila["recurrence"] == "monthly"


@pytest.mark.asyncio
async def test_borrar_nota_con_palabra_borrar(tmp_path):
    db, rid = await _preparar(tmp_path)
    settings = _settings()
    bot = FakeBot()

    await handlers.edit_command(FakeMessage(bot, f"/editar {rid}"), db, settings)
    await handlers.callback_edit(FakeCallback(bot, f"edit:note:{rid}"), db, settings)
    await handlers.receive_edit_value(FakeMessage(bot, "borrar"), db, settings)
    assert handlers._edit_drafts[KEY]["note"] == ""

    await handlers.callback_edit(FakeCallback(bot, f"edit:save:{rid}"), db, settings)
    fila = await db.get_reminder(rid, USER_ID)
    assert fila["note"] is None


@pytest.mark.asyncio
async def test_cambiar_etiquetas(tmp_path):
    db, rid = await _preparar(tmp_path)
    settings = _settings()
    bot = FakeBot()

    await handlers.edit_command(FakeMessage(bot, f"/editar {rid}"), db, settings)
    await handlers.callback_edit(FakeCallback(bot, f"edit:tags:{rid}"), db, settings)
    assert handlers._edit_waiting[KEY] == "tags"

    await handlers.receive_edit_value(FakeMessage(bot, "#casa #compras #urgente"), db, settings)
    assert handlers._edit_drafts[KEY]["tags"] == ["casa", "compras", "urgente"]

    await handlers.callback_edit(FakeCallback(bot, f"edit:save:{rid}"), db, settings)
    fila = await db.get_reminder(rid, USER_ID)
    assert fila["tags"] == "casa,compras,urgente"
    assert fila["note"] == "domiciliado"


@pytest.mark.asyncio
async def test_etiquetas_sin_almohadilla_tambien_valen(tmp_path):
    db, rid = await _preparar(tmp_path)
    settings = _settings()
    bot = FakeBot()

    await handlers.edit_command(FakeMessage(bot, f"/editar {rid}"), db, settings)
    await handlers.callback_edit(FakeCallback(bot, f"edit:tags:{rid}"), db, settings)
    await handlers.receive_edit_value(FakeMessage(bot, "trabajo personal"), db, settings)
    assert handlers._edit_drafts[KEY]["tags"] == ["trabajo", "personal"]


@pytest.mark.asyncio
async def test_quitar_todas_las_etiquetas(tmp_path):
    db, rid = await _preparar(tmp_path)
    settings = _settings()
    bot = FakeBot()

    await handlers.edit_command(FakeMessage(bot, f"/editar {rid}"), db, settings)
    await handlers.callback_edit(FakeCallback(bot, f"edit:tags:{rid}"), db, settings)
    await handlers.receive_edit_value(FakeMessage(bot, "borrar"), db, settings)
    await handlers.callback_edit(FakeCallback(bot, f"edit:save:{rid}"), db, settings)
    fila = await db.get_reminder(rid, USER_ID)
    assert fila["tags"] == ""


@pytest.mark.asyncio
async def test_cancelar_tras_cambiar_nota_no_guarda(tmp_path):
    db, rid = await _preparar(tmp_path)
    settings = _settings()
    bot = FakeBot()

    await handlers.edit_command(FakeMessage(bot, f"/editar {rid}"), db, settings)
    await handlers.callback_edit(FakeCallback(bot, f"edit:note:{rid}"), db, settings)
    await handlers.receive_edit_value(FakeMessage(bot, "temporal"), db, settings)
    # Volver sin guardar.
    await handlers.callback_edit(FakeCallback(bot, f"edit:cancel:{rid}"), db, settings)

    fila = await db.get_reminder(rid, USER_ID)
    assert fila["note"] == "domiciliado"
