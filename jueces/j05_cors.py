#!/usr/bin/env python3
"""j05 — CORS por dominio, nunca por IP ni comodín.

Implementa el punto 5 de la Guía 8.

  El navegador arma la cabecera `Origin` con el dominio de la barra de
  direcciones, NUNCA con la IP del servidor. Así que un origen escrito por IP no
  calza jamás con una petición real —es configuración muerta que parece
  configuración— y `"*"` abre el servicio a cualquier origen de internet.

DOS DEFECTOS DISTINTOS, Y EL SEGUNDO ES PEOR
  1. `allow_origins=["*"]`: el servicio acepta a cualquiera.
  2. El repositorio declara `CORS_ORIGINS` en su `.env.example`, lo lee en su
     configuración... y el middleware no lo usa. Entonces alguien escribe
     `CORS_ORIGINS=https://iam.conaf.cl` en el `.env` del servidor, lo da por
     cerrado, y no pasa absolutamente nada. Una variable inerte es peor que una
     variable ausente: la ausente se nota.

NO USAR CORS NO ES UN DEFECTO
  `coipo_prensa2` y `COIPO_ENTREGA_PLANTA` no registran `CORSMiddleware` en
  absoluto, y es correcto: el nginx del contenedor `app` sirve el frontend y
  proxea el backend bajo el MISMO origen, así que el navegador nunca emite una
  petición cruzada. Ahí no hay nada que juzgar, y este juez lo declara NO_APLICA
  (`no_corresponde`) en vez de inventarse un hallazgo. Hasta el 2026-11-21 este
  párrafo decía «NO EVALUADO», que es otro veredicto y frena el gate.

CALIBRACIÓN INVERSA (medida el 2026-09-05)
  coipo_dendroenergia  -> VERDE: `allow_origins=settings.cors_origins`, y su
                          `.env.example` trae un dominio real.
  coipo_prensa2        -> NO_APLICA: no usa CORS (mismo origen).
  COIPO_ENTREGA_PLANTA -> NO_APLICA: no usa CORS (mismo origen).
  una aplicación       -> ROJO por los dos defectos a la vez: su `main.py`
                          cablea `allow_origins=["*"]` mientras su configuración
                          define una lista de orígenes que no usa nadie. (Sin
                          nombre desde el 2026-11-21: este repositorio es
                          público, y la calibración no necesita decir cuál.)
"""

from __future__ import annotations

import ast
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import Repo, Resultado, ejecutar, sin_indice, suprimido  # noqa: E402

PERFILES = ("aplicacion",)

# Un origen escrito por IP: `http://192.0.2.10:8111`. El navegador nunca manda
# esto como Origin, asi que la entrada no casa nunca con una peticion real.
ORIGEN_POR_IP = re.compile(r"^https?://(\d{1,3}\.){3}\d{1,3}(:\d+)?/?$")

ES_PRUEBA = re.compile(
    r"(^|/)(tests?|__tests__|spec|fixtures)(/|$)"
    r"|(^|/)conftest\.py$|(^|/)test_[^/]*$|[^/]*(_test|\.test)\.py$"
)


def _archivos_python(repo: Repo) -> list[str]:
    return [r for r in repo.versionados() if r.endswith(".py") and not ES_PRUEBA.search(r)]


def _literales(nodo: ast.AST) -> list[str] | None:
    """Devuelve la lista de textos si el nodo es una lista/tupla literal."""
    if not isinstance(nodo, (ast.List, ast.Tuple)):
        return None
    valores = []
    for e in nodo.elts:
        if isinstance(e, ast.Constant) and isinstance(e.value, str):
            valores.append(e.value)
        else:
            return None  # mezcla literal y no literal: no se juzga a ciegas
    return valores


def _constantes(arbol: ast.Module) -> dict[str, ast.expr]:
    """nombre -> valor de las constantes del módulo que se escriben UNA sola vez.

    Una que se reasigna o se amplía (`ORIGENES += ...`) no se juzga: no se sabe qué vale."""
    escrituras = Counter(
        n.id for n in ast.walk(arbol) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)
    )
    constantes: dict[str, ast.expr] = {}
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign):
            destinos = nodo.targets
        elif isinstance(nodo, ast.AnnAssign):
            destinos = [nodo.target]
        else:
            continue
        for d in destinos:
            if isinstance(d, ast.Name) and nodo.value is not None and escrituras[d.id] == 1:
                constantes[d.id] = nodo.value
    return constantes


def _literales_ampliados(nodo: ast.AST, constantes: dict[str, ast.expr]) -> list[str]:
    """Los textos que se leen en lo que `_literales` no juzga: una cadena suelta, un
    conjunto, una lista que mezcla literales y configuración, una constante del módulo."""
    if isinstance(nodo, ast.Name):
        nodo = constantes.get(nodo.id, nodo)
    elementos = nodo.elts if isinstance(nodo, (ast.List, ast.Tuple, ast.Set)) else [nodo]
    return [e.value for e in elementos if isinstance(e, ast.Constant) and isinstance(e.value, str)]


