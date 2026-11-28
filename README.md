# Numark Mixstream Pro Go para Traktor Pro 4

Mapeo completo de la **Numark Mixstream Pro Go** como controlador de **Traktor Pro 4** en macOS: mixer, browser, plato con scratch, pitch, pads con sus cuatro modos, luces y efectos. Incluye un traductor MIDI en Python que hace lo que Traktor no puede leer directo de la consola.

![Diagrama de la Mixstream Pro Go con los números del manual](docs/mixstream-pro-go.svg)

**Mapa interactivo:** abre [`docs/index.html`](docs/index.html) en el navegador. Tocas un control y te dice qué hace en Traktor; con el botón Shift ves las funciones secundarias, y con el selector de modo ves qué hace cada pad en cada banco. Los números del diagrama son los del manual oficial (*Mixstream Pro, Mixstream Pro+, Mixstream Pro Go User Guide v3.3.0*, sección Top Panel).

> La pantalla de la Mixstream no funciona con Traktor. Todo lo demás de esta página sí está mapeado, salvo lo que se marca como "no mapeado".

## Cómo funciona

```
Mixstream Pro Go ──USB MIDI──▶ traductor.py ──puerto virtual "Mixstream Traktor"──▶ Traktor Pro 4
        ▲                           │                                                   │
        └────────── luces (LEDs) ◀──┴──────────────── estado de Traktor ◀────────────────┘
```

La consola manda la posición del plato como un valor **absoluto** de 14 bits, y Traktor solo entiende jogs **relativos**. El traductor:

- convierte el plato a relativo y manda el pitch fader en 14 bits;
- lleva el modo de los pads (Cue, Saved Loop, Auto Loop, Roll), los dos bancos y Shift, y le manda a Traktor notas virtuales en los canales MIDI 11 y 12;
- lleva el browser por niveles (canciones y carpetas) con Back y el encoder;
- maneja las luces de Play, Cue, Sync, Scratch Mode, efectos y pads;
- prende el Flux de Traktor mientras tocas el plato en smart scratch;
- detecta el doble toque en Load (instant double) y los rangos de pitch como en Engine (4, 8, 10, 20, 50 y 100 %).

El traductor crea su propio puerto MIDI virtual, así que **no hace falta el IAC Driver** ni ningún driver para la Mixstream en Mac.

## Requisitos

- Mac con macOS (probado en Mac Studio con Apple Silicon).
- Traktor Pro 4 (probado con la 4.5.1).
- Python 3 (sirve el que viene con las Command Line Tools de Xcode) con `mido` y `python-rtmidi` (ver [`traductor/requirements.txt`](traductor/requirements.txt)).
- La Mixstream Pro Go conectada por USB y en modo computadora: en la pantalla de la consola toca el ícono de computadora de la barra de arriba (manual, sección *Computer Mode*). En macOS aparece como puerto MIDI `MIXSTREAM PRO GO` y como dispositivo de audio `MIXSTREAM PRO GO Audio`.

## Instalación

### 1. Traductor

