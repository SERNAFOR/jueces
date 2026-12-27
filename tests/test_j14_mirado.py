"""Pruebas de FAB-9 (j14): alguien MIRÓ la interfaz antes de desplegar.

Fixtures SINTÉTICOS: este repositorio es público. Negativas primero.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ayuda import CasoConRepo  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "jueces"))
import j14_construccion as j14  # noqa: E402

# La vigencia es el 2026-11-13; el 12 —el día de la publicación, cuando se sembraron dos
# aplicaciones antes de que la regla existiera— sólo avisa.
HOY = "version: 2026-11-13\nfabrica: 2026-11-13\nadopta: semilla\n"
AYER = "version: 2026-11-12\nfabrica: 2026-11-12\nadopta: semilla, interfaz\n"

BASE = """# Construcción
metodologia: smb-metodologia-construir-una-aplicacion-coipo-de-prueba
instancia: conaf
objetivos:
- 1 se leyó
consultas:
- 2026-11-12 ver_metodologia corr-1700000000000-0000abcd
registrado: no aplica: prueba sintética
"""
MIRADO = "mirado: 2026-11-12, npm run comparar:maqueta, 0,00 % en ingreso; diff revisado\n"


class PruebaFab9(CasoConRepo):
    MODULO = j14

    def _fab9(self, r=None):
        r = r or self.repo.juzga()
        return [h for h in r.hallazgos if h.regla == "FAB-9"]

    def _app(self, semilla: str, construccion: str, frontend: bool = True) -> None:
        self.repo.escribe(".semilla", semilla)
        self.repo.escribe("docs/CONSTRUCCION.md", construccion)
        if frontend:
            self.repo.escribe("frontend/package.json", "{}\n")

    def test_sin_mirado_bloquea_en_lo_nuevo(self):
        self._app(HOY, BASE)
        self.assertRegla("FAB-9", "BLOQUEA", "no dice qué se MIRÓ")

    def test_mirado_pendiente_bloquea(self):
        self._app(HOY, BASE + "mirado: [PENDIENTE] fecha y comando\n")
        self.assertRegla("FAB-9", "BLOQUEA", "vacío o pendiente")

    def test_mirado_vacio_bloquea(self):
        self._app(HOY, BASE + "mirado: sí\n")
        self.assertRegla("FAB-9", "BLOQUEA", "vacío o pendiente")

    def test_en_lo_anterior_solo_avisa(self):
        self._app(AYER, BASE)
        self.assertRegla("FAB-9", "AVISA", "no dice qué se MIRÓ")
        self.assertFalse([h for h in self.repo.juzga().bloqueantes if h.regla == "FAB-9"])

    def test_sin_frontend_no_se_pide(self):
        self._app(HOY, BASE, frontend=False)
        self.assertEqual([], self._fab9())

    def test_mirado_completo_pasa(self):
        self._app(HOY, BASE + MIRADO)
        self.assertEqual([], self._fab9())

    def test_mirado_en_lista_tambien_cuenta(self):
        self._app(HOY, BASE + "- " + MIRADO)
        self.assertEqual([], self._fab9())


# La lectura del `mirado:` negado rige desde el 2026-12-08 (VIGENCIA_MIRADO_NEGADO).
NUEVA = "version: 2026-12-08\nfabrica: 2026-12-08\nadopta: semilla\n"
NEGACIONES = [
    "mirado: no lo comprobé: sin navegador en esta sesión\n",
    "mirado: 2026-12-06, no lo comprobé, sin servidor\n",
    "mirado: No se miró la interfaz, solo el backend\n",
    "mirado: sin capturas; la interfaz no cambió\n",
    "mirado: pendiente de mirar con npm run capturas\n",
    "- mirado: no miré los PNG todavía, quedan para mañana\n",
]


class PruebaFab9Negado(CasoConRepo):
    """Un `mirado:` que declara NO haber mirado no es un mirado (2026-12-06)."""

    MODULO = j14

    def _app(self, semilla: str, mirado: str) -> None:
        self.repo.escribe(".semilla", semilla)
        self.repo.escribe("docs/CONSTRUCCION.md", BASE + mirado)
        self.repo.escribe("frontend/package.json", "{}\n")

    def test_negado_bloquea_en_lo_sembrado_desde_la_vigencia(self):
        for mirado in NEGACIONES:
            with self.subTest(mirado=mirado):
                self._app(NUEVA, mirado)
                self.assertRegla("FAB-9", "BLOQUEA", "declara que la interfaz NO se miró")

    def test_negado_en_lo_anterior_solo_avisa(self):
        """Lo que hoy está verde no se pone rojo: lo sembrado antes, sólo aviso."""
        for semilla in (HOY, AYER):
            with self.subTest(semilla=semilla):
                self._app(semilla, NEGACIONES[0])
                r = self.repo.juzga()
                self.assertRegla("FAB-9", "AVISA", "NO se miró", resultado=r)
                self.assertFalse([h for h in r.bloqueantes if h.regla == "FAB-9"])

    def test_un_mirado_real_que_menciona_una_negacion_al_final_pasa(self):
        """La negación se busca al COMIENZO del valor, no en cualquier parte."""
        self._app(NUEVA, MIRADO.rstrip("\n") + "; no lo comprobé en móvil\n")
        self.assertSinRegla("FAB-9")

    def test_un_mirado_real_sigue_pasando(self):
        self._app(NUEVA, MIRADO)
        self.assertSinRegla("FAB-9")


class PruebaContextoFab9(CasoConRepo):
    """El motivo del aviso, sin contradecir las fechas (2026-12-27): decía «regla anterior
    a esta aplicación» en lo sembrado ANTES de la regla, y «posterior» en lo sembrado
    después que no adopta `semilla`."""

    MODULO = j14

    def _mensaje(self, semilla: str, mirado: str) -> str:
        self.repo.escribe(".semilla", semilla)
        self.repo.escribe("docs/CONSTRUCCION.md", BASE + mirado)
        self.repo.escribe("frontend/package.json", "{}\n")
        return self.assertRegla("FAB-9", "AVISA").mensaje

    def test_sembrado_antes_de_la_regla(self):
        self.assertIn("antes de la regla del 2026-11-13", self._mensaje(AYER, ""))

    def test_sembrado_despues_sin_adoptar_semilla(self):
        mensaje = self._mensaje("fabrica: 2026-12-20\nadopta: interfaz\n", NEGACIONES[0])
        self.assertIn("declara no adoptar `semilla`", mensaje)
        self.assertNotIn("posterior", mensaje)