def _acepta_cualquiera(patron: str) -> bool:
    """¿Este `allow_origin_regex` casa orígenes que no tienen nada en común?"""
    try:
        return all(re.fullmatch(patron, o) for o in ("https://a.invalid", "https://zz9.test:81"))
    except re.error:
        return False


def _nombre(nodo: ast.AST) -> str:
    return nodo.attr if isinstance(nodo, ast.Attribute) else getattr(nodo, "id", "")


def _llamadas_cors(arbol: ast.Module):
    """`app.add_middleware(CORSMiddleware, ...)`, en cualquiera de sus formas."""
    # `from ... import CORSMiddleware as X`: salía NO_APLICA hasta el 2026-12-27.
    cors = {"CORSMiddleware"} | {
        a.asname
        for n in ast.walk(arbol)
        if isinstance(n, ast.ImportFrom)
        for a in n.names
        if a.name == "CORSMiddleware" and a.asname
    }
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue
        nombre = _nombre(nodo.func)
        # `Middleware(CORSMiddleware, ...)`, el de `FastAPI(middleware=[...])`, se lee
        # desde el 2026-12-27: salía NO_APLICA, «no se registra CORSMiddleware».
        registra = nombre in ("add_middleware", "Middleware")
        if nombre in cors or (registra and nodo.args and _nombre(nodo.args[0]) in cors):
            yield nodo


def _declara_cors_origins(repo: Repo) -> bool:
    for linea in repo.lineas(".env.example"):
        limpia = linea.strip()
        if not limpia.startswith("#") and limpia.split("=")[0].strip() == "CORS_ORIGINS":
            return True
    return False


def comprobar(repo: Repo, r: Resultado) -> None:
    # Sin índice no hay archivos que leer, y «no encontré CORSMiddleware» saldría
    # NO_APLICA: cero de cero (auditoría del 2026-10-25).
    if sin_indice(repo, r):
        return
    encontrado = False
    ilegibles: list[str] = []

    for ruta in _archivos_python(repo):
        texto = repo.texto(ruta)
        if texto is None or "CORSMiddleware" not in texto:
            continue
        try:
            arbol = ast.parse(texto, filename=ruta)
        except (SyntaxError, ValueError) as e:  # ValueError: bytes nulos en Python 3.10
            # Ruidoso a proposito: un archivo que no parsea no se declara limpio.
            r.no_evaluado.append(f"{ruta}: no se pudo parsear ({getattr(e, 'msg', e)}).")
            ilegibles.append(ruta)
            continue

        lineas = texto.splitlines()
        constantes = _constantes(arbol)
        for llamada in _llamadas_cors(arbol):
            encontrado = True
            r.comprobo(f"CORS ({ruta}:{llamada.lineno})")
            _juzgar(repo, r, ruta, lineas, llamada, constantes)

    if encontrado:
        return
    for ruta in ilegibles:
        # Nombra `CORSMiddleware` y no se pudo leer: decir NO_APLICA era falso
        # (2026-12-27). Avisa, porque puede ser sintaxis más nueva que el python del runner.
        r.avisa(
            "G8-5",
            ruta,
            "no se pudo leer este archivo, que nombra `CORSMiddleware`: no se sabe qué "
            "orígenes acepta",
            "un `*` o una IP en `allow_origins` pasaría sin que nadie lo viera",
            arreglo="si el archivo es válido en el python de la imagen, revisar sus orígenes "
            "a mano (Guía 8, punto 5)",
        )
    if not ilegibles:
        # NO es un hallazgo: detras del nginx del contenedor `app` el frontend y
        # el backend comparten origen y el navegador no emite peticion cruzada.
        r.no_corresponde(
            "no se registra `CORSMiddleware` en ningún archivo versionado: esta "
            "aplicación sirve su frontend y su API bajo el mismo origen detrás del "
            "nginx del contenedor `app`, así que el navegador nunca emite una "
            "petición cruzada y no hay CORS que configurar. OJO: si en el futuro "
            "otra aplicación CONAF va a consumir esta API desde otro dominio, "
            "entonces sí hará falta (Guía 8, punto 5)."
        )


