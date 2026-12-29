# NexSal Reels · sistema autónomo

Produce, publica, mide y aprende solo, todos los días, en **GitHub Actions** (gratis). No depende de Claude ni de ninguna suscripción.

## Qué publica

Reels con el estilo de los videos de Sumate, con tu voz, para tres públicos (la mezcla se cambia en `config.json` → `mezcla_publico`):

| Público | Lógica del reel | Cierre |
|---|---|---|
| **Asesores** (40 %) | Sumate como asesor de salud en la plataforma de las prepagas → te registrás, te capacitás y salís vendiendo el mismo día → importantes comisiones, libertad horaria y un portal que es tu oficina móvil | ¡Sumate! · link a /sumate |
| **Embajadores** (30 %) | ¿Sos el compañero que organiza los asados? → en NexSal premiamos tu influencia → comisiones, libertad horaria, oficina móvil | Vendé prepagas en tu tiempo libre · link a /embajadores |
| **Clientes** (30 %) | ¿Te cansaste de tu obra social? / ¿Tu prepaga te cobra muy caro? → tus aportes pueden cubrir todo o gran parte → la mejor prepaga, los mejores sanatorios, descuentos en farmacia y atención por colegio médico | Mandá PREPAGA y te pasamos el enlace |

Cada frase tiene varios diseños y el mismo mensaje se dice con distintas palabras: el sistema aprende qué combinación rinde más.
Cada reel sale con un tema de color (noche, petróleo, violeta, grafito, océano o bosque), un estilo de animación y un fondo distintos;
el sistema también aprende cuáles rinden más. Antes de renderizar, revisa cada cuarto de segundo que ninguna pieza se pise con otra:
si algo se superpone, prueba otro diseño solo.
Arriba de todo, cada reel muestra siempre de qué se trata (por ejemplo, «NexSal · Asesores de salud»).
Si alguien manda o comenta PREPAGA, SUMATE o EMBAJADOR, el sistema le responde por mensaje con el enlace.

Los reels venden el **beneficio**: nunca muestran ni explican el portal. Cada link lleva una marca (`utm_campaign`) con el código del reel,
para que en tus estadísticas de la web sepas qué reel trajo a cada persona.

## Qué hace cada día (hora argentina)

| Hora | Qué pasa |
|---|---|
| 03:13 | **Medir y aprender**: lee las métricas de los reels publicados y ajusta qué conviene hacer. |
| 05:07 | **Producir**: arma los reels del día con tu voz, el estilo NexSal y capturas reales del portal. Te abre un aviso (Issue) por cada uno. |
| 10:30 · 12:30 · 16:30 · 19:30 · 21:30 | **Publicar**: lee tus respuestas y publica en Instagram, Facebook y YouTube Shorts los aprobados cuya hora llegó. |
| Cada 3 horas | **Comentarios**: a quien comenta PREPAGA, SUMATE o EMBAJADOR, o pide info ("info", "precio", "cuánto", "me interesa", "link"…), le manda el link por privado y le responde en público. |

## Instalación (una sola vez, unos 15 minutos)

1. **Subir los archivos.** Entrá a github.com/cgarciasagra/nexsal-reels → **uploading an existing file** (o **Add file → Upload files**).
   Arrastrá **todo el contenido** de `F:\NexSal\reels\sistema` (las carpetas `datos`, `motor`, `musica`, `nx`, `voces`, `INSTALAR` y los archivos sueltos) y tocá **Commit changes**.
   ⚠️ **No subas `Secrets.txt`**: las claves van en el paso 3, que es un lugar cifrado.
2. **Crear el "reloj" del sistema.** En el repositorio: **Add file → Create new file**. En el nombre escribí exactamente
   `.github/workflows/nexsal.yml` (al escribir las barras, GitHub crea las carpetas solo). Abrí `INSTALAR\nexsal.yml` con el Bloc de notas,
   copiá todo, pegalo en GitHub y tocá **Commit changes**.
3. **Cargar las claves.** En el repositorio: **Settings → Secrets and variables → Actions → New repository secret**. Creá dos:
   - `META_APP_SECRET` → la "Clave secreta" de tu Secrets.txt
   - `META_USER_TOKEN` → el "Token largo" de tu Secrets.txt
4. **Permitir mensajes en Instagram** (para mandar el link por privado a quien comenta): en la app de Instagram → Configuración → **Mensajes y respuestas a historias** → **Herramientas conectadas** → activá **Permitir acceso a los mensajes**.
5. **Avisos en el celular.** Instalá la app **GitHub** e iniciá sesión. En el repositorio tocá **Watch → All activity**: cada reel nuevo te llega como notificación.
6. **Probar.** En el repositorio: **Actions** → si pregunta, **I understand… enable them** → **NexSal Reels** → **Run workflow** → tarea **diagnostico**. Tiene que terminar en verde con "✅ Todo en orden".
7. **Primer reel de prueba.** **Actions → NexSal Reels → Run workflow** → tarea **producir**, cantidad **1**. En unos 5 minutos aparece un Issue con el video. Respondé `ahora` y después corré la tarea **publicar**.

