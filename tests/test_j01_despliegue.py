"""Pruebas de j01 — sobre de despliegue.

Fixtures sintéticos: ningún compose de aquí abajo es copia de un repositorio de
CONAF. Reproducen la FORMA del defecto, no el archivo.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ayuda import CasoConRepo, RepoSintetico  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jueces"))
import j01_despliegue as j01  # noqa: E402

# El compose que cumple el contrato. Cada prueba lo degrada en un solo punto,
# para que el hallazgo no pueda venir de otra cosa.
COMPOSE_BUENO = """\
services:
  backend:
    build:
      context: .
      dockerfile: backend/Dockerfile
    env_file: .env
    healthcheck:
      test: ["CMD", "python", "-c", "import sys; sys.exit(0)"]
      interval: 30s
    mem_limit: 512m
    restart: unless-stopped

  app:
    build:
      context: .
      dockerfile: frontend/Dockerfile
    depends_on:
      - backend
    ports:
      - "${APP_PORT:-8080}:8000"
    mem_limit: 128m
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "true"]
"""

NGINX_BUENO = """\
server {
    listen 8000;
    resolver 127.0.0.11 valid=10s ipv6=off;
    set $destino backend;
    location /api/ {
        proxy_pass http://$destino:8000$request_uri;
    }
}
"""

NGINX_LITERAL = """\
server {
    listen 8000;
    location /api/ {
        proxy_pass http://backend:8000/api/;
    }
}
"""


class PruebaCompose(CasoConRepo):
    MODULO = j01

    def _base(self, compose: str = COMPOSE_BUENO) -> None:
        self.repo.escribe("docker-compose.yml", compose)
        self.repo.escribe(".dockerignore", ".git\n.env\nnode_modules\n")
        self.repo.escribe("frontend/nginx.conf", NGINX_BUENO)

    def test_el_compose_correcto_no_bloquea(self):
        """El caso de referencia. Si esto falla, el resto de las pruebas mienten."""
        self._base()
        self.assertSinBloqueos()

    def test_version_obsoleta_bloquea(self):
        self._base("version: '3.8'\n" + COMPOSE_BUENO)
        self.assertRegla("G8-7", "BLOQUEA", "`version:`")

    def test_dos_servicios_con_puerto_bloquean(self):
        self._base(
            COMPOSE_BUENO.replace(
                "    env_file: .env\n", '    env_file: .env\n    ports:\n      - "9000:8000"\n'
            )
        )
        self.assertRegla("G8-7", "BLOQUEA", "publican puerto")

    def test_ningun_puerto_bloquea(self):
        """Sin puerto no hay smoke test posible: el despliegue no se puede verificar."""
        self._base(COMPOSE_BUENO.replace('    ports:\n      - "${APP_PORT:-8080}:8000"\n', ""))
        self.assertRegla("G8-7", "BLOQUEA", "ningún servicio publica un puerto")

    def test_base_de_datos_en_el_compose_bloquea(self):
        self._base(
            COMPOSE_BUENO
            + """
  db:
    image: postgres:17-alpine
    restart: unless-stopped
    mem_limit: 1g
    healthcheck:
      test: ["CMD", "true"]
"""
        )
        self.assertRegla("DK-3", "BLOQUEA", "motor de base de datos")

    def test_compose_ausente_no_se_declara_limpio(self):
        """«No pude evaluar» y «evalué y está bien» no son lo mismo."""
        self.repo.escribe("README.md", "# x\n")
        r = self.repo.juzga()
        self.assertEqual([], r.bloqueantes)
        self.assertTrue(r.no_evaluado)

    def test_compose_inparseable_no_se_declara_limpio(self):
        """Un parser que no entiende un archivo no puede dar verde.

        Es la razón de que carga_yaml lance en vez de adivinar: un compose mal
        leído produciría un veredicto por el motivo equivocado.
        """
        # Hasta el 2026-10-25 el ejemplo era un escalar en bloque (`command: |`),
        # que desde ese día se entiende; una etiqueta (`!reset`) sigue sin entenderse.
        self.repo.escribe("docker-compose.yml", "services:\n  backend:\n    ports: !reset []\n")
        r = self.repo.juzga()
        self.assertEqual([], r.bloqueantes)
        self.assertTrue(any("no se pudo verificar" in n for n in r.no_evaluado))

    def test_avisos_de_robustez(self):
        self._base("""\
