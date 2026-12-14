"""Montaje 9:16: 4 coches, 3 pruebas. Uso: python montaje_4coches.py datos.json
Si no existe datos.json, crea uno de ejemplo para rellenar."""
import json, os, subprocess, sys, tempfile
from collections import Counter
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H, AMARILLO, NEGRO = 1080, 1920, (255, 214, 0), (15, 15, 18)
EJEMPLO = {
 "titulo": "¿CUÁL GANA?", "salida": "video.mp4", "audio": "",
 "fuente": "", "segundos_pensar": 3, "segundos_resultado": 2.5,
 "coches": [{"nombre": f"COCHE {i}", "foto": f"fotos/coche{i}.jpg"} for i in range(1, 5)],
 "pruebas": [{"nombre": n, "valores": ["?", "?", "?", "?"], "ganador": 1}
             for n in ("ACELERACIÓN 0-100", "VELOCIDAD PUNTA", "FRENADA 100-0")]
}

def fuente(cfg, tam):
    for f in (cfg.get("fuente"), "Montserrat-ExtraBold.ttf", "Poppins-Bold.ttf",
              "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        if f:
            try: return ImageFont.truetype(f, tam)
            except OSError: pass
    return ImageFont.load_default(tam)

def texto(d, cfg, xy, t, tam, color="white", ancho=960):
    f = fuente(cfg, tam)
    while d.textlength(t, font=f) > ancho and tam > 20:
        tam -= 4; f = fuente(cfg, tam)
    d.text(xy, t, font=f, fill=color, anchor="mm", stroke_width=6, stroke_fill=NEGRO)

def pantalla(cfg, fotos, cabecera, sub, valores=None, ganador=None):
    im = Image.new("RGB", (W, H), NEGRO); d = ImageDraw.Draw(im)
    texto(d, cfg, (540, 230), cabecera, 84, AMARILLO)
    texto(d, cfg, (540, 340), sub, 60)
    for i, foto in enumerate(fotos):
        x, y = 40 + (i % 2) * 510, 430 + (i // 2) * 570
        im.paste(foto, (x, y))
        gana = ganador == i
        d.rectangle((x, y, x + 490, y + 550), outline=AMARILLO if gana else "white",
                    width=18 if gana else 6)
        texto(d, cfg, (x + 245, y + 45), f"{i+1}. {cfg['coches'][i]['nombre']}", 40, ancho=450)
        if valores:
            texto(d, cfg, (x + 245, y + 485), str(valores[i]), 68,
                  AMARILLO if gana else "white", 450)
    return im

def main():
    ruta = sys.argv[1] if len(sys.argv) > 1 else "datos.json"
    if not os.path.exists(ruta):
        json.dump(EJEMPLO, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        sys.exit(f"Creado {ruta}: rellénalo y vuelve a ejecutar.")
    cfg = json.load(open(ruta, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(ruta))
    en = lambda p: os.path.join(base, p)
    fotos = [ImageOps.fit(ImageOps.exif_transpose(Image.open(en(c["foto"]))).convert("RGB"),
                          (490, 550)) for c in cfg["coches"]]
    escenas = [(pantalla(cfg, fotos, cfg["titulo"], "ELIGE TU COCHE"), 2.5)]
    for n, p in enumerate(cfg["pruebas"], 1):
        cab = f"PRUEBA {n}"
        for s in range(int(cfg["segundos_pensar"]), 0, -1):
            escenas.append((pantalla(cfg, fotos, cab, f"{p['nombre']} · {s}"), 1))
        escenas.append((pantalla(cfg, fotos, cab, p["nombre"], p["valores"],
                                 p["ganador"] - 1), cfg["segundos_resultado"]))
    puntos = Counter(p["ganador"] for p in cfg["pruebas"])
    lideres = [c for c, v in puntos.items() if v == max(puntos.values())]
    if len(lideres) == 1:
        g = lideres[0] - 1
        final = pantalla(cfg, fotos, "GANADOR", cfg["coches"][g]["nombre"], ganador=g)
    else:
        final = pantalla(cfg, fotos, "¡EMPATE!", "DESEMPATA EN COMENTARIOS")
    escenas.append((final, 3))
    with tempfile.TemporaryDirectory() as tmp:
        lineas = []
        for i, (im, dur) in enumerate(escenas):
            im.save(f"{tmp}/{i:03}.png")
            lineas += [f"file '{i:03}.png'", f"duration {dur}"]
        lineas.append(f"file '{len(escenas)-1:03}.png'")
        open(f"{tmp}/lista.txt", "w").write("\n".join(lineas))
        total = sum(d for _, d in escenas)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
               "-i", f"{tmp}/lista.txt"]
        if cfg.get("audio"):
            cmd += ["-i", en(cfg["audio"]), "-map", "0:v", "-map", "1:a", "-af", "apad",
                    "-c:a", "aac"]
        cmd += ["-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-t", str(total),
                en(cfg["salida"])]
        subprocess.run(cmd, check=True)
    print(f"Listo: {cfg['salida']} ({total:.1f} s)")

main()
