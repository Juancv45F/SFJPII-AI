import re
import unicodedata


PHARMACY_TERMS = {
    "farmacia", "medicamento", "medicina", "producto", "catalogo",
    "precio", "cuesta", "costo", "stock", "existencia", "disponible",
    "agotado", "oferta", "descuento", "receta", "dosis", "dolor",
    "sintoma", "pedido", "pedidos", "encargo", "encargos", "entrega",
    "cancelar", "compra", "carrito", "horario", "abren", "cierran",
    "telefono", "contacto", "whatsapp", "direccion", "ubicacion",
    "sucursal", "tienen", "venden", "buscar", "busca", "comprar"
}

OFF_TOPIC_TERMS = {
    "internet", "navegador", "browser", "programacion", "programar",
    "codigo fuente", "python", "javascript", "historia universal",
    "politica", "futbol", "videojuego", "pelicula", "musica",
    "algebra", "ecuacion", "derivada", "integral", "raiz cuadrada"
}


def _normalizar(texto: str) -> str:
    value = unicodedata.normalize("NFD", str(texto or "").lower())
    return "".join(char for char in value if unicodedata.category(char) != "Mn").strip()


def es_consulta_permitida(mensaje: str) -> bool:
    texto = _normalizar(mensaje)
    if not texto:
        return False
    # Lo ajeno se rechaza aunque mencione un término de farmacia ("programa en Python ... precio").
    if any(term in texto for term in OFF_TOPIC_TERMS):
        return False
    if any(term in texto for term in PHARMACY_TERMS):
        return True
    if re.search(r"(?:cuanto\s+(?:es|da)|calcula|resuelve|suma|resta|multiplica|divide)", texto):
        return False
    if re.fullmatch(r"[\d\s+*/=().,%^-]+", texto):
        return False
    # Por defecto se permite (saludos, medicamentos fuera de la lista): el prompt acota el resto.
    return True


RESPUESTA_FUERA_DE_ALCANCE = (
    "Puedo ayudarte únicamente con asuntos de la Farmacia Juan Pablo II: "
    "productos, precios, disponibilidad, pedidos, encargos, horarios, "
    "ubicación y medios de contacto."
)
