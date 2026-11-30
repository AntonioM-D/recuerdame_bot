"""Pruebas de la edicion de recordatorios (v1.1.2)."""
from datetime import datetime, timedelta, timezone

import pytest

from app.db import Database


def _utc(value):
    return datetime.fromisoformat(value)


async def _crear(db, user_id=1):
    due = datetime.now(timezone.utc) + timedelta(days=2)
    rid = await db.create_reminder(
        user_id,
        user_id,
        "Comprar leche",
        due,
        recurrence="weekly",
        url="https://example.com",
        note="llevar la bolsa",
        tags=["casa", "compras"],
    )
    return rid, due


@pytest.mark.asyncio
async def test_editar_descripcion_conserva_el_resto(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    await db.initialize()
    rid, due = await _crear(db)

    ok = await db.update_reminder(rid, 1, description="Comprar pan")
    assert ok is True

    fila = await db.get_reminder(rid, 1)
    assert fila["id"] == rid
    assert fila["description"] == "Comprar pan"
    # Etiquetas, nota, url y recurrencia se conservan.
    assert fila["tags"] == "casa,compras"
    assert fila["note"] == "llevar la bolsa"
    assert fila["url"] == "https://example.com"
    assert fila["recurrence"] == "weekly"
    # La fecha no se toca al editar solo la descripcion.
    assert abs((_utc(fila["due_at"]) - due).total_seconds()) < 1


@pytest.mark.asyncio
async def test_editar_fecha_de_un_aviso_lo_devuelve_a_pendiente(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    await db.initialize()
    rid, _ = await _crear(db)

    await db.mark_notified(rid, 999)
    fila = await db.get_reminder(rid, 1)
    assert fila["status"] == "notified"
    assert fila["active_message_id"] == 999

    nueva = datetime.now(timezone.utc) + timedelta(days=10)
    ok = await db.update_reminder(rid, 1, due_at=nueva)
    assert ok is True

    fila = await db.get_reminder(rid, 1)
    assert fila["status"] == "pending"
    assert fila["notified_at"] is None
    assert fila["retry_count"] == 0
    assert fila["active_message_id"] is None
    assert abs((_utc(fila["due_at"]) - nueva).total_seconds()) < 1
    # La recurrencia se mantiene y su fecha base se actualiza.
    assert fila["recurrence"] == "weekly"
    assert abs((_utc(fila["recurrence_at"]) - nueva).total_seconds()) < 1


@pytest.mark.asyncio
async def test_no_edita_recordatorios_de_otro_usuario(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    await db.initialize()
    rid, _ = await _crear(db, user_id=1)

    assert await db.update_reminder(rid, 2, description="otra cosa") is False
    fila = await db.get_reminder(rid, 1)
    assert fila["description"] == "Comprar leche"


@pytest.mark.asyncio
async def test_no_edita_recordatorios_cancelados(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    await db.initialize()
    rid, _ = await _crear(db)
    await db.cancel_reminder(rid, 1)

    assert await db.update_reminder(rid, 1, description="x") is False


@pytest.mark.asyncio
async def test_descripcion_vacia_o_demasiado_larga(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    await db.initialize()
    rid, _ = await _crear(db)

    with pytest.raises(ValueError):
        await db.update_reminder(rid, 1, description="   ")
    with pytest.raises(ValueError):
        await db.update_reminder(rid, 1, description="x" * 501)


@pytest.mark.asyncio
async def test_la_edicion_queda_en_el_historial(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    await db.initialize()
    rid, _ = await _crear(db)

    nueva = datetime.now(timezone.utc) + timedelta(days=5)
    await db.update_reminder(rid, 1, description="Comprar pan", due_at=nueva)

    async with db.connect() as conn:
        cur = await conn.execute(
            "SELECT event_type, description, due_at, new_due_at "
            "FROM reminder_events WHERE reminder_id=? ORDER BY id",
            (rid,),
        )
        eventos = await cur.fetchall()

    tipos = [e["event_type"] for e in eventos]
    assert "created" in tipos
    assert "edited" in tipos
    editado = [e for e in eventos if e["event_type"] == "edited"][0]
    assert editado["description"] == "Comprar pan"
    assert editado["due_at"] is not None
    assert editado["new_due_at"] is not None
    assert abs((_utc(editado["new_due_at"]) - nueva).total_seconds()) < 1