## YouTube Shorts (una sola vez, 10 minutos)

Cada reel que sale en Instagram se sube también como Short al canal **Nexsal (@Nexsal-ar)**, con el link completo
(código `w-y…`, así la web mide lo que trae YouTube por separado). Si YouTube falla, Instagram y Facebook salen igual.

1. **Credenciales de Google.** Podés usar el mismo proyecto de Google Cloud que ya usa Vara Libertaria (mismo `YT_CLIENT_ID` y
   `YT_CLIENT_SECRET`), o crear uno nuevo en console.cloud.google.com → habilitar **YouTube Data API v3** → **Credenciales →
   ID de cliente OAuth → App de escritorio**. En **Pantalla de consentimiento** poné el proyecto **En producción**
   (si queda "En prueba", el permiso se vence a los 7 días).
2. **Permiso del canal.** Doble clic en `CONECTAR_YOUTUBE.bat` (en esta carpeta). Pegá el Client ID y el Client Secret, se abre el
   navegador: elegí tu cuenta y, cuando pregunte el canal, **Nexsal (@Nexsal-ar)**. Al final muestra un token largo.
3. **Cargar las claves en GitHub** (Settings → Secrets and variables → Actions → New repository secret):
   `YT_CLIENT_ID`, `YT_CLIENT_SECRET` y `YT_REFRESH_TOKEN` (el token del paso 2).
4. **Actualizar el reloj.** Reemplazá el contenido de `.github/workflows/nexsal.yml` en GitHub por el de `INSTALAR\nexsal.yml`.
5. **Probar.** Actions → NexSal Reels → Run workflow → **diagnostico**: en "YouTube" tiene que aparecer `Canal: Nexsal (@nexsal-ar)`.

Para apagarlo: `config.json` → `"youtube": {"activo": false}`.
Si YouTube deja los Shorts en **privado**, el proyecto de Google todavía no pasó la auditoría de la API: el sistema te abre un
aviso con el formulario para pedirla (gratis) y deja de subir a YouTube hasta que la aprueben.

## Estética: paletas, fondos y persona de apoyo

Para que ningún reel parezca de plantilla, cada uno sale con una combinación distinta (y el sistema aprende cuáles rinden más):

- **11 paletas** (`config.json → estilos.temas`): cada una cambia el fondo **y** el color de acento (títulos, sellos, botones, íconos).
  noche/dorado · océano/celeste · petróleo/menta · violeta/rosa · grafito/naranja · bosque/lima · vino/durazno ·
  medianoche/coral · turquesa · ciruela/amarillo · terracota/salvia.
- **4 fondos** (`estilos.fondos`): degradé, foco de estudio, diagonal, luces desenfocadas.
- **Persona de apoyo** (`config.json → persona`): una persona fotorrealista **generada con IA (no es una persona real)** detrás de las
  tarjetas, que cambia de pose con cada frase (duda en el gancho, señala, explica, sonríe en el cierre), a la derecha o a la izquierda,
  teñida con el color del tema. El sistema alterna reels con y sin persona y aprende qué rinde más.
  - Hoy: **Laura** (solo en reels con voz de mujer). Fotos en `motor/img/persona/laura/` (neutra, duda, senala, sonrie + `_matte.png`).
  - Las fotos se generan con el Worker `nexsal-personas` de la cuenta de Cloudflare nexosaludtucuman (cuota gratis: ~1 persona por día).
  - Para apagarla: `"persona": {"activo": false}`.
- El motor con todo esto se arma solo en cada render a partir de `motor/sumate.html` (`nx/motor_estilos.py` + `motor/persona.js`).

## Formato "foto protagonista" (18/12): los reels rehechos de raíz

Cada reel dura **8 a 12 segundos** y tiene 3 frases: **gancho + cuerpo + cierre**.

- **Fondo:** la foto hiperrealista de lo que se dice, **entera y con sus colores reales**, cambia cada ~3 s.
- **Arriba:** el gancho en letra grande, palabra por palabra al ritmo de la voz, visible desde el primer cuadro.
- **Abajo:** subtítulos grandes de 2 a 4 palabras; la que suena se marca en amarillo.
- **Al final:** tarjeta blanca con el logo, la frase de cierre y el link.
- **Un solo estilo de color** (blanco con contorno negro): se lee sobre cualquier foto. Se acabaron las paletas que no se veían.
- **Ningún texto tapa una cara:** el sistema detecta dónde están las caras de cada foto y la corre lo justo para que queden
  en la franja libre del medio. Las fotos con la cara demasiado grande se rehacen solas (hasta 3 veces).
