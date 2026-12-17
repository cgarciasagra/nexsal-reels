# -*- coding: utf-8 -*-
"""ESTILOS DEL MOTOR · arma, a partir de motor/sumate.html (que no se toca), la versión con:
- PALETAS: cada tema cambia el fondo Y el color de acento (dorados, sellos, botones, íconos, flechas).
- PERSONA de apoyo (motor/persona.js): a la derecha o a la izquierda, con el color del tema y luz de acento detrás.
- FONDOS: degradé, foco de estudio, diagonal o luces desenfocadas.
- FOTOS DE ESCENA (motor/escena.js, 16/12): foto hiperrealista de fondo a pantalla completa que cambia cada ~3 s.
Se genera en cada render, así siempre sale de la última versión de sumate.html.
"""
import re, os


def generar(MOTOR):
    s = open(os.path.join(MOTOR, "sumate.html"), encoding="utf-8").read()

    # 1) acentos -> variables CSS (en JS que arma SVG se usa TM.acc directo)
    s = s.replace("(col||'#e8c46c')", "(col||TM.acc)")
    s = s.replace('stroke="#e8c46c" stroke-width="16"', 'stroke="\'+TM.acc+\'" stroke-width="16"')
    for a, b in [("#e3c06a", "var(--acc)"), ("#e8c46c", "var(--acc)"), ("#f0d48a", "var(--acc2)"), ("#f6dc8c", "var(--acc2)"), ("#f2d999", "var(--acc2)"),
                 ("#d9ae4e", "var(--acc3)"), ("#e0b54c", "var(--acc3)"), ("#a37f2c", "var(--acc4)"), ("#b8862a", "var(--acc4)")]:
        s = s.replace(a, b)
    s = re.sub(r"rgba\((227,192,106|232,196,108|240,205,110|240,200,90),", "rgba(var(--accrgb),", s)

    # 2) paletas
    TEMAS = r"""const TEMAS={
     noche:     {bg:['#123a6b','#0b2547','#071a33','#06132a'],glow:'70,130,210', dot:'#cfe0ff',acc:['#e3c06a','#f0d48a','#d9ae4e','#a37f2c','227,192,106']},
     oceano:    {bg:['#1450a0','#0d3470','#08234d','#061a3a'],glow:'90,160,255', dot:'#d6e8ff',acc:['#7cc8ff','#b0deff','#46a8ee','#1f6fae','124,200,255']},
     petroleo:  {bg:['#0f4a55','#0a3038','#071f25','#05151a'],glow:'60,170,180', dot:'#c9f1ee',acc:['#5fe0c0','#9af0da','#35c4a2','#1f8a72','95,224,192']},
     violeta:   {bg:['#2c2466','#1c1747','#120f30','#0a0820'],glow:'130,110,230',dot:'#e2dcff',acc:['#f29bd4','#f8c3e6','#e070b8','#a8448a','242,155,212']},
     grafito:   {bg:['#2b313c','#1c2028','#13161c','#0c0e12'],glow:'210,170,90', dot:'#f1e6cf',acc:['#ff9f5a','#ffc394','#f07f33','#b5561b','255,159,90']},
     bosque:    {bg:['#174a3a','#0f3328','#0a231c','#061712'],glow:'80,190,140', dot:'#d4f5e6',acc:['#c2ea6a','#dcf4a6','#a0d33a','#6a961f','194,234,106']},
     vino:      {bg:['#5a1a2e','#3d1120','#290b16','#1a070e'],glow:'200,80,110', dot:'#ffd9e2',acc:['#ffb38a','#ffd2b8','#f5945f','#b9653a','255,179,138']},
     medianoche:{bg:['#22276a','#161a4a','#0d1030','#070818'],glow:'110,120,255',dot:'#dfe2ff',acc:['#ff7f70','#ffafa4','#f05e4e','#b23a2e','255,127,112']},
     turquesa:  {bg:['#1d3a40','#14282c','#0e1b1e','#091113'],glow:'60,200,200', dot:'#d2f7f7',acc:['#45dada','#8eeaea','#24b8b8','#157a7a','69,218,218']},
     ciruela:   {bg:['#43205a','#2e163e','#1f0f2a','#13091a'],glow:'170,90,210', dot:'#f0dcff',acc:['#ffd166','#ffe29c','#f2b93b','#b3841d','255,209,102']},
     terracota: {bg:['#5a2c1d','#3d1d13','#29130c','#1a0c07'],glow:'220,120,70', dot:'#ffe6d6',acc:['#9fdcb3','#c8edd4','#72c391','#3f8a5c','159,220,179']},
    };"""
    s = re.sub(r"const TEMAS=\{.*?\n\};", lambda m: TEMAS, s, count=1, flags=re.S)
    s = s.replace("document.documentElement.style.setProperty('--dot',TM.dot);",
                  "document.documentElement.style.setProperty('--dot',TM.dot);"
                  "{const R=document.documentElement.style;R.setProperty('--acc',TM.acc[0]);R.setProperty('--acc2',TM.acc[1]);R.setProperty('--acc3',TM.acc[2]);"
                  "R.setProperty('--acc4',TM.acc[3]);R.setProperty('--accrgb',TM.acc[4]);R.setProperty('--lin','rgba('+TM.acc[4]+',.16)');TM.acc=TM.acc[0];}"
                  "if(SP.fondo)document.body.classList.add('fondo-'+SP.fondo);")

    # 3) estilos de fondo + persona
    css = r"""
    :root{--acc:#e3c06a;--acc2:#f0d48a;--acc3:#d9ae4e;--acc4:#a37f2c;--accrgb:227,192,106}
    #fx{position:absolute;inset:0;overflow:hidden}
    #fx i{position:absolute;border-radius:50%;filter:blur(38px)}
    #pglow{position:absolute;border-radius:50%;opacity:0}
    #persona{position:absolute}
    #persona .pz{position:absolute;inset:0;opacity:0;transform-origin:55% 30%}
    #persona .pz img,#persona .pz .tin{position:absolute;inset:0;width:100%;height:100%}
    #persona .pz img{filter:saturate(1.05) contrast(1.04)}
    #persona .pz .tin{mix-blend-mode:color;-webkit-mask-size:100% 100%;mask-size:100% 100%}
    #persona .pz .tin2{position:absolute;inset:0;mix-blend-mode:soft-light;opacity:.35}
    #persona.der{-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 24%),linear-gradient(180deg,transparent 0,#000 12%);-webkit-mask-composite:source-in;mask-image:linear-gradient(90deg,transparent 0,#000 24%),linear-gradient(180deg,transparent 0,#000 12%);mask-composite:intersect}
    #persona.izq{-webkit-mask-image:linear-gradient(270deg,transparent 0,#000 24%),linear-gradient(180deg,transparent 0,#000 12%);-webkit-mask-composite:source-in;mask-image:linear-gradient(270deg,transparent 0,#000 24%),linear-gradient(180deg,transparent 0,#000 12%);mask-composite:intersect}
    #persona.izq .pz{transform-origin:45% 30%}
    #pfade{position:absolute;left:0;right:0;bottom:0;height:520px}
    body.p-der #stage{transform:translateX(-58px) scale(.86);transform-origin:0 50%}
    body.p-der .ttl{left:150px;right:40px}
    body.p-der .cap{right:300px}
    body.p-izq #stage{transform:translateX(58px) scale(.86);transform-origin:100% 50%}
    body.p-izq .ttl{left:-159px;right:114px}
    body.p-izq .cap{left:330px;right:60px}
    #escena{position:absolute;inset:0;overflow:hidden;background:#000}
    #escena .ez{position:absolute;inset:-2%;opacity:0;transform-origin:50% 42%}
    #escena .ez img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:saturate(1.04) contrast(1.05)}
    #escena .etono{position:absolute;inset:0;mix-blend-mode:color;opacity:.20}
    #escena .evelo{position:absolute;inset:0}
    body.con-escena #glow,body.con-escena #dots,body.con-escena #fx,body.con-escena #deco,body.con-escena #pglow{display:none}
    """
    s = s.replace("</style>", css + "</style>", 1)
    s = s.replace('<div id="deco"></div>', '<div id="fx"></div><div id="deco"></div><div id="pglow"></div><div id="persona"></div><div id="pfade"></div>', 1)
    s = s.replace("</script></body></html>", "</script>\n<script src=\"persona.js\"></script>\n<script src=\"escena.js\"></script></body></html>")
    return s
