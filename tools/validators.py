from datetime import datetime, timedelta, timezone

from tools.constants import TZ_NEGOCIO


class ToolValidationError(ValueError):
    pass


def error_de_tool(error: Exception) -> dict:
    # Se devuelve al modelo como salida de la tool para que pida el dato correcto
    # (JSONDecodeError y ToolValidationError son ValueError).
    if isinstance(error, KeyError):
        return {"error": f"Falta el argumento obligatorio {error}"}
    return {"error": str(error) or type(error).__name__}


def texto_busqueda(valor, nombre: str, maximo: int = 100) -> str:
    # Sin "strict" el modelo puede enviar cualquier tipo en los argumentos.
    if not isinstance(valor, str) or not valor.strip() or len(valor) > maximo:
        raise ToolValidationError(f"{nombre} debe ser un texto de 1 a {maximo} caracteres")
    return valor.strip()


def fecha_iso(valor, nombre: str, fin_del_dia: bool = False) -> datetime:
    if isinstance(valor, datetime):
        fecha = valor
    elif isinstance(valor, str):
        try:
            fecha = datetime.fromisoformat(valor.strip().replace("Z", "+00:00"))
        except ValueError as error:
            raise ToolValidationError(f"{nombre} debe ser una fecha ISO 8601 válida") from error
    else:
        raise ToolValidationError(f"{nombre} debe ser una fecha ISO 8601 válida")
    if fecha.tzinfo is None:
        # Sin desfase, la fecha es hora de la farmacia, igual que ventas_por_dia.
        fecha = fecha.replace(tzinfo=TZ_NEGOCIO)
    if fin_del_dia and isinstance(valor, str) and len(valor.strip()) <= 10:
        # Solo fecha ("2026-11-29"): el fin del rango cubre ese día completo.
        fecha += timedelta(days=1, microseconds=-1)
    return fecha.astimezone(timezone.utc)


def rango(argumentos: dict, inicio: str = "fecha_inicio", fin: str = "fecha_fin"):
    fecha_inicio = fecha_iso(argumentos.get(inicio), inicio)
    fecha_fin = fecha_iso(argumentos.get(fin), fin, fin_del_dia=True)
    if fecha_inicio > fecha_fin:
        raise ToolValidationError(f"{inicio} no puede ser posterior a {fin}")
    return fecha_inicio, fecha_fin


def entero_limite(valor, nombre: str, minimo: int, maximo: int) -> int:
    if isinstance(valor, bool):
        raise ToolValidationError(f"{nombre} debe ser un número entero")
    try:
        numero = int(valor)
    except (TypeError, ValueError) as error:
        raise ToolValidationError(f"{nombre} debe ser un número entero") from error
    if not isinstance(valor, int) and str(valor).strip() not in {str(numero), f"+{numero}"}:
        raise ToolValidationError(f"{nombre} debe ser un número entero")
    if numero < minimo or numero > maximo:
        raise ToolValidationError(f"{nombre} debe estar entre {minimo} y {maximo}")
    return numero
