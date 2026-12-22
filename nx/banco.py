# -*- coding: utf-8 -*-
"""
BANCO DE VOCES Y ESCENAS · NexSal Reels
=======================================
Públicos:
  vendedor  → asesores de salud (link /sumate)
  embajador → el compañero que recomienda y cobra por cada alta (link /embajadores)
  cliente   → personas con recibo de sueldo que pueden pasarse a una prepaga con sus aportes

LÓGICA DE CADA REEL (asesores y embajadores):
  1. Qué es, en los primeros segundos  ("Sumate como asesor de salud en la plataforma de las prepagas")
  2. Cómo es                            ("Te registrás, te capacitás y salís vendiendo el mismo día")
  3. Los tres pilares, siempre          (importantes comisiones · libertad horaria · un portal que es tu oficina móvil)
  4. Cierre                             ("¡Sumate!")
Las frases dicen lo mismo con otras palabras y cada una tiene varios diseños: el sistema aprende qué combinación rinde más.
Los reels venden el beneficio: nunca muestran ni explican el portal por dentro.

Cada frase: texto (subtítulos; *dorado*, | corte de renglón) · rol · publico · variantes (diseños).
Si el mp3 todavía no está en voces/, la frase no se usa. Tiempos "r": 0 = empieza la frase, 1 = termina.
"""

RECIBO = [["Sueldo bruto", "$1.200.000"], ["Jubilación 11 %", "-$132.000"], ["Ley 19.032 3 %", "-$36.000"], ["Obra social 3 %", "-$36.000"]]