def _juzgar(
    repo: Repo,
    r: Resultado,
    ruta: str,
    lineas: list[str],
    llamada: ast.Call,
    constantes: dict[str, ast.expr],
) -> None:
    claves = {k.arg: k.value for k in llamada.keywords if k.arg}
    _juzgar_regex(r, ruta, lineas, claves.get("allow_origin_regex"))
    origenes = claves.get("allow_origins")
    if origenes is None:
        return

    n = origenes.lineno
    enteros = _literales(origenes)
    # Lo que se lee desde el 2026-12-27 —`Middleware(...)`, otro nombre en el `import`, una
    # cadena suelta, una lista mezclada, una constante del módulo— sólo AVISA: hasta ese día salía verde, y ampliar
    # lo que bloquea es una mayor nueva (`docs/VERSIONADO.md`).
    nombres = {_nombre(llamada.func), *(_nombre(a) for a in llamada.args[:1])}
    de_siempre = "CORSMiddleware" in nombres and "Middleware" not in nombres
    bloquea = enteros is not None and de_siempre
    valores = enteros if enteros is not None else _literales_ampliados(origenes, constantes)

    if enteros is None and not any(v == "*" or ORIGEN_POR_IP.match(v.strip()) for v in valores):
        # Viene de la configuracion (`settings.cors_origins`): la forma correcta.
        # El valor real lo pone el `.env` del servidor y no pasa por git.
        return

    if motivo := suprimido(lineas, n - 1, "G8-5"):
        r.supresiones.append(f"{ruta}:{n} allow_origins literal — {motivo}")
        return

    credenciales = claves.get("allow_credentials")
    con_credenciales = not (isinstance(credenciales, ast.Constant) and credenciales.value is False)
    defectos: list[tuple[str, str, str]] = []  # mensaje, manifestación, arreglo

    if "*" in valores:
        agravante = (
            " Y `allow_credentials` no está en False, así que un sitio hostil puede "
            "leer respuestas autenticadas con la sesión de la persona."
            if con_credenciales
            else " `allow_credentials=False` limita el daño —el navegador no adjunta la "
            "cookie— pero deja abierto todo lo que responda sin autenticación."
        )
        defectos.append(
            (
                "`allow_origins` acepta `*`",
                "cualquier página de internet puede llamar a esta API desde el navegador "
                "de un funcionario." + agravante,
                "lista explícita de dominios leída de `CORS_ORIGINS`, nunca `*` (Guía 8, punto 5)",
            )
        )

    for v in valores:
        if ORIGEN_POR_IP.match(v.strip()):
            defectos.append(
                (
                    f"`allow_origins` incluye la IP `{v}`",
                    "el navegador arma `Origin` con el dominio de la barra de "
                    "direcciones, nunca con la IP del servidor: esa entrada no va a "
                    "casar jamás con una petición real. Es configuración muerta que "
                    "parece configuración, y la petición legítima se rechaza",
                    "escribir el dominio (`https://<app>.conaf.cl`). No hace "
                    "falta que exista todavía en el DNS para configurarlo",
                )
            )

    # El defecto peor: la variable existe, se documenta... y no la usa nadie. Sólo con la
    # lista entera a la vista: una mezclada puede estar leyendo `CORS_ORIGINS`.
    if enteros is not None and _declara_cors_origins(repo):
        defectos.append(
            (
                "`allow_origins` está cableado en el código mientras el repositorio "
                "declara `CORS_ORIGINS` en su `.env.example`",
                "quien despliegue va a escribir `CORS_ORIGINS=https://...` en el `.env` "
                "del servidor, va a dar el asunto por cerrado, y no va a pasar nada: la "
                "variable es inerte. Una variable que miente es peor que una ausente, "
                "porque la ausente se nota",
                "pasar la lista desde la configuración —`allow_origins="
                "settings.cors_origins`— o borrar `CORS_ORIGINS` del "
                "`.env.example` para que nadie crea que sirve",
            )
        )

    for mensaje, manifestacion, arreglo in defectos:
        if bloquea:
            r.bloquea("G8-5", ruta, mensaje, manifestacion, linea=n, arreglo=arreglo)
        else:
            r.avisa("G8-5", ruta, mensaje, manifestacion, linea=n, arreglo=arreglo)


def _juzgar_regex(r: Resultado, ruta: str, lineas: list[str], nodo: ast.expr | None) -> None:
    """`allow_origin_regex=".*"` es un `*` escrito de otra forma. AVISA (2026-12-27)."""
    if not (isinstance(nodo, ast.Constant) and isinstance(nodo.value, str)):
        return
    if not _acepta_cualquiera(nodo.value):
        return
    n = nodo.lineno
    if motivo := suprimido(lineas, n - 1, "G8-5"):
        r.supresiones.append(f"{ruta}:{n} allow_origin_regex abierto — {motivo}")
        return
    r.avisa(
        "G8-5",
        ruta,
        f"`allow_origin_regex` acepta cualquier origen (`{nodo.value}`)",
        "equivale a `*`: cualquier página de internet puede llamar a esta API desde el "
        "navegador de un funcionario",
        linea=n,
        arreglo="una expresión anclada al dominio, o la lista explícita leída de "
        "`CORS_ORIGINS` (Guía 8, punto 5)",
    )


if __name__ == "__main__":
    ejecutar("j05", "CORS por dominio, nunca por IP ni `*` (Guía 8, punto 5)", comprobar)
