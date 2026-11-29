import unittest

from services.client_scope import es_consulta_permitida


class ClientScopeTest(unittest.TestCase):
    def test_rejects_math_and_general_internet_questions(self):
        self.assertFalse(es_consulta_permitida("¿Cuánto es 25 por 8?"))
        self.assertFalse(es_consulta_permitida("¿Qué navegador de internet me recomiendas?"))
        self.assertFalse(es_consulta_permitida("Escribe un programa en Python"))

    def test_accepts_pharmacy_questions(self):
        self.assertTrue(es_consulta_permitida("¿Tienen atorvastatina?"))
        self.assertTrue(es_consulta_permitida("¿Cuál es el horario de la farmacia?"))
        self.assertTrue(es_consulta_permitida("Muéstrame mis encargos"))

    def test_accepts_greetings_and_common_pharmacy_questions(self):
        for mensaje in ("¿Hay paracetamol?", "Hola!", "Hola, busco ibuprofeno",
                        "Necesito algo para la tos", "¿Qué es el ibuprofeno?", "¿Y el segundo?"):
            self.assertTrue(es_consulta_permitida(mensaje), mensaje)

    def test_rejects_off_topic_even_with_a_pharmacy_term(self):
        self.assertFalse(es_consulta_permitida("Escribe un programa en Python que calcule el precio de 3 cosas"))
        self.assertFalse(es_consulta_permitida(""))

if __name__ == "__main__":
    unittest.main()