BANCO = {
 # ===========================================================================
 # ASESORES · voces ya grabadas (video de Sumate)
 # ===========================================================================
 "s4-plataforma": dict(texto="La medicina prepaga ya tiene su plataforma digital: | *NexSal.*", rol="gancho", publico="vendedor", cortes=[0.78], variantes=[
   dict(tipo="hero", titulo="La medicina prepaga,", sub="ahora en una plataforma digital", icono="spark", big="Buscamos<br><em>asesores de salud</em>", rbig=0.5),
 ]),
 "s4-experiencia": dict(texto="¿En todos lados te piden experiencia? | *Nosotros no.*", rol="gancho", publico="vendedor", cortes=[0.66], variantes=[
   dict(tipo="cv", titulo="¿En todos lados te piden <em>experiencia</em>?", sellos=["2 años de<br>experiencia", "Excluyente"], sello="<div>NOSOTROS<b>NO.</b></div>", rsello=0.7),
 ]),
 "s4-capacita": dict(texto="Te capacita paso a paso, | te certifica como asesor | y te paga importantes comisiones por cada afiliación.",
   rol="cuerpo", publico="vendedor", cortes=[0.27, 0.52], variantes=[
   dict(tipo="pasos", titulo="Asesor de salud <em>en NexSal</em>", pasos=[["Te capacita", "paso a paso, gratis", 0.0], ["Te certifica", "como asesor de salud", 0.27],
        ["Te paga comisiones", "por cada afiliación", 0.52]]),
   dict(tipo="lista", titulo="Asesor de salud <em>en NexSal</em>", filas=[["cel", "Te capacita", "paso a paso, gratis", 0.0], ["star", "Te certifica", "como asesor de salud", 0.27],
        ["money", "Importantes comisiones", "por cada afiliación", 0.52]]),
 ]),
 "s4-tugente": dict(texto="Empezás con tu propia gente: | familia, amigos y compañeros que trabajan en blanco.", rol="cuerpo", publico="vendedor", cortes=[0.34], variantes=[
   dict(tipo="red", titulo="Empezás con tu <em>propia gente</em>", nodos=[["Mamá", "f"], ["Primo", "m"], ["Vecina", "f"], ["Compañero", "m"], ["Amiga", "f"], ["Tío", "m"]]),
 ]),
 "s4-cuantoganas": dict(texto="¿Y cuánto *ganás*?", rol="gancho", publico="vendedor", variantes=[dict(tipo="texto", big="¿Y cuánto<br><em>ganás?</em>")]),
 "s4-pagounico": dict(texto="Por cada afiliación aprobada | cobrás un *pago único.*", rol="cuerpo", publico="vendedor", variantes=[
   dict(tipo="notif", titulo="Importantes <em>comisiones</em>", t="Afiliación aprobada", s="Tu compañero · Prepaga", chip="Cobrás un pago único", rchip=0.6),
 ]),
 "s4-ejemplo": dict(texto="Por ejemplo, por un cliente con un sueldo de un millón y medio, | *noventa mil pesos.*", rol="cuerpo", publico="vendedor", cortes=[0.7], variantes=[
   dict(tipo="monto", notif=["Afiliación aprobada", "Tu compañero · Prepaga", "Cobrás un pago único"], recibo=[["Sueldo bruto", "$1.500.000"]], valor=90000, rnum=0.72,
        nota="Ejemplo ilustrativo. Actividad independiente, por comisión."),
 ]),
 "s4-creatucuenta": dict(texto="Creá tu cuenta ahora | y empezá hoy tu *Formación.*", rol="cierre", publico="vendedor", variantes=[dict(tipo="cta")]),

 # ===========================================================================
 # ASESORES · voces nuevas (BLOQUE 3)
 # ===========================================================================
 "as-01": dict(texto="Sumate como *asesor de salud* | en la plataforma de las prepagas.", rol="gancho", publico="vendedor", variantes=[
   dict(tipo="hero", titulo="Sumate como <em>asesor de salud</em>", sub="en la plataforma de las prepagas", icono="shield", big="Buscamos<br><em>asesores</em>", rbig=0.45),
   dict(tipo="cert", titulo="Sumate como <em>asesor de salud</em>", sub="en la plataforma de las prepagas"),
 ]),
 "as-02": dict(texto="Te formamos *gratis* | como asesor de salud.", rol="gancho", publico="vendedor", variantes=[
   dict(tipo="cert", titulo="Te formamos <em>gratis</em>", sub="como asesor de salud", pills=[["🎓 Formación gratuita", 0.5]]),
   dict(tipo="hero", titulo="Formación <em>gratuita</em>", icono="star", big="Asesor<br><em>de salud</em>", rbig=0.4),
 ]),
 "as-03": dict(texto="NexSal incorpora *asesores de salud* | en tu ciudad.", rol="gancho", publico="vendedor", variantes=[
   dict(tipo="hero", titulo="NexSal <em>incorpora</em>", sub="en tu ciudad", icono="users", big="Asesores<br><em>de salud</em>"),
 ]),
 "as-04": dict(texto="¿Te gustaría vender prepagas | *desde tu celular*?", rol="gancho", publico="vendedor", variantes=[
   dict(tipo="pilares", titulo="Vendé prepagas <em>desde tu celular</em>", diseno="movil", orden=["oficina", "comisiones", "horario"], r=[0.3, 0.55, 0.8]),
 ]),
 "as-05": dict(texto="Te registrás, te capacitás | y salís vendiendo *el mismo día.*", rol="cuerpo", publico="vendedor", variantes=[
   dict(tipo="pasos", titulo="Así de <em>simple</em>", pasos=[["Te registrás", "en un minuto", 0.0], ["Te capacitás", "gratis, desde el celular", 0.3], ["Salís vendiendo", "el mismo día", 0.62]]),
   dict(tipo="lista", titulo="Así de <em>simple</em>", filas=[["user", "Te registrás", "en un minuto", 0.0], ["star", "Te capacitás", "gratis, desde el celular", 0.3],
        ["rocket", "Salís vendiendo", "el mismo día", 0.62]]),
 ]),
 "as-06": dict(texto="No necesitás experiencia: | te capacitamos gratis y con *certificado.*", rol="cuerpo", publico="vendedor", variantes=[
   dict(tipo="cv", titulo="Sin <em>experiencia</em>", sellos=["2 años de<br>experiencia", "Excluyente"], sello="<div>NO HACE<b style='font-size:100px'>FALTA</b></div>", rsello=0.35),
   dict(tipo="cert", titulo="Sin <em>experiencia</em>", sub="te capacitamos gratis"),
 ]),
 "as-07": dict(texto="Ofrecés planes de salud | a tu gente, *con tus tiempos.*", rol="cuerpo", publico="vendedor", variantes=[
   dict(tipo="red", titulo="A tu <em>gente</em>", nodos=[["Mamá", "f"], ["Primo", "m"], ["Vecina", "f"], ["Compañero", "m"], ["Amiga", "f"]]),
 ]),
 "as-08": dict(texto="*¡Sumate!*", rol="cierre", publico="vendedor", variantes=[dict(tipo="cta", big="Sumate como<br><em>asesor de salud</em>")]),
 "as-09": dict(texto="Sumate hoy: | *el link está en la descripción.*", rol="cierre", publico="vendedor", variantes=[dict(tipo="cta")]),
 # as-10, em-08 y cl-11 ya no se usan en ninguna receta: pedir "comentá X" o "mandale este video a…" es lo que Meta llama
# pedido de interacción ("engagement bait") y le baja el alcance a toda la página.
"as-10": dict(texto="Comentá *SUMATE* | y te mando el link.", rol="cierre", publico="vendedor", variantes=[dict(tipo="cta")]),

 # ===========================================================================
 # LOS TRES PILARES · sirven para asesores y embajadores (BLOQUE 3)
 # ===========================================================================
 "pi-01": dict(texto="Importantes comisiones, | libertad horaria | y un portal que es *tu oficina móvil.*", rol="cuerpo", publico="todos", cortes=[0.33, 0.55], variantes=[
   dict(tipo="pilares", titulo="Lo que te <em>ofrecemos</em>", diseno="lista", r=[0.0, 0.33, 0.56]),
   dict(tipo="pilares", titulo="Lo que te <em>ofrecemos</em>", diseno="trio", r=[0.0, 0.33, 0.56]),
   dict(tipo="pilares", titulo="Tu <em>oficina móvil</em>", diseno="movil", r=[0.05, 0.33, 0.56]),
 ]),
 "pi-02": dict(texto="Ganás *buenas comisiones,* | manejás tus horarios | y trabajás desde *tu celular.*", rol="cuerpo", publico="todos", cortes=[0.36, 0.62], variantes=[
   dict(tipo="pilares", titulo="Así <em>trabajás</em>", diseno="trio", r=[0.0, 0.36, 0.62]),
   dict(tipo="pilares", titulo="Así <em>trabajás</em>", diseno="pills", r=[0.05, 0.36, 0.62]),
 ]),
 "pi-03": dict(texto="Comisiones importantes por cada afiliación.", rol="cuerpo", publico="todos", variantes=[
   dict(tipo="notif", titulo="Importantes <em>comisiones</em>", t="Afiliación aprobada", s="Tu cliente · Prepaga", chip="Cobrás tu comisión", rchip=0.55),
   dict(tipo="hero", titulo="Importantes <em>comisiones</em>", icono="money", big="Por cada<br><em>afiliación</em>"),
 ]),
 "pi-04": dict(texto="Libertad horaria: | *trabajás cuando quieras.*", rol="cuerpo", publico="todos", variantes=[
   dict(tipo="hero", titulo="Libertad <em>horaria</em>", icono="clock", big="Vos decidís<br><em>cuándo</em>"),
   dict(tipo="lista", titulo="Libertad <em>horaria</em>", filas=[["clock", "Cuándo", "vos decidís", 0.0], ["cal", "Cuánto", "vos decidís", 0.45]]),
 ]),
 "pi-05": dict(texto="Y un portal | que es *tu oficina móvil.*", rol="cuerpo", publico="todos", variantes=[
   dict(tipo="pilares", titulo="Tu <em>oficina móvil</em>", diseno="movil", orden=["oficina", "comisiones", "horario"], r=[0.1, 0.4, 0.7]),
 ]),

 # ===========================================================================
 # EMBAJADORES (BLOQUE 2)
 # ===========================================================================
 "em-01": dict(texto="¿Sos el compañero | que *organiza los asados*?", rol="gancho", publico="embajador", variantes=[
   dict(tipo="red", titulo="¿Sos el que <em>organiza los asados</em>?", centro="🔥", nodos=[["Juan", "m"], ["Sofi", "f"], ["Marcos", "m"], ["Lau", "f"], ["Diego", "m"], ["Caro", "f"]]),
   dict(tipo="emoji", titulo="Programa de <em>Embajadores</em>", emoji="🔥", big="¿Organizás<br><em>los asados?</em>"),
 ]),
 "em-02": dict(texto="¿Sos el que todos consultan | *antes de comprar algo*?", rol="gancho", publico="embajador", variantes=[
   dict(tipo="red", titulo="¿Todos te <em>consultan</em>?", centro="yo", centro_txt="Vos", nodos=[["Juan", "m"], ["Sofi", "f"], ["Marcos", "m"], ["Lau", "f"], ["Diego", "m"]]),
 ]),
 "em-03": dict(texto="En NexSal | *premiamos tu influencia.*", rol="cuerpo", publico="embajador", variantes=[
   dict(tipo="cv", titulo="En NexSal", sellos=["Vender", "Horarios fijos"], sello="<div>PREMIAMOS<b style='font-size:58px'>TU INFLUENCIA</b></div>", rsello=0.35),
   dict(tipo="hero", titulo="En <em>NexSal</em>", icono="star", big="Premiamos<br><em>tu influencia</em>", rbig=0.2),
 ]),
 "em-04": dict(texto="Tus compañeros pueden pasarse a una prepaga | con los *aportes de su recibo.*", rol="cuerpo", publico="embajador", variantes=[
   dict(tipo="recibo", titulo="Con <em>su recibo</em>", filas=RECIBO, rmarca=0.65),
 ]),
 "em-05": dict(texto="Recomendás, ellos se afilian | y *vos cobrás.*", rol="cuerpo", publico="embajador", variantes=[
   dict(tipo="pasos", titulo="Así de <em>simple</em>", pasos=[["Recomendás", "con tu enlace", 0.0], ["Se afilian", "con sus aportes", 0.3], ["Vos cobrás", "por cada alta aprobada", 0.62]]),
   dict(tipo="notif", titulo="Vos <em>cobrás</em>", t="Alta aprobada", s="Tu compañero · Prepaga", chip="Cobrás tu comisión", rchip=0.65, persona="sofi"),
 ]),
 "em-06": dict(texto="Vendé prepagas | *en tu tiempo libre.*", rol="cuerpo", publico="embajador", variantes=[
   dict(tipo="hero", titulo="Programa de <em>Embajadores</em>", icono="clock", big="Vendé medicina prepaga<br><em>en tu tiempo libre</em>", rbig=0.1),
   dict(tipo="emoji", titulo="Programa de <em>Embajadores</em>", emoji="⏰", big="Vendé medicina prepaga<br><em>en tu tiempo libre</em>"),
 ]),
 "em-07": dict(texto="Sumate como Embajador: | *el link está en la descripción.*", rol="cierre", publico="embajador", variantes=[dict(tipo="cta")]),
 "em-08": dict(texto="Comentá *EMBAJADOR* | y te mando el link.", rol="cierre", publico="embajador", variantes=[dict(tipo="cta")]),

 # ===========================================================================
 # CLIENTES · venta directa (BLOQUE 1)
 # Lógica: gancho (cansado / caro / no cubre) → tus aportes → la mejor prepaga, sanatorios, farmacia, colegio médico → "Mandá PREPAGA"
 # ===========================================================================
 "cl-01": dict(texto="¿Te cansaste de *tu obra social*?", rol="gancho", publico="cliente", variantes=[
   dict(tipo="emoji", titulo="Tu salud, <em>tu elección</em>", emoji="😮‍💨", big="¿Te cansaste de<br><em>tu obra social?</em>"),
   dict(tipo="cv", titulo="¿Te cansaste de <em>tu obra social</em>?", hoja="Obra social", sellos=["Sin turnos", "Cartilla<br>chica"], sello="<div>HAY<b style='font-size:110px'>OTRA</b></div>", rsello=0.75),
 ]),
 "cl-02": dict(texto="¿Tu prepaga | te cobra *muy caro*?", rol="gancho", publico="cliente", variantes=[
   dict(tipo="cv", titulo="¿Tu prepaga te cobra <em>muy caro</em>?", hoja="Tu cuota", sellos=["Aumento", "Copago"], sello="<div>PAGÁS<b style='font-size:110px'>DE MÁS</b></div>", rsello=0.7),
   dict(tipo="emoji", titulo="Tu cuota <em>de prepaga</em>", emoji="💸", big="¿Te cobra<br><em>muy caro?</em>"),
 ]),
 "cl-03": dict(texto="¿Tu prepaga no te cubre nada? | *Cambiala.*", rol="gancho", publico="cliente", cortes=[0.72], variantes=[
   dict(tipo="cv", titulo="¿Tu prepaga <em>no te cubre</em>?", hoja="Tu plan actual", sellos=["No cubre", "Copago"], sello="<div><b style='font-size:96px'>CAMBIALA.</b></div>", rsello=0.74),
   dict(tipo="texto", big="¿No te cubre?<br><em>Cambiala.</em>", fs=110),
 ]),
 "cl-04": dict(texto="Esto tu obra social | *no te lo va a contar.*", rol="gancho", publico="cliente", variantes=[
   dict(tipo="emoji", titulo="Lo que <em>nadie te cuenta</em>", emoji="🤫", big="Tus aportes<br><em>pueden más</em>"),
 ]),
 "cl-05": dict(texto="Si trabajás en blanco, | tus aportes pueden cubrir *todo o gran parte de tu plan.*", rol="cuerpo", publico="cliente", cortes=[0.3], variantes=[
   dict(tipo="recibo", titulo="Con <em>tus aportes</em>", filas=RECIBO, rmarca=0.35, pills=[["✅ Cubren todo o gran parte", 0.65]]),
   dict(tipo="monto", titulo="Con <em>tus aportes</em>", recibo=[["Tus aportes cubren", "Todo o gran parte"]], valor=0, rnum=0.62, nota="Diferencia a pagar en muchos casos · Depende de tu sueldo y tu grupo familiar."),
 ]),
 "cl-06": dict(texto="Cotizá en NexSal: | la mejor prepaga, | los mejores sanatorios, | descuentos en farmacia | y atención por *colegio médico.*",
   rol="cuerpo", publico="cliente", cortes=[0.24, 0.45, 0.66, 0.84], variantes=[
   dict(tipo="pilares", titulo="Cotizá en <em>NexSal</em>", diseno="grid", orden=["prepaga", "sanatorios", "farmacia", "colegio"], r=[0.24, 0.45, 0.66, 0.84]),
   dict(tipo="pilares", titulo="Cotizá en <em>NexSal</em>", diseno="lista", orden=["prepaga", "sanatorios", "farmacia", "colegio"], r=[0.24, 0.45, 0.66, 0.84]),
 ]),
 "cl-07": dict(texto="Con NexSal tenés la mejor prepaga, | los mejores sanatorios, | descuentos en farmacia | y atención por *colegio médico.*",
   rol="cuerpo", publico="cliente", cortes=[0.36, 0.58, 0.8], variantes=[
   dict(tipo="pilares", titulo="Todo lo que <em>tenés</em>", diseno="lista", orden=["prepaga", "sanatorios", "farmacia", "colegio"], r=[0.1, 0.36, 0.58, 0.8]),
   dict(tipo="pilares", titulo="Todo lo que <em>tenés</em>", diseno="grid", orden=["prepaga", "sanatorios", "farmacia", "colegio"], r=[0.1, 0.36, 0.58, 0.8]),
 ]),
 "cl-08": dict(texto="Cotizás gratis en un minuto, | y si te conviene, *te afiliás desde tu casa.*", rol="cuerpo", publico="cliente", cortes=[0.45], variantes=[
   dict(tipo="pasos", titulo="Así de <em>simple</em>", pasos=[["Cotizás gratis", "en un minuto", 0.0], ["Si te conviene", "decidís vos", 0.45], ["Te afiliás", "desde tu casa", 0.7]]),
 ]),
 "cl-09": dict(texto="Mandá *PREPAGA* | y te pasamos el enlace.", rol="cierre", publico="cliente", variantes=[
   dict(tipo="cta", big="Mandá <em>PREPAGA</em><br>y te pasamos el enlace"),
 ]),
 "cl-11": dict(texto="Mandale este video | a ese compañero que *siempre se queja de su obra social.*", rol="cierre", publico="cliente", variantes=[dict(tipo="cta", modo="compartir")]),
 "cl-12": dict(texto="Todos los meses, | una parte de tu sueldo va a tu *obra social.*", rol="cuerpo", publico="cliente", variantes=[
   dict(tipo="recibo", titulo="Mirá tu <em>recibo</em>", filas=RECIBO, rmarca=0.55),
 ]),
 # ===========================================================================
 # FRASES NUEVAS (19/12, el dueño: "dice recomendá, pero no dice recomendá qué").
 # NexSal es un BROKER (no una prepaga): las frases hablan de "la mejor prepaga" y dejan claro cuánto se gana. Se graban aparte (BLOQUE 4 · bloque-nuevas.mp3).
 # Mientras no estén grabadas, los guiones que las usan simplemente no salen.
 # ===========================================================================
 "em-09": dict(texto="Recomendá la mejor prepaga | a *tus compañeros de trabajo.*", rol="cuerpo", publico="embajador", bloque="nuevas", variantes=[dict(tipo="frase")]),
 "em-10": dict(texto="Por cada compañero que se afilia, | *vos cobrás una comisión.*", rol="cuerpo", publico="embajador", bloque="nuevas", variantes=[dict(tipo="frase")]),
 "em-11": dict(texto="Cuantos más compañeros se afilian, | *más ganás vos.*", rol="cuerpo", publico="embajador", bloque="nuevas", variantes=[dict(tipo="frase")]),
 "cl-13": dict(texto="Con tus aportes | podés pasarte *a la mejor prepaga.*", rol="cuerpo", publico="cliente", bloque="nuevas", variantes=[dict(tipo="frase")]),
 "as-11": dict(texto="Vendés la mejor prepaga | y cobrás *por cada afiliación.*", rol="cuerpo", publico="vendedor", bloque="nuevas", variantes=[dict(tipo="frase")]),
}