services:
  app:
    build:
      context: .
    ports:
      - "8080:8000"
""")
        r = self.repo.juzga()
        for codigo, fragmento in (
            ("G8-7", "no tiene healthcheck"),
            ("OPS-1", "no declara `mem_limit`"),
            ("G8-7", "no declara `restart:`"),
        ):
            with self.subTest(fragmento=fragmento):
                self.assertRegla(codigo, "AVISA", fragmento, r)

    def test_un_servicio_de_imagen_upstream_no_exige_healthcheck(self):
        """El `app` de coipo_n8n es un nginx traductor sin healthcheck, a propósito.

        Exigírselo a una imagen de terceros que no controlas es la clase de
        regla que la gente suprime, y con ella suprime las que sí importan.
        """
        self._base("""\
services:
  app:
    image: nginx:1.27-alpine
    ports:
      - "8125:8000"
    mem_limit: 128m
    restart: unless-stopped
""")
        r = self.repo.juzga()
        self.assertSinBloqueos(r)
        avisos = [h.mensaje for h in r.hallazgos if h not in r.bloqueantes]
        self.assertFalse([a for a in avisos if "healthcheck" in a], avisos)


class PruebaContextoDeBuild(CasoConRepo):
    MODULO = j01

    def test_context_raiz_sin_dockerignore_bloquea(self):
        """El defecto real de COIPO_ENTREGA_PLANTA, reproducido en sintético."""
        self.repo.escribe("docker-compose.yml", COMPOSE_BUENO)
        self.repo.escribe("frontend/nginx.conf", NGINX_BUENO)
        self.assertRegla("DK-4", "BLOQUEA", "falta `.dockerignore`")

    def test_dockerignore_que_no_excluye_env_bloquea(self):
        """El defecto real del caso de j09: existe, pero deja pasar el .env."""
        self.repo.escribe("docker-compose.yml", COMPOSE_BUENO)
        self.repo.escribe("frontend/nginx.conf", NGINX_BUENO)
        self.repo.escribe(".dockerignore", ".git\n**/node_modules\nfrontend/dist\n")
        self.assertRegla("DK-4", "BLOQUEA", "no excluye `.env`")

    def test_sin_dockerignore_y_sin_contexto_raiz_avisa(self):
        """La rama AVISA de DK-4: hoy nada viaja de más, pero el primer `context: .`
        que alguien añada lo hará sin avisar."""
        self.repo.escribe(
            "docker-compose.yml",
            COMPOSE_BUENO.replace(
                "      context: .\n      dockerfile: backend/Dockerfile\n",
                "      context: ./backend\n",
            ).replace(
                "      context: .\n      dockerfile: frontend/Dockerfile\n",
                "      context: ./frontend\n",
            ),
        )
        self.repo.escribe("frontend/nginx.conf", NGINX_BUENO)
        r = self.repo.juzga()
        self.assertRegla("DK-4", "AVISA", "no hay `.dockerignore` en la raíz", r)
        self.assertSinBloqueos(r)

    def test_sin_builds_no_se_exige_dockerignore(self):
        """Un encuadre operativo que solo usa `image:` no tiene contexto que proteger."""
        self.repo.escribe(
            "docker-compose.yml",
            """\
services:
  app:
    image: nginx:1.27-alpine
    ports:
      - "8125:8000"
    mem_limit: 128m
    restart: unless-stopped
