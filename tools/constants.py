from zoneinfo import ZoneInfo

ESTADOS_VENTA = ("pagado", "en_camino", "entregado")

# Los productos exclusivos por encargo mantienen stock cero por diseño y no
# representan existencias disponibles dentro del inventario físico.
FILTRO_INVENTARIO_FISICO = {"solo_encargo": {"$ne": True}}
# Una categoría desactivada oculta sus productos en todas las búsquedas del catálogo.
CATALOGO_VISIBLE = {"categoria.activa": {"$ne": False}}
# Switch "Visible en catálogo": el cliente no ve productos ocultos; sin campo = visible.
PRODUCTO_VISIBLE = {"visible": {"$ne": False}}
ZONA_HORARIA_NEGOCIO = "America/Mexico_City"
TZ_NEGOCIO = ZoneInfo(ZONA_HORARIA_NEGOCIO)
