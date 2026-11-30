import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

# tools.productos importa database; se aísla para no depender de configuración real.
with patch.dict(sys.modules, {"database": SimpleNamespace(db=MagicMock())}):
    sys.modules.pop("tools.productos", None)
    from tools import productos
    from services import admin_tools, cliente_tools

VISIBLE = {"$ne": False}


class VisibilidadProductoTest(unittest.TestCase):
    def setUp(self):
        self.db = MagicMock()
        self.db.productos.find_one.return_value = None
        self.db.productos.find.return_value.limit.return_value = []
        patcher = patch.object(productos, "db", self.db)
        patcher.start()
        self.addCleanup(patcher.stop)

    def filtro(self):
        llamada = self.db.productos.find_one.call_args or self.db.productos.find.call_args
        return llamada.args[0]

    def test_tools_del_cliente_ocultan_productos_no_visibles(self):
        casos = (
            ("buscar_producto", {"nombre": "x"}),
            ("buscar_productos", {"busqueda": "x", "limite": 5}),
            ("productos_por_categoria", {"categoria": "x", "limite": 5}),
            ("productos_con_descuento", {}),
        )
        for nombre, argumentos in casos:
            with self.subTest(nombre):
                self.db.reset_mock()
                cliente_tools.ejecutar_cliente_tool(nombre, argumentos, "u1")
                self.assertEqual(self.filtro()["visible"], VISIBLE)

    def test_tools_del_admin_ven_productos_ocultos(self):
        for nombre, argumentos in (("buscar_producto", {"nombre": "x"}), ("productos_con_descuento", {})):
            with self.subTest(nombre):
                self.db.reset_mock()
                admin_tools.ejecutar_tool(nombre, argumentos)
                self.assertNotIn("visible", self.filtro())


if __name__ == "__main__":
    unittest.main()
