"""Draws every diagram of the defense documents (docs/DEFENSA_PARTE1_GENERAL.md and docs/DEFENSA.md)
into docs/diagramas/*.svg. Run from the repo root:
    python3 Tools/Diagramas/diagramas_defensa.py
The boxes are placed by hand (center x, center y) so the drawings are tidy and always the same.
"""

import os

from svg_diagrama import Diagram

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "diagramas")
os.makedirs(OUT, exist_ok=True)


def out(name):
    return os.path.join(OUT, name + ".svg")


# ================================ PART 1: the game ================================================

def flujo_pantallas():
    d = Diagram(1180, 380)
    d.box("menu", 90, 78, "Menú principal", "dark")
    d.box("intro", 262, 78, "Intro del Padre")
    d.group("juego", 370, 22, 960, 130, "Juego")
    d.box("i1", 470, 85, "Instancia 1\nXochimilco", "accent")
    d.box("i2", 665, 85, "Instancia 2\nHacienda", "accent")
    d.box("i3", 860, 85, "Instancia 3\nEx-convento", "accent")
    d.box("vic", 1085, 85, "Victoria")
    d.box("cred", 1085, 245, "Créditos")
    d.box("pausa", 500, 245, "Pausa (Esc)\nContinuar · Reiniciar · Salir")
    d.box("derrota", 820, 245, "Derrota (vida en 0)\nReintentar · Salir al menú")
    d.arrow("menu", "intro", "Jugar", label_at=(176, 60))
    d.arrow("intro", "i1")
    d.arrow("i1", "i2")
    d.arrow("i2", "i3")
    d.arrow("i3", "vic")
    d.arrow("vic", "cred")
    d.arrow("juego", "pausa", "Esc", sa="s", sb="n", oa=460 - 665, ob=-40)
    d.arrow("pausa", "juego", "Continuar", sa="n", sb="s", oa=40, ob=540 - 665)
    d.arrow("juego", "derrota", "vida 0", sa="s", sb="n", oa=780 - 665, ob=-40)
    d.arrow("derrota", "juego", "Reintentar", sa="n", sb="s", oa=40, ob=860 - 665)
    d.arrow("pausa", "menu", "Salir al menú", sa="w", sb="s")
    d.arrow("cred", "menu", "Volver al menú", sa="s", sb="w", via=[(1085, 345), (10, 345), (10, 78)])
    d.save(out("p1_flujo_pantallas"))


def ciclo_juego():
    d = Diagram(1100, 320)
    top = [("1. Avanzar", "normal"), ("2. Recoger\nmateriales", "normal"),
           ("3. Sobrevivir a\nlos cultistas", "normal"), ("4. Llegar al\ncuarto seguro", "accent")]
    bottom = [("5. Craftear y curarse\nen el altar", "accent"), ("6. Segunda\nsección", "normal"),
              ("7. Ritual en\nel ancla", "accent"), ("8. Huida a\nla salida", "normal")]
    xs = [140, 400, 660, 940]
    for i, (t, k) in enumerate(top):
        d.box(f"t{i}", xs[i], 75, t, k, w=210, h=66)
    for i, (t, k) in enumerate(bottom):
        d.box(f"b{i}", xs[3 - i], 235, t, k, w=210, h=66)
    for i in range(3):
        d.arrow(f"t{i}", f"t{i + 1}")
        d.arrow(f"b{i}", f"b{i + 1}")
    d.arrow("t3", "b0")
    d.arrow("b3", "t0", "siguiente\ninstancia")
    d.save(out("p1_ciclo_juego"))


def estructura_instancia():
    d = Diagram(1100, 330)
    d.box("ent", 110, 75, "Entrada", "dark")
    d.box("s1", 350, 75, "Sección 1\nreconocimiento · ofrendas 1 y 2")
    d.box("cs", 640, 75, "Cuarto seguro\naltar · autoguardado", "accent")
    d.box("s2", 925, 75, "Sección 2\nclímax · ofrenda 3")
    d.box("rit", 925, 255, "Ritual en el ancla\nbarra de 60 s · oleadas", "accent")
    d.box("hui", 640, 255, "Huida\nsin checkpoint")
    d.box("sal", 350, 255, "Salida\nsiguiente instancia", "dark")
    d.arrow("ent", "s1")
    d.arrow("s1", "cs")
    d.arrow("cs", "s2")
    d.arrow("s2", "rit")
    d.arrow("rit", "hui")
    d.arrow("hui", "sal")
    d.arrow("hui", "cs", "si muere: reaparece aquí\ncon 60 de vida o más", dashed=True)
    d.save(out("p1_estructura_instancia"))


