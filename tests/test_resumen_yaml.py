"""`resumen.yml` «nunca rompe el build»: se ejecuta su paso, no se lee.

Hasta el 2026-12-27 la cabecera del workflow lo prometía y el paso no lo cumplía: `run:`
corre con `bash -e`, y si GitHub no entregaba el token OIDC la asignación
`token=$(curl … | python3 …)` salía con 1 y ponía rojo el build de la aplicación. Aquí se
corre el texto real del paso con `curl` y `python3` sustituidos por funciones.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
RESUMEN = RAIZ / ".github" / "workflows" / "resumen.yml"


def bash() -> str | None:
    """El bash de Git en Windows: el primero del PATH puede ser el de WSL, que es otra máquina."""
    if os.name != "nt":
        return shutil.which("bash")
    donde = subprocess.run(["git", "--exec-path"], capture_output=True, encoding="utf-8").stdout
    for padre in Path(donde.strip()).parents:
        if (padre / "bin" / "bash.exe").is_file():
            return str(padre / "bin" / "bash.exe")
    return None


def paso() -> str:
    """El `run:` del último paso, sin su sangría."""
    texto = RESUMEN.read_text(encoding="utf-8")
    return textwrap.dedent(texto[re.search(r"^ +run: \|\n", texto, re.MULTILINE).end() :])


GENERA = 'python3() { if [ "$1" = "-c" ]; then cat; else echo "{}"; fi; }\n'
SIN_GENERADOR = "python3() { return 1; }\n"
CURL_OK = 'curl() { case "$*" in *audience*) echo token-falso;; *) printf 200;; esac; }\n'
SIN_TOKEN = "curl() { return 22; }\n"
SIN_IGNUS = 'curl() { case "$*" in *audience*) echo token-falso;; *) return 7;; esac; }\n'
# El `python3` real falla al leer un JSON vacío; el doble de arriba, no.
TOKEN_ILEGIBLE = 'python3() { if [ "$1" = "-c" ]; then return 1; else echo "{}"; fi; }\n'


class PruebaNuncaRompeElBuild(unittest.TestCase):
    def setUp(self):
        self.bash = bash()
        if self.bash is None:
            self.fail("falta `bash`: esta prueba ejecuta el paso del workflow de verdad")

    def _correr(self, dobles: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory(prefix="coipo_jueces_resumen_") as t:
            guion = Path(t) / "paso.sh"
            guion.write_text(dobles + paso(), encoding="utf-8", newline="\n")
            entorno = {
                **os.environ,
                "RUNNER_TEMP": Path(t).as_posix(),
                "URL": "https://ignus.invalid/repo-resumen",
                "ACTIONS_ID_TOKEN_REQUEST_URL": "https://oidc.invalid/?a=1",
                "ACTIONS_ID_TOKEN_REQUEST_TOKEN": "falso",
            }
            return subprocess.run(
                [self.bash, "-e", guion.as_posix()],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                env=entorno,
                timeout=60,
            )

    def test_cada_fallo_avisa_y_sale_0(self):
        casos = {
            "el generador falla": (SIN_GENERADOR + CURL_OK, "No se pudo generar el resumen"),
            "GitHub no da el token": (TOKEN_ILEGIBLE + SIN_TOKEN, "no entregó el token OIDC"),
            "IGNUS no responde": (GENERA + SIN_IGNUS, "IGNUS no guardó el resumen"),
        }
        for caso, (dobles, aviso) in casos.items():
            with self.subTest(caso=caso):
                p = self._correr(dobles)
                self.assertEqual(0, p.returncode, p.stdout + p.stderr)
                self.assertIn("::warning::", p.stdout)
                self.assertIn(aviso, p.stdout)

    def test_con_todo_en_orden_envia_y_no_avisa(self):
        p = self._correr(GENERA + CURL_OK)
        self.assertEqual(0, p.returncode, p.stdout + p.stderr)
        self.assertIn("IGNUS respondió HTTP 200", p.stdout)
        self.assertNotIn("::warning::", p.stdout)


if __name__ == "__main__":
    unittest.main()
