from threading import Lock
from uuid import uuid4
from datetime import datetime, timezone, timedelta
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import PyMongoError

from database import db
from config import settings
from logging_setup import get_logger


logger = get_logger("sfjpii.ai.conversations")

coleccion = db.conversaciones_ai

_indices_listos = False
_indices_lock = Lock()


# Admins y clientes comparten la colección: cada índice único cubre solo los
# documentos de su tipo para que un conversation_id repetido no choque entre dueños.
INDICES_UNICOS = {
    "admin_conversation_unique": ("admin_id", {"admin_id": {"$exists": True}}),
    "user_conversation_unique": ("user_id", {"tipo_usuario": "cliente"}),
}


def preparar_indices_conversaciones():
    existentes = coleccion.index_information()
    for nombre, (dueno, filtro) in INDICES_UNICOS.items():
        # Migración: la versión anterior (sin filtro parcial) se reemplaza;
        # borrar un índice no toca los documentos.
        if nombre in existentes and "partialFilterExpression" not in existentes[nombre]:
            coleccion.drop_index(nombre)
        coleccion.create_index([(dueno, ASCENDING), ("conversation_id", ASCENDING)],
                               unique=True, partialFilterExpression=filtro, name=nombre)

    coleccion.create_index([("admin_id", ASCENDING), ("updatedAt", DESCENDING)],
                           name="admin_updated_desc")
    coleccion.create_index("expiresAt", expireAfterSeconds=0, name="conversation_expiration")
    coleccion.create_index([("user_id", ASCENDING), ("updatedAt", DESCENDING)],
                           sparse=True, name="user_updated_desc")


def asegurar_indices_conversaciones():
    """Crea los índices una vez por instancia sin bloquear el servicio si fallan.

    create_index es idempotente. Se llama al arrancar y antes de cada escritura
    porque en serverless el arranque puede fallar o repetirse por instancia.
    """
    global _indices_listos

    if _indices_listos:
        return

    with _indices_lock:
        if _indices_listos:
            return
        try:
            preparar_indices_conversaciones()
        except PyMongoError as error:
            # Se reintenta en la siguiente escritura.
            logger.warning("conversation_indexes_failed", extra={"error_type": type(error).__name__})
            return
        _indices_listos = True
        logger.info("conversation_indexes_ready", extra={"operation": "startup"})


def _expiracion(ahora):
    return ahora + timedelta(days=settings.chat_retention_days) if settings.chat_retention_days > 0 else None


def crear_conversation_id() -> str:
    return str(uuid4())


def obtener_historial(
    admin_id: str,
    conversation_id: str
) -> list[dict]:

    conversacion = coleccion.find_one(
        {
            "admin_id": admin_id,
            "conversation_id": conversation_id
        },
        {
            "_id": 0,
            "mensajes": 1
        }
    )

    if not conversacion:
        return []

    return conversacion.get(
        "mensajes",
        []
    )


def borrar_conversacion(
    admin_id: str,
    conversation_id: str
):
    resultado = coleccion.delete_one(
        {
            "admin_id": admin_id,
            "conversation_id": conversation_id
        }
    )
    return resultado.deleted_count == 1

def listar_conversaciones(admin_id: str, offset: int = 0):
    documentos = coleccion.find({"admin_id": admin_id}, {
        "_id": 0, "conversation_id": 1, "createdAt": 1, "updatedAt": 1,
        "mensajes": {"$slice": 1}
    }).sort([("updatedAt", -1), ("conversation_id", 1)]).skip(offset).limit(31)
    items = list(documentos)
    return {"items": [{"conversation_id": d["conversation_id"],
        "titulo": next((m["content"][:100] for m in d.get("mensajes", []) if m.get("role") == "user"), "Consulta"),
        "updatedAt": d.get("updatedAt"), "createdAt": d.get("createdAt")}
        for d in items[:30]], "has_more": len(items) > 30}


def recuperar_conversacion(admin_id: str, conversation_id: str):
    return coleccion.find_one({"admin_id": admin_id, "conversation_id": conversation_id},
                             {"_id": 0, "admin_id": 0})


def guardar_turno(admin_id: str, conversation_id: str, mensaje: str, respuesta: str, grafica=None):
    asegurar_indices_conversaciones()
    ahora = datetime.now(timezone.utc)
    campos = {"updatedAt": ahora}
    expiracion = _expiracion(ahora)
    if expiracion is not None:
        campos["expiresAt"] = expiracion
    coleccion.update_one({"admin_id": admin_id, "conversation_id": conversation_id}, {
        "$setOnInsert": {"admin_id": admin_id, "conversation_id": conversation_id, "createdAt": ahora},
        "$set": campos,
        **({"$unset": {"expiresAt": ""}} if expiracion is None else {}),
        "$push": {"mensajes": {"$each": [
            {"role": "user", "content": mensaje},
            {"role": "assistant", "content": respuesta, "grafica": grafica}
        ]}}
    }, upsert=True)

def obtener_historial_cliente(
    user_id: str,
    conversation_id: str
) -> list[dict]:

    conversacion = coleccion.find_one(
        {
            "tipo_usuario": "cliente",
            "user_id": user_id,
            "conversation_id": conversation_id
        },
        {
            "_id": 0,
            "mensajes": 1
        }
    )

    if not conversacion:
        return []

    return conversacion.get(
        "mensajes",
        []
    )

def guardar_turno_cliente(
    user_id: str,
    conversation_id: str,
    mensaje: str,
    respuesta: str
):
    asegurar_indices_conversaciones()
    ahora = datetime.now(timezone.utc)

    campos = {
        "updatedAt": ahora
    }

    expiracion = _expiracion(ahora)

    if expiracion is not None:
        campos["expiresAt"] = expiracion

    coleccion.update_one(
        {
            "tipo_usuario": "cliente",
            "user_id": user_id,
            "conversation_id": conversation_id
        },
        {
            "$setOnInsert": {
                "tipo_usuario": "cliente",
                "user_id": user_id,
                "conversation_id": conversation_id,
                "createdAt": ahora
            },
            "$set": campos,

            **(
                {
                    "$unset": {
                        "expiresAt": ""
                    }
                }
                if expiracion is None
                else {}
            ),

            "$push": {
                "mensajes": {
                    "$each": [
                        {
                            "role": "user",
                            "content": mensaje
                        },
                        {
                            "role": "assistant",
                            "content": respuesta
                        }
                    ]
                }
            }
        },
        upsert=True
    )