#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Actualiza los canales Animax Latino dentro de mi_lista.m3u.

Los enlaces de Animax son tokens temporales (duran ~2 horas). Por eso el
workflow .github/workflows/animax.yml corre cada 30 minutos y este script
vuelve a pedir los enlaces nuevos a la API del sitio.

Uso:
    python3 animax.py                          # actualiza el bloque en mi_lista.m3u
    python3 animax.py --merge mi_lista.m3u     # igual, indicando el archivo
    python3 animax.py --out Animax_Latino.m3u  # lista aparte, solo Animax
"""

import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime

BASE = "https://animaxlatino.ai.studio"
USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Mobile Safari/537.36"
)

INI = "# ===== ANIMAX LATINO (auto) ====="
FIN = "# ===== FIN ANIMAX ====="

# Los 6 canales propios de Animax (los demas de la API son Pluto TV, etc.)
CANALES = {
    "animax-latino-principal": "Animax Latino",
    "animax-clasicos-24-7": "Animax Clásico",
    "animax-max-24-7": "Animax MAX",
    "animax-movies-24-7": "Animax Movies",
    "animax-kpop-jpop-24-7": "Animax K-POP and J-POP!",
    "animax-doramas-24-7": "Animax Doramas",
}


def pedir_json(ruta, intentos=3):
    """Pide JSON a la API, con reintentos por si falla la red."""
    url = ruta if ruta.startswith("http") else BASE + ruta
    ultimo_error = None

    for intento in range(1, intentos + 1):
        try:
            pedido = urllib.request.Request(
                url,
                headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            )
            with urllib.request.urlopen(pedido, timeout=60) as r:
                return json.loads(r.read().decode("utf-8", errors="replace"))
        except Exception as e:
            ultimo_error = e
            if intento < intentos:
                time.sleep(2 * intento)

    raise ultimo_error


def obtener_canales():
    """Devuelve los 6 canales Animax con su stream actual."""
    datos = pedir_json("/api/tv-channels")
    por_id = {c.get("id"): c for c in datos.get("channels", [])}
    canales = []

    for cid, nombre in CANALES.items():
        canal = por_id.get(cid, {})
        try:
            ahora = pedir_json(
                "/api/animax-tv/now?channel=" + urllib.parse.quote(cid)
            )
        except Exception as e:
            print("Aviso: no se pudo consultar %s: %s" % (cid, e))
            ahora = {}

        stream = ahora.get("streamUrl") or ""
        if stream.startswith("/"):
            stream = BASE + stream

        logo = canal.get("logo") or ""
        if logo.startswith("/"):
            logo = BASE + logo

        canales.append(
            {
                "id": cid,
                "name": nombre,
                "logo": logo,
                "stream": stream,
            }
        )
        print("  %-28s %s" % (cid, "OK" if stream else "sin stream"))

    return canales


def leer_bloque(texto):
    """Lee el bloque Animax que ya existe y lo devuelve como {id: [lineas]}."""
    if INI not in texto:
        return {}
    parte = texto.split(INI, 1)[1]
    if FIN in parte:
        parte = parte.split(FIN, 1)[0]

    entradas = {}
    extinf = None
    clave = None
    for linea in parte.splitlines():
        linea = linea.strip()
        if not linea:
            continue
        if linea.startswith("#EXTINF"):
            extinf = linea
            m = re.search(r'tvg-id="([^"]*)"', linea)
            clave = m.group(1) if m else linea
        elif linea.startswith("#"):
            continue
        elif extinf:
            entradas[clave] = [extinf, linea]
            extinf = None
            clave = None
    return entradas


def construir_bloque(canales, viejos=None):
    """Arma las lineas del bloque Animax, conservando lo viejo si falla algo."""
    viejos = viejos or {}
    filas = []

    for canal in canales:
        stream = canal.get("stream")
        if not stream:
            previo = viejos.get(canal["id"])
            if previo:
                print("  Usando enlace anterior de %s" % canal["id"])
                filas.append(previo)
            else:
                print("  Se omite %s (sin enlace)" % canal["id"])
            continue

        extinf = (
            '#EXTINF:-1 tvg-id="%s" tvg-name="%s" tvg-logo="%s" '
            'group-title="Animax",%s'
            % (canal["id"], canal["name"], canal["logo"], canal["name"])
        )
        filas.append([extinf, stream])

    if not filas:
        return []

    lineas = [INI]
    for extinf, stream in filas:
        lineas.append(extinf)
        lineas.append(stream)
    lineas.append(FIN)
    return lineas


def reemplazar_bloque(texto, bloque):
    """Reemplaza el bloque Animax o lo agrega al final del archivo."""
    if not bloque:
        return texto
    nuevo_bloque = "\n".join(bloque)

    if INI in texto:
        antes, resto = texto.split(INI, 1)
        despues = resto.split(FIN, 1)[1] if FIN in resto else ""
        return antes.rstrip() + "\n" + nuevo_bloque + "\n" + despues.lstrip("\n")

    return texto.rstrip() + "\n\n" + nuevo_bloque + "\n"


def escribir_standalone(canales, ruta):
    """Crea una lista .m3u con solo los canales Animax."""
    lineas = [
        "#EXTM3U",
        "# Animax Latino - solo canales Animax",
        "# Generado: %s" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "# Fuente: %s" % BASE,
        "# Nota: los enlaces son temporales; volver a ejecutar este script.",
        "",
    ]
    for canal in canales:
        if not canal.get("stream"):
            continue
        lineas.append(
            '#EXTINF:-1 tvg-id="%s" tvg-name="%s" tvg-logo="%s" '
            'group-title="Animax",%s'
            % (canal["id"], canal["name"], canal["logo"], canal["name"])
        )
        lineas.append(canal["stream"])

    with open(ruta, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lineas) + "\n")


def main():
    ap = argparse.ArgumentParser(description="Actualiza los canales Animax Latino.")
    ap.add_argument(
        "--merge",
        metavar="ARCHIVO",
        default=None,
        help="archivo m3u donde insertar el bloque (por defecto mi_lista.m3u)",
    )
    ap.add_argument(
        "--out",
        metavar="ARCHIVO",
        default=None,
        help="crear una lista aparte con solo los canales Animax",
    )
    args = ap.parse_args()

    print("Consultando canales Animax...")
    canales = obtener_canales()

    if args.out:
        escribir_standalone(canales, args.out)
        print("Guardado:", args.out)
        return 0

    destino = args.merge or "mi_lista.m3u"
    try:
        with open(destino, "r", encoding="utf-8") as f:
            texto = f.read()
    except FileNotFoundError:
        texto = "#EXTM3U\n"

    viejos = leer_bloque(texto)
    bloque = construir_bloque(canales, viejos)
    if not bloque:
        print("No se pudo obtener ningun canal Animax; no se modifica la lista.")
        return 1

    nuevo = reemplazar_bloque(texto, bloque)
    if nuevo == texto:
        print("Sin cambios.")
        return 0

    with open(destino, "w", encoding="utf-8", newline="\n") as f:
        f.write(nuevo)
    print("Actualizado:", destino)
    return 0


if __name__ == "__main__":
    sys.exit(main())
