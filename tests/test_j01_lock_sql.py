"""Pruebas de DK-6 (el lock cubre los requirements) y SQL-1 (un .sql aplicado no cambia).

Las dos salen de un mismo día: el 2026-12-06 ocho apps de la flota estaban caídas con
`esquema_no_aplicado` por un reemplazo de IP que editó comentarios de `db/0000_*.sql`, y
tres de ellas tampoco podían desplegar el arreglo porque su `requirements.lock` no traía
`boto3`, `numpy`, `google-auth`… Cada prueba de abajo reproduce uno de esos estados.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ayuda import CasoConRepo, _git  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "jueces"))
import j01_despliegue as j01  # noqa: E402

DOCKERFILE = (
    "FROM python:3.14-slim\n"
    "RUN pip install --no-cache-dir --require-hashes --only-binary :all: -r requirements.lock \\\n"
    " && pip install --no-index -r requirements.txt\n"
)
LOCK = (
    "fastapi==0.120.0 \\\n    --hash=sha256:aaa\n"
    "psycopg[binary]==3.2.0 \\\n    --hash=sha256:bbb\n"
    "Google_Auth==2.63.3 \\\n    --hash=sha256:ccc\n"
)
SQL = "-- protegen de quien administre el Postgres: 172.31.2.40 es un servidor COMPARTIDO\nCREATE TABLE t (id int);\n"


class ConCompose(CasoConRepo):
    """Base SIN pruebas: DK-6 y SQL-1 sólo corren si hay compose en la raíz."""

    MODULO = j01

    def setUp(self) -> None:
        super().setUp()
        self.repo.escribe("docker-compose.yml", "services:\n  app:\n    image: nginx\n")


class PruebaDK6(ConCompose):
    def _base(
        self, requirements: str, *, dockerfile: str = DOCKERFILE, base: str | None = None
    ) -> None:
        self.repo.escribe("backend/Dockerfile", dockerfile)
        self.repo.escribe("backend/requirements.lock", LOCK)
        self.repo.escribe("backend/requirements.txt", requirements)
        if base is not None:
            self.repo.escribe("backend/requirements-base.txt", base)

    def test_lock_completo_no_avisa(self):
        """El caso de referencia: nombres normalizados (PEP 503), extras y comentarios."""
        self._base("# comentario\nfastapi>=0.110\npsycopg[binary]>=3.1  # driver\ngoogle-auth>=2\n")
        self.assertSinRegla("DK-6")

    def test_paquete_que_falta_avisa(self):
        """coipo_app@4109168: `boto3` en requirements.txt y no en el lock."""
        self._base("fastapi>=0.110\nboto3>=1.35,<2.0\n")
        h = self.assertRegla("DK-6", "AVISA", "boto3")
        self.assertEqual("backend/requirements.lock", h.archivo)

    def test_sigue_los_r_relativos(self):
        """El requirements de la semilla incluye `-r requirements-base.txt`."""
        self._base("-r requirements-base.txt\nfastapi\n", base="numpy>=2\n")
        self.assertRegla("DK-6", "AVISA", "numpy")

    def test_marcador_de_entorno_no_se_ata_al_lock(self):
        """Un paquete sólo de Windows puede faltar en el lock de Linux con toda razón."""
        self._base('fastapi\npywin32>=300 ; sys_platform == "win32"\n')
        self.assertSinRegla("DK-6")

    def test_lock_que_ningun_dockerfile_instala_no_se_juzga(self):
        """coipo_boton_rojo: copia el lock a la imagen pero instala otro archivo."""
        self._base(
            "boto3\n",
            dockerfile="FROM python:3.14-slim\nCOPY requirements.lock ./\nRUN pip install -r requirements.runtime.txt\n",
        )
        self.assertSinRegla("DK-6")


class PruebaSQL1(ConCompose):
    def _confirma(self, mensaje: str) -> None:
        _git(self.repo.dir, "commit", "-q", "-m", mensaje)

    def test_editar_un_sql_ya_confirmado_avisa(self):
        """El reemplazo de IP del 2026-12-02, reducido a una línea de comentario."""
        self.repo.escribe("db/0000_plataforma.sql", SQL)
        self._confirma("esquema")
        self.repo.escribe("db/0000_plataforma.sql", SQL.replace("172.31.2.40", "172.31.2.44"))
        self._confirma("cambio de IP en toda la flota")
        self.assertRegla("SQL-1", "AVISA", "cambió en el último commit")

    def test_edicion_sin_confirmar_avisa(self):
        self.repo.escribe("db/0000_plataforma.sql", SQL)
        self._confirma("esquema")
        self.repo.escribe("db/0000_plataforma.sql", SQL + "-- una nota\n", versionar=False)
        self.assertRegla("SQL-1", "AVISA", "sin confirmar")

    def test_un_sql_nuevo_no_avisa(self):
        """El arreglo correcto: el cambio va en un archivo con el número siguiente."""
        self.repo.escribe("db/0000_plataforma.sql", SQL)
        self._confirma("esquema")
        self.repo.escribe("db/0001_dominio.sql", "ALTER TABLE t ADD COLUMN x int;\n")
        self._confirma("cambio de esquema")
        self.assertSinRegla("SQL-1")

    def test_el_fin_de_linea_no_cuenta(self):
        """El motor de migraciones normaliza CRLF: un checkout en Windows no es un cambio."""
        self.repo.escribe("db/0000_plataforma.sql", SQL)
        self._confirma("esquema")
        self.repo.escribe("db/0000_plataforma.sql", SQL.replace("\n", "\r\n"), versionar=False)
        self.assertSinRegla("SQL-1")

    def test_fuera_de_db_raiz_no_se_juzga(self):
        """El motor aplica `db/*.sql`, no `db/diferido/` ni otras carpetas."""
        self.repo.escribe("db/diferido/0000_plataforma.sql", SQL)
        self._confirma("esquema diferido")
        self.repo.escribe("db/diferido/0000_plataforma.sql", SQL + "-- x\n")
        self._confirma("edición")
        self.assertSinRegla("SQL-1")

    def test_sin_commit_anterior_lo_dice(self):
        """Clon de profundidad 1 o primer commit: no adivina, y queda escrito."""
        self.repo.escribe("db/0000_plataforma.sql", SQL)
        self._confirma("primero")
        r = self.repo.juzga()
        self.assertSinRegla("SQL-1", r)
        self.assertTrue(any("sin commit anterior" in c for c in r.comprobado), r.comprobado)


class PruebaSinCompose(CasoConRepo):
    MODULO = j01

    def test_sin_compose_sigue_sin_evaluar(self):
        """Sin compose j01 dice «no pude mirarlo»; un `comprobo` de DK-6 no lo tapa."""
        self.repo.escribe("backend/Dockerfile", DOCKERFILE)
        self.repo.escribe("backend/requirements.lock", LOCK)
        self.repo.escribe("backend/requirements.txt", "boto3\n")
        r = self.repo.juzga()
        self.assertSinRegla("DK-6", r)
        self.assertEqual("SIN_EVALUAR", r.veredicto)


class PruebaDK6DeQuienEsElLock(ConCompose):
    """2026-12-27: qué Dockerfile instala qué lock."""

    def test_pip_install_partido_en_lineas_se_lee(self):
        self.repo.escribe(
            "backend/Dockerfile",
            "FROM python:3.14-slim\nRUN pip install --require-hashes \\\n    -r requirements.lock\n",
        )
        self.repo.escribe("backend/requirements.lock", LOCK)
        self.repo.escribe("backend/requirements.txt", "boto3\n")
        self.assertRegla("DK-6", "AVISA", "boto3")

    def test_un_pip_install_comentado_no_instala(self):
        self.repo.escribe(
            "backend/Dockerfile", "FROM python:3.14-slim\n# RUN pip install -r requirements.lock\n"
        )
        self.repo.escribe("backend/requirements.lock", LOCK)
        self.repo.escribe("backend/requirements.txt", "boto3\n")
        self.assertSinRegla("DK-6")

    def test_el_lock_de_otro_componente_no_cuenta(self):
        self.repo.escribe("backend/Dockerfile", "RUN pip install -r requirements.txt\n")
        self.repo.escribe("backend/requirements.lock", LOCK)
        self.repo.escribe("backend/requirements.txt", "boto3\n")
        self.repo.escribe("correo/Dockerfile", DOCKERFILE)
        self.repo.escribe("correo/requirements.lock", LOCK)
        self.repo.escribe("correo/requirements.txt", "numpy\n")
        r = self.repo.juzga()
        avisos = [h.archivo for h in r.hallazgos if h.regla == "DK-6"]
        self.assertEqual(["correo/requirements.lock"], avisos)


if __name__ == "__main__":
    unittest.main()