# ---------------------------------------------------------------------------
# ESTRUCTURAS: el orden de frases de cada reel. El sistema aprende cuál rinde más.
# Solo se usan las que tienen todas sus voces grabadas.
# ---------------------------------------------------------------------------
ESTRUCTURAS = {
 # Asesores · ya disponibles (voces de Sumate)
 "V1": ["s4-plataforma", "s4-capacita", "s4-creatucuenta"],
 "V2": ["s4-cuantoganas", "s4-pagounico", "s4-ejemplo", "s4-creatucuenta"],
 "V3": ["s4-plataforma", "s4-tugente", "s4-pagounico", "s4-creatucuenta"],
 # Asesores · con las voces nuevas
 "A1": ["as-01", "pi-01", "as-08"],                          # Sumate como asesor · 3 pilares · ¡Sumate!
 "A2": ["as-02", "as-05", "pi-01", "as-09"],                 # Te formamos gratis · te registrás… · pilares
 "A3": ["as-03", "as-06", "pi-02", "as-09"],
 "A4": ["as-04", "as-05", "pi-03", "pi-04", "as-08"],
 "A5": ["as-01", "as-05", "pi-03", "pi-04", "pi-05", "as-09"],
 "A6": ["s4-experiencia", "as-05", "pi-01", "as-08"],
 "A7": ["as-02", "as-07", "pi-02", "as-09"],
 "A8": ["s4-plataforma", "as-01", "pi-01", "as-09"],
 "A9": ["as-04", "as-06", "pi-01", "as-09"],
 "A10": ["as-03", "as-05", "pi-02", "as-08"],
 "A11": ["as-01", "as-07", "pi-05", "as-09"],
 "A12": ["as-02", "as-06", "as-05", "pi-02", "as-08"],
 # Cortos (8 a 12 s): gancho + pilares + cierre. El sistema compara cortos contra largos.
 "A13": ["as-01", "pi-01", "as-08"],
 "A14": ["as-04", "pi-02", "as-09"],
 "A15": ["as-02", "as-05", "as-08"],
 # Embajadores
 "E1": ["em-01", "em-06", "em-03", "pi-01", "em-07"],        # asados · tiempo libre · premiamos tu influencia · pilares · el link está en la descripción
 "E2": ["em-02", "em-06", "em-03", "em-05", "em-07"],
 "E3": ["em-01", "em-06", "em-04", "em-05", "em-07"],
 "E4": ["em-02", "em-06", "em-05", "pi-01", "em-07"],
 "E5": ["em-01", "em-06", "em-05", "pi-02", "em-07"],
 "E6": ["em-02", "em-06", "em-04", "pi-01", "em-07"],
 "E7": ["em-01", "em-06", "em-03", "pi-02", "em-07"],
 # cortos
 "E8": ["em-01", "em-06", "em-07"],
 "E9": ["em-02", "em-06", "em-07"],
 # Clientes · venta directa (siempre cierran con "mandá PREPAGA y te pasamos el enlace": la persona cotiza sola)
 "C1": ["cl-01", "cl-05", "cl-06", "cl-09"],                 # cansado de la obra social · aportes · beneficios · mandá PREPAGA
 "C2": ["cl-02", "cl-06", "cl-08", "cl-09"],                 # te cobra caro
 "C3": ["cl-03", "cl-05", "cl-06", "cl-09"],                 # no te cubre nada · cambiala
 "C4": ["cl-04", "cl-12", "cl-05", "cl-07", "cl-09"],
 "C5": ["cl-01", "cl-07", "cl-08", "cl-09"],
 "C6": ["cl-02", "cl-05", "cl-07", "cl-09"],
 "C7": ["cl-04", "cl-05", "cl-06", "cl-08", "cl-09"],
 "C8": ["cl-03", "cl-12", "cl-05", "cl-07", "cl-09"],
 "C9": ["cl-02", "cl-12", "cl-06", "cl-09"],
 "C10": ["cl-01", "cl-06", "cl-09"],
 "C11": ["cl-03", "cl-05", "cl-09"],
 "C12": ["cl-02", "cl-07", "cl-09"],
}

