import urllib.request

LISTAS = [
    "https://raw.githubusercontent.com/JMigue85/IPTV-SV/refs/heads/main/IPTVSV.m3u",
    "https://github.com/luisms123/tdt/raw/refs/heads/master/listamexico.m3u",
]

def bajar(url):
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        return r.read().decode("utf-8-sig", errors="replace")

cabecera = "#EXTM3U"
salida, vistos = [], set()

for url in LISTAS:
    bloque, nuevos = [], 0
    for linea in bajar(url).splitlines():
        linea = linea.strip()
        if not linea:
            continue
        if linea.startswith("#EXTM3U"):
            if len(linea) > len(cabecera):
                cabecera = linea  # conserva la guia de programacion si la trae
        elif linea.startswith("#"):
            bloque.append(linea)
        else:  # es el link del canal
            if bloque:
                vistos.add(linea)
                salida += bloque + [linea]
                nuevos += 1
            bloque = []
    print(f"{nuevos} canales de {url}")

if not salida:
    raise SystemExit("No se encontraron canales, no se toca la lista anterior")

with open("mi_lista.m3u", "w", encoding="utf-8") as f:
    f.write("\n".join([cabecera] + salida) + "\n")
print(f"Total: {sum(not l.startswith('#') for l in salida)}")
