"""Prueba de flujo completo de edicion, sin Telegram: stubs minimos de aiogram."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.handlers import bot as handlers
from app.config import Settings
from app.db import Database

USER_ID = 341907520
CHAT_ID = 341907520


class FakeBot:
    def __init__(self):
        self.sent = []
        self.edited = []
        self._msg_id = 500

    async def send_message(self, chat_id, text, reply_markup=None):
        self.sent.append({"chat_id": chat_id, "text": text, "markup": reply_markup})
        self._msg_id += 1
        return SimpleNamespace(message_id=self._msg_id)

    async def edit_message_text(self, chat_id, message_id, text, reply_markup=None):
        self.edited.append({"chat_id": chat_id, "message_id": message_id, "text": text})
        return True


class FakeMessage:
    def __init__(self, bot, text="", user_id=USER_ID, chat_id=CHAT_ID):
        self.bot = bot
        self.text = text
        self.from_user = SimpleNamespace(id=user_id)
        self.chat = SimpleNamespace(id=chat_id)
        self.message_id = 100
        self.answers = []

    async def answer(self, text, **kwargs):
        self.answers.append(text)
        return SimpleNamespace(message_id=999)

    async def edit_text(self, text, **kwargs):
        self.answers.append(text)
        return True


class FakeCallback:
    def __init__(self, bot, data, user_id=USER_ID, chat_id=CHAT_ID, message_id=500):
        self.bot = bot
        self.data = data
        self.from_user = SimpleNamespace(id=user_id)
        self.message = FakeMessage(bot, user_id=user_id, chat_id=chat_id)
        self.message.message_id = message_id
        self.alerts = []

    async def answer(self, text=None, show_alert=False):
        if text:
            self.alerts.append(text)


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
    db = Database(str(tmp_path / "flow.db"))
    await db.initialize()
    due = datetime.now(timezone.utc) + timedelta(days=3)
    rid = await db.create_reminder(
        USER_ID, CHAT_ID, "Pagar la luz", due,
        recurrence="monthly", note="domiciliado", tags=["casa"],
    )
    return db, rid, due


@pytest.mark.asyncio
async def test_flujo_editar_descripcion_y_guardar(tmp_path):
    db, rid, due = await _preparar(tmp_path)
    settings = _settings()
    bot = FakeBot()
    handlers._edit_drafts.clear()
    handlers._edit_waiting.clear()

    # 1) /editar <id>
    msg = FakeMessage(bot, f"/editar {rid}")
    await handlers.edit_command(msg, db, settings)
    assert len(bot.sent) == 1
    panel = bot.sent[0]["text"]
    assert f"#{rid}" in panel
    assert "Pagar la luz" in panel
    assert "Mensual (se conserva)" in panel
    assert "Casa (se conservan)" in panel or "#Casa" in panel
    key = (USER_ID, CHAT_ID)
    assert handlers._edit_drafts[key]["id"] == rid

    # 2) Pulsar "Cambiar descripción"
    cb = FakeCallback(bot, f"edit:desc:{rid}")
    await handlers.callback_edit(cb, db, settings)
    assert handlers._edit_waiting[key] == "desc"
    assert any("nueva descripción" in a for a in cb.message.answers)

    # 3) Escribir la nueva descripción
    texto = FakeMessage(bot, "Pagar la luz y el agua")
    await handlers.receive_edit_value(texto, db, settings)
    assert key not in handlers._edit_waiting
    assert handlers._edit_drafts[key]["description"] == "Pagar la luz y el agua"
    # El panel se repinta con el aviso de "sin guardar".
    assert any("sin guardar" in e["text"] for e in bot.edited)

    # 4) Guardar
    cb_save = FakeCallback(bot, f"edit:save:{rid}")
    await handlers.callback_edit(cb_save, db, settings)
    fila = await db.get_reminder(rid, USER_ID)
    assert fila["description"] == "Pagar la luz y el agua"
    assert fila["tags"] == "casa"
    assert fila["note"] == "domiciliado"
    assert fila["recurrence"] == "monthly"
    assert fila["status"] == "pending"
    assert key not in handlers._edit_drafts


@pytest.mark.asyncio
async def test_cancelar_no_modifica_nada(tmp_path):
    db, rid, due = await _preparar(tmp_path)
    settings = _settings()
    bot = FakeBot()
    handlers._edit_drafts.clear()
    handlers._edit_waiting.clear()

    await handlers.edit_command(FakeMessage(bot, f"/editar {rid}"), db, settings)
    key = (USER_ID, CHAT_ID)
    cb = FakeCallback(bot, f"edit:desc:{rid}")
    await handlers.callback_edit(cb, db, settings)

    # /cancelar durante la captura del valor
    await handlers.receive_edit_value(FakeMessage(bot, "/cancelar"), db, settings)

    fila = await db.get_reminder(rid, USER_ID)
    assert fila["description"] == "Pagar la luz"
    assert key not in handlers._edit_drafts
    assert key not in handlers._edit_waiting


@pytest.mark.asyncio
async def test_cambiar_fecha_desde_el_panel(tmp_path):
    db, rid, _ = await _preparar(tmp_path)
    settings = _settings()
    bot = FakeBot()
    handlers._edit_drafts.clear()
    handlers._edit_waiting.clear()

    await handlers.edit_command(FakeMessage(bot, f"/editar {rid}"), db, settings)
    key = (USER_ID, CHAT_ID)

    cb = FakeCallback(bot, f"edit:date:{rid}")
    await handlers.callback_edit(cb, db, settings)
    assert handlers._edit_waiting[key] == "date"

    await handlers.receive_edit_value(FakeMessage(bot, "15/12/2027"), db, settings)
    draft = handlers._edit_drafts[key]
    assert (draft["due_at"].year, draft["due_at"].month, draft["due_at"].day) == (2027, 12, 15)

    cb_save = FakeCallback(bot, f"edit:save:{rid}")
    await handlers.callback_edit(cb_save, db, settings)
    fila = await db.get_reminder(rid, USER_ID)
    assert fila["due_at"].startswith("2027-12-15")
    assert fila["recurrence"] == "monthly"
    assert fila["recurrence_at"].startswith("2027-12-15")


@pytest.mark.asyncio
async def test_fecha_pasada_se_rechaza(tmp_path):
    db, rid, _ = await _preparar(tmp_path)
    settings = _settings()
    bot = FakeBot()
    handlers._edit_drafts.clear()
    handlers._edit_waiting.clear()

    await handlers.edit_command(FakeMessage(bot, f"/editar {rid}"), db, settings)
    key = (USER_ID, CHAT_ID)
    await handlers.callback_edit(FakeCallback(bot, f"edit:date:{rid}"), db, settings)

    msg = FakeMessage(bot, "01/01/2020")
    await handlers.receive_edit_value(msg, db, settings)
    assert any("ya han pasado" in a for a in msg.answers)
    assert handlers._edit_drafts[key]["due_at"] == handlers._edit_drafts[key]["original_due_at"]


@pytest.mark.asyncio
async def test_editar_id_inexistente(tmp_path):
    db = Database(str(tmp_path / "flow.db"))
    await db.initialize()
    settings = _settings()
    bot = FakeBot()
    msg = FakeMessage(bot, "/editar 999")
    await handlers.edit_command(msg, db, settings)
    assert any("No encuentro" in a for a in msg.answers)