def ia_cultista():
    d = Diagram(1000, 360)
    d.box("pat", 120, 80, "Patrulla\nsigue su ruta", "state")
    d.box("per", 470, 80, "Persigue\ncorre hacia el Padre", "state")
    d.box("ata", 820, 80, "Ataca\nmachete, 10 de daño", "state")
    d.box("bus", 470, 270, "Busca\nhasta 10 s", "state")
    d.box("reg", 120, 270, "Regresa\na su ruta", "state")
    d.box("mue", 820, 270, "Muere\nsuelta botín", "accent")
    d.arrow("pat", "per", "lo ve o lo oye", label_at=(286, 62))
    d.arrow("per", "ata", "lo alcanza", oa=-14, ob=-14, label_at=(645, 50))
    d.arrow("ata", "per", "se aleja", oa=14, ob=14, label_at=(645, 110))
    d.arrow("per", "bus", "lo pierde\nde vista", sa="s", sb="n", oa=-35, ob=-35, label_at=(375, 175))
    d.arrow("bus", "per", "lo vuelve\na ver", sa="n", sb="s", oa=35, ob=35, label_at=(565, 175))
    d.arrow("bus", "reg", "no lo encontró")
    d.arrow("reg", "pat")
    d.arrow("ata", "mue", "vida en 0")
    d.save(out("p1_ia_cultista"))


def jefes():
    d = Diagram(1230, 410)
    rows = [
        ("La Llorona\nXochimilco", ["Acecho\nrecorre los canales;\nsu llanto la delata",
                                    "Ritual\n3 ofrendas y\n3 veladoras",
                                    "Cierre\nrezo en el círculo\nhasta que se disuelve",
                                    "Huida\nen trajinera"]),
        ("El Charro Negro\nHacienda", ["Persecución\na caballo; no entra\na la capilla",
                                       "Ofrenda\n3 monedas en el\naltar de la capilla",
                                       "Pelea\nsolo daño bendito;\n×3 tras el agua bendita",
                                       "Huida\na pie hasta\nel portón"]),
        ("La Tzitzimime\nEx-convento", ["Ritual\ncon oleadas\nde cultistas",
                                        "En el techo\ninvisible; el copal\nla revela 15 s",
                                        "Forma final\nse le daña con\nluz y rezo",
                                        "Huida\na la salida"]),
    ]
    for r, (name, phases) in enumerate(rows):
        y = 70 + r * 135
        d.box(f"n{r}", 95, y, name, "accent", w=170, h=100)
        prev = f"n{r}"
        for c, text in enumerate(phases):
            key = f"p{r}{c}"
            d.box(key, 315 + c * 260, y, text, w=225, h=100)
            d.arrow(prev, key)
            prev = key
    d.save(out("p1_jefes"))


def crafteo():
    recipes = [("Botella + Sal", "Agua bendita"), ("Casquillos + Sal", "Balas de sal"),
               ("Sal", "Línea de sal"), ("Cera + Mecha", "Veladora"),
               ("Botella + Mezcal + Trapo", "Molotov de mezcal"), ("Plata + Madera", "Cruz de plata"),
               ("Chancla + Agua bendita", "Chancla bendita"), ("Resina + Brasas", "Copal"),
               ("Tela", "Vendaje (cura 30)")]
    top, step = 85, 48
    d = Diagram(1000, top + step * len(recipes) + 10)
    d.text(180, 35, "MATERIALES (se recogen)", 13, "#5A5A5A", weight="600")
    d.text(500, 35, "F EN EL ALTAR", 13, "#5A5A5A", weight="600")
    d.text(820, 35, "OBJETO FABRICADO", 13, "#5A5A5A", weight="600")
    span = step * (len(recipes) - 1) + 40
    altar_y = top + step * (len(recipes) - 1) / 2
    d.box("altar", 500, altar_y, "Altar\ndel cuarto\nseguro", "dark", w=150, h=span)
    for i, (mats, item) in enumerate(recipes):
        y = top + i * step
        d.box(f"m{i}", 180, y, mats, "data", w=270, h=36)
        d.box(f"o{i}", 820, y, item, "accent", w=230, h=36)
        d.arrow(f"m{i}", "altar", sa="e", sb="w", ob=y - altar_y)
        d.arrow("altar", f"o{i}", sa="e", sb="w", oa=y - altar_y)
    d.save(out("p1_crafteo"))