""",
        )
        # Hasta el 2026-11-25 sólo afirmaba `assertSinBloqueos()`: sin `.dockerignore` y
        # sin `context: .` DK-4 AVISA, así que la prueba pasaba igual si se exigía.
        r = self.repo.juzga()
        self.assertSinBloqueos(r)
        self.assertSinRegla("DK-4", r)


class PruebaNginxInterno(CasoConRepo):
    MODULO = j01

    def _con_nginx(self, contenido: str) -> None:
        self.repo.escribe("docker-compose.yml", COMPOSE_BUENO)
        self.repo.escribe(".dockerignore", ".git\n.env\n")
        self.repo.escribe("frontend/nginx.conf", contenido)

    def test_proxy_pass_literal_sin_resolver_avisa(self):
        """Avisa y no bloquea: `NG-1` no tiene documento que la respalde.

        Ver REGLAS.md, «Reglas sin fuente escrita». El defecto es real y
        verificable, pero una regla que nadie escribio no puede detener el
        despliegue de siete repositorios que la incumplen.
        """
        self._con_nginx(NGINX_LITERAL)
        self.assertRegla("NG-1", "AVISA", "sin `resolver`")

    def test_upstream_en_variable_con_resolver_no_avisa(self):
        """La única forma eximida: el upstream en `$variable` y un `resolver`.

        Hasta el 2026-11-21 esta prueba se llamaba `test_con_resolver_no_bloquea` y
        comprobaba `assertSinBloqueos` sobre una regla que SÓLO avisa: un NG-1 falso
        sobre la forma correcta la pasaba igual."""
        self._con_nginx(NGINX_BUENO)
        self.assertSinRegla("NG-1")

    def test_nombre_literal_con_resolver_sigue_avisando(self):
        """`resolver` sólo actúa sobre un upstream en variable: con un nombre literal
        nginx lo resuelve una vez al arrancar, haya o no `resolver` en el bloque."""
        self._con_nginx(
            NGINX_LITERAL.replace(
                "    listen 8000;\n", "    listen 8000;\n    resolver 127.0.0.11 valid=10s;\n"
            )
        )
        self.assertRegla("NG-1", "AVISA", "`backend`")

    def test_proxy_pass_a_ip_no_bloquea(self):
        """El vhost del host proxea a 127.0.0.1:APP_PORT y eso es correcto.

        Marcarlo confundiría el nginx de dentro del contenedor con el de fuera,
        que son dos cosas distintas con dos contratos distintos.
        """
        self._con_nginx("""\