- El sistema aprende qué gancho, qué cuerpo y qué cierre rinden más, y no repite combinaciones recientes.
- Letra Montserrat Black/ExtraBold e Inter Tight (licencia libre OFL, en `motor/`). El gancho entra palabra por palabra con
  desenfoque y las palabras clave llevan resaltador amarillo; en los subtítulos, una pastilla verde sigue a la palabra que suena;
  el cierre es una tarjeta de vidrio esmerilado con botón. Video a calidad alta (x264 CRF 17).
- **Fotos verticales nativas** con FLUX.2 [klein] (1088×1920, sin recortar ni agrandar). Las del modelo anterior se rehacen
  solas en el lugar, unas 30 por noche con el cupo gratis; mientras tanto se usan las viejas.
- Motor: `motor/foto.html` · guion: `nx/formato_foto.py` · ajustes: `config.json → "formato"`.
- **Publicación en pausa** hasta que apruebes el formato nuevo: los reels se producen y te llegan por mail, pero no salen.
  Para soltarla: `config.json → "publicacion_pausada": false`. Los reels del formato anterior que quedaron en la cola se descartan solos.

## Fotos de escena: lo que dice la voz, en imágenes (16/12)

Cada frase tiene su escena hiperrealista, que va **de fondo a pantalla completa** y **cambia cada ~3 segundos**, con cualquier voz
(mujer u hombre). Ejemplo: «¿Sos el que organiza los asados?» → un hombre con pinta de asador en la parrilla; «¿Te cansaste de tu
obra social?» → una sala de espera llena; «los mejores sanatorios» → una clínica moderna. Arriba y abajo la foto se oscurece con
el color del tema para que el título, las tarjetas y los subtítulos se lean siempre.

- Las fotos son **generadas con IA** en Cloudflare (personas inventadas, nunca reales) y quedan guardadas en
  `motor/img/escena/<grupo>/`: se hacen una sola vez, no en cada reel. Son 32 escenas × 4 fotos.
- Qué muestra cada frase está en `nx/fotos_escena.py` (`GRUPOS` y `FRASE_GRUPO`).
- Se generan solas: cada noche a las 21:20 (cuando se renueva el cupo gratis) y antes de producir. Para hacerlas ya:
  **Actions → NexSal Reels → Run workflow → tarea fotos**.
- Cada tanda nueva te llega en un aviso **«🖼️ Fotos de escena para revisar»**. Respondé `borrar asado-2 comentar-1`,
  `rehacer asado-2: más joven, de remera` u `ok`.
- Cuando todas las frases del reel tienen fotos, van siempre (y reemplazan a la persona de apoyo). Para apagarlas:
  `config.json → "escenas": {"activo": false}`.
- **Una sola vez:** en GitHub → Settings → Secrets and variables → Actions, crear `CLOUDFLARE_ACCOUNT_ID` y
  `CLOUDFLARE_API_TOKEN` (cuenta de Cloudflare de NexSal → My Profile → API Tokens → plantilla «Workers AI»).
  La tarea **diagnostico** dice si Cloudflare responde.

## Medir ventas reales por reel (una sola vez, 10 minutos)

Cada reel publica sus links con un código propio (`?src=w-r…`). Tu web ya mide todo lo que pasa con ese código
(cotizador, legajos iniciados y aprobados, cuentas de asesor, altas de Embajador). Para que el sistema aprenda de eso:

1. En `F:\NexSal\reels\instalar_web` están `Web.gs` y `Codigo.gs` con el único cambio necesario (la función `reelsResumen`
   y una línea que la habilita). Copialos sobre los de `F:\NexSal\1_AppsScript` y publicá el Apps Script como siempre,
   **como nueva versión de la misma implementación** (así no cambia la dirección).
   Si tocaste `Codigo.gs` después del 5/12, no lo reemplaces: agregá a mano la línea que dice `reelsResumen` debajo de `webEvento` en `doPost`.
2. En el Apps Script: **Configuración del proyecto → Propiedades del script → Agregar** `REELS_CLAVE` con una clave larga que inventes.
3. En GitHub: **Settings → Secrets and variables → Actions → New repository secret** `NEXSAL_REELS_CLAVE` con esa misma clave.

Desde ahí, cada noche el sistema suma a su aprendizaje las afiliaciones aprobadas (vale 8), legajos (4), cuentas de asesor (4),
altas de Embajador (3), «Afiliarme» (2), contactos en el cotizador (1) y filtros aprobados en /sumate (1).
Los mismos datos los ves en tu Administrador → Páginas web, con el código de cada reel.

