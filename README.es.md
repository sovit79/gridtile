<p align="center"><img src="docs/images/banner.png" alt="GridTile — cuenta solo las ventanas abiertas y las pone en rejilla; otro clic la rota" width="100%"/></p>

<h1 align="center">GridTile — rejilla de ventanas con un solo botón</h1>

<p align="center">
  <a href="README.md">한국어</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.es.md">Español</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows-0ea5e9" alt="Plataforma: Windows"/>
  <img src="https://img.shields.io/badge/license-Proprietary-22d3ee" alt="Licencia: Propietaria"/>
  <img src="https://img.shields.io/badge/admin-not%20required-b026d3" alt="Sin administrador"/>
  <a href="https://github.com/sovit79/gridtile/releases"><img src="https://img.shields.io/github/v/release/sovit79/gridtile?color=FF8C1A&label=release" alt="Release"/></a>
</p>

Windows 11 quitó *Acoplar ventanas*; los gestores de tiling permanentes (GlazeWM, komorebi, FancyZones) reconfiguran el escritorio a perpetuidad. GridTile es el punto medio: **ventanas libres, solo al pulsar el botón** se acomodan según la cantidad abierta, sin huecos (3→3, 4→2×2, 5→3+2). Otro clic **la rota 90° en su sitio**; el doble restaura hasta maximizados/minimizados.

