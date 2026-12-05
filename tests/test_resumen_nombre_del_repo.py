"""El resumen reconoce una llamada a los jueces con cualquiera de los nombres del repositorio.

Por qué existe (2026-12-05): en SERNAFOR el repositorio pasó de `coipo_jueces` a `jueces`.
`resumen/resumir_repo.py` decidía si una app «llama a los jueces» buscando la cadena
`coipo_jueces` en sus workflows, así que una app que los llama por el nombre nuevo
(`SERNAFOR/jueces/.github/workflows/verificar.yml@...`) quedaba resumida como «no llama».

FIXTURES SINTÉTICOS, SIEMPRE: los workflows de aquí se escriben en un directorio temporal.
"""

import importlib.util
import pathlib
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parents[1]

# Por ruta y no con `import resumir_repo`: `resumen/` no es un paquete ni está en el camino
# de la suite, y `test_solo_biblioteca_estandar` lee un `import` así como de terceros.
_spec = importlib.util.spec_from_file_location("resumir_repo", RAIZ / "resumen" / "resumir_repo.py")
resumir_repo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(resumir_repo)


def repo_con_workflow(base, texto):
    d = pathlib.Path(base) / ".github" / "workflows"
    d.mkdir(parents=True)
    (d / "ci.yml").write_text(texto, encoding="utf-8")
    return base


class NombreDelRepositorioDeLosJueces(unittest.TestCase):
    def resumen(self, linea_uses):
        with tempfile.TemporaryDirectory(prefix="coipo_jueces_resumen_") as t:
            repo_con_workflow(t, f"jobs:\n  jueces:\n    {linea_uses}\n")
            return resumir_repo.jueces(t, None)

    def test_nombre_nuevo_en_sernafor(self):
        r = self.resumen("uses: SERNAFOR/jueces/.github/workflows/verificar.yml@v2.0.29")
        self.assertIn("ci.yml", r)
        self.assertNotIn("no llama", r)

    def test_nombre_de_sud_austral(self):
        r = self.resumen("uses: Sud-Austral/coipo_jueces/.github/workflows/verificar.yml@v2")
        self.assertIn("ci.yml", r)
        self.assertNotIn("no llama", r)

    def test_un_workflow_que_no_los_llama(self):
        """La palabra suelta no basta: un job que se llama `jueces` no es una llamada."""
        r = self.resumen("runs-on: ubuntu-latest  # aquí no hay jueces de la fábrica")
        self.assertIn("no llama", r)


if __name__ == "__main__":
    unittest.main()
