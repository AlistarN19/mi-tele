# mi-tele

Lista IPTV que se actualiza sola con GitHub Actions.

## Canales Animax

`animax.py` agrega y actualiza los 6 canales de Animax Latino al final de
`mi_lista.m3u`:

- Animax Latino
- Animax Clásico
- Animax MAX
- Animax Movies
- Animax K-POP and J-POP!
- Animax Doramas

Los enlaces de esos canales son tokens temporales (duran alrededor de 2 horas),
por eso el workflow `.github/workflows/animax.yml` corre cada 30 minutos y
vuelve a pedir los enlaces nuevos.

### Actualizar a mano en Windows

Doble clic en `actualizar_animax.bat`, o desde una consola:

```bat
python animax.py --merge mi_lista.m3u
```

### Crear una lista aparte solo con Animax

```bat
python animax.py --out Animax_Latino.m3u
```