```bash
mkdir -p ~/Scripts/mixstream
cp traductor/traductor.py traductor/requirements.txt ~/Scripts/mixstream/
cd ~/Scripts/mixstream
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Pruébalo a mano con la consola conectada (Ctrl+C para salir):

```bash
.venv/bin/python -u traductor.py
# Debe decir: Traductor activo. Ctrl+C para salir.
```

### 2. Que arranque solo (LaunchAgent)

El LaunchAgent arranca el traductor al iniciar sesión y lo vuelve a levantar en uno o dos segundos si se cae o si desconectas y reconectas la Mixstream. Si la consola no está conectada, el traductor se cierra y launchd lo reintenta hasta que aparece.

```bash
sed "s|HOMEDIR|$HOME|g" traductor/com.mixstream.traductor.plist > ~/Library/LaunchAgents/com.mixstream.traductor.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.mixstream.traductor.plist
launchctl print gui/$(id -u)/com.mixstream.traductor | grep state   # state = running
tail ~/Scripts/mixstream/traductor.log
```

Si instalaste el traductor en otra carpeta, cambia las rutas dentro del `.plist`. No corras el traductor a mano mientras el LaunchAgent está activo, porque habría dos copias peleando por el puerto.

### 3. Importar el mapeo en Traktor

1. Abre Traktor y ve a **Preferences > Controller Manager**.
2. Debajo de **Device** da clic en **Add...**, elige **Import TSI > Import Other...** y abre [`mapeo/Mixstream-Pro-Go-v20.tsi`](mapeo/Mixstream-Pro-Go-v20.tsi).
3. En **In-Port** y **Out-Port** elige **Mixstream Traktor** (el puerto del traductor, no `MIXSTREAM PRO GO`).
4. Importa el mapeo **una sola vez**. Si hay dos dispositivos "Mixstream Pro Go" en la lista, cada mensaje llega doble: Play, Sync y los botones que prenden y apagan se cancelan solos y el encoder salta de dos en dos. Borra los repetidos.

Referencia de Native Instruments: [How to Set Up a Generic MIDI Controller in Traktor](https://support.native-instruments.com/support/solutions/articles/69000879394-how-to-set-up-a-generic-midi-controller-in-traktor).

### 4. Audio

En **Preferences > Audio Setup** elige **MIXSTREAM PRO GO Audio**. En **Preferences > Output Routing** deja el Mixing Mode en **Internal**, **Output Master** en las salidas **1/2** y **Output Monitor** (audífonos) en **3/4**. Traktor guarda el routing por dispositivo de audio, así que revísalo si cambias de tarjeta de sonido.

### 5. Layouts para el botón View

View cambia entre los layouts **Mixer** y **Parallel**, y Shift+View abre **Browser**. El mapeo los elige por su posición en el Layout Manager de Traktor (Essential, Extended, Browser, Mixer, Parallel, Preparation). Si cambiaste el orden o borraste alguno, View va a caer en otro layout.

## Qué hace cada control

Los nombres son los del manual oficial de la Mixstream. En [`docs/index.html`](docs/index.html) está lo mismo en versión interactiva, y en [`docs/tabla-midi.md`](docs/tabla-midi.md) los mensajes MIDI que manda cada control.

**Browser**

| # | Control | Qué hace en Traktor | Con Shift |
|---|---|---|---|
| 2 | Browse Knob | Girar: sube y baja en la lista de canciones. Si presionaste Back (LED de Back prendido) se mueve por las carpetas. Presionar estando en carpetas: abre la carpeta y te quedas en carpetas. Presionar otra vez sin girar: regresas a la lista de canciones. | Shift + girar: se mueve por las carpetas sin pasar por Back. |
| 3 · 4 | Load 1 / Load 2 | Carga la canción seleccionada en el Deck 1 (Load 1) o en el Deck 2 (Load 2). Doble toque rápido (menos de 0.4 s): instant double, copia la canción que suena en el otro deck, en la misma posición. | — |
| 5 | Back | Pasa la navegación a las carpetas (se prende el LED de Back). Si ya estás en carpetas, cierra la carpeta abierta. | — |
| 6 | View | Cambia el layout de Traktor entre Mixer y Parallel. | Shift + View: abre el layout Browser (lista grande). Al presionar View otra vez regresas al layout que tenías. |
| 7 | Lighting | Agrega o quita la canción seleccionada de la lista de Preparación (Preparation) de Traktor. | — |
| 8 | Control Center | Empieza o detiene la grabación del set con el Audio Recorder de Traktor. El LED se queda prendido mientras graba. | — |

**Mixer**

| # | Control | Qué hace en Traktor | Con Shift |
|---|---|---|---|
| 10 | Channel Level | Gain del canal en Traktor. | — |
| 11 | Channel EQ | EQ del canal en Traktor: agudos (High), medios (Mid) y graves (Low). | — |
| 12 | Filter | Filtro del canal (Mixer FX Filter de Traktor). Se prende solo al moverlo. Al centro no filtra; a la izquierda quita agudos, a la derecha quita graves. | — |
| 15 | Channel Fader | Volumen del canal en Traktor. | — |
| 16 | Crossfader | Crossfader de Traktor entre el Deck 1 y el Deck 2. | — |
| 17 | Main Level Meters | No están mapeados en Traktor. | — |
| 18 | Headphone Preview | Manda el canal a los audífonos (Cue de Traktor). El LED muestra si está activo. | — |

**Audífonos**

| # | Control | Qué hace en Traktor | Con Shift |
|---|---|---|---|
| 19 | Headphone Mix | Mezcla entre el Cue y el Master en los audífonos (Traktor). | — |
| 20 | Headphone Volume | Volumen de los audífonos (Traktor). | — |

**Efectos**

| # | Control | Qué hace en Traktor | Con Shift |
|---|---|---|---|
| 13 | FX Select | Echo, Flanger, Delay y Phaser: pone ese efecto en las FX Unit 1 y 2 de Traktor (Echo usa el Delay T3). El último que presionaste se queda con luz fuerte y los demás tenues. | — |
| 14 | Effects Toggle | Hacia adelante (se queda): prende la FX Unit del deck con el efecto elegido y Dry/Wet al 60 %. Hacia ti (momentáneo): lo mismo, solo mientras lo sostienes. Al centro: apagado. Deck 1 usa la FX Unit 1 y Deck 2 la FX Unit 2. | — |

**Deck**

| # | Control | Qué hace en Traktor | Con Shift |
|---|---|---|---|
| 9 | Shift | Mantenlo presionado para usar las funciones secundarias. Usa el Shift del mismo deck que el control. | — |
| 21 | Platter | Tocando la parte de arriba: scratch, según el modo del botón Scratch Mode. Girando la orilla: pitch bend (acelera o frena un poco). Con Scratch Mode apagado, todo el plato hace pitch bend. | — |
| 22 | Scratch Mode | Tres estados, como en Engine. Luz fuerte: smart scratch (Flux de Traktor, al soltar el plato la canción sigue donde iba). Luz tenue: scratch normal, como vinilo. Presionar alterna entre los dos. | Shift + Scratch Mode: apaga el scratch (luz apagada) y el plato solo hace pitch bend. Presionar otra vez regresa a smart. |
| 23 | Sync / Sync Off | Prende o apaga Sync. Luz fuerte = prendido, tenue = apagado. | Shift + Sync: prende o apaga Keylock. |
| 24 | Cue / Previous | Cue de Traktor. La luz está fuerte en pausa y tenue mientras suena. | Shift + Cue: regresa al inicio del track. |
| 25 | Play/Pause | Play y pausa. La luz se queda fija mientras suena y parpadea en pausa. | Shift + Play: stutter, regresa al cue y sigue tocando. |
| 26 | Pitch Fader | Tempo del deck, con 14 bits de resolución. Arriba es menos, abajo es más. El tempo sigue al fader de inmediato (sin soft takeover). | — |
| 27 | Pitch Bend – / + | Mientras lo sostienes baja (–) o sube (+) la velocidad un momento. | Shift + Pitch Bend: cambia el rango del Pitch Fader entre 4, 8, 10, 20, 50 y 100 %. – baja el rango, + lo sube. |

**Pads**

| # | Control | Qué hace en Traktor | Con Shift |
|---|---|---|---|
| 28 | Performance Pads | Hacen algo distinto según el modo de pads (Cue, Saved Loop, Auto Loop o Roll). Presiona el botón del modo otra vez para el banco 2 (la luz del modo parpadea). | En modo Cue, Shift + pad borra ese hot cue. |
| 29 | Cue (modo) | Modo Cue. Banco 1 = hot cues 1–4, banco 2 = hot cues 5–8. El pad pone el hot cue si está vacío o salta a él; la luz fuerte indica que hay cue. | Shift + pad: borra ese hot cue. |
| 30 | Saved Loop (modo) | Loop manual. Banco 1: pad 1 marca el inicio y luego el final del loop (se queda prendido mientras el loop está activo), pad 2 reloop (prende o apaga el último loop), pad 3 loop a la mitad, pad 4 loop al doble. Banco 2: beatjump –4, +4, –8 y +8 beats (si hay loop activo, lo mueve). | — |
| 31 | Auto Loop (modo) | Banco 1: loops de 4, 8, 16 y 32 beats. Banco 2: 1/8, 1/4, 1/2 y 1 beat. El mismo pad otra vez apaga el loop. | — |
| 32 | Roll (modo) | Loop roll mientras sostienes el pad. Banco 1: 1/16, 1/8, 1/4 y 1/2 beat. Banco 2: 1, 2, 4 y 8 beats. Shift + Roll (Sampler en Engine) no está mapeado. | — |

**Centro**

| # | Control | Qué hace en Traktor | Con Shift |
|---|---|---|---|
| 1 | Touchscreen | No funciona con Traktor. La pantalla solo trabaja con Engine DJ. | — |

**Consola**

| # | Control | Qué hace en Traktor | Con Shift |
|---|---|---|---|
| 33 | Speakers | Bocinas de la consola. Suenan igual que la salida Main. | — |
| 34 | Main Level | Volumen de la salida Main. Es control de la consola, no está mapeado en Traktor. | — |
| 35 | Speaker Level | Volumen de las bocinas. Es control de la consola, no está mapeado en Traktor. | — |

### Pads por modo y banco

Presiona el botón del modo una vez para el banco 1 y otra vez para el banco 2 (en el banco 2 la luz del modo parpadea).

| Modo | Banco | Pad 1 | Pad 2 | Pad 3 | Pad 4 |
|---|---|---|---|---|---|
| Cue | 1 | Hot cue 1 | Hot cue 2 | Hot cue 3 | Hot cue 4 |
| Cue | 2 | Hot cue 5 | Hot cue 6 | Hot cue 7 | Hot cue 8 |
| Saved Loop | 1 | Inicio y luego fin del loop | Reloop (prende o apaga el último loop) | Loop ÷2 | Loop ×2 |
| Saved Loop | 2 | Beatjump –4 | Beatjump +4 | Beatjump –8 | Beatjump +8 |
| Auto Loop | 1 | 4 beats | 8 beats | 16 beats | 32 beats |
| Auto Loop | 2 | 1/8 | 1/4 | 1/2 | 1 beat |
| Roll | 1 | 1/16 | 1/8 | 1/4 | 1/2 |
| Roll | 2 | 1 beat | 2 beats | 4 beats | 8 beats |

En modo Cue, **Shift + pad** borra ese hot cue. En Auto Loop el mismo pad otra vez apaga el loop. Roll dura mientras sostienes el pad.

## Lo que no funciona o no está mapeado

- La pantalla (Touchscreen): solo trabaja con Engine DJ.
- Main Level Meters, Main Level y Speaker Level: son de la consola, no pasan por Traktor.
- Shift + Browse Knob (en Engine manda a la lista Prepare): en este mapeo eso lo hace el botón Lighting.
- Shift + Roll (Sampler en Engine).
- Presionar el Browse Knob estando en la lista de canciones no hace nada (para cargar usa Load 1 / Load 2).
- Saved Loop no guarda loops en los pads como en Engine: aquí es un loop manual (Traktor comparte los 8 lugares entre hot cues y loops).

## Desinstalar

```bash
launchctl bootout gui/$(id -u)/com.mixstream.traductor
rm ~/Library/LaunchAgents/com.mixstream.traductor.plist
rm -r ~/Scripts/mixstream
```

Y en Traktor borra el dispositivo en Preferences > Controller Manager.

## Qué hay en el repo

| Carpeta | Qué tiene |
|---|---|
| `mapeo/` | El mapeo final para Traktor (v20). |
| `traductor/` | El traductor MIDI, sus dependencias y la plantilla del LaunchAgent. |
| `docs/` | Mapa interactivo (`index.html`), diagrama (`mixstream-pro-go.svg`), tabla MIDI y el script que los genera (`generar_docs.py`). |
| `herramientas/` | Scripts usados para construir y probar el mapeo (ver abajo). |

### Herramientas

- `build_tsi.py`: genera el `.tsi` en Python clonando entradas de las plantillas de fábrica de Traktor (Pioneer DDJ-FLX4 y DDJ-T1). Usa la librería [py-ni-traktor-tsi](https://github.com/troshab/py-ni-traktor-tsi). Uso: `python3 build_tsi.py <flx4.bin> <salida.tsi> <ddj-t1.bin>`. Los `.bin` se sacan de los `.tsi` de fábrica con `extraer_blob.py`. Esas plantillas son de Native Instruments y no vienen en el repo.
- `extraer_blob.py`: saca el bloque binario del controlador de un `.tsi`.
- `ajustar_settings.py`: con Traktor cerrado, cambia el mapeo dentro de `Traktor Settings.tsi`, quita los repetidos y pone el audio en la Mixstream (Master 1/2, Monitor 3/4).
- `listar.py`: lista los controladores que tiene `Traktor Settings.tsi` (sirve para ver si hay repetidos).
- `aplicar_al_cerrar.sh`: espera a que cierres Traktor, respalda tu configuración, aplica una versión nueva del mapeo y vuelve a abrir Traktor.
- `monitor.py`, `captura2.py`, `verifica.py`: capturan lo que manda la consola o el traductor a un log.
- `enviar.py`: manda mensajes MIDI de prueba al traductor por el puerto virtual `Mixstream Prueba`.

Para regenerar el mapa interactivo y el diagrama después de cambiar algo: `python3 docs/generar_docs.py`.

## Créditos

- La tabla MIDI de la consola se capturó en el hardware y se comparó con el mapeo público *Numark Mixstream Pro* de [Mixxx](https://mixxx.org).
- Los nombres y la numeración de los controles vienen del manual oficial de Numark (*User Guide v3.3.0*).
- El diagrama es un dibujo propio y simplificado. No usa fotos ni arte de Numark.

## Licencia

[MIT](LICENSE). Numark, Mixstream y Engine DJ son marcas de inMusic; Traktor es marca de Native Instruments. Este proyecto no está afiliado ni respaldado por ninguna de las dos.