> **💜 Tu apoyo vale $0.99** — el instalador es **gratis** en las [Releases](https://github.com/sovit79/gridtile/releases); [comprarlo por $0.99 en Microsoft Store](https://apps.microsoft.com/detail/9P6PKGV0WQ3Z) impulsa desarrollo y actualizaciones. *(Mismas funciones; la compra impulsa el desarrollo y las actualizaciones.)*

- Web: https://gridtile.xyz (7 idiomas) · Espejo: https://sovit79.github.io/gridtile/
- Privacidad: https://gridtile.xyz/privacy.html (recopilación cero: sin cuentas, analítica ni red)
- App hermana: [IconNest](https://github.com/sovit79/iconnest)

## ☕ Patrocinio (Solana)

```
7ezFFRe8fvEPPFySXcgUZoh9sHWN7De7gDCEVceVgDGm
```

SOL, USDC y USDT: solo esta dirección (red SPL). **Enviar por otra red es irrecuperable**; quien pida otra dirección es estafador. La compra en tienda es el mejor apoyo; las criptos, después.

## Capturas

<p align="center"><video src="https://github.com/user-attachments/assets/2e2ccd63-d535-4ebf-a110-fd29dfe94d88" width="900" controls muted loop></video></p>
<p align="center"><b>13 ventanas → un pulsado y hay rejilla → otro y gira en su sitio → doble clic y todo vuelve. Se divide según cuántas haya, sin huecos.</b></p>


<p align="center">Si el reproductor queda en blanco, un bloqueador está cortando la redirección S3 de GitHub — prueba en incógnito o [descarga directa](https://sovit79.github.io/gridtile/media/gridtile-demo.mp4|mp4) / [mirror](https://github.com/sovit79/gridtile/releases/download/v1.3.8/gridtile-demo.mp4)</p>

<p align="center"><img src="docs/images/shot-tiled.png" alt="5 ventanas en rejilla 3+2 (botón arriba a la derecha)" width="900"/></p>

| Segundo clic: rota en el sitio (col ⇄ filas) | 4 ventanas en 2×2 |
|---|---|
| <img src="docs/images/shot-flipped.png" alt="Después de rotar" width="460"/> | <img src="docs/images/shot-2x2.png" alt="Rejilla 2x2" width="460"/> |
|---|---|
| <img src="docs/images/shot-13-tiled.png" alt="13 ventanas divididas" width="460"/> | <img src="docs/images/shot-13-flipped.png" alt="Las 13 tras girar" width="460"/> |

## El contrato del botón

El botón flotante es todo el producto; reglas simples por diseño.

| Estado de la pantalla | Al hacer clic |
| --- | --- |
| Ventanas superpuestas | Rejilla según la cantidad (`2x2H`) |
| Embaldosado, misma cantidad | **Rota 90° en la misma área** (`2x2H → 2x2V`): 2 en fila ⇄ apiladas; 4 intercambia puestos; 5: 3+2 → 2+2+1 |
| Se abre/cierra una ventana | Se subdivide a la nueva cantidad |
| Doble clic | Restaura coordenadas, max y min previos |

La asignación ventana→celda queda fija en la cadena: aunque cambien z-order o foco, al deshacer cada ventana vuelve a su celda. El botón se ancla **a la izquierda del minimizar** del monitor con foco.

| Acción | Método |
| --- | --- |
| Embaldosar / rotar | Clic en botón · clic izq. bandeja · `Win+Ctrl+G` |
| Deshacer todo | Doble clic · *Undo* en bandeja · `Win+Ctrl+Shift+G` |
| Diseño (balanced ⇄ uniform) | Bandeja · `Win+Ctrl+Shift+T` |
| Elegir pantalla destino | Bandeja → *Tile on:* (enfocada → todas → #1 → #2 …) |
| Reordenar celdas | Clic derecho · bandeja |
| Mover/ocultar botón | Arrastrar · *Show floating button* |

Si el atajo está ocupado, GridTile toma la primera tecla libre de su lista alternativa, con aviso toast.

## Instalación

**Windows 10/11, sin administrador, sin hooks permanentes.**

```powershell
# Método 1 (recomendado): instalador de Releases — sin Python
# Ejecuta GridTile-Setup-1.3.6.exe (por usuario, desinstala limpio)

# Método 2: desde la fuente (Python 3.9+, única dependencia: Pillow)
git clone https://github.com/sovit79/gridtile.git
cd gridtile
pip install pillow
python -m gridtile

# Autoarranque
python scripts\autostart.py            # registrar (--remove quita)
```

## Verificado en esta PC (solo resultados)

| Afirmación | Condición de pase | Observado (2026-12-08) |
| --- | --- | --- |
| 74 pruebas unitarias | `python scripts\test.py` en verde | `74 passed, 0 failed` |
| Ventanas reales, ida/vuelta | `scripts\flipcheck.py`/`clicktest.py`: embaldosar→rotar→restaurar→deshacer con coordenadas Win32 | PASS; capturas por paso en `%APPDATA%\GridTile` |
| Rejilla = cantidad exacta | Formas 1–12 (`scripts\shapes.py`) + adaptación vertical/ultraancha | 5→3+2; 3→3 filas en vertical 1080×1920 |
| Sin congelamientos | Todo movimiento usa `SWP_ASYNCWINDOWPOS`: una app colgada no frena la operación | Code review + clicktest |
| Paquete de tienda | `GridTile_1.3.6.x64.msix` pasa esquema makeappx; test-sign: instalar → ejecutar → clicktest PASS | 12-07 (`STORE.md`) |

## Arquitectura

```
gridtile/
  layout.py    Geometría pura: n ventanas -> n celdas (sin Win32)
  winutil.py   Win32/ctypes: enumerar, filtrar, medir, mover
  engine.py    Selección, orden, snapshots (undo), mover
  hotkeys.py   RegisterHotKey en hilo de mensajes dedicado
  winbuttons.py Botón de título en ventanas embaldosadas (banda z, no topmost)
  app.py       Cableado, cola de workers, CLI
```

- **Sin hooks permanentes** — no vigila ventanas; el estado solo se lee al clic.
- **DPI preciso** — per-monitor-v2: exacto al 125/150% y DPI mixto.
- **Filtrado real** — shell, tool windows, cloaked de otros escritorios, widgets y popups quedan fuera por estilo/clase/proceso/cloak DWM.
- **Undo exacto** — guarda rect y banderas max/min antes de embaldosar: restaura, no aproxima.
- **Config** `%APPDATA%\GridTile\config.json` — valor inválido cae al default; un typo no tumba la app.

Ajustes, CLI, troubleshooting y comparativa: [README.en.md](README.en.md) (mismo código, en inglés).

## Licencia

Propietaria — todos los derechos reservados. El código se publica solo para consulta y referencia; copiar, modificar, redistribuir, revender o crear obras derivadas requiere permiso previo por escrito. Comprar en la tienda es apoyo opcional.