## Cómo aprobar (desde el celular)

Abrí el Issue del reel, mirá el video (**Ver el video**) y respondé con una palabra:
- `publicar` → sale en su horario
- `ahora` → sale en la próxima pasada
- `descartar: motivo` → no sale (el sistema lo toma como mal resultado y lo evita)

## Pasar a automático

Editá `config.json` en GitHub (ícono del lápiz) y cambiá `"modo": "aprobar"` por:
- `"silencio"` → si no respondés en 4 horas, se publica solo
- `"automatico"` → se publica sin preguntar (los Issues siguen llegando para que veas qué salió)

Para **frenar todo**: `"pausado": true`.

## Cómo aprende

- **Lo que importa** (aprende fuerte): el gancho (la primera frase), la estructura, la duración (corto/medio/largo) y el horario.
- **La variedad** (aprende suave): color, animación, fondo y diseño de cada frase.
- **Puntaje de cada reel**: cada métrica se compara con el historial y se pondera: ventas reales 30 %, pedidos de info (PREPAGA/SUMATE/EMBAJADOR) 15 %,
  compartidos 15 %, guardados 10 %, tiempo visto 10 %, los que no lo pasaron de largo 10 % y alcance 10 %.
- **Señal temprana**: aprende un 40 % a las 24 h y el 60 % restante a las 72 h.
- **Pruebas A/B de ganchos**: cada 2 días, los 2 reels del día son el mismo reel con distinta primera frase, publicados como trial reels
  (los ve gente que no te sigue). El ganador le enseña al sistema qué frena el dedo.
- **Primer segundo**: el gancho ya está en pantalla en el primer cuadro y es la portada.
- Cada 14 días ajusta cuántos reels por día conviene publicar (empieza con 2, entre 1 y 3).
En una simulación de 45 días, el sistema encontró los ganchos y la duración que mejor funcionaban y los pasó a usar más seguido.
El resumen en castellano queda en `datos/RESUMEN.md`.

## Sumar voces

Abrí `voces/GUION_VOCES.txt`: son **3 bloques de texto** (clientes, embajadores y asesores) con las pausas ya puestas.
Grabá cada bloque de una sola vez en ElevenLabs (modelo Multilingual v2, la misma voz de Sumate), descargalo como
`bloque-clientes.mp3`, `bloque-embajadores.mp3` y `bloque-asesores.mp3`, y subilos a `voces/entrada/`.
El sistema corta cada frase, le pone su nombre y la empieza a usar en la siguiente producción.
Si algo no coincide (por ejemplo, salteó una frase), te abre un aviso y no pisa nada.

## Costos

**$0.** GitHub da 2.000 minutos por mes gratis en repositorios privados; este sistema usa unos 600. Las APIs de Meta son gratuitas.
Podés ver el consumo en GitHub → Settings → Billing.

## Si algo falla

El sistema te abre un Issue con la etiqueta **aviso** explicando qué pasó y cómo arreglarlo.
Lo más común: Meta invalida el permiso (por ejemplo, si cambiás la contraseña de Facebook). Se arregla generando un token nuevo
en el Explorador de la API Graph (app Nexsal Reels), extendiéndolo en el Depurador de token y pegándolo en el secret `META_USER_TOKEN`.

## Panel «Reels del día» (29/12/2026)
Página: **https://nexsal.com.ar/reels-panel** (entra con el usuario y la contraseña del Administrador).
- Muestra lo que sale hoy, mañana y pasado en Instagram, Facebook y YouTube, con el texto exacto de cada red y la vista previa del video.
- Cada reel en cola se puede **cambiar por un video propio**, pasar a mañana, publicar ya, descartar o editar sus textos.
- Al cargar un video propio: revisa formato, duración y peso; lo sube al release `videos`; la IA de Cloudflare lo escucha (Whisper) y arma gancho, texto de Instagram y Facebook, título, descripción y etiquetas de YouTube, y marca los montos para verificar con el cotizador. Todo se puede corregir antes de confirmar.
- Opciones por reel: con o sin etiqueta de IA (`sin_ia`), en qué redes sale (`redes`), portada (`portada_ms`).
- El panel nunca toca `datos/estado.json`: deja pedidos en `datos/ordenes/` y `nx/ordenes.py` los aplica al principio de cada tarea (cada 30 min de 9 a 24 h). «Publicar ya» lanza la tarea `ordenes`.
- Lo que hace cada pedido queda en `estado["ordenes_log"]` y se ve en el panel («Últimos cambios aplicados»).
- Configuración en Cloudflare (Pages → nexo-salud): secreto `REELS_GH_TOKEN` (token de GitHub de este repo con Contents y Actions en lectura y escritura) y binding **Workers AI** con el nombre `AI`.