# 20/12 (dueño): reels CORTOS (3 a 6 s). Versión A: solo la pregunta. Versión B: pregunta + "En NexSal…" (qué es, en 3-4 palabras).
# La web NO se dice: va en la tarjeta final, en pantalla. Se graban en el BLOQUE 5 (bloque-cortos.mp3).
BANCO.update({
    'k-v01': dict(texto='¿Estás buscando *trabajo*?', rol='gancho', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-v02': dict(texto='¿Querés un *ingreso extra*?', rol='gancho', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-v03': dict(texto='¿En todos lados | te piden *experiencia*?', rol='gancho', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-v04': dict(texto='¿No te toman | *por tu edad*?', rol='gancho', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-v05': dict(texto='¿El sueldo | *no te alcanza*?', rol='gancho', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-v06': dict(texto='¿Te quedaste | *sin trabajo*?', rol='gancho', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-v07': dict(texto='¿Querés trabajar | *desde tu casa*?', rol='gancho', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-v08': dict(texto='¿Tenés más de cincuenta | y *nadie te llama*?', rol='gancho', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-v09': dict(texto='¿Necesitás | *manejar tus horarios*?', rol='gancho', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-v10': dict(texto='¿Te cansaste | de *cumplir horario*?', rol='gancho', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-v11': dict(texto='¿Querés trabajar | *desde el celular*?', rol='gancho', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-v12': dict(texto='¿Sos mamá | y necesitás *trabajar sin horarios*?', rol='gancho', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-v13': dict(texto='¿Te sobra tiempo | y *te falta plata*?', rol='gancho', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-vr1': dict(texto='En NexSal | te formamos *gratis.*', rol='cuerpo', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-vr2': dict(texto='En NexSal vendés prepagas | *desde el celular.*', rol='cuerpo', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-vr3': dict(texto='En NexSal | *no pedimos experiencia.*', rol='cuerpo', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-vr4': dict(texto='En NexSal | *la edad no importa.*', rol='cuerpo', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-vr5': dict(texto='En NexSal | *manejás tus horarios.*', rol='cuerpo', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-vr6': dict(texto='En NexSal | cobrás *por cada afiliación.*', rol='cuerpo', publico='vendedor', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-e01': dict(texto='¿Querés ganar plata | *sin dejar tu trabajo*?', rol='gancho', publico='embajador', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-e02': dict(texto='¿Tus compañeros | se quejan de *su obra social*?', rol='gancho', publico='embajador', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-e03': dict(texto='¿Todos te piden *consejo*?', rol='gancho', publico='embajador', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-e04': dict(texto='¿Querés cobrar | *por recomendar*?', rol='gancho', publico='embajador', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-er1': dict(texto='En NexSal | cobrás por *recomendar prepagas.*', rol='cuerpo', publico='embajador', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-c01': dict(texto='¿Te aumentó *otra vez* | la prepaga?', rol='gancho', publico='cliente', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-c02': dict(texto='¿Pagás obra social | y *no la usás*?', rol='gancho', publico='cliente', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-c03': dict(texto='¿Turno para | *dentro de tres meses*?', rol='gancho', publico='cliente', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-c04': dict(texto='¿Trabajás en blanco | y *no tenés prepaga*?', rol='gancho', publico='cliente', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-c05': dict(texto='¿Tu obra social | *no te atiende*?', rol='gancho', publico='cliente', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-c06': dict(texto='¿Pagás prepaga | y aportes *al mismo tiempo*?', rol='gancho', publico='cliente', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-cr1': dict(texto='En NexSal, | *tus aportes* pueden pagar tu prepaga.', rol='cuerpo', publico='cliente', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-cr2': dict(texto='En NexSal | cotizás *gratis.*', rol='cuerpo', publico='cliente', bloque="cortos", variantes=[dict(tipo="frase")]),
    'k-cr3': dict(texto='En NexSal | usás tus aportes | *en una prepaga.*', rol='cuerpo', publico='cliente', bloque="cortos", variantes=[dict(tipo="frase")]),
})

# 21/12 (dueño): la versión de solo pregunta no se entendía. Respuestas COMPLETAS: qué es + cómo + qué ganás (BLOQUE 6).
BANCO.update({
    'k-rv1': dict(texto='Sumate a NexSal: | vendés prepagas desde tu celular | y *cobrás por cada afiliación.*', rol="cuerpo", publico='vendedor', bloque="respuestas", variantes=[dict(tipo="frase")]),
    'k-rv2': dict(texto='En NexSal te capacitamos *gratis* | para vender prepagas, | y cobrás por cada afiliación.', rol="cuerpo", publico='vendedor', bloque="respuestas", variantes=[dict(tipo="frase")]),
    'k-rv3': dict(texto='En NexSal *no pedimos experiencia:* | te enseñamos a vender prepagas | y cobrás por cada venta.', rol="cuerpo", publico='vendedor', bloque="respuestas", variantes=[dict(tipo="frase")]),
    'k-rv4': dict(texto='En NexSal *la edad no importa:* | vendés prepagas desde tu celular | y cobrás comisión.', rol="cuerpo", publico='vendedor', bloque="respuestas", variantes=[dict(tipo="frase")]),
    'k-rv5': dict(texto='En NexSal vendés prepagas | *en tus horarios,* desde tu casa, | y cobrás por cada afiliación.', rol="cuerpo", publico='vendedor', bloque="respuestas", variantes=[dict(tipo="frase")]),
    'k-rv6': dict(texto='Con NexSal sumás un ingreso | vendiendo prepagas desde el celular, | *sin dejar lo que hacés.*', rol="cuerpo", publico='vendedor', bloque="respuestas", variantes=[dict(tipo="frase")]),
    'k-re1': dict(texto='Con NexSal les recomendás una prepaga | que pagan con sus aportes, | y *cobrás por cada uno que se pasa.*', rol="cuerpo", publico='embajador', bloque="respuestas", variantes=[dict(tipo="frase")]),
    'k-re2': dict(texto='Sumate como embajador de NexSal: | recomendás prepagas | y *cobrás por cada persona que se afilia.*', rol="cuerpo", publico='embajador', bloque="respuestas", variantes=[dict(tipo="frase")]),
    'k-rc1': dict(texto='En NexSal te ayudamos | a pasar tus aportes a una prepaga. | Cotizás *gratis y sin compromiso.*', rol="cuerpo", publico='cliente', bloque="respuestas", variantes=[dict(tipo="frase")]),
    'k-rc2': dict(texto='Con tus aportes | podés pagar una prepaga. | En NexSal te cotizamos *gratis.*', rol="cuerpo", publico='cliente', bloque="respuestas", variantes=[dict(tipo="frase")]),
    'k-rc3': dict(texto='Si trabajás en blanco, | tus aportes pueden pagar tu prepaga. | En NexSal *te lo cotizamos gratis.*', rol="cuerpo", publico='cliente', bloque="respuestas", variantes=[dict(tipo="frase")]),
})