def flujo_trabajo():
    d = Diagram(1180, 330)
    row1 = ["1. Issue\nen GitHub", "2. Rama propia\nsprint-N/tema", "3. Programar\ncon Claude Code",
            "4. Probar en\nPlay Mode", "5. Revisar contra\nla rúbrica"]
    row2 = ["6. Actualizar\nDEFENSA y licencias", "7. Pull request\nen GitHub", "8. Revisión\nde Jesús",
            "9. Merge a main"]
    xs = [120, 350, 580, 810, 1040]
    for i, t in enumerate(row1):
        d.box(f"a{i}", xs[i], 90, t, w=200, h=66)
    for i, t in enumerate(row2):
        d.box(f"b{i}", xs[4 - i], 255, t, "accent" if i == 3 else "normal", w=200, h=66)
    for i in range(4):
        d.arrow(f"a{i}", f"a{i + 1}")
    for i in range(3):
        d.arrow(f"b{i}", f"b{i + 1}")
    d.arrow("a4", "b0")
    d.arrow("a3", "a2", "si falla, se corrige", sa="n", sb="n", via=[(810, 22), (580, 22)], dashed=True)
    d.arrow("b3", "a0", "siguiente issue", sa="w", sb="s")
    d.save(out("p1_flujo_trabajo"))


def pipeline_modelos():
    d = Diagram(1220, 380)
    d.box("gem", 120, 90, "Gemini\nimagen de referencia")
    d.box("tre", 362, 90, "TRELLIS o Meshy\nimagen → modelo 3D\n(archivo .glb)")
    d.box("ble", 605, 90, "Blender + Python\nreduce polígonos,\nescala y origen", "accent")
    d.box("mix", 845, 90, "Mixamo\nesqueleto y\nanimaciones")
    d.box("uni", 1090, 90, "Unity\nHumanoid, materiales\nPS1 y prefab", "dark")
    d.box("low", 605, 315, "Scripts de Blender\nescenarios y props\nlow-poly hechos con código", "data")
    d.arrow("gem", "tre")
    d.arrow("tre", "ble")
    d.arrow("ble", "mix", "personajes\nhumanos", label_at=(737, 28))
    d.arrow("mix", "uni")
    d.arrow("ble", "uni", "sin esqueleto humano: caballo, araña, armas y objetos",
            sa="s", sb="s", ob=-40, via=[(605, 205), (1050, 205)], label_at=(830, 205))
    d.arrow("low", "uni", sa="e", sb="s", ob=40)
    d.save(out("p1_pipeline_modelos"))


def pipeline_audio():
    d = Diagram(1200, 360)
    d.box("np", 150, 70, "Python + NumPy\nsíntesis de efectos\ny música")
    d.box("es", 150, 185, "espeak-ng + MBROLA\nvoces del Padre,\nLlorona y cultistas")
    d.box("el", 150, 300, "ElevenLabs (opcional)\nefectos y voces con IA", "note")
    d.box("imp", 420, 300, "importar_elevenlabs.py\nconvierte con ffmpeg", "note")
    d.box("wav", 640, 185, "Archivos WAV\nAssets/_Project/Audio", "data")
    d.box("niv", 870, 185, "nivelar.py\nmismo volumen\npor tipo")
    d.box("uni", 1090, 185, "Unity\nAudioMixer: música,\nefectos y voces", "dark")
    d.arrow("np", "wav", sa="e", sb="n")
    d.arrow("es", "wav")
    d.arrow("el", "imp")
    d.arrow("imp", "wav", sa="e", sb="s")
    d.arrow("wav", "niv")
    d.arrow("niv", "uni")
    d.save(out("p1_pipeline_audio"))


