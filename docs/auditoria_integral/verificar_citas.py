#!/usr/bin/env python3
"""Citas entre documentos, comentarios y código: adónde apuntan y si el destino existe.

    python docs/auditoria_integral/verificar_citas.py            # resumen y las marcadas
    python docs/auditoria_integral/verificar_citas.py --csv citas.csv

Adaptación de la metodología de `analisis_leyes`: un corpus con coordenadas (aquí,
archivos versionados y nombres definidos en el código en vez de artículos), cada cita con
su posición exacta y un estado para su destino. El programa no decide si una cita marcada
es un problema: un documento de historia nombra a propósito archivos que ya no están, y
muchos nombres son de las aplicaciones o de la fábrica. Eso lo decide quien la lee.

Sólo biblioteca estándar y sólo lectura. No es un juez: no corre en el CI de nadie.
"""

import argparse
import ast
import collections
import csv
import pathlib
import re
import subprocess

RAIZ = pathlib.Path(__file__).resolve().parents[2]
PROPIOS = ("jueces/", "tests/", "resumen/", "docs/", ".github/")
CODIGO = re.compile(r"``?([^`\n]{2,160}?)``?")
ENLACE = re.compile(r"\]\((?!https?:|#|mailto:)([^)\s]+)\)")
RUTA = re.compile(r"^(?P<ruta>[\w./-]+\.(?:py|md|ya?ml|toml|lock|historial))(?::(?P<linea>\d+))?$")
FUNCION = re.compile(r"^(?:[\w./]+\.)?(?P<nombre>[A-Za-z_]\w*)\(\)$")
PRUEBA = re.compile(r"\btest_\w+")
# Marcas de que la frase habla del pasado: lo equivalente a «derogado» en una ley.
PASADO = re.compile(r"[Hh]asta el|retir|borr[óa]|no exist|ya no|antes|se quitó|eliminad", re.I)


def versionados():
    salida = subprocess.run(
        ["git", "-C", str(RAIZ), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        capture_output=True,
        check=True,
        encoding="utf-8",
    ).stdout
    archivos = [a for a in salida.split("\0") if a and (RAIZ / a).is_file()]
    # Los informes de la auditoría citan defectos ya corregidos: no son corpus.
    return [a for a in archivos if not a.startswith("docs/auditoria_integral/")]


def definidos(archivos, textos):
    nombres = collections.defaultdict(set)
    for a in archivos:
        if a.endswith(".py"):
            for n in ast.walk(ast.parse(textos[a])):
                if isinstance(n, ast.FunctionDef | ast.ClassDef):
                    nombres[n.name].add(a)
    return nombres


def destino_ruta(ruta, linea, origen, archivos, textos):
    ruta = ruta.removeprefix("./")
    vecino = (pathlib.PurePosixPath(origen).parent / ruta).as_posix()
    hallados = [a for a in archivos if a in (ruta, vecino)]
    if not hallados:
        hallados = [a for a in archivos if "/" not in ruta and a.rsplit("/", 1)[-1] == ruta]
    if len(hallados) > 1:
        return "destino ambiguo"
    if not hallados:
        return "destino ausente" if ruta.startswith(PROPIOS) else "fuera del corpus"
    if linea and int(linea) > len(textos[hallados[0]].splitlines()):
        return "línea fuera del archivo"
    return "destino indexado"


def clasificar(cita, clase, origen, archivos, textos, nombres):
    """El estado del destino, o None si lo que va entre acentos graves no es una cita."""
    if m := RUTA.match(cita):
        estado = destino_ruta(m["ruta"], m["linea"], origen, archivos, textos)
        return "destino ausente" if (clase, estado) == ("enlace", "fuera del corpus") else estado
    if m := FUNCION.match(cita):
        return "destino indexado" if m["nombre"] in nombres else "nombre no definido"
    if PRUEBA.fullmatch(cita):
        existe = f"tests/{cita}.py" in archivos or cita in nombres
        return "destino indexado" if existe else "destino ausente"
    return None


def lineas_con_citas(archivos, textos):
    for origen in archivos:
        if origen.startswith("semilla.lock"):
            continue
        for n, linea in enumerate(textos[origen].splitlines(), 1):
            if not origen.endswith(".py") or re.search(r"`|#", linea):
                yield origen, n, linea


def citas(archivos, textos):
    nombres = definidos(archivos, textos)
    for origen, n, linea in lineas_con_citas(archivos, textos):
        candidatos = [(m.group(1).strip(), "código") for m in CODIGO.finditer(linea)]
        candidatos += [(m.group(1).split("#")[0], "enlace") for m in ENLACE.finditer(linea)]
        for cita, clase in candidatos:
            estado = clasificar(cita, clase, origen, archivos, textos, nombres)
            if estado is None:
                continue
            if estado != "destino indexado" and PASADO.search(linea):
                estado += " (en pasado)"
            yield {"origen": origen, "linea": n, "cita": cita, "estado": estado}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--csv", default=None)
    args = p.parse_args()
    archivos = versionados()
    textos = {a: (RAIZ / a).read_text(encoding="utf-8", errors="replace") for a in archivos}
    filas = list(citas(archivos, textos))
    if not filas:
        raise SystemExit("ninguna cita leída: un verificador que no mira nada no aprueba")
    print(f"{len(archivos)} archivos, {len(filas)} citas")
    for estado, n in collections.Counter(f["estado"] for f in filas).most_common():
        print(f"  {n:5d}  {estado}")
    for f in filas:
        if f["estado"] in ("destino ausente", "línea fuera del archivo", "nombre no definido"):
            print(f"{f['origen']}:{f['linea']}: {f['estado']}: {f['cita']}")
    if args.csv:
        with open(args.csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(filas[0]))
            w.writeheader()
            w.writerows(filas)


if __name__ == "__main__":
    main()
