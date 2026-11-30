# Defensa del proyecto — Parte 1: el juego y cómo se hizo

**Ánimas mexicanas** · Juego de terror en primera persona · Unity 6.3 LTS · PC (Windows)

Esta defensa tiene dos partes:

| Parte | Documento | Qué explica | Para quién |
|---|---|---|---|
| **1. El juego y cómo se hizo** | este archivo | De qué trata el juego, cómo se juega, enemigos, objetos, herramientas y el flujo de trabajo | Todo el equipo, para la presentación general |
| **2. Sistemas y código** | [`DEFENSA.md`](DEFENSA.md) | Cómo funciona por dentro cada sistema, con los scripts reales y las preguntas del profesor | Para la defensa individual del código |

Lee esta parte completa antes de la Parte 2: en unos 20 minutos tendrás el panorama de todo el proyecto. Todos los diagramas están en `docs/diagramas/` y se generan con `python3 Tools/Diagramas/diagramas_defensa.py`. La versión para imprimir de las dos partes está en `docs/pdf/` y se vuelve a generar con `python3 Tools/Diagramas/exportar_defensa_pdf.py`.

---

## Contenido

1. [Contexto general del juego](#1-contexto-general-del-juego)
2. [Cómo se juega](#2-cómo-se-juega)
3. [Las tres instancias](#3-las-tres-instancias)
4. [Enemigos](#4-enemigos)
5. [Objetos, armas y crafteo](#5-objetos-armas-y-crafteo)
6. [Herramientas utilizadas y qué son](#6-herramientas-utilizadas-y-qué-son)
7. [Flujo de trabajo](#7-flujo-de-trabajo)
8. [Cómo se hicieron el arte y el audio](#8-cómo-se-hicieron-el-arte-y-el-audio)
9. [Datos rápidos para la presentación](#9-datos-rápidos-para-la-presentación)

---

## 1. Contexto general del juego

### 1.1 La idea en una frase
Un sacerdote exorcista tiene que **escapar de tres lugares malditos de México**, y para abrir la salida de cada uno debe **romper el ancla de una criatura del folclore** con objetos de fe que fabrica él mismo.

### 1.2 Historia
El **Padre Anselmo Quiroz** es un exorcista retirado que carga con la culpa de un exorcismo que falló hace veinte años. Una secta ficticia, los **Hijos de la Estrella Negra**, está despertando a tres entidades del folclore mexicano, una en cada lugar. El Padre reconoce el símbolo de la secta desde el principio, y los cultistas lo reconocen a él. La historia se cuenta con **notas** que el jugador encuentra y con los **comentarios en voz alta** del Padre (24 frases con subtítulos).

### 1.3 Ficha técnica
| Dato | Valor |
|---|---|
| Género | Terror y supervivencia en primera persona |
| Jugadores | Uno |
| Plataforma | PC con Windows (se desarrolla en Linux) |
| Motor | Unity 6.3 LTS (`6000.3.27f1`) con URP |
| Duración | 3 instancias de unos 10 minutos cada una |
| Estilo visual | Low-poly con texturas pixeladas, inspirado en los juegos de PlayStation 1 |
| Entrega | Mediados de diciembre de 2026 |

### 1.4 Qué lo hace distinto
- Las criaturas **no se vencen a balazos**, sino con **objetos de fe** (agua bendita, línea de sal, cruz de plata, copal) y con el **rezo**.
- Cada criatura actúa **según su leyenda**: la Llorona recorre los canales llorando, el Charro Negro persigue a caballo, la Tzitzimime acecha desde el techo.
- El **inventario es limitado** (8 espacios), así que hay que decidir qué fabricar y qué llevar.
- La estructura viene de los juegos de campaña con **cuartos seguros** y **oleadas** de enemigos.

### 1.5 Pilares de diseño
1. **Escapar es la meta; exorcizar es el medio.** Cada instancia termina al salir, y para abrir la salida hay que romper el ancla.
2. **Folclore con mecánica propia.** Ninguna entidad es un monstruo genérico con otro nombre.
3. **Crafteo con decisiones.** No cabe todo en el inventario.

---

## 2. Cómo se juega

### 2.1 Flujo de pantallas
![Flujo de pantallas](diagramas/p1_flujo_pantallas.svg)

**Cómo leerlo.** Cada caja es una pantalla y cada flecha, la forma de pasar de una a otra.
- Desde el **menú principal**, *Jugar* muestra una breve **intro del Padre** y empieza la instancia 1.
- Las tres instancias se juegan **en orden**. Al terminar la tercera aparecen la **victoria** y los **créditos**, que regresan al menú.
- Durante el juego (el recuadro punteado), **Esc** abre la **pausa**:
  - *Continuar* regresa al juego;
  - *Reiniciar* vuelve al último cuarto seguro;
  - *Salir al menú* va al menú principal.
- Si la vida llega a **0**, aparece la **pantalla de derrota**. *Reintentar* devuelve al Padre al último cuarto seguro.

La rúbrica exige menú, pausa con esas tres opciones, derrota con *Reintentar* y victoria o créditos. El diagrama muestra que las cuatro están.

### 2.2 Ciclo de juego
![Ciclo de juego](diagramas/p1_ciclo_juego.svg)

**Cómo leerlo.** Es lo que el jugador repite en cada instancia; se lee de izquierda a derecha y luego de vuelta.
- **Pasos 1 a 3:** el Padre avanza, recoge materiales y sobrevive a los cultistas.
- **Pasos 4 y 5, en rojo:** son los momentos de alivio. En el cuarto seguro fabrica objetos en el altar y se cura.
- **Paso 6:** la segunda sección.
- **Paso 7, también en rojo:** el clímax, el ritual en el ancla.
- **Paso 8:** la huida. Al salir, el ciclo vuelve a empezar en la siguiente instancia, con el mismo inventario.

### 2.3 Controles
| Tecla | Acción | Tecla | Acción |
|---|---|---|---|
| WASD | Moverse | F | Interactuar (puertas, altar, armas, notas) |
| Mouse | Mirar | R (mantener 1.5 s) | Rezar: círculo que repele a los espíritus |
| Shift | Correr (gasta resistencia) | E | Linterna |
| Ctrl | Agacharse (sigilo) | 1–4 | Usar objeto rápido |
| Clic izquierdo | Atacar o disparar | Tab | Inventario |
| Clic derecho | Apuntar (escopeta) | Esc | Pausa |
| C | Recargar | Q o rueda | Cambiar de arma |

### 2.4 Reglas principales
| Sistema | Regla |
|---|---|
| **Vida** | 0 a 100 y no se regenera sola. Una venda cura 30; el altar restaura hasta 60. |
| **Resistencia** | Correr y golpear la gastan; se recupera sola. Al llegar a 0 no se puede correr ni golpear por un momento. |
| **Inventario** | 8 espacios y 4 accesos rápidos. Los materiales no ocupan espacio (hasta 99 de cada uno). |
| **Armas** | Se cargan 2 a la vez, de cualquier tipo. La munición va aparte, con un límite por arma. |
| **Rezo** | Mantener R 1.5 s crea un círculo de 4 m que repele espíritus por 10 s y da un escudo con +50 % de daño. Después hay que esperar 20 s. |
| **Sigilo** | Agachado, los cultistas lo ven a la mitad de distancia. Un ojo en el HUD avisa si está oculto, si lo buscan o si lo ven. |
| **Guardado** | Automático al entrar y al salir del cuarto seguro. Al morir se reaparece ahí con al menos 60 de vida. |

---

## 3. Las tres instancias

### 3.1 Estructura de cada instancia
![Estructura de una instancia](diagramas/p1_estructura_instancia.svg)

**Cómo leerlo.** Las tres instancias tienen la misma estructura:
- Una **sección 1** para reconocer el lugar, donde están las dos primeras ofrendas.
- Un **cuarto seguro** en medio, con altar y autoguardado.
- Una **sección 2**, la más difícil, con la tercera ofrenda.
- El **ritual en el ancla**: estar dentro del círculo llena una barra en 60 s mientras llegan oleadas de cultistas.
- La **huida** hasta la salida.

La flecha punteada es la regla de la muerte: si el Padre muere en cualquier punto después del cuarto seguro, reaparece ahí con 60 de vida o más. La huida no tiene punto de control propio, así que morir en ella también regresa al cuarto seguro.

### 3.2 Los lugares
| | Instancia 1 | Instancia 2 | Instancia 3 |
|---|---|---|---|
| **Lugar** | Xochimilco, de noche | Hacienda abandonada del Bajío, al atardecer | Ex-convento: claustro, criptas y catacumbas |
| **Entidad** | La Llorona | El Charro Negro | La Tzitzimime |
| **Ofrendas** | 3 muñecas ofrenda | 3 monedas del pacto | 3 fragmentos de obsidiana |
| **Enemigos menores** | Muñecas poseídas, chaneques | Chaneques | Arañas del techo |
| **Cuarto seguro** | Choza del cuidador | Casa principal | Coro del convento |
| **Lo especial** | Cruce y huida en trajinera (avanza sola por una ruta; el Padre solo se defiende) | No hay barra de ritual: pelea contra el Charro con barra de vida | Ritual con oleadas y una entidad invisible en el techo |
| **Cultistas por encuentro** | 2–3 | 3–4 | 4–5 |

La dificultad sube por diseño: cada instancia trae más cultistas por encuentro.

---

## 4. Enemigos

Hay tres tipos de enemigos: el **cultista** (el enemigo común), los **enemigos menores** (uno o dos por instancia) y las **entidades** (los jefes).

### 4.1 El Cultista
Miembro de la secta. Tiene 40 de vida, golpea con machete (10 de daño) y patrulla en grupos.

![IA del Cultista](diagramas/p1_ia_cultista.svg)

**Cómo leerlo.** Es una **máquina de estados**: el cultista siempre está en una sola caja y cambia de caja cuando pasa lo que dice la flecha.
- **Patrulla** recorriendo su ruta. Si **ve** al Padre (15 m, en un cono de 110°) o lo **oye correr** (10 m), pasa a **Persigue**.
- **Persigue:** si lo alcanza, **ataca**; si el Padre se aleja, vuelve a perseguir.
- Si lo **pierde de vista**, **busca** durante 10 s en el último lugar donde lo vio. Si lo vuelve a ver, persigue otra vez.
- Si no lo encontró, **regresa** a su ruta y vuelve a patrullar.
- Si su vida llega a 0, **muere** y suelta botín: sal, trapo, munición, y en las instancias 2 y 3 también tela y casquillos.

### 4.2 Enemigos menores
| Enemigo | Dónde | Cómo se comporta | Cómo se vence |
|---|---|---|---|
| **Muñeca poseída** | Xochimilco | **Solo se mueve cuando no la miras**, y entonces corre hacia el Padre riéndose. Si lo atrapa, lo asusta y le quita 15 de vida. | Mirarla la congela; cualquier arma la rompe. |
| **Chaneque** | Xochimilco y hacienda | Ronda a unos metros **riéndose**: la risa delata qué tan cerca está. De pronto corre, **roba un objeto** del inventario y huye. | Cualquier arma. Al morir suelta lo que robó. |
| **Araña del techo** | Ex-convento | Espera en la bóveda y **cae cuando el Padre pasa debajo**; lo agarra y lo sube hacia el techo. | Un golpe la hace soltarlo; también se escapa presionando F 8 veces. |

### 4.3 Las entidades (jefes)
![Fases de los jefes](diagramas/p1_jefes.svg)

**Cómo leerlo.** Cada fila es un jefe y se lee de izquierda a derecha, fase por fase. Ninguna entidad se vence con daño normal: cada una necesita el ritual, el rezo o los objetos de fe.
- **La Llorona:**
  - acecha por los canales y su llanto avisa que está cerca;
  - en el ritual se colocan las 3 ofrendas y se encienden 3 veladoras;
  - el rezo dentro del círculo la disuelve;
  - la huida es en trajinera.
- **El Charro Negro:**
  - persigue a caballo y no puede entrar a la capilla;
  - al poner las 3 monedas en el altar de la capilla empieza la pelea;
  - su barra de vida **solo baja con daño bendito**, y recibe **el triple** cuando embiste y cruza la línea de agua bendita;
  - al vencerlo, el Padre huye a pie hasta el portón.
- **La Tzitzimime:**
  - el ritual trae oleadas de cultistas;
  - ella se esconde **invisible en el techo** y solo el humo del **copal** la revela, durante 15 s;
  - en su forma final se le daña con luz y rezo.

---

## 5. Objetos, armas y crafteo

### 5.1 Tipos de objetos
| Categoría | Ejemplos | Cómo se obtienen |
|---|---|---|
| **Materiales** | sal, botellas, cera, mecha, plata, madera, mezcal, trapo, tela, casquillos, chancla, resina, brasas | En el mapa y como botín de los cultistas. Se recogen al pasar sobre ellos y no ocupan espacio. |
| **Objetos de fe** | agua bendita, línea de sal, veladora, cruz de plata, copal | Se fabrican en el altar. |
| **Consumibles** | vendas, molotov de mezcal | Se fabrican o se encuentran. |
| **Armas** | machete, chancla, cruz, escopeta, pistola, metralleta, ballesta, martillo chillón | En el mapa y en la armería de cada cuarto seguro. Se recogen con F. |
| **Munición** | balas normales y de sal | En el mapa y en el altar (las de sal). |
| **Objetos clave** | muñecas ofrenda, monedas del pacto, fragmentos de obsidiana | Tres por instancia; abren el ritual. |
| **Notas** | páginas del diario y de la secta | Cuentan la historia y desbloquean recetas. |

### 5.2 Crafteo en el altar
![Recetas del altar](diagramas/p1_crafteo.svg)

**Cómo leerlo.** A la izquierda están los materiales que pide cada receta; en medio, el **altar del cuarto seguro**, el único lugar donde se fabrica (se usa con F); a la derecha, el objeto que resulta.
- Una misma materia prima sirve para varias cosas: la **sal** aparece en tres recetas y la **botella** en dos.
- Por eso hay que decidir qué fabricar: si se gasta toda la sal en balas, no queda para el agua bendita.

### 5.3 Armas
| Arma | Tipo | Qué la distingue |
|---|---|---|
| **Machete** | Cuerpo a cuerpo | El arma inicial: 20 de daño y golpes rápidos. |
| **Chancla bendita** | Cuerpo a cuerpo | Silenciosa; hace el doble de daño a los espíritus. |
| **Cruz de plata** | Cuerpo a cuerpo | Ataque cargado; es la clave contra el Charro Negro. |
| **Martillo chillón** | Cuerpo a cuerpo | Un toque de humor: chilla al pegar y es bendito. |
| **Escopeta** | A distancia | 8 perdigones; de cerca mata a un cultista de un tiro. Usa balas de sal. |
| **Pistola** | A distancia | Precisa y con más balas. |
| **Metralleta** | A distancia | Dispara en ráfaga; gasta mucha munición. |
| **Ballesta** | A distancia | Silenciosa y lenta de recargar. |

A los espíritus solo les llega el 25 % del daño de un arma sin bendición. Bajo el escudo del rezo, cualquier arma cuenta como bendita.

---

## 6. Herramientas utilizadas y qué son

![Mapa de herramientas](diagramas/p1_herramientas.svg)

**Cómo leerlo.** Las herramientas están agrupadas por área de trabajo. Abajo se explica cada una para alguien que nunca la ha usado.

### 6.1 Diseño y gestión
| Herramienta | Qué es | Para qué se usó |
|---|---|---|
| **GitHub** | Una página web que guarda proyectos de software en la nube y permite organizar el trabajo. | Guardar el proyecto; organizar las tareas como *issues* agrupados en 9 sprints; revisar cada cambio con un *pull request* antes de unirlo. |
| **Git** | Un programa que guarda el historial de todos los cambios de un proyecto, como un "deshacer" infinito. | Cada cambio tiene autor, fecha y descripción, y cualquier versión anterior se puede recuperar. |
| **Git LFS** | Una extensión de Git para archivos pesados. | Los modelos, texturas y audios se guardan aparte para que el repositorio no se vuelva lento. |
| **Markdown** | Un formato de texto sencillo, con `#` para títulos y `**` para negritas, que GitHub muestra con formato. | El documento de diseño (`GDD.md`), la rúbrica, las licencias y esta defensa. |

### 6.2 Programación
| Herramienta | Qué es | Para qué se usó |
|---|---|---|
| **Unity 6.3 LTS** | Un **motor de videojuegos**: el programa donde se arman las escenas, se colocan los objetos y se ejecuta el juego. LTS significa versión con soporte largo, la más estable. | Todo el juego: escenas, física, luces, animaciones, interfaz y el ejecutable final. |
| **URP** | *Universal Render Pipeline*: el sistema de Unity que dibuja los gráficos, pensado para computadoras comunes. | Luces, niebla, post-procesado y el efecto de baja resolución tipo PS1 sin pedir una computadora potente. |
| **C#** | El lenguaje de programación de Unity. | Los 145 scripts del juego: movimiento, IA, inventario, menús… |
| **Claude Code** | Un asistente de inteligencia artificial de Anthropic que trabaja dentro del proyecto: lee el código, lo escribe, lo prueba y lo explica. | Programar cada issue siguiendo las reglas de `CLAUDE.md`, probar en Play Mode y mantener esta defensa al día. |
| **Unity CLI y paquete Pipeline** | Herramientas que permiten dar órdenes al Editor de Unity desde la terminal. | Que Claude Code pudiera crear objetos, editar prefabs y entrar a Play Mode sin editar archivos a mano. |

### 6.3 Modelos 3D y animación
| Herramienta | Qué es | Para qué se usó |
|---|---|---|
| **Gemini** | Una inteligencia artificial de Google que genera imágenes a partir de una descripción. | Crear las imágenes de referencia de cada personaje y objeto, como si fueran *concept art*. |
| **TRELLIS** | Un modelo de IA de Microsoft, de uso libre, que convierte **una imagen en un modelo 3D**. | Los modelos de los personajes y de varias armas. |
| **Meshy** | Un servicio web que también convierte imágenes en modelos 3D y les pone textura. | 18 objetos, props y armas con textura. |
| **Blender** | Un programa gratuito de modelado y animación 3D. Se puede controlar con scripts de Python. | Limpiar los modelos de la IA (reducir polígonos, escalar a metros, poner el origen en los pies), armar escenarios y props low-poly por código y crear el esqueleto del caballo y de la araña. |
| **Mixamo** | Un servicio gratuito de Adobe que le pone **esqueleto** a un personaje humano y le aplica **animaciones** ya hechas (caminar, correr, atacar). | Esqueleto y animaciones del Padre, el Cultista, la Llorona, la muñeca, el chaneque, la Tzitzimime y el Charro. |
| **ProBuilder** | Un paquete de Unity para construir geometría con bloques dentro del editor. | Armar paredes, pisos y la forma general de los niveles. |

### 6.4 Texturas e interfaz
| Herramienta | Qué es | Para qué se usó |
|---|---|---|
| **Python + Pillow** | Python es un lenguaje de programación; Pillow es una librería para dibujar y editar imágenes. | Generar las texturas pixeladas estilo PS1, los íconos del inventario y las imágenes de los sustos. |
| **Unity UI + TextMeshPro** | El sistema de interfaz de Unity y su módulo de texto nítido. | Menús, HUD, inventario, altar, subtítulos y créditos, con la paleta de la portada (rojo sangre, blanco hueso y negro). |
| **Post-procesado de URP** | Filtros que se aplican a la imagen final, como en una foto. | Niebla, viñeta oscura en los bordes y ajuste de color de cada lugar. |

### 6.5 Audio
| Herramienta | Qué es | Para qué se usó |
|---|---|---|
| **Python + NumPy** | NumPy es una librería de Python para cálculos con muchos números a la vez. Un sonido es una lista de números. | **Sintetizar** los 118 sonidos con fórmulas: disparos, pasos, ambientes y música. No se descargó ningún sonido. |
| **espeak-ng y MBROLA** | Programas libres que convierten texto en voz. | Las voces del Padre, el "¡Ay, mis hijos!" de la Llorona y las risas. |
| **ffmpeg** | Un programa libre para convertir audio y video entre formatos. | Pasar audios a WAV mono, el formato que usa el juego. |
| **ElevenLabs** (opcional) | Un servicio de IA que genera voces y efectos realistas. | Rehacer los sonidos que más se notan; la guía está en `docs/AUDIOS_ELEVENLABS.md`. |
| **AudioMixer de Unity** | Una mesa de mezcla dentro de Unity. | Separar música, efectos y voces para que cada uno tenga su volumen en Opciones. |

### 6.6 Pruebas y entrega
| Herramienta | Qué es | Para qué se usó |
|---|---|---|
| **Play Mode** | El botón *Play* de Unity: ejecuta el juego dentro del editor. | Probar cada issue antes de darlo por terminado. |
| **Escenas de prueba** | Niveles pequeños que no son parte del juego (`EnemyArena`, `CharroArena`, `TzitzimimeArena`, `Sandbox`). | Probar enemigos y armas sin recorrer un nivel completo. |
| **Build de Windows** | El ejecutable `.exe` que genera Unity. | La entrega final. |
| **BuildBenchmark** | Un script propio que recorre el juego y mide los cuadros por segundo. | Comprobar que el juego corre fluido. |

---

## 7. Flujo de trabajo

![Flujo de trabajo por issue](diagramas/p1_flujo_trabajo.svg)

**Cómo leerlo.** Cada tarea del proyecto siguió este camino, y luego volvió a empezar con la siguiente.
1. **Issue en GitHub:** cada tarea es una ficha con su descripción, su criterio de terminado y su sprint.
2. **Rama propia:** el trabajo se hace en una copia aparte del proyecto (por ejemplo, `sprint-8/ui-terror`), así `main` nunca se rompe.
3. **Programar con Claude Code:** primero se lee el diseño (GDD) y la arquitectura; después se escribe el código.
4. **Probar en Play Mode.** Si algo falla, se corrige y se vuelve a probar (la flecha punteada).
5. **Revisar contra la rúbrica:** movimiento con `Time.deltaTime`, límites en los valores, feedback en cada acción…
6. **Actualizar la documentación:** la sección del sistema en `DEFENSA.md` y, si hubo un asset externo, su licencia en `LICENCIAS.md`.
7. **Pull request en GitHub:** el cambio se describe y se propone para unirlo.
8. **Revisión de Jesús.**
9. **Merge a `main`:** el cambio entra al proyecto principal. Nadie sube cambios directo a `main`.

**Por qué así.** Los cambios pequeños se revisan fácil y, si uno rompe algo, se deshace sin afectar lo demás. Además, el historial de GitHub muestra el trabajo de cada sprint. En total fueron 115 issues y 96 pull requests fusionados (contados el 29 de noviembre de 2026).

### 7.1 Planeación por sprints
El backlog se dividió en **9 sprints** (hitos de GitHub). Al principio iban los sistemas base (jugador, vida, inventario, cultista) y después las instancias y las entidades. Los últimos sprints fueron para el arte final, el audio, la interfaz y las pruebas. Las decisiones de diseño que el GDD dejaba abiertas se registraron en `docs/PENDIENTES_DISENO.md` antes de programarlas.

---

## 8. Cómo se hicieron el arte y el audio

### 8.1 Modelos 3D
![Pipeline de modelos](diagramas/p1_pipeline_modelos.svg)

**Cómo leerlo.** Es la cadena de herramientas por la que pasa cada modelo, de izquierda a derecha.
1. **Gemini** genera una imagen del personaje según su ficha (`docs/personajes/`).
2. **TRELLIS o Meshy** convierten esa imagen en un modelo 3D (archivo `.glb`).
3. **Blender**, con el script `Tools/Blender/preparar_mixamo.py`, deja el modelo listo para el juego:
   - le baja los polígonos (unos 2 000 triángulos, para que corra en cualquier PC);
   - lo escala a su altura real (1 unidad = 1 metro);
   - pone el origen en los pies.
4. **Personajes humanos:** van a **Mixamo**, que les pone esqueleto y animaciones.
5. **Lo que no tiene forma humana** (el caballo, la araña, las armas y los objetos) se salta Mixamo: el esqueleto o el ajuste se hace en Blender con scripts propios.
6. **Unity** lo importa como *Humanoid*: las animaciones se comparten entre personajes. Después se le aplica el material estilo PS1 y se guarda como prefab.

La caja de abajo son los **escenarios y props low-poly** (casas, cercas, tumbas, antorchas), que se construyeron directamente con código en Blender.

### 8.2 Audio
![Pipeline de audio](diagramas/p1_pipeline_audio.svg)

**Cómo leerlo.**
- Los sonidos nacen de tres fuentes:
  - **síntesis con Python** (efectos y música);
  - **texto a voz** con espeak-ng y MBROLA (voces);
  - opcionalmente **ElevenLabs**, que entra con el script `importar_elevenlabs.py`.
- Todo termina como archivos **WAV** en `Assets/_Project/Audio`.
- **`nivelar.py`** ajusta el volumen para que todos los sonidos del mismo tipo suenen igual de fuerte.
- **Unity** los reproduce por el **AudioMixer**, separados en música, efectos y voces.

### 8.3 Licencias
Todo asset externo está registrado en `docs/LICENCIAS.md` con su fuente y licencia.
- Los modelos de TRELLIS, Meshy y Mixamo y las imágenes de Gemini son de uso permitido para este proyecto.
- Los sonidos son propios, porque los sintetizamos nosotros.
- La pantalla de créditos menciona estas herramientas.

---

## 9. Datos rápidos para la presentación

| Pregunta | Respuesta corta |
|---|---|
| ¿De qué trata? | Un exorcista escapa de tres lugares malditos de México rompiendo el ancla de la Llorona, el Charro Negro y la Tzitzimime. |
| ¿Cuánto dura? | Unos 30 minutos: tres instancias de unos 10 minutos. |
| ¿Cómo se gana? | Escapando de la instancia 3 después de vencer a la Tzitzimime. |
| ¿Cómo se pierde? | Si la vida llega a 0. Con *Reintentar* se vuelve al último cuarto seguro. |
| ¿Qué lo hace diferente? | Las criaturas se vencen con fe y crafteo, no con balas, y cada una actúa según su leyenda. |
| ¿Con qué se hizo? | Unity 6.3 con C#; modelos con Gemini, TRELLIS, Meshy, Blender y Mixamo; sonidos sintetizados con Python. |
| ¿Quién hizo qué? | Jesús hizo todo el desarrollo apoyado en Claude Code. El equipo revisó el diseño y defiende el proyecto con estos documentos. |
| ¿Cómo se organizó? | Con issues de GitHub en 9 sprints: una tarea, una rama y un pull request, siempre probado en Play Mode. |
| ¿Por qué estilo PS1? | Los modelos low-poly y las texturas pixeladas dan una estética de terror retro, corren en cualquier PC y unifican modelos de distintas fuentes. |

Para el detalle técnico de cada sistema, sigue con la **[Parte 2: sistemas y código](DEFENSA.md)**.