def herramientas():
    areas = [
        ("Diseño y gestión", ["GitHub\nissues, sprints y pull requests", "Git + Git LFS\nhistorial y archivos pesados",
                              "Markdown\nGDD, rúbrica y esta defensa"]),
        ("Programación", ["Unity 6.3 LTS + URP\nmotor y gráficos", "C#\nlenguaje de los scripts",
                          "Claude Code\nIA que programa y explica", "Unity CLI\ncontrola el Editor"]),
        ("Modelos 3D y animación", ["Gemini\nimágenes de referencia", "TRELLIS y Meshy\nimagen → modelo 3D",
                                    "Blender + Python\nlimpieza y modelos por código", "Mixamo\nesqueleto y animaciones",
                                    "ProBuilder\nniveles dentro de Unity"]),
        ("Texturas e interfaz", ["Python + Pillow\ntexturas PS1 e íconos", "Unity UI + TextMeshPro\nmenús y HUD",
                                 "Post-procesado URP\nniebla, viñeta y color"]),
        ("Audio", ["Python + NumPy\nsíntesis de sonidos", "espeak-ng + MBROLA\nvoces sintetizadas",
                   "ffmpeg\nconversión de audio", "ElevenLabs (opcional)\nsonidos con IA",
                   "AudioMixer de Unity\nvolúmenes por categoría"]),
        ("Pruebas y entrega", ["Play Mode\nprobar cada cambio", "Escenas de prueba\nEnemyArena y otras",
                               "Build de Windows\nel ejecutable final", "BuildBenchmark\nmide los FPS"]),
    ]
    gw, bh, gap = 370, 54, 62
    d = Diagram(1180, 40 + 2 * (50 + 5 * gap) + 20)
    for i, (title, tools) in enumerate(areas):
        col, row = i % 3, i // 3
        x0 = 15 + col * (gw + 18)
        y0 = 15 + row * (60 + 5 * gap)
        d.group(f"g{i}", x0, y0, x0 + gw, y0 + 40 + len(tools) * gap, title)
        for j, t in enumerate(tools):
            d.box(f"t{i}{j}", x0 + gw / 2, y0 + 40 + j * gap + bh / 2, t, "normal", w=gw - 40, h=bh)
    d.save(out("p1_herramientas"))


# ================================ PART 2: systems and code ========================================

def arquitectura():
    d = Diagram(1180, 470)
    layers = [
        ("Interfaz (UI)", 20, ["HUDController", "InventoryUI", "AltarUI", "PauseMenu", "DeathScreen", "VictoryScreen"]),
        ("Juego", 170, ["Player", "Enemies", "Entities", "Items", "Levels", "Narrative", "Audio"]),
        ("Base", 320, ["Health", "SceneFlow", "GameSettings", "SaveSystem", "ScriptableObjects"]),
    ]
    for i, (title, y0, names) in enumerate(layers):
        d.group(f"L{i}", 20, y0, 1160, y0 + 110, title)
        n = len(names)
        w = (1100 - (n - 1) * 14) / n
        for j, name in enumerate(names):
            kind = "data" if name == "ScriptableObjects" else ("accent" if i == 1 else "normal")
            d.box(f"L{i}{j}", 50 + w / 2 + j * (w + 14), y0 + 66, name, kind, w=w, h=44)
    d.arrow("L0", "L1", "escucha sus eventos", sa="s", sb="n")
    d.arrow("L1", "L2", "usa", sa="s", sb="n")
    d.save(out("p2_arquitectura"))


def jugador():
    d = Diagram(1180, 520)
    d.box("p", 590, 260, "Player\n(GameObject del Padre)", "dark", w=260, h=64)
    groups = [
        ("Movimiento", ["PlayerController", "PlayerLook", "PlayerStamina"]),
        ("Combate", ["PlayerCombat", "PlayerShotgun", "WeaponSwitcher"]),
        ("Objetos", ["Inventory", "ItemUser", "Interactor"]),
        ("Vida", ["Health", "PlayerDeathHandler", "PlayerRespawn"]),
        ("Fe", ["PlayerPrayer", "PrayerCircle", "Flashlight"]),
        ("Vista", ["FirstPersonArms", "ViewModelMotion", "PlayerAudio"]),
    ]
    for i, (title, comps) in enumerate(groups):
        col, top = i % 3, i < 3
        x0 = 30 + col * 385
        y0 = 15 if top else 345
        d.group(f"g{i}", x0, y0, x0 + 350, y0 + 160, title)
        for j, c in enumerate(comps):
            d.box(f"c{i}{j}", x0 + 175, y0 + 52 + j * 38, c, "normal", w=300, h=32)
        if top:
            d.arrow("p", f"g{i}", sa="n", sb="s", mid=225, oa=(col - 1) * 60)
        else:
            d.arrow("p", f"g{i}", sa="s", sb="n", mid=315, oa=(col - 1) * 60)
    d.save(out("p2_jugador"))