server {
    listen 80;
    location / {
        proxy_pass http://127.0.0.1:8113;
    }
}
""")
        self.assertSinRegla("NG-1")

    def test_se_puede_suprimir_con_motivo(self):
        self._con_nginx(
            NGINX_LITERAL.replace(
                "        proxy_pass http://backend:8000/api/;",
                "        # coipo-jueces:ignorar(NG-1) upstream fijo por decisión de red\n"
                "        proxy_pass http://backend:8000/api/;",
            )
        )
        r = self.repo.juzga()
        self.assertSinRegla("NG-1", r)
        self.assertEqual(1, len(r.supresiones))


class PruebaDelPropioJuez(unittest.TestCase):
    def test_el_juez_detecta_lo_que_dice_detectar(self):
        """Se planta la violación y se exige que el verificador la vea.

        Sin esto, vaciar `comprobar_nginx_interno` deja la suite en verde.
        """
        repo = RepoSintetico(j01)
        try:
            repo.escribe("docker-compose.yml", COMPOSE_BUENO)
            repo.escribe(".dockerignore", ".git\n.env\n")
            repo.escribe("frontend/nginx.conf", NGINX_LITERAL)
            self.assertTrue(
                [h for h in repo.juzga().hallazgos if h.regla == "NG-1"],
                "el juez dejó pasar un proxy_pass literal sin resolver",
            )
        finally:
            repo.cierra()


class PruebaAuditoria20261227(CasoConRepo):
    """Falsos rojos y falsos verdes de la auditoría del 2026-12-27."""

    MODULO = j01

    def _con(self, compose: str, dockerignore: str = ".env\n") -> None:
        self.repo.escribe("docker-compose.yml", compose)
        self.repo.escribe(".dockerignore", dockerignore)

    def _servicio(self, imagen: str) -> str:
        return COMPOSE_BUENO + f"\n  otro:\n    image: {imagen}\n    restart: always\n"

    def test_lo_que_empieza_como_un_motor_y_no_lo_es_no_bloquea(self):
        for imagen in ("postgrest/postgrest:v12", "mongo-express:1", "oraclelinux:9"):
            with self.subTest(imagen=imagen):
                self._con(self._servicio(imagen))
                self.assertSinRegla("DK-3")

    def test_un_motor_con_registro_delante_avisa(self):
        for imagen in (
            "postgis/postgis:17-3.5",
            "docker.io/library/postgres:17",
            "mcr.microsoft.com/mssql/server:2022-latest",
        ):
            with self.subTest(imagen=imagen):
                self._con(self._servicio(imagen))
                self.assertRegla("DK-3", "AVISA", "motor de base de datos")
                self.assertSinBloqueos()

    def test_las_formas_de_siempre_siguen_bloqueando(self):
        for imagen in ("postgres:17", "mysql/mysql-server:8", "mongo"):
            with self.subTest(imagen=imagen):
                self._con(self._servicio(imagen))
                self.assertRegla("DK-3", "BLOQUEA", "motor de base de datos")

    def test_dockerignore_sin_env_y_contextos_acotados_avisa(self):
        """Tener el archivo no puede costar más que no tenerlo."""
        compose = COMPOSE_BUENO.replace("context: .\n", "context: ./backend\n")
        self._con(compose, ".git\n")
        r = self.repo.juzga()
        self.assertSinBloqueos(r)
        self.assertRegla("DK-4", "AVISA", "no excluye `.env`", r)

    def test_dockerignore_sin_env_y_contexto_que_no_se_sabe_bloquea(self):
        for contexto in ("..", "${RAIZ}", "./backend/.."):
            with self.subTest(contexto=contexto):
                compose = COMPOSE_BUENO.replace("context: .\n", f"context: {contexto}\n")
                self._con(compose, ".git\n")
                self.assertRegla("DK-4", "BLOQUEA", "no excluye `.env`")

    def test_build_con_image_tambien_necesita_healthcheck(self):
        self._con(
            COMPOSE_BUENO.replace(
                '    healthcheck:\n      test: ["CMD", "true"]\n', "    image: conaf/app\n"
            )
        )
        self.assertRegla("G8-7", "AVISA", "`app` no tiene healthcheck")

    def test_deploy_sin_limite_de_memoria_avisa(self):
        self._con(COMPOSE_BUENO.replace("    mem_limit: 128m\n", "    deploy: {replicas: 1}\n"))
        self.assertRegla("OPS-1", "AVISA", "`app`")

    def test_deploy_con_limite_de_memoria_no_avisa(self):
        self._con(
            COMPOSE_BUENO.replace(
                "    mem_limit: 128m\n", "    deploy: {resources: {limits: {memory: 128m}}}\n"
            )
        )
        self.assertSinRegla("OPS-1")

    def test_proxy_pass_en_una_sola_linea_avisa(self):
        self._con(COMPOSE_BUENO)
        self.repo.escribe(
            "nginx.conf",
            "# location /x/ { proxy_pass http://viejo:1; }\n\n"
            "location /api/ { proxy_pass http://backend:8000; }\n",
        )
        r = self.repo.juzga()
        self.assertEqual(3, self.assertRegla("NG-1", "AVISA", "`backend`", r).linea)
        self.assertEqual(1, len([h for h in r.hallazgos if h.regla == "NG-1"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