def eventos_vida():
    d = Diagram(1100, 430)
    d.box("h", 130, 210, "Health\n(vida del Padre)", "dark", w=200, h=64)
    d.box("ch", 430, 75, "Changed", "event", w=150)
    d.box("da", 430, 210, "Damaged", "event", w=150)
    d.box("di", 430, 345, "Died", "event", w=150)
    subs = {
        "ch": [("HUDController: barra de vida", 75)],
        "da": [("DamageFlashUI: bordes rojos", 165), ("PlayerAudio: quejido", 210),
               ("RitualController: barra −10 %", 255)],
        "di": [("PlayerDeathHandler: bloquea controles", 300), ("DeathScreen: pantalla de derrota", 345),
               ("VictoryScreen: cuenta las muertes", 390)],
    }
    for ev, rows in subs.items():
        for k, (t, y) in enumerate(rows):
            key = f"{ev}{k}"
            d.box(key, 830, y, t, w=400, h=36)
            d.arrow(ev, key, sa="e", sb="w", mid=600)
    for ev in ("ch", "da", "di"):
        d.arrow("h", ev, sa="e", sb="w", mid=280)
    d.save(out("p2_eventos_vida"))


def guardado():
    d = Diagram(1180, 360)
    d.box("a1", 120, 70, "El Padre entra\nal cuarto seguro", "accent", w=190)
    d.box("a2", 360, 70, "SafeRoom\ncierra la puerta", w=190)
    d.box("a3", 600, 70, "PlayerPersistence\n.Capture()", w=200)
    d.box("a4", 845, 70, "SaveSystem\n.Save()", w=190)
    d.box("f", 1060, 180, "partida.json\n(persistentDataPath)", "data", w=200)
    d.box("b4", 845, 290, "SaveSystem\n.Load()", w=190)
    d.box("b3", 600, 290, "PlayerRespawn\n.Respawn()", w=200)
    d.box("b2", 360, 290, "DeathScreen\nbotón Reintentar", w=190)
    d.box("b1", 120, 290, "Vida en 0", "accent", w=190)
    d.box("b0", 600, 180, "PlayerPersistence.Restore()\nvida mínima 60, inventario, armas", "note", w=330)
    for x, y in (("a1", "a2"), ("a2", "a3"), ("a3", "a4"), ("b1", "b2"), ("b2", "b3")):
        d.arrow(x, y)
    d.arrow("a4", "f", sa="e", sb="n", label="escribe")
    d.arrow("f", "b4", sa="s", sb="e", label="lee")
    d.arrow("b4", "b3")
    d.arrow("b3", "b0", sa="n", sb="s")
    d.save(out("p2_guardado"))


def ritual():
    d = Diagram(1200, 330)
    d.box("o", 120, 75, "3 ofrendas\nrecogidas", "data", w=180)
    d.box("an", 340, 75, "Anchor\nlas coloca con F", w=190)
    d.box("rc", 640, 75, "RitualController\ncírculo dorado", "accent", w=220)
    d.box("ws", 640, 260, "WaveSpawner\noleadas de cultistas", w=220)
    d.box("bar", 905, 75, "Barra del ritual\n60 s dentro del círculo", w=230)
    d.box("es", 905, 260, "EscapeRun\nhuida", w=200)
    d.box("ex", 1105, 260, "LevelExit\nsiguiente instancia", "dark", w=170)
    d.arrow("o", "an")
    d.arrow("an", "rc", "OfferingsComplete", label_at=(482, 26))
    d.arrow("rc", "ws", "empieza")
    d.arrow("rc", "bar")
    d.arrow("bar", "es", "Completed")
    d.arrow("es", "ex")
    d.box("n", 1080, 165, "salir del círculo\nla pausa; un golpe\nde 15+ la baja 10 %", "note", w=200)
    d.save(out("p2_ritual"))


if __name__ == "__main__":
    for fn in (flujo_pantallas, ciclo_juego, estructura_instancia, ia_cultista, jefes, crafteo, flujo_trabajo,
               pipeline_modelos, pipeline_audio, herramientas, arquitectura, jugador, eventos_vida, guardado,
               ritual):
        fn()
        print("  ", fn.__name__)
