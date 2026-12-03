# Defensa del proyecto — Parte 2: sistemas y código

**Ánimas mexicanas** · cómo funciona el juego por dentro

Esta es la segunda parte de la defensa. La **[Parte 1](DEFENSA_PARTE1_GENERAL.md)** explica el juego, los enemigos, los objetos, las herramientas y el flujo de trabajo; léela primero. Esta parte explica **cómo está construido cada sistema**, con los scripts reales, por qué se hizo así y qué preguntas puede hacer el profesor. Está escrita para alguien que no programa. La rúbrica da 5 puntos a que **cada integrante** demuestre conocer el código y las decisiones técnicas.

Cómo usarla:
- Lee las secciones 1 a 4, unos 15 minutos. Después, el sistema que te toque explicar en la sección 5.
- Para practicar, usa el prompt #9 de `docs/PROMPTS.md`: Claude te hace preguntas como el profesor.
- Este documento crece con el juego: **cada sistema nuevo agrega su sección en el mismo pull request** (regla de `CLAUDE.md`).

---

## 1. Mapa del código

### 1.1 Las tres capas
Los 145 scripts del juego están en `Assets/_Project/Scripts`, en una carpeta por área. Se organizan en tres capas:

![Arquitectura en capas](diagramas/p2_arquitectura.svg)

**Cómo leerlo.** Cada recuadro es una capa y cada caja es una carpeta de scripts (o un script, en la capa de interfaz).
- **Interfaz (UI):** lo que se ve en pantalla, como el HUD, el inventario, el altar y los menús. No decide nada del juego; solo **escucha los eventos** de la capa de abajo y se actualiza.
- **Juego:** las reglas.
  - `Player`: el Padre.
  - `Enemies`: cultistas, muñecas, chaneques y arañas.
  - `Entities`: los tres jefes.
  - `Items`: inventario y crafteo.
  - `Levels`: puertas, cuartos seguros, ritual y oleadas.
  - `Narrative`: voces y subtítulos.
  - `Audio`.
- **Base:** piezas que usan todos. `Health` es la vida de cualquier personaje, `SceneFlow` cambia de escena, `GameSettings` guarda las opciones y `SaveSystem` guarda la partida. Los **ScriptableObjects** son archivos de datos (vida, daño, recetas) que se ajustan sin tocar el código.

**Por qué así.** Las flechas van solo hacia abajo: la vida no sabe que existe una barra en el HUD. Así se puede cambiar la interfaz sin romper las reglas, y cada parte se explica por separado.

### 1.2 El Padre: un objeto, muchos componentes
![Componentes del jugador](diagramas/p2_jugador.svg)

**Cómo leerlo.** En Unity, el Padre es **un solo GameObject** con muchos **componentes**. Cada componente es un script con un solo trabajo:
- **Movimiento:** caminar y correr (`PlayerController`), mirar (`PlayerLook`) y la resistencia (`PlayerStamina`).
- **Combate:** cuerpo a cuerpo (`PlayerCombat`), armas de fuego (`PlayerShotgun`) y cambiar de arma (`WeaponSwitcher`).
- **Objetos:** el inventario (`Inventory`), usar objetos (`ItemUser`) y la tecla F (`Interactor`).
- **Vida:** la vida (`Health`), qué pasa al morir (`PlayerDeathHandler`) y reaparecer (`PlayerRespawn`).
- **Fe:** el rezo (`PlayerPrayer`) con su círculo (`PrayerCircle`) y la linterna (`Flashlight`).
- **Vista:** los brazos en primera persona (`FirstPersonArms`), el balanceo del arma (`ViewModelMotion`) y los sonidos del Padre (`PlayerAudio`).

**Por qué así.** Un script gigante con todo sería imposible de explicar y de probar. Con piezas pequeñas, cada una se entiende en minutos; además, `Health` es el mismo componente para el Padre, los cultistas y los jefes.

## 2. Flujos importantes

### 2.1 Eventos: cómo se avisan los sistemas
![Eventos de la vida](diagramas/p2_eventos_vida.svg)

**Cómo leerlo.** `Health` tiene tres **eventos**, que son avisos a los que otros scripts se suscriben:
- **`Changed`** avisa que la vida cambió: el HUD mueve la barra.
- **`Damaged`** avisa que el Padre recibió daño:
  - los bordes de la pantalla se ponen rojos;
  - suena un quejido;
  - si el Padre está en el ritual y el golpe es de 15 o más, la barra baja 10 %.
- **`Died`** avisa que la vida llegó a 0:
  - se bloquean los controles;
  - aparece la pantalla de derrota;
  - la pantalla de victoria suma una muerte a sus estadísticas.

**Por qué así.** `Health` no conoce a ninguno de ellos: solo grita "me dañaron" y quien quiera escucha. Para agregar algo nuevo, como un sonido de latido, basta suscribirse, sin tocar `Health`. El mismo patrón usan el inventario (`Inventory.Changed`), el ritual (`RitualController.Completed`) y las armas (`WeaponBag.Changed`).

### 2.2 Guardar y reaparecer
![Guardado y reaparición](diagramas/p2_guardado.svg)

**Cómo leerlo.** La fila de arriba es el **guardado** y la de abajo, la **reaparición**.
- **Guardado:**
  1. Al entrar al cuarto seguro, `SafeRoom` cierra la puerta.
  2. Le pide a `PlayerPersistence.Capture()` una "foto" del Padre: vida, inventario, materiales, armas, recetas, notas y ofrendas.
  3. `SaveSystem.Save()` escribe esa foto en el archivo `partida.json`, en la carpeta de datos del usuario (`Application.persistentDataPath`).
- **Reaparición:**
  1. Cuando la vida llega a 0 y el jugador presiona *Reintentar*, `PlayerRespawn.Respawn()` lee ese archivo con `SaveSystem.Load()`.
  2. Mueve al Padre al cuarto seguro.
  3. `PlayerPersistence.Restore()` le devuelve lo que tenía, con al menos 60 de vida.

**Por qué así.** JSON es texto legible: se puede abrir el archivo y ver qué se guardó. Se escribe primero en un archivo temporal y luego se reemplaza el original, para que un corte de luz a medio guardar no deje la partida rota.

### 2.3 El ritual
![Ritual](diagramas/p2_ritual.svg)

**Cómo leerlo.**
1. Con las 3 ofrendas en el inventario, el Padre las coloca en el **ancla** (`Anchor`) con F.
2. Al completarlas, el ancla lanza el evento `OfferingsComplete`.
3. `RitualController` lo escucha y dibuja el **círculo dorado**. Al mismo tiempo, `WaveSpawner` empieza a mandar **oleadas** de cultistas.
4. Mientras el Padre está dentro del círculo, la **barra** se llena en 60 s. Salir la pausa, y un golpe de 15 o más la baja 10 % (la nota de la derecha).
5. Al llenarse, `RitualController` lanza `Completed`: la entidad se debilita y empieza la **huida** (`EscapeRun`).
6. Al llegar a la salida (`LevelExit`), se carga la siguiente instancia.

## 3. Conceptos de Unity que hay que conocer
| Término | Qué es, en simple |
|---|---|
| **Escena** | Un nivel o pantalla (menú, Xochimilco…). Contiene todos los objetos de ese momento. |
| **GameObject** | Cualquier cosa en la escena: el jugador, una puerta, una luz. Por sí solo no hace nada. |
| **Componente** | Una pieza que se le pone a un GameObject para darle comportamiento: un collider (choca), una luz, un script. |
| **Script (C#)** | Un componente escrito en código. Ejemplo: el que mueve al jugador cuando presionas WASD. |
| **Prefab** | Un GameObject guardado como plantilla para reutilizarlo: el Cultista se hace una vez y se coloca muchas veces. |
| **ScriptableObject** | Un archivo de datos (no de código): por ejemplo, cuánto cura una venda o qué pide una receta. Sirve para ajustar el balance sin tocar el código. |
| **`Update` y `Time.deltaTime`** | `Update` se ejecuta una vez por cuadro (frame). Multiplicar el movimiento por `Time.deltaTime` (el tiempo que tardó el último cuadro) hace que el jugador se mueva igual de rápido en una computadora lenta que en una rápida. La rúbrica lo revisa. |
| **CharacterController** | Componente de Unity para mover a un personaje que choca con paredes y sube escalones sin usar física realista. |
| **NavMesh** | Un mapa de por dónde se puede caminar. Los enemigos lo usan para encontrar el camino hacia el jugador. |
| **Evento** | Un aviso entre sistemas: cuando la vida cambia, el sistema de salud "avisa" y el HUD se actualiza solo, sin preguntar a cada cuadro. |
| **Máquina de estados** | La forma de organizar la IA: el Cultista está en un estado (patrullar, perseguir, atacar, buscar) y cambia de uno a otro según lo que ve. |

## 4. Configuración del proyecto (ya hecho)
| Decisión | Por qué |
|---|---|
| Unity 6.3 LTS con plantilla **Universal 3D** | Versión estable con soporte largo; URP da buena iluminación con poco costo. |
| Módulo **Windows Build Support (Mono)** | El juego se entrega para Windows y se desarrolla en Linux; el módulo permite generar el `.exe` desde Linux. |
| Paquetes **Input System, AI Navigation, ProBuilder** | Input System lee teclado, mouse y gamepad; AI Navigation crea el NavMesh de los enemigos; ProBuilder permite armar los niveles con bloques dentro de Unity. |
| Se quitaron **Collab, Multiplayer Center y Visual Scripting** | El proyecto usa Git, es de un jugador y se programa en C#; quitarlos deja el proyecto más limpio. |
| **Asset Serialization = Force Text** y **Visible Meta Files** | Unity guarda escenas y prefabs como texto y cada archivo lleva su `.meta` (su identificador). Así Git puede guardar y comparar los cambios. |
| **Git LFS** (`.gitattributes`) | Los archivos pesados (modelos, texturas, audio) se guardan aparte para que el repositorio no se vuelva lento. |
| Carpetas en `Assets/_Project/` | Arte, audio, datos, prefabs, escenas y scripts separados por tipo, como dice `docs/ARQUITECTURA_UNITY.md`. Los assets de terceros van en `Assets/ThirdParty/` con su licencia. |

## 5. Sistemas del juego
Cada sistema sigue el mismo formato: **qué hace**, **cómo funciona** (scripts y piezas), **por qué así** (y qué alternativas había) y **preguntas probables**. Se llena cuando el sistema existe en el juego.

### 5.1 Jugador: movimiento, cámara, linterna e interacción
*Issue #12.*

**Qué hace.** El jugador camina con WASD, corre con Shift mientras le dure la resistencia, mira con el mouse, prende y apaga la linterna con E y usa objetos con F (abrir puertas, recoger cosas). Cuando mira algo usable, el punto del centro de la pantalla se ilumina y aparece el texto "[F] Abrir puerta".

**Cómo funciona.** El prefab `PF_Player` (en `Prefabs/Player`) tiene estas piezas:

| Script | Dónde está | Qué hace |
|---|---|---|
| `PlayerController` | raíz del jugador, con un `CharacterController` | Lee WASD y Shift, calcula la dirección y la velocidad (3 m/s caminando, 5.5 m/s corriendo), aplica gravedad y mueve al jugador multiplicando por `Time.deltaTime`. |
| `PlayerStamina` | raíz | Resistencia de 0 a 100. Correr gasta 15 por segundo; después de 1 s sin gastar se recupera 20 por segundo. Si llega a 0, el jugador queda "agotado" y no puede correr hasta volver a 25. Avisa con un evento cuando cambia (lo usará la barra del HUD). |
| `PlayerLook` | raíz, con una referencia a `CameraPivot` | El mouse gira el cuerpo a los lados y solo la cámara arriba y abajo, con un límite de 80° para que nunca se voltee. |
| `Flashlight` | `CameraPivot/Flashlight`, con una luz tipo foco | E alterna la luz y avisa con un evento. Tiene un espacio para el sonido de clic, que llega con los issues de audio. |
| `Interactor` | `CameraPivot` | Lanza un rayo invisible de 2.5 m hacia donde mira la cámara. Si choca con algo que tenga `IInteractable`, avisa a la UI; si se presiona F, lo usa. |
| `IInteractable` | (interfaz) | El "contrato" que cumple todo lo usable: un texto (`Prompt`) y una acción (`Interact`). La puerta (`Door`) y el objeto de prueba (`PickupItem`) lo implementan; después lo harán el altar, las notas y los objetos clave. |
| `InteractionPromptUI` | prefab `PF_InteractionPrompt` (UI) | Escucha al `Interactor` y muestra u oculta el texto. No pregunta cada cuadro: reacciona al evento `FocusChanged`. |
| `PlayerTuning` | archivo de datos `Data/Player/PlayerTuning.asset` | Guarda todos los números (velocidades, resistencia, sensibilidad, distancia de interacción) para ajustarlos en el Inspector sin tocar el código. |

Los controles están en `Data/Input/AnimasControls.inputactions` (Input System) y son las acciones del proyecto ("project-wide actions"), así que cualquier script las encuentra con `InputSystem.actions.FindAction("Player/Move")`. Ya incluyen todas las teclas del GDD (atacar, apuntar, rezar, objetos rápidos, inventario, pausa) para los siguientes issues. Se quitó el archivo de controles de la plantilla porque traía saltar y agacharse, que no existen en el juego, y ponía interactuar en la E.

Se prueba en `Scenes/Test/Sandbox`: un cuarto oscuro con una puerta y una botella sobre una mesa.

**Por qué así.**
- **`CharacterController` y no `Rigidbody`:** el jugador no necesita física realista (no lo empujan ni salta). El `CharacterController` choca con las paredes y sube escalones sin temblar, y es más fácil de controlar y de explicar.
- **`Time.deltaTime` en el movimiento, pero no en el mouse:** el movimiento se calcula en metros por segundo, así que se multiplica por el tiempo del cuadro para que sea igual en cualquier computadora. El mouse ya entrega "cuánto se movió en este cuadro"; multiplicarlo por `deltaTime` haría la cámara más lenta en computadoras rápidas.
- **Resistencia en su propio script:** el combate (#13) también la gasta y el HUD (#22) la muestra; separarla evita que dependan del movimiento.
- **Una interfaz para todo lo usable:** el `Interactor` no necesita saber si es una puerta o una nota; agregar algo nuevo usable no cambia el `Interactor`.
- **Eventos en vez de revisar cada cuadro:** la UI solo cambia cuando cambia lo que se mira. Es más eficiente y es lo que pide `ARQUITECTURA_UNITY.md`.
- **Números en un ScriptableObject:** se balancean en los playtests sin recompilar.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Por qué el jugador no corre más rápido en diagonal? | La dirección se limita a largo 1 (`Vector3.ClampMagnitude`); sin eso, W + D sumaría las dos direcciones y sería un 41 % más rápido. |
| ¿Cómo evitan que la cámara se voltee? | El ángulo vertical se limita con `Mathf.Clamp` entre −80° y 80°. |
| ¿Por qué los brazos no se meten en las paredes? | Se dibujan con una segunda cámara "overlay" (URP *camera stacking*) que solo ve la capa `PrimeraPersona` y pinta encima del mundo. La cámara principal no dibuja esa capa. `MatchFieldOfView` le copia el campo de visión, también cuando la escopeta hace zoom (#51). |
| ¿Qué pasa si la resistencia llega a 0? | El jugador queda agotado: camina, pero no corre hasta recuperar 25 puntos. Así no "tartamudea" corriendo con un poquito de resistencia. |
| ¿Cómo sabe el juego qué objeto estás mirando? | Con un `Physics.Raycast` desde la cámara de 2.5 m de largo; busca el componente `IInteractable` en lo que toca. |
| ¿Por qué la puerta se abre poco a poco? | `Quaternion.RotateTowards` con `deltaTime` la gira 180° por segundo; da feedback visual claro, que la rúbrica pide. |

#### No caer al vacío (#146)

**El error.** Al acercarse a la trajinera, el Padre podía dar un paso fuera del embarcadero o entre el embarcadero y el bote, y caía para siempre. Los canales son solo la superficie del agua; debajo no hay nada, porque la trajinera es la forma de cruzar.

**La corrección.** `FallRecovery` recuerda, cuatro veces por segundo, dónde pisó el Padre por última vez (`CharacterController.isGrounded`). Si cae más de 4 m por debajo de ese punto, lo regresa ahí con un chapoteo y el aviso "Caíste al agua. Usa la trajinera para cruzar". Mientras va en la trajinera no vigila nada, porque su control está apagado.

**Prueba (Play Mode):**
- **Caída:** desde el embarcadero se empujó al Padre al agua junto a la trajinera; cayó y en menos de 2 s volvió al embarcadero.
- **Recorrido completo:** subir con F, cruzar y bajar funcionó sin caídas.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué no poner piso bajo el agua? | Se podrían cruzar los canales caminando y saltarse la trajinera. Regresar al último punto firme corrige cualquier caída sin cambiar el diseño del nivel. |

#### Agacharse y ojo de sigilo (#136)

**Qué hace.**
- **Agacharse:** manteniendo **Ctrl** el Padre baja (la cámara y su cuerpo), camina a la mitad de velocidad y no puede correr. Como solo se le oye correr, agachado es silencioso.
- **Ser visto:** los cultistas solo lo ven a la mitad de su distancia (7.5 m en vez de 15).
- **El ojo del HUD:**
  - **cerrado:** nadie sabe dónde está;
  - **amarillo:** un cultista lo está buscando;
  - **rojo y latiendo:** lo están viendo.

![Agachado y oculto · de pie y visto](img/ui/sigilo_ojo.png)

**Cómo funciona.**
| Pieza | Qué hace |
|---|---|
| `PlayerController` | Lee la acción `Crouch` (Ctrl). Cambia poco a poco la altura del `CharacterController` (1.8 → 1.15 m) y baja la cámara lo mismo. Al soltar Ctrl, revisa con un `SphereCast` hacia arriba si hay espacio para pararse; si hay techo, se queda agachado. Expone `IsCrouching` y `SightMultiplier`. |
| `CultistAI.CanSeePlayer` | Multiplica su rango de vista por `SightMultiplier` y apunta más bajo (al pecho del Padre agachado). |
| `StealthEyeUI` | Cinco veces por segundo revisa el estado de los cultistas: alguno en `Chase` o `Attack` → visto; alguno en `Search` → buscando; si no, oculto. Se muestra mientras el Padre está agachado o mientras alguien lo persigue. |

**Prueba (Play Mode).**
- **Agachado:** un cultista que mira de frente al Padre a 11 m lo ignoró (siguió patrullando) y el ojo quedó cerrado.
- **De pie:** a la misma distancia lo vio de inmediato y el ojo se puso rojo.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué el ojo no aparece siempre? | Para no estorbar: solo importa cuando te escondes o cuando alguien te persigue. |
| ¿Qué pasa si sueltas Ctrl debajo de algo bajo? | `RoomToStand` lanza una esfera hacia arriba del tamaño del cuerpo; si choca con algo, el Padre sigue agachado hasta que haya espacio. |

### 5.2 Salud, daño y combate cuerpo a cuerpo
*Issue #13.*

**Qué hace.** El Padre tiene 100 de vida que no se regenera. Con clic izquierdo da un machetazo: gasta 15 de resistencia, tarda 0.6 s en poder volver a golpear y quita 20 de vida, así que un Cultista (40) cae en 2 golpes. Las vendas curan 30. Si la vida llega a 0, el Padre muere y deja de responder a los controles. Cada golpe se nota: la cámara da un pequeño tirón al golpear, el enemigo se pone rojo un instante y, cuando al Padre le pegan, los bordes de la pantalla se tiñen de rojo.

**Cómo funciona.**
| Script | Dónde está | Qué hace |
|---|---|---|
| `Health` | Padre, Cultista y entidades | Vida actual y máxima. `TakeDamage` y `Heal` siempre la mantienen entre 0 y el máximo (`Mathf.Clamp`). Avisa con eventos: `Changed` (para la barra del HUD), `Damaged` (para los efectos) y `Died`. Tiene un tipo, humano o espíritu, para el daño reducido a espíritus. |
| `MeleeWeaponDefinition` | archivo de datos `Data/Items/Weapons/WPN_Machete.asset` | Daño a humanos (20) y a espíritus (5, una cuarta parte), espera entre golpes, alcance, gasto de resistencia y los sonidos. La chancla bendita será otro archivo igual con otros números. |
| `PlayerCombat` | Padre | Al hacer clic revisa la espera y la resistencia (`TrySpend`), lanza un rayo grueso (`Physics.SphereCastNonAlloc`) desde la cámara y le quita vida al `Health` más cercano que toque, ignorando el cuerpo del propio Padre. |
| `PlayerDeathHandler` | Padre | Al morir apaga movimiento, cámara, combate, interacción y linterna, y libera el cursor. La pantalla de derrota (`DeathScreen`, #47) escucha el mismo evento. |
| `HitFlash` | enemigos | Tiñe de rojo el modelo 0.12 s al recibir daño, con un `MaterialPropertyBlock` (no modifica el material compartido). |
| `DeathAnimation` | enemigos | Al morir dispara la animación `Die` y apaga sus colliders para que el cuerpo no estorbe. |
| `DamageFlashUI` | prefab `PF_DamageFlash` (UI) | Imagen roja a pantalla completa que aparece con cada golpe (más fuerte si el golpe es mayor) y se desvanece. |
| `DamageZone` | escena de prueba | Zona que quita 10 de vida por segundo a quien esté dentro (servirá para fuego o agua maldita). |

En `Sandbox` hay un Cultista con 40 de vida detrás de la puerta, vendas sobre la mesa (se recogen al inventario y se usan con 1–4, ver 5.3) y una zona de daño en la esquina.

**Por qué así.**
- **Un solo `Health` para todos:** el Padre, los cultistas y las entidades se dañan igual; el combate, la IA y el HUD solo necesitan conocer ese componente.
- **Eventos:** `Health` no sabe nada de la UI ni de las animaciones; cada sistema se suscribe a lo que le interesa. Agregar un sonido de dolor después no cambia `Health`.
- **Rayo grueso en vez de fino:** en un juego de terror con poca luz, exigir puntería exacta frustra; un radio de 35 cm perdona rozar al enemigo.
- **Datos del arma en un ScriptableObject:** el balance se ajusta en el Inspector durante los playtests.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Cómo garantizan que la vida no pase de 100 ni baje de 0? | Toda modificación pasa por `TakeDamage` o `Heal`, que usan `Mathf.Clamp(valor, 0, máximo)`; nadie cambia la vida directamente. |
| ¿Por qué el machete mata en 2 golpes? | El GDD da 40 de vida al Cultista y 20 de daño al machete (tabla de balance, sección 12). |
| ¿Qué pasa si atacas sin resistencia? | `TrySpend` devuelve falso y el golpe no sale; el Padre debe esperar a recuperar 25 puntos. |
| ¿Por qué los espíritus reciben menos daño? | El GDD dice que las entidades se vencen con objetos de fe; un machete normal les hace la cuarta parte para empujar al jugador al crafteo. |
| ¿Cómo sabe el jugador que golpeó? | Tirón de cámara al golpear, destello rojo en el enemigo y sonido de impacto (espacio listo para el clip); al recibir daño, la pantalla se tiñe de rojo. |

### 5.3 Inventario, materiales y objetos rápidos
*Issue #14 (la pantalla del inventario y el HUD son #22).*

**Qué hace.** El Padre carga 8 espacios de objetos; los primeros 4 son los objetos rápidos y se usan con las teclas 1–4 (por ejemplo, una venda cura 30). Los materiales de crafteo (sal, botellas…) no ocupan espacios: van a una bolsa aparte con un máximo de 99 de cada uno. Con F se recogen objetos del suelo; si no caben, se quedan ahí. Cada acción muestra un aviso corto abajo de la pantalla: "Recogiste: venda", "Inventario lleno", "Ya tienes la vida completa".

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `ItemDefinition` | archivos de datos en `Data/Items/` (`ITM_Venda`, `ITM_AguaBendita`, `MAT_Sal`, `MAT_Botella`) | Nombre, descripción, icono, categoría (arma, munición, objeto de fe, consumible, material, objeto clave, nota), cuánto se apila, cuánto cura y qué modelo usa al tirarse. Un objeto nuevo es un archivo nuevo, sin código. |
| `Inventory` | Padre | Los 8 espacios (`InventorySlot`: objeto + cantidad) y la bolsa de materiales (`Dictionary`). `TryAdd` mete lo que quepa y devuelve cuánto entró; `Remove` quita todo o nada (para el crafteo); `UseSlot` usa un objeto; `Drop` lo tira al suelo. Avisa con eventos: `Changed` (para la UI) y `Notice` (para los avisos). |
| `PickupItem` | objetos en el mundo (`PF_Pickup_Generic`) | Implementa `IInteractable`: muestra "Recoger venda ×2" y con F llama a `TryAdd`. Si solo entra una parte, el resto se queda en el suelo. |
| `QuickSlotInput` | Padre | Lee las acciones `QuickSlot1`–`QuickSlot4` del Input System y llama a `UseSlot`. Se apaga al morir. |
| `NotificationUI` | prefab `PF_Notifications` (UI) | Escucha `Notice` y muestra el texto 2 s; luego se desvanece en medio segundo. |

**Detalles que importan.**
- **Nunca se pierde nada en silencio:** con el inventario lleno o 99 materiales, el objeto no desaparece; se queda en el suelo y el jugador recibe un aviso.
- **Una venda no se gasta con la vida llena:** `UseSlot` usa el valor que devuelve `Health.Heal`; si curó 0, el objeto se conserva.
- **Recoger de cerca:** al mirar hacia abajo un objeto pegado, el rayo de interacción empezaba dentro del cuerpo del Padre y chocaba con él. Ahora `Interactor` ignora el cuerpo propio y, si el rayo fino toca la mesa, usa un rayo grueso (20 cm) que elige el objeto usable más cercano. El machete usa la misma corrección.
- **Sin basura de memoria:** los rayos usan versiones `NonAlloc` con un arreglo reutilizado, porque se lanzan en cada cuadro.

**Cómo se probó (Play Mode).** 9 vendas → entran 8 y aparece "Inventario lleno", la novena se queda en la mesa; 120 de sal → entran 99 con aviso; usar una venda cura 30; tirar un objeto lo deja en el suelo con el mismo objeto; mirando la venda desde 75, 45, 30, 20 y 10 cm de la mesa siempre aparece "Recoger venda" (antes fallaba de cerca). Sin errores en la consola.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Por qué los materiales van aparte? | El GDD pide juntar muchos materiales para craftear; si ocuparan espacios, el inventario de 8 se llenaría enseguida. |
| ¿Por qué ScriptableObjects para los objetos? | Los datos (cuánto cura, cuánto se apila) se cambian en el Inspector durante los playtests sin tocar código, y varios objetos del mundo comparten el mismo archivo. |
| ¿Cómo se entera la UI de los cambios? | Por el evento `Changed`; el inventario no conoce a la UI. La pantalla de inventario (#22) solo tendrá que suscribirse. |
| ¿Qué pasa con el agua bendita? | Ya se puede recoger y guardar; su uso (contra entidades) llega con los objetos de fe. Por ahora avisa "todavía no se puede usar". |

#### Iconos de los objetos (#132)

**Qué hace.** Cada objeto se ve con su propio icono en el inventario y en los espacios rápidos 1–4: las vendas con su cruz roja, el agua bendita azul con una cruz, la veladora encendida, las ofrendas con su brillo. Los objetos de fe y los clave brillan para distinguirlos de los comunes.

![Iconos](img/ui/iconos.png)
![Inventario con iconos](img/ui/inventario_iconos.png)

**Cómo funciona.**
- **Los dibujos:** `Tools/Iconos/dibujar_iconos.py` dibuja con PIL 33 iconos de 256 × 256 con un solo estilo: contorno oscuro, color base con un lado más claro y halo para lo bendito. Incluye los de las armas y municiones que vienen en #134 y #135.
- **Por qué dibujados y no capturas de los modelos:** varios objetos comparten modelo (la bolsa de sal es el material, las balas de sal y la línea de sal), así que una captura no los distinguiría.
- **En Unity:** cada `ItemDefinition` apunta a su icono en el campo `icon`, y `ItemSlotView` ya mostraba el icono cuando existe.

| Pregunta | Respuesta |
|---|---|
| ¿Cómo sabe el inventario qué icono mostrar? | Cada objeto es un archivo `ItemDefinition` con un campo `icon`. El espacio del inventario lee ese campo; si estuviera vacío mostraría el nombre. |

#### Recoger al pasar y mesa de suministros (#138, #133)

**Qué hace.**
- **Al pasar encima:** los objetos, materiales, municiones y ofrendas se recogen solos, sin presionar F.
- **Las armas:** siguen con F, porque cambian lo que el Padre carga en las manos y no deben tomarse por accidente.
- **La mesa de suministros:** cada cuarto seguro tiene una junto a la pared sur, con 2 vendas, 6 balas de sal y 3 de sal.

![Mesa de suministros](img/ui/mesa_suministros.png)

**Cómo funciona.**
- **`PickupItem`:** revisa cada cuadro si el Padre está a 1.3 m o menos y llama al mismo `Collect` que usa F.
  - **Armas:** las salta (`AutoCollect` es falso para las categorías de arma).
  - **Inventario lleno:** espera 3 s antes de reintentar, para no repetir "Inventario lleno" en cada cuadro.
  - **Lo que tira el jugador:** queda marcado y no se recoge hasta que el Padre se aleja; si no, volvería a la mano al instante.
- **`KeyItemPickup`:** las ofrendas usan la misma idea.

**Prueba (Play Mode, Xochimilco):**
- **Desde lejos:** a 2.6 m de la mesa no se recoge nada.
- **Junto a la mesa:** se recogieron los 4 suministros.
- **Al tirar algo:** una venda tirada se quedó en el suelo y volvió al inventario al alejarse y regresar.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué no se usan triggers de física para recoger? | El proyecto revisa la posición del jugador en cada cuadro, igual que los cuartos seguros y las salidas. Es fácil de seguir y no depende de capas de colisión. |

### 5.4 IA del Cultista
*Issue #15.*

**Qué hace.** El Cultista camina entre puntos de patrulla. Si ve al Padre (hasta 15 m, en un cono de 110° al frente y sin paredes ni puertas en medio) o lo oye correr (hasta 10 m), lo persigue a 3.5 m/s, más lento que el Padre corriendo. Al llegar a 1.6 m lo ataca con el machete (10 de daño cada 1.5 s). Si lo pierde de vista, va al último lugar donde lo vio y busca alrededor durante 10 segundos; luego vuelve a su ruta y sigue patrullando. Al morir se detiene.

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `CultistAI` | prefab `PF_Cultista` (Prefabs/Enemies) | Máquina de estados: `Patrol`, `Chase`, `Attack`, `Search` y `Return`. Cada cuadro revisa si ve u oye al jugador y ejecuta el estado actual. Avisa con el evento `StateChanged` (para sonidos o música de tensión). |
| `NavMeshAgent` | el mismo prefab | Calcula el camino y mueve al Cultista sobre el NavMesh esquivando paredes y mesas. La IA solo le dice a dónde ir (`SetDestination`). |
| `NavMeshSurface` | `TestRoom` en `Sandbox` | El mapa de por dónde se puede caminar, horneado de los pisos y paredes (`NavMesh-TestRoom.asset`). |
| `NavMeshObstacle` (carving) | la hoja de la puerta | La puerta no se hornea: es un obstáculo que "recorta" el NavMesh. Cerrada bloquea el paso; abierta lo deja libre. |
| `CultistTuning` | `Data/Enemies/CultistTuning.asset` | Distancias de vista y oído, ángulo de visión, velocidades, alcance y daño del ataque, espera entre golpes y duración de la búsqueda. |
| `AC_Cultista` | Animator | El parámetro `Speed` recibe la velocidad real del agente, así que pasa solo de quieto a caminar y a correr; el trigger `Attack` lanza el machetazo. |

**Detalles que importan.**
- **Vista realista:** primero la distancia, luego el ángulo (no ve por la espalda) y al final un `Physics.Raycast` desde su cabeza al pecho del Padre: si el rayo choca con una pared o con la puerta cerrada, no lo ve.
- **Oído:** caminar es silencioso; correr se oye a 10 m. La escopeta (#24) llamará a `HearNoise` para atraer a los cultistas.
- **El golpe llega con la animación:** el daño se aplica 0.45 s después de empezar el machetazo, cuando el machete baja; si el jugador se aleja a tiempo, esquiva.
- **Sin buscar en cada cuadro:** al jugador lo encuentra una sola vez al empezar (por la etiqueta `Player`), como pide la arquitectura.

**Cómo se probó (Play Mode).** Con el jugador frente a su ruta: patrulla → persigue (1 s) → ataca (la vida del Padre baja 100 → 90 → 80 → 70) → el Padre escapa al otro cuarto → busca durante 10 s → regresa → patrulla de nuevo. El camino siempre fue completo (`PathComplete`), sin atorarse.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Qué es una máquina de estados? | Una forma de organizar el comportamiento: el Cultista siempre está en un estado (patrullar, perseguir, atacar, buscar, regresar) y hay reglas claras para pasar de uno a otro. |
| ¿Cómo encuentra el camino? | Con el NavMesh de Unity: un mapa de zonas caminables. El `NavMeshAgent` calcula la ruta más corta y la sigue esquivando obstáculos. |
| ¿Por qué no ve a través de la puerta? | Porque la vista usa un rayo (`Physics.Raycast`): si lo primero que toca no es el Padre, no lo ve. |
| ¿Por qué el jugador puede escapar? | El Cultista persigue a 3.5 m/s y el Padre corre a 5.5 m/s; además, si lo pierde de vista solo busca 10 segundos. |
| ¿Cómo sabe la animación si camina o corre? | El Animator recibe la velocidad real del agente en `Speed` y mezcla quieto, caminar y correr. |

#### Modelo nuevo del cultista (#177)
**Qué cambió.** El cultista ya no es el muñeco low poly hecho por script: ahora es un encapuchado con túnica rota, máscara de calavera y una cuerda con huesos en la cintura. La IA, la vida, el ataque y la muerte son exactamente los mismos; solo cambió lo que se ve.

**Cómo se hizo (de la idea al juego).**
1. **Imagen de referencia:** Gemini dibujó al cultista de frente, en pose A (brazos separados del cuerpo), con fondo liso.
2. **Modelo 3D:** TRELLIS (Microsoft, licencia MIT) convirtió esa imagen en un modelo con textura. La fuente original quedó en `Tools/Modelos/cultista_trellis.glb`.
3. **Optimización en Blender:** se redujo de 9,459 a **6,000 caras** (lo que aguantan las hordas de 20–30 cultistas), se escaló a 1.8 m y se puso el origen en los pies.
4. **Esqueleto y animaciones en Mixamo:** el auto-rig de Mixamo le puso un esqueleto humanoide de 41 huesos y de su biblioteca salieron 5 animaciones: Zombie Idle, Zombie Walk, Zombie Running, Zombie Attack y Zombie Death. Walk y Run se bajaron con **In Place** (la animación no avanza sola).
5. **Unity:** se importaron como **Humanoid** y se conectaron al mismo Animator de antes.

| Pieza | Dónde | Qué hace |
|---|---|---|
| `cultista_idle.fbx` | `Art/Models/Characters/Cultista/` | Trae el cuerpo y crea el **Avatar** humanoide (el "mapa" que dice qué hueso es la cadera, la cabeza, cada brazo…). |
| `cultista_walk/run/attack/death.fbx` | la misma carpeta | Solo aportan su animación; usan el Avatar del idle (`Copy From Other Avatar`). |
| `T_Cultista.png` + `M_Cultista.mat` | la misma carpeta | La textura (bajada a 512 px y sin filtrado, para el look PS1) en un material URP Lit propio. |
| `AC_Cultista` | `Art/Animations/` | El mismo controlador: el blend tree `Locomotion` (Idle → Walk → Run según `Speed`), `Attack` y `Death`; solo se cambiaron los clips. |
| `PF_Cultista` | `Prefabs/Enemies/` | El cuerpo viejo quedó oculto y el nuevo es el hijo `Modelo`, con su propio `Animator`. `CultistAI` y `DeathAnimation` apuntan a ese Animator. |

**Detalles que importan.**
- **Humanoid permite reusar animaciones:** como Unity sabe qué hueso es cuál, cualquier animación humanoide (de Mixamo o nuestra) funciona en este cuerpo.
- **La IA manda, no la animación:** todos los clips tienen la posición y rotación de la raíz "horneadas en la pose" (`Bake Into Pose`) y el Animator no aplica *root motion*. Así el `NavMeshAgent` es el único que mueve al cultista y los pies no "patinan" ni lo sacan del NavMesh.
- **No se tocó ninguna escena:** como todas las oleadas y hordas usan el mismo `PF_Cultista`, cambiar el prefab cambió a todos los cultistas del juego a la vez.

**Cómo se probó (Play Mode).** En Xochimilco apareció un cultista a 7 m del Padre: corrió hacia él (`Locomotion` con `Speed` 3.5), lo atacó (estado `Attack`, la vida bajó), murió con 999 de daño (estado `Death`) y su cuerpo desapareció a los 8 s. Sin errores en la consola.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Ustedes hicieron el modelo? | La forma y la textura las generó una IA (TRELLIS) a partir de una imagen nuestra; nosotros lo optimizamos, lo riggeamos en Mixamo y lo integramos. Está anotado en `LICENCIAS.md`. |
| ¿Qué es un rig? | Un esqueleto dentro del modelo: cada vértice se pega a uno o varios huesos, y al mover los huesos se deforma la malla. |
| ¿Por qué 6,000 caras? | Porque en las hordas hay hasta 30 cultistas a la vez; con el modelo original de Meshy (468 mil caras) el juego no correría. |
| ¿Qué es "In Place"? | Que la animación camina sin avanzar. Si avanzara, el cultista se adelantaría a donde la IA lo pone. |

### 5.5 Altar y crafteo
*Issue #23.*

**Qué hace.** En cada cuarto seguro hay un altar. Con F se abre su menú: a la izquierda, las recetas; a la derecha, qué hace el objeto, qué materiales pide (cuántos tienes / cuántos pide, en rojo los que faltan) y el botón **Bendecir y fabricar**. Al fabricar, se gastan los materiales, el objeto entra al inventario, la luz de las velas brilla un instante (el Padre lo bendice) y aparece "Bendijiste: agua bendita". Usar el altar también devuelve la vida hasta 60 si tenías menos (GDD §5). Las recetas que aún no conoces salen como "Receta desconocida" hasta que encuentres su nota (#32).

![Altar](img/ui/altar.png)

**Las recetas** (GDD §18): agua bendita, balas de sal, línea de sal, veladora, molotov de mezcal y venda se conocen desde el inicio; cruz de plata, chancla bendita y copal se aprenden con notas. Las cantidades exactas están en `docs/PENDIENTES_DISENO.md`.

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `RecipeDefinition` | `Data/Recipes/RCP_*.asset` | Una receta: el resultado, cuántos hace y sus ingredientes. Un ingrediente puede ser un material o un objeto (la chancla bendita pide un agua bendita). |
| `RecipeBook` | Padre | Las recetas que conoce. `Unlock` agrega una (lo usarán las notas) y avisa con el evento `Unlocked`. |
| `AltarCrafting` | código, sin escena | Las reglas: la receta debe conocerse, deben estar todos los ingredientes y el resultado debe caber. Solo entonces gasta y entrega. |
| `Altar` | prefab `PF_Altar` (Prefabs/Levels) | Lo que se usa con F: cura hasta 60 % y abre el menú. `Bless()` hace brillar las velas. |
| `AltarUI` | dentro de `PF_HUD` | El menú. Se abre con el evento `Altar.Opened`, así cualquier altar de cualquier nivel funciona sin conectarlo a mano. Mientras está abierto apaga la cámara, el ataque, la interacción y el inventario. |
| `Inventory.CanFit` | Padre | Dice si algo cabe sin meterlo, para no gastar materiales en vano. |

**Detalles que importan.**
- **Nunca se pierden materiales:** si el resultado no cabe, los ingredientes regresan y aparece "Inventario lleno".
- **Gastar puede liberar espacio:** para la chancla bendita se gasta un agua bendita que ocupaba un espacio; por eso primero se sacan los ingredientes y luego se revisa si cabe el resultado.
- **No se cierra al abrir:** la misma F que abre el altar no lo cierra en ese mismo cuadro.

**Cómo se probó (Play Mode, `EnemyArena`).** Con 30 de vida, usar el altar la subió a 60. Sin materiales: "faltan ingredientes". Con materiales se fabricaron las 6 recetas conocidas y la sal bajó de 20 a 14 (1 + 2 + 3). La venda con el inventario lleno dio "sin espacio" sin perder la tela. La cruz de plata sin aprenderla quedó bloqueada. La chancla bendita, ya aprendida y con el inventario lleno, sí se fabricó porque gastó el agua bendita. Con el botón del menú se fabricó un agua bendita y salió el aviso. Al cerrar se recuperaron la cámara y el inventario. Consola sin errores.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Cómo sabe el altar si alcanzan los materiales? | `AltarCrafting.HasIngredients` recorre la receta y compara con `Inventory.CountOf` (materiales y objetos). |
| ¿Por qué las recetas son archivos y no código? | Para balancear en el Inspector y agregar recetas sin programar (ScriptableObject). |
| ¿Por qué el altar cura solo hasta 60? | Así lo pide el GDD: el cuarto seguro ayuda, pero las vendas siguen siendo necesarias. |

### 5.6 Escopeta y balas de sal
*Issue #24.*

**Qué hace.** Q (o la rueda del mouse) cambia del machete a la escopeta. Clic izquierdo dispara y clic derecho apunta (la cámara se acerca un poco). Tiene 2 cartuchos; al vaciarse recarga sola en 2 segundos con las balas de sal del inventario, que se fabrican en el altar; con **C** se recarga antes, aunque quede un cartucho (issue #113). Si no hay balas, C suena el "clic" vacío. Cada disparo suelta **8 perdigones** que se abren en un cono de 5°: de cerca pegan casi todos y hacen 48 de daño (un cultista, con 40 de vida, muere de un tiro); a menos de 8 m cada perdigón vale 6 y más lejos 2.5, y además muchos ya no le atinan al cuerpo, así que de lejos casi no hace nada. A los espíritus solo el 25 %. El disparo hace ruido: todo cultista a 20 m lo oye y va a ver (deja de patrullar y persigue). Abajo a la derecha, el HUD muestra el arma en la mano y la munición: "2 | 10" (cargados | en el inventario).

![Escopeta](img/ui/escopeta.png)

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `RangedWeaponDefinition` | `Data/Items/Weapons/WPN_Escopeta.asset` | Daño cerca y lejos, distancia, capacidad, recarga, radio del ruido, zoom y sonidos. |
| `PlayerShotgun` | Padre | Lanza un rayo por perdigón (`SphereCastNonAlloc`, ignorando el cuerpo del Padre), cada uno desviado al azar dentro del cono (`Random.insideUnitCircle`). Suma el daño de los perdigones que tocan a cada blanco y aplica **un solo** `TakeDamage` por blanco, así el golpe se ve y suena una vez. El daño depende de la distancia y del tipo de vida. Avisa a los cultistas con `Physics.OverlapSphereNonAlloc` + `CultistAI.HearNoise`. Recarga con un temporizador, sin corrutinas. |
| Acción `Reload` (C) | `Data/Input/AnimasControls.inputactions` | `PlayerShotgun.TryReload` revisa que falten cartuchos y que haya balas, y usa el mismo temporizador de la recarga automática. |
| `WeaponSwitcher` | Padre | Solo una de las dos armas está encendida (`enabled`), así el clic hace una sola cosa. Si un menú o la muerte lo apagan, apaga también el arma en la mano. |
| `HUDController` | `PF_HUD` | Escucha `WeaponSwitcher.Switched` y `PlayerShotgun.AmmoChanged`. |

**Detalles que importan.**
- **Munición con límites:** los cartuchos nunca pasan de 2 y solo se sacan del inventario los que caben; si no hay balas, no recarga y suena el "clic" vacío.
- **Un error que se corrigió en las pruebas:** al terminar de recargar, sacar las balas del inventario avisaba "cambió el inventario" cuando la escopeta aún marcaba 0 cartuchos, y eso empezaba una segunda recarga. Ahora los cartuchos se cargan antes de sacar las balas.
- **Dispersión (issue #111):** el `damageNear`/`damageFar` del asset es el total si todos los perdigones pegan; cada uno lleva su parte (`daño / pellets`). Así se ajusta el balance con dos números (`pellets` y `spreadDegrees`) sin tocar código.
- **El ruido es una decisión de juego:** disparar resuelve un problema pero atrae a otros; por eso la escopeta no reemplaza al machete.

**Cómo se probó (Play Mode, `EnemyArena`).**
- **Recarga:** con 6 balas, cargó 2 en 2 s (inventario 6 → 4). Durante la recarga no dispara; sin balas en el inventario no recarga.
- **Daño (con dispersión, #111):** en un campo de tiro limpio, un cultista a 3 m y otro a 5 m murieron de un tiro; a 7 m bajó 30, a 10 m bajó 10 y a 14 m bajó 5. A 3 m, 400 de 400 perdigones pegaron.
- **Ruido:** tras los disparos, los dos cultistas a 15–16 m pasaron de patrullar a perseguir.
- **Recarga con C (#113):** con 2 cartuchos, C no hace nada; tras disparar uno, C recargó en 2 s (1 → 2 cartuchos, inventario 4 → 3).
- **Cambio de arma:** Q enciende una arma y apaga la otra; con el inventario abierto ninguna dispara y al cerrarlo vuelve la escopeta.
- Consola sin errores.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Cómo atrae el disparo a los cultistas? | `Physics.OverlapSphereNonAlloc` busca colliders a 20 m; a cada `CultistAI` le llama `HearNoise(posición)` y él va a ese punto. |
| ¿Por qué el daño baja con la distancia? | Así lo marca la tabla de balance (48 a menos de 8 m, 20 más lejos) y además los perdigones se abren: la escopeta es para distancias cortas. |
| ¿Cómo funciona la dispersión? | Cada perdigón sale en la dirección de la mira más un desvío al azar dentro de un círculo; el tamaño del círculo sale de la tangente del ángulo (5°). Entre más lejos, más separados quedan los perdigones. |
| ¿Cómo evitan que dispare al hacer clic en un menú? | El menú apaga `WeaponSwitcher`, y este apaga el arma en la mano. |

#### Armas como objetos y dos tipos de balas (#134)

**Qué hace.**
- **Al empezar:** el Padre ya no tiene siempre el machete y la escopeta. En una partida nueva le toca **una al azar**: el machete, o la escopeta con 6 balas de sal. La otra está en la mesa del cuarto seguro de Xochimilco y se toma con F.
- **Cambiar de arma:** Q recorre las armas que carga; la chancla y la cruz se siguen sacando desde el inventario.
- **Las balas:** las armas de fuego usan **balas de sal**, que hacen 1.5 veces más daño y son las únicas que lastiman a la Llorona, al Charro y a la Tzitzimime, o **balas normales**, que solo lastiman a las personas. Al recargar se usan primero las de sal, y el HUD dice cuál está cargada.

**Cómo funciona.**
| Pieza | Qué hace |
|---|---|
| `ItemDefinition.meleeWeapon` / `rangedWeapon` | Un objeto que apunta a los datos de un arma *es* un arma (`ITM_Machete`, `ITM_Escopeta`). |
| `WeaponBag` | La lista de armas que carga el Padre. No ocupa espacios del inventario y se guarda con la partida (`SaveData.weapons`), igual que los objetos clave. |
| `WeaponSwitcher` | Q pasa a la siguiente arma de la bolsa. Enciende `PlayerCombat` (cuerpo a cuerpo) o `PlayerShotgun` (armas de fuego) y apaga el otro. `EquipOverride` pone la chancla o la cruz encima, y `ClearOverride` regresa al arma anterior. |
| `PlayerShotgun` | Ahora dispara cualquier arma de fuego. Cada arma guarda su "cargador" (cuántas balas tiene y de qué tipo) en un diccionario, así que cambiar de arma no las pierde. Los tipos nunca se mezclan: si hay balas de sal y el arma tiene normales, al recargar devuelve las normales al inventario. |
| `StartingLoadout` | Si el Padre empieza sin armas (partida nueva), elige una con `Random.value < 0.5`. |
| `StarterWeaponPickup` | En la mesa: se convierte en el arma inicial que *no* te tocó. |
| `PickupItem` | Si lo que se recoge es un arma, va a la bolsa y a la mano, no a un espacio del inventario. |

**Prueba (Play Mode).**
- **Azar:** en 9 partidas salió el machete 7 veces y la escopeta 2; la mesa siempre mostró la otra arma, y con F se tomó.
- **Bala de sal:** al espíritu le quitó 15.7 y a un cultista lo mató (72 de daño).
- **Bala normal:** al espíritu le quitó 0 y a un cultista lo mató (48).
- **Recarga:** sin balas de sal, cargó normales.
- **Entre instancias:** las armas pasaron a la siguiente.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué la bolsa de armas está separada del inventario? | Para que llevar armas no te quite espacio para vendas y objetos de fe; es la misma idea que los objetos clave. |
| ¿Cómo sabe el arma cuántas balas tiene si cambias a otra? | `PlayerShotgun` guarda un `Magazine` por cada arma en un `Dictionary`; al volver, recupera el suyo. |
| ¿Por qué las balas normales no lastiman a los espíritus? | Así lo pide el diseño: solo lo bendito (sal, agua bendita, rezo) los afecta. En el código, si el objetivo es `Spirit` y la bala no es de sal, el daño se multiplica por 0. |

#### Armas nuevas: pistola, metralleta, ballesta y martillo chillón (#135)

**Qué hace.**
| Arma | Dónde está | Cómo se siente |
|---|---|---|
| Pistola | Mesa del cuarto seguro de la hacienda | 8 tiros, precisa, se recarga rápido |
| Metralleta | Mesa del convento | Dispara sola mientras mantienes el clic; gasta mucho y se oye lejos |
| Ballesta | Mesa de la hacienda | Un virote a la vez, mucho daño y **en silencio**: no atrae cultistas |
| Martillo chillón | Mesa de Xochimilco | Martillo de juguete bendecido: brilla, chilla al pegar y lastima más a los espíritus |

![Pistola, metralleta, ballesta y martillo en la mano](img/ui/armas_135.png)

**Cómo funciona.** No hubo que programar armas nuevas: todo sale de **datos**.
- **Las armas de fuego:** cada una es un `RangedWeaponDefinition` (`WPN_Pistola`, `WPN_Metralleta`, `WPN_Ballesta`) que usa el mismo `PlayerShotgun` de #134. La metralleta tiene `automatic` activado y la ballesta `noiseRadius` en 0.
- **El martillo:** es un `MeleeWeaponDefinition` con su sonido de chillido.
- **Modelos y sonidos:** se hacen con código, en `Tools/Blender/obj_armas_nuevas.py` y `Tools/Audio/sintetizar_armas.py`.
- **El aura del martillo:** es una luz dorada que titila (`LightFlicker`) con chispas, dentro de su modelo en primera persona.

**Prueba (Play Mode, `EnemyArena`).**
- **Metralleta:** mantener el clic 1 s vació el cargador y el ruido atrajo a los cultistas.
- **Ballesta:** los cultistas que patrullaban siguieron patrullando tras el disparo.
- **Martillo:** al espíritu de prueba le quitó 22.

| Pregunta | Respuesta |
|---|---|
| ¿Cuánto código costó agregar cuatro armas? | Casi nada: son archivos de datos (ScriptableObjects) que usan los mismos scripts. Eso es lo bueno de separar datos y lógica. |
| ¿Cómo dispara sola la metralleta? | Con `automatic` activado, `PlayerShotgun` revisa si el clic sigue **presionado** (`IsPressed`) en vez de si **se acaba de presionar**, y respeta el tiempo entre balas (`fireCooldown`). |

#### Dos espacios de arma y munición propia de cada arma (#152)

**Qué hace.**
- **Solo 2 armas.** El Padre carga 2 armas, de cualquier tipo: por ejemplo machete y escopeta, o pistola y metralleta. Si toma una tercera con F, deja en su lugar la que tenía en la mano. Así puede volver por ella si se arrepiente.
- **El HUD.** Muestra los 2 espacios de arma (marcados con Q) a la izquierda de los 4 objetos rápidos (1–4). El arma en la mano se resalta, y cada arma de fuego muestra cuántas balas lleva para ella.
- **La munición.** Ya no ocupa espacios del inventario. Cada arma tiene la suya, de sal y normal, con un límite que suma las dos:

| Arma | Munición de sal | Munición normal | Límite (sal + normal) |
|---|---|---|---|
| Escopeta | cartuchos de sal | cartuchos | 99 |
| Pistola | balas de pistola de sal | balas de pistola | 160 |
| Metralleta | balas de metralleta de sal | balas de metralleta | 360 |
| Ballesta | — | virotes | 99 |

- **El cuarto seguro.** Junto a la mesa de suministros hay una segunda mesa, la **armería**, con las armas que faltan en ese cuarto. Frente a ella, en el piso, hay mucha munición de cada tipo: 24 + 24 cartuchos, 32 + 48 de pistola, 90 + 120 de metralleta y 20 virotes.

![Los 2 espacios de arma y los 4 objetos rápidos](img/ui/hud_armas_152.png)

**Cómo funciona.**
- **`WeaponBag`:** tiene `MaxWeapons = 2`. Con la bolsa llena, `Add` ya no agrega, y `Swap(givenAway, taken)` pone la nueva arma en el lugar de la vieja. Avisa con el evento `Changed`, que el HUD escucha.
- **`PickupItem.TakeWeapon`:** si la bolsa está llena, cambia el arma de la mano por la del suelo. Con `Inventory.SpawnPickup` deja la vieja donde estaba la nueva.
- **`Inventory`:** guarda la munición en un diccionario aparte (`Ammo`), igual que los materiales, y no en los 8 espacios. `AmmoRoom()` calcula cuánto cabe: `ammoLimit` menos lo que ya se lleva de esa munición y de su pareja (`ammoSharesLimitWith`, la sal ↔ la normal del mismo arma). Si no cabe todo, lo que sobra se queda en el piso con el aviso "No puedes cargar más… (máximo N)".
- **`ItemDefinition`:** tiene dos campos nuevos para la munición, `ammoLimit` y `ammoSharesLimitWith`. Cada `WPN_*` apunta a su propia munición de sal y normal.
- **`HUDController`:** dibuja `weaponSlots` con `ItemSlotView.ShowWeapon`. El número de cada espacio es la munición de sal más la normal de esa arma.
- **Partidas viejas:** el guardado escribe la munición en la misma lista que los materiales. Si una partida vieja traía munición en un espacio o más de 2 armas, al cargarla la munición pasa a su lugar aparte y se quedan las 2 primeras armas.

**Prueba (Play Mode).**
- **`EnemyArena`:** al pasar por la fila de munición se recogió toda y no se ocupó ningún espacio del inventario. Al intentar agregar de más quedaron exactamente 99 en la escopeta (75 de sal + 24 normales), 360 en la metralleta, 160 en la pistola y 99 virotes.
- **Con machete y pistola:** al tomar la metralleta, la pistola quedó en la mesa en su lugar.
- **`I1_Xochimilco`:** la armería aparece junto a la mesa de suministros, y el arma soltada queda a la altura de las demás.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué la munición no ocupa espacio? | Porque es de cada arma y se ve en el HUD junto a ella. Si ocupara espacios, con 4 tipos de bala se llenaría el inventario. |
| ¿Cómo se respeta el límite de sal + normal juntas? | Cada munición apunta a su pareja (`ammoSharesLimitWith`). `AmmoRoom()` suma las dos antes de dejar entrar más. |
| ¿Qué pasa con las balas cargadas del arma que suelto? | `PlayerShotgun` recuerda el cargador de cada arma. Si la vuelves a tomar, sigue con las mismas balas. |
| ¿Por qué cambia el arma de la mano y no la otra? | Es la que el jugador está usando, así que es la elección más clara. Además, queda en la mesa para volver por ella. |

### 5.7 Rezo y ritual
*Rezo: issue #25. Ritual final: issue #34. Escudo, rezo más rápido y ritual en círculo: issue #131.*

> **Cambió en #131:**
> - **El rezo:** se castea en **1.5 s** (antes 3 s). Al completarlo, un **escudo** rodea al Padre durante 10 s: se ve un brillo dorado en las orillas de la pantalla y una luz cálida a su alrededor, y sus armas hacen **+50 % de daño**.
> - **El ritual:** ya no se mantiene R. Al estar listo se dibuja un **círculo dorado** alrededor del ancla, y estar dentro llena la barra sola en 60 s; salir la pausa. Lo que sigue describe la versión original y sigue valiendo en todo lo demás.
>
> **Cómo funciona:**
> - **Escudo:** `PlayerPrayer` guarda hasta cuándo dura y ofrece `DamageMultiplier` (1.5 con escudo, 1 sin él). `PlayerCombat` y `PlayerShotgun` multiplican su daño por ese valor. `PrayerShieldUI`, en el HUD, dibuja el brillo con la viñeta y enciende la luz.
> - **Círculo del ritual:** `RitualController` lo dibuja con un `LineRenderer` que se apoya en el suelo con rayos hacia abajo. Revisa cada cuadro si el Padre está dentro (`Near()`) y expone `Filling` para que los brazos junten las manos.
>
> ![Escudo del rezo](img/ui/rezo_escudo.png)
> ![Círculo del ritual](img/ui/ritual_circulo.png)
>
> **Prueba (Play Mode):**
> - **Rezo:** se completó en 1.5 s y el escudo duró 10 s.
> - **Daño con escudo:** un machetazo quitó 30 en lugar de 20.
> - **Ritual:** dentro del círculo la barra subió 5 % en 3 s; al salir se detuvo.

**Qué hace el rezo.** Manteniendo R durante 3 segundos, el Padre reza: casi no puede moverse (va al 15 % de su velocidad) y una barra bajo la mira se llena. Si suelta R antes, se cancela sin castigo. Al completarse deja en el suelo un círculo de luz dorada de 4 m de radio que los espíritus no pueden cruzar durante 10 segundos; en el último segundo se desvanece. Después hay que esperar 20 segundos para volver a rezar: el HUD dice "Rezo listo [R]" o "Rezo en 13 s", y si aprietas R antes avisa "Aún no puedes rezar". El círculo no detiene a los cultistas: son humanos (GDD §5).

![Rezo](img/ui/rezo.png)

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `PlayerPrayer` | Padre | Lee la acción `Pray` (R): mide cuánto se mantiene, frena al Padre con `PlayerController.SpeedMultiplier`, crea el círculo y lleva el enfriamiento. Avisa con eventos (`ProgressChanged`, `Completed`, `Notice`). |
| `PrayerCircle` | prefab `PF_PrayerCircle` | El anillo (`LineRenderer`) y su luz. Es un `ISpiritWard`: dice si un punto está dentro y a dónde empujarlo afuera. |
| `SpiritWards` | código | La lista de barreras activas. Un espíritu pregunta ahí si puede estar donde está. La línea de sal (#31) se sumará como otra barrera. |
| `SpiritBody` | cada espíritu | En cada cuadro pregunta a `SpiritWards`; si entró a una barrera, lo regresa al borde (`NavMeshAgent.Warp`) y avisa con `Repelled`. |
| `PlayerTuning` | `Data` | 3 s, 4 m, 10 s, 20 s y la velocidad al rezar: se ajustan sin tocar código. |

**Por qué así.** La barrera es una interfaz (`ISpiritWard`) para que el rezo, la línea de sal y lo que venga funcionen igual: el espíritu no necesita saber qué lo detuvo. Rezar cuesta (quedarse quieto y vulnerable) para que sea una decisión, no un botón para spamear.

**Cómo se probó (Play Mode, `EnemyArena`, con la tecla R real simulada).** A los 1.2 s: rezando, velocidad al 15 % y barra visible. A los 3.5 s: círculo creado, enfriamiento de 19 s y velocidad normal. El espíritu de prueba (botón "Aparecer espíritu de prueba") se quedó a 4.3 m del Padre mientras duró el círculo; al acabar los 10 s llegó hasta 0.7 m. R durante el enfriamiento no rezó y mostró "Aún no puedes rezar (14 s)". Consola sin errores.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Cómo sabe el espíritu que no puede entrar? | `SpiritBody` llama a `SpiritWards.TryRepel(posición)` en cada cuadro; si está dentro de una barrera, recibe un punto afuera y se mueve ahí. |
| ¿Por qué el círculo se queda donde rezó y no sigue al Padre? | Así es una zona segura que el jugador debe usar con cabeza; si lo siguiera, sería invencible 10 s. |
| ¿Qué pasa si sueltas R antes? | Se cancela: el Padre recupera su velocidad y no empieza el enfriamiento. |

**El ritual final** (*issue #34*, el mismo código para las 3 instancias; GDD §5, P3 y P6):
1. Se colocan los 3 objetos clave en el ancla (5.11).
2. Si el ancla tiene veladoras fijas, como la de la Llorona, se encienden con F (no gastan inventario). Avisos: "Enciende las 3 veladoras del ancla" y "Mantén R junto al ancla".
3. Junto al ancla (4 m), mantener R llena la barra del ritual, arriba en la pantalla, sin enfriamiento. Soltar R o alejarse la pausa. Ahí R es del ritual: el rezo normal no se activa (vuelve al alejarse).
4. Al empezar llegan las oleadas de cultistas (5.9). Un golpe de 15 o más hace retroceder la barra un 10 % ("¡El golpe te hizo perder el rezo!"). Los golpes del cultista de Xochimilco (10) no la mueven, pero un agarre de la Llorona sí.
5. Con la barra llena (60 s de rezo): "El ritual está completo. ¡Huye!", se detienen las oleadas y se desbloquea la trajinera de la huida. La entidad escucha `Completed` para debilitarse (#35, #45).
6. Si el Padre muere, el ritual empieza de cero: el ancla se vacía, las veladoras se apagan, la barra vuelve a 0 y desaparecen los cultistas de las oleadas.

| Pieza | Qué hace |
|---|---|
| `RitualController` | Las etapas (esperar ofrendas, encender veladoras, listo, rezando, completo), la barra, el retroceso con `Health.Damaged`, las oleadas (`WaveSpawner.Begin/Stop/ResetWaves`) y el reinicio con `PlayerRespawn.Respawned`. |
| `RitualCandle` | Cada veladora fija del ancla: F la enciende. |
| `PlayerPrayer.Suppressed` | Mientras el Padre está en el ancla durante el ritual, R no hace el rezo normal. |
| `TrajineraRide.Unlock` | La huida en trajinera espera al ritual. |

**Cómo se probó (Play Mode, `I1_Xochimilco`).**
- **Antes del ritual:** la trajinera de huida no avanzó. Con las ofrendas: "Enciende las 3 veladoras"; con las veladoras: listo.
- **Rezando:** con R mantenida (simulada con el Input System) empezó el ritual, la barra subió, salió la oleada 1 y el rezo normal quedó suprimido.
- **Golpes:** uno de 10 no movió la barra; uno de 20 la bajó un 10 %.
- **Pausa:** al soltar R la barra se quedó igual (0.041 por 2 s). Lejos del ancla no subió y el rezo normal volvió.
- **Muerte:** el ritual se reinició (ancla 0, veladoras apagadas, sin cultistas de oleada).
- **Final:** en un segundo intento se completó tras las 3 oleadas, la trajinera se desbloqueó y las oleadas se detuvieron.
- Consola sin errores.

### 5.8 Cuarto seguro, checkpoint y guardado
*Issue #26.*

**Qué hace.** Cada instancia tiene un cuarto seguro con puerta y altar. Al entrar, la puerta se cierra detrás del Padre y el juego guarda; al salir guarda otra vez, para conservar lo fabricado en el altar (GDD §26). Adentro no hay amenazas: los cultistas no lo ven ni lo oyen y los espíritus no pueden entrar. Si el Padre muere, reaparece en el último cuarto seguro con lo que tenía al guardarse y con al menos 60 de vida (o más, si se guardó con más). Desde #47 lo trae de vuelta la pantalla de derrota (Reintentar); antes reaparecía solo a los 3 segundos.

**Qué se guarda** (un archivo `partida.json` en `Application.persistentDataPath`): escena, sección, cuarto seguro, vida, los 8 espacios del inventario, los materiales y las recetas conocidas; ya hay lugar para las notas y los objetos clave (#32).

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `SafeRoom` | objeto con una caja (`BoxCollider`) que cubre el interior | Cada cuadro revisa si el Padre está adentro. Al cambiar (entrar o salir) cierra la puerta y guarda. Es un `ISpiritWard` (los espíritus no entran) y expone `PlayerInside` para que los cultistas lo ignoren. |
| `SaveData` | código | Los datos que se guardan, en una forma que `JsonUtility` puede escribir. |
| `SaveSystem` | código | Escribe y lee el JSON. Escribe primero a un archivo temporal y luego lo cambia, para no romper la partida si el juego se cierra a la mitad; si el archivo está dañado, avisa y no truena. |
| `ItemDatabase` | `Data/ItemDatabase.asset` | Lista de todos los objetos y recetas: el archivo guarda nombres ("ITM_Venda") y esta lista los convierte de nuevo en objetos. |
| `PlayerPersistence` | Padre | `Capture` toma el estado del Padre; `Restore` lo vuelve a poner (`Inventory.SetContents`, `RecipeBook.SetKnown`, `Health.Revive`). |
| `PlayerRespawn` | Padre | Al morir: lleva al Padre al punto de reaparición del último cuarto seguro, restaura el guardado y le devuelve los controles (`PlayerDeathHandler.Revive`). |

**Por qué así.**
- **Revisar la posición en vez de usar triggers:** al reaparecer el Padre se teletransporta, y Unity no siempre avisa la salida de un trigger en ese caso. Revisar si está dentro de la caja nunca falla.
- **JSON en un archivo:** es legible (se puede abrir y revisar) y Unity lo trae incluido (`JsonUtility`).
- **Nombres en vez de referencias:** un archivo no puede guardar un objeto de Unity; guarda su nombre y la base de datos lo encuentra.

**Cómo se probó (Play Mode, `EnemyArena`; el cuarto de inicio ahora es un cuarto seguro con puerta).**
1. Al empezar, el Padre está adentro: la puerta se cerró y se guardó.
2. Recibió objetos de prueba y 10 de daño, y salió: se guardó con vida 90, 4 objetos, 13 materiales y 6 recetas.
3. Tiró objetos, gastó sal y murió afuera.
4. A los 3 s reapareció en el cuarto con vida 90 y exactamente el inventario guardado: vendas, agua bendita, balas y 20 de sal. La cámara, el arma y el cursor bloqueado volvieron, y la puerta se cerró.
5. Un cultista frente a la puerta abierta no detectó al Padre adentro; a 3.5 m, ya afuera, sí lo vio y atacó.
6. Un espíritu de prueba se quedó afuera (z −6.8) con la puerta abierta.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Dónde se guarda la partida? | En `partida.json`, dentro de la carpeta de datos del juego (`Application.persistentDataPath`), en formato JSON. |
| ¿Por qué se reaparece con 60 de vida? | Lo pide el GDD: castiga morir sin dejar al jugador sin opciones; si se guardó con más vida, se respeta. |
| ¿Qué pasa si se borra un objeto del juego y había uno guardado? | `PlayerPersistence` lo salta y deja un aviso en la consola; la partida carga igual. |

### 5.9 Encuentros, oleadas y dificultad
*Issue #27.*

**Qué hace.** Los cultistas no están todos desde el inicio: cada sección tiene zonas de encuentro. Cuando el Padre entra a una, aparece un grupo (2–3 en Xochimilco, 3–4 en la hacienda, 4–5 en el convento) que patrulla o embosca. Pasa una sola vez y nunca dentro del cuarto seguro. En el ritual llegan oleadas (3 de 3 en Xochimilco, 4 de 4 en el convento): cada una sale cuando se vence la anterior o, a lo más, 25 s después. Cada instancia es más difícil que la anterior: cultistas más rápidos, que pegan más fuerte y ven más lejos. Al morir, un cultista puede soltar materiales (sal, trapo, tela, casquillos, balas). La tabla completa está en el GDD §20.

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `InstanceDifficulty` | `Data/Difficulty/DIF_Instancia1..3` | Cuántos cultistas por encuentro, su `CultistTuning`, las oleadas y el botín. Una instancia más difícil es otro archivo con otros números. |
| `CultistTuning_I2`, `_I3` | `Data/Enemies` | Copias del ajuste del cultista con más velocidad, daño, vista y menos espera. |
| `CultistSpawner` | código | Crea un cultista con el ajuste de la instancia, su ruta, alerta si es emboscada y, al morir, tira el botín (`PickupItem`). |
| `Encounter` | zona con `BoxCollider` en el nivel | Cuando el Padre entra (revisando su posición), aparece el grupo una vez. Avisa con `Started` y `Cleared`. |
| `WaveSpawner` | objeto en la zona del ritual | `Begin`, `Stop` y los eventos `WaveStarted` y `AllWavesDefeated`, para el ritual (#34). |
| `CultistAI.SetTuning` | Cultista | Cambia su ajuste al aparecer. Un cultista que nace persiguiendo ya no se reinicia a patrullar. |

**Por qué así.** Los encuentros por guion (no aleatorios) hacen que cada partida sea justa y que el nivel se pueda diseñar: el GDD deja el "Director de ritmo" como deseable. La dificultad vive en datos para ajustarla en los playtests.

**Cómo se probó (Play Mode, `EnemyArena`, que tiene una zona de encuentro en el centro y un botón "Iniciar oleadas del ritual").**
- **Encuentro:** al entrar a la zona aparecieron 2 cultistas (un tiro de 2–3). Al vencerlos aparecieron 2 objetos de botín, y al volver a entrar no salieron más.
- **Oleadas:** con `Begin`, a los 2 s salió la oleada 1 (3 cultistas persiguiendo). Al vencerla salieron la 2 y la 3; al vencer la 3 terminaron (`Finished`).
- **Instancia 3:** un cultista creado con su dificultad usó `CultistTuning_I3` (daño 14, persecución 3.9 m/s) y siguió persiguiendo después de su `Start`.
- Consola sin errores.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Cómo se nota que cada instancia es más difícil? | Más cultistas por grupo, más rápidos, más daño y más oleadas (tabla del GDD §20). |
| ¿Por qué el encuentro no se repite? | Para que el jugador avance; si muere, reaparece en el cuarto seguro y lo que ya limpió no vuelve. |
| ¿Por qué las oleadas no esperan siempre a que mueras a todos? | Para que la tensión no baje: si el jugador se esconde, a los 25 s llega la siguiente. |

### 5.10 Objetos de fe y sus efectos
*Issue #31.*

**Qué hace cada objeto** (se usan con las teclas 1–4, GDD §14 y §18):
| Objeto | Cómo se usa | Efecto | Contra |
|---|---|---|---|
| Agua bendita | Se lanza hacia donde miras | Al romperse: 20 de daño a los espíritus en 3 m y los detiene 3 s. No daña humanos. | Espíritus |
| Molotov de mezcal | Se lanza | Fuego de 3 m: 15 de daño por segundo durante 5 s. No quema al Padre. | Cultistas |
| Línea de sal | Se pone en el suelo, de lado a lado frente al Padre | Durante 20 s ningún espíritu la cruza | Espíritus |
| Veladora | Se pone en el suelo | Luz durante 45 s; delata (revela) a los espíritus a 8 m | Utilidad |
| Copal | Se pone en el suelo | Humo que revela a los espíritus a 7 m durante 15 s (la Tzitzimime, fase 2) | Tzitzimime |
| Chancla bendita | Se equipa en lugar del machete | 15 a humanos y 30 a espíritus | Espíritus |
| Cruz de plata | Se equipa | Golpe normal de 10; manteniendo clic 1 s sale el golpe cargado (40 a espíritus), con barra "¡Cruz cargada!" | Charro Negro |

Usar otra vez la chancla o la cruz regresa el machete; si se tira, también. Las cantidades que el GDD no fija están en `docs/PENDIENTES_DISENO.md`.

**Cómo funciona.**
| Pieza | Qué hace |
|---|---|
| `ItemEffect` | Clase base (ScriptableObject) de "qué pasa al usar". Cada objeto apunta a uno en `Data/Items/Effects`. `Inventory.UseSlot` lo llama y gasta el objeto si el efecto lo pide (las armas no se gastan). |
| `ThrowEffect` + `ThrownFlask` | Lanzan un frasco con física (`Rigidbody`) que ignora el cuerpo del Padre; al chocar deja su efecto en el suelo. |
| `HolyWaterSplash` / `FireArea` | La salpicadura y el fuego: buscan vidas cercanas con `Physics.OverlapSphere` y les quitan vida. El fuego aplica el daño en pasos de 0.25 s. |
| `PlaceEffect` | Pone un objeto en el suelo frente al Padre, mirando hacia donde él mira; si no hay piso, no lo gasta. |
| `SaltLine` | Es un `ISpiritWard` como el círculo del rezo: si un espíritu entra a la franja, lo regresa del lado de donde venía. |
| `RevealArea` | Veladora y copal: cada medio segundo marca como revelados a los espíritus cercanos (`SpiritBody.Reveal`). |
| `EquipMeleeEffect` + `ItemUser` | Cambian el arma cuerpo a cuerpo (`PlayerCombat.SetWeapon`) y regresan al machete cuando toca. |
| `PlayerCombat` (cambio) | Armas con carga: mantener clic llena la barra y al soltar sale el golpe cargado; avisa con `ChargedHitLanded` (el Charro, #39, solo cuenta esos). |
| `SpiritBody` (cambio) | `Stun` (lo detiene) y `Reveal` (lo hace visible), con eventos para las IA de las entidades. |

**Por qué así.** Con un efecto por archivo, el inventario no tiene un `if` por cada objeto: el agua bendita y el molotov usan el mismo código de lanzar con distinto frasco. Y la línea de sal reutiliza las barreras del rezo, así que cualquier espíritu nuevo las respeta sin programar nada más.

**Cómo se probó (Play Mode, `EnemyArena`).**
- **Agua bendita:** un espíritu bajó de 60 a 40 y quedó detenido; un cultista junto a él siguió con 40.
- **Molotov:** un cultista en el fuego murió en 3 s (40 de vida); el Padre siguió con 100.
- **Línea de sal:** un espíritu que corría hacia el Padre se quedó del otro lado (a 0.6 m de la línea).
- **Veladora y copal:** revelaron a los espíritus cercanos.
- **Chancla:** un golpe le quitó 30 a un espíritu.
- **Cruz:** con el clic mantenido (simulado con el Input System), la barra mostró "¡Cruz cargada!" y al soltar el golpe cargado mató al espíritu (30 → 0). Al tirar la cruz volvió el machete.
- Consola sin errores.

### 5.11 Objetos clave, notas y recetas desbloqueables
*Issue #32.*

**Qué hace.** Cada instancia tiene 3 objetos clave (muñecas ofrenda, monedas del pacto o fragmentos de obsidiana). Se toman con F y no ocupan los 8 espacios: van aparte, como los materiales, para que el jugador nunca tenga que tirar una venda por una ofrenda. Al tomar uno aparece "Muñeca ofrenda (2/3)", y el inventario los lista. En el ancla, F coloca todos los que traigas; con los 3 aparece "Las ofrendas están completas" y empieza el ritual (#34). Las notas se leen con F en un papel en pantalla. La primera vez que lees una que enseña algo, aprendes su receta: "Receta nueva en el altar: cruz de plata".

![Nota](img/ui/nota.png)

**Si el Padre muere** (GDD §6), todo vuelve al último guardado sin que el nivel quede trabado:
- vuelven a aparecer en el mundo solo los objetos clave que tomó después de guardar;
- el ancla se vacía (el ritual se repite);
- las notas leídas y las recetas guardadas se conservan.

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `KeyItemBag` | Padre | Cuántos objetos clave lleva, cuáles del mundo ya tomó (por un id único, p. ej. `I1_Muneca3`) y qué notas leyó. Todo eso entra al guardado. |
| `KeyItemPickup` | cada objeto clave | No se destruye al tomarlo: se oculta mientras su id esté en la bolsa y reaparece si un guardado anterior ya no lo tiene. |
| `NoteDefinition` | `Data/Notes/NOTE_*` | Título, texto y la receta que enseña (si enseña una). |
| `NotePickup` + `NoteUI` | nota en el mundo + `PF_HUD` | Abre el papel en pantalla (la cámara y los controles se pausan, el juego no) y desbloquea la receta en el `RecipeBook`. |
| `Anchor` | ancla de la entidad | Recibe las ofrendas, muestra los modelos colocados y lanza `OfferingsComplete`. Se vacía con `PlayerRespawn.Respawned`. |
| `PlayerPersistence` (cambio) | Padre | Guarda y restaura objetos clave, ids tomados y notas leídas (`ItemDatabase` ahora también lista las notas). |

**Las notas de ahora** (textos cortos que #33 puede ampliar): en Xochimilco, 3 notas que dicen dónde están las ofrendas, que la sal detiene a la Llorona y para qué son las veladoras del ancla. Además, la que deja la Llorona enseña la cruz de plata, la de la hacienda la chancla bendita y la del convento el copal.

**Cómo se probó (Play Mode, `I1_Xochimilco`).**
1. Leer la nota abrió el papel y desactivó la cámara; la nota de la Llorona enseñó la cruz de plata y avisó.
2. Se tomaron las muñecas 1 y 2 (desaparecieron, "1/3" y "2/3") y se entró a la choza: se guardaron 2 muñecas, 2 ids y 1 nota.
3. Al salir se tomó la 3 y el Padre murió. Reapareció con 2 muñecas: la 3 volvió a su lugar y la 1 y la 2 no.
4. Retomó la 3 y en el ancla colocó las 3 (completa, evento lanzado, modelos visibles).
5. Al morir ahí, el ancla se vació y la muñeca 3 volvió al mundo para retomarla.

**Un error que se encontró en la prueba:** el cuarto seguro podía guardar en el mismo cuadro en que el Padre moría (teletransporte). Ahora `SafeRoom` nunca guarda a un Padre muerto.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Por qué los objetos clave no ocupan espacio? | Son de misión: si ocuparan espacio, el jugador podría tirarlos o quedarse sin lugar para curarse, y eso no aporta decisión, solo frustración. |
| ¿Cómo evitan que el nivel quede sin la tercera muñeca si mueres? | Cada muñeca tiene un id; al cargar, las que no están en la bolsa guardada vuelven a aparecer. |
| ¿Cómo se desbloquea una receta? | `NotePickup` llama a `RecipeBook.Unlock` la primera vez que se lee la nota; el altar muestra la receta desde ese momento. |

#### Textos del culto y del Padre (#33)

**Qué hay.** Todos los textos del juego están en `docs/TEXTOS.md`, para leerlos y revisarlos en un solo lugar.
- **8 notas del culto.** Cuentan la historia de los Hijos de la Estrella Negra y del Padre Ignacio, el sacerdote que casi los detuvo hace veinte años, y dan pistas de cómo vencer a cada entidad. Tres de ellas enseñan recetas. La octava, el *Sermón de la Estrella Negra* en las criptas del convento, revela el plan del culto.
- **Frases del Padre.** Van en subtítulos con «comillas» y son de dos tipos:
  - las que responden a lo que pasa: vida baja, primer rezo, reaparecer, primera vez en cada cuarto seguro, cada objeto clave, y el inicio y el final del ritual;
  - las que dice al llegar a un lugar: 4 por instancia, como el inicio, la chinampa de las muñecas, la capilla o las catacumbas.

![Subtítulo del Padre](img/ui/subtitulo_padre.png)

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `NoteDefinition` | `Data/Notes/NOTE_*` | El título y el texto de cada nota. |
| `PadreLines` | `Data/Textos/PadreLines.asset` | Las frases de cada momento. Cuando hay varias, se elige una al azar. |
| `PadreVoice` | `PF_Player` | Escucha eventos que ya existen (`Health.Changed`, `PlayerPrayer.Completed`, `PlayerRespawn.Respawned`, `SafeRoom.Saved`, `KeyItemBag.Changed` y `RitualController.StageChanged`) y muestra la frase en `SubtitleUI`. La vida baja habla como mucho una vez por minuto. Cada cuarto seguro habla solo la primera vez. Al cargar una partida no anuncia los objetos clave restaurados. |
| `SubtitleTrigger` | `Frases_Padre` en cada nivel | Una caja: la primera vez que el Padre entra, dice su frase. Revisa la posición cada cuadro, como los encuentros, así que no falla ni con teletransportes. |

Los textos se pasaron de `docs/TEXTOS.md` a Unity con un script, no a mano, para que no haya diferencias entre el documento y el juego. Si se apagan los subtítulos en Opciones, no se muestra ninguna frase.

**Cómo se probó (Play Mode).**
- En I1 se vieron, en orden:
  - la frase del inicio;
  - «Una ofrenda…» al tomar la primera muñeca;
  - «Todavía no, Señor…» al bajar a 25 de vida;
  - «Aquí no entran. Respira.» al entrar a la choza;
  - la frase de la isla.
- En el convento se vio la frase del inicio.
- Consola sin errores.

**Un error que salió en la prueba.** La referencia de `PadreVoice` a `PadreLines` quedaba vacía: el asset se había creado en el mismo script antes de cambiar de escena, y Unity lo descargó. Se reasignó, y la prueba se repitió hasta que salieron todas las frases.

### 5.12 Entidades: La Llorona, el Charro Negro y la Tzitzimime
*La Llorona: issue #35. El Charro Negro: #39. La Tzitzimime: #45.*

#### La Llorona (instancia 1)

**Qué hace.** La Llorona ronda los canales de Xochimilco. De lejos se la ve flotando sobre el agua. Cuando se acerca, la pantalla se deforma y pierde color, y aparece el subtítulo "(Se oye un llanto) ¡Ay, mis hijos!". Si el Padre pasa a menos de 12 m, lo persigue. Si lo alcanza, lo agarra 2 s: no puede moverse, pierde 15 de vida de golpe y luego 4 por segundo. Después ella se hunde en el agua y vuelve a salir 12 s más tarde, lejos de él.

Las armas no la matan (GDD §13: "se vence con crafteo y rezo"). Lo que sí funciona:
- la **línea de sal** y el **círculo de rezo**: no los puede cruzar;
- la luz de la **veladora**;
- el **agua bendita** o un golpe bendito (chancla, cruz).

Con cualquiera de ellos grita y se hunde. Solo se vence **completando el ritual** en el ancla. Durante el ritual siempre sabe dónde está el Padre, y cada agarre hace retroceder la barra un 10 %, porque el primer daño es de 15 (GDD P3). Al llenarse la barra se disuelve: se hunde y se encoge. Deja junto al ancla la nota que enseña la cruz de plata.

![La Llorona cerca](img/ui/llorona_presencia.png)

**Cómo funciona.** Es una máquina de estados, igual que el Cultista:

`Hidden` (bajo el agua) → `Stalk` (recorre los canales) → `Chase` (lo persigue) → `Grab` (lo agarra) → `Retreat` (vuelve al canal) → `Hidden`. Al final del ritual pasa a `Dissolved`.

| Pieza | Dónde | Qué hace |
|---|---|---|
| `LloronaEntity` | `PF_Llorona` | La máquina de estados. Escucha a `SpiritBody` (sal, rezo, agua bendita, veladora), a `Health` (golpes), a `RitualController.Completed` y a `PlayerRespawn.Respawned`. |
| `LloronaTuning` | `Data/Enemies/LloronaTuning.asset` | Todos sus números: velocidades (1.6 al acechar, 3.4 al perseguir), distancias (12 m para verlo, 22 m para perderlo), daño del agarre y tiempo bajo el agua. |
| `EntityPresence` | `PF_Llorona` | Mientras más cerca está, más peso le da a un Volume de posprocesado (`Art/VFX/VP_LloronaPresencia`: distorsión de lente, aberración cromática, viñeta y menos color). También sube el volumen de su llanto y muestra el subtítulo. Sirve igual para las otras entidades. |
| `Llorona_Canales` | `I1_Xochimilco` | 12 puntos sobre el agua. Va al que esté más cerca del Padre y reaparece en el más cercano que esté al menos a 15 m. |
| `Nota_Llorona` | junto al ancla | Empieza oculta; se muestra cuando ella se disuelve. |

Es un fantasma: se desliza en línea recta sobre el agua y la tierra, sin NavMesh. Así puede "recorrer los canales", donde el Padre no puede entrar. La choza es un cuarto seguro: no la deja entrar, y con el Padre adentro ella no sale del agua.

Para que la pantalla se deforme, la cámara del Padre ahora tiene activado el posprocesado (`PF_Player`).

**Cómo se probó (Play Mode, `I1_Xochimilco`).**
- Con el Padre en el embarcadero, ella salió del agua a 20 m. Se acercó por el canal y lo persiguió al estar a menos de 12 m. Lo agarró: la vida bajó de 100 a 77 (15 de golpe y el resto drenado) y la velocidad del Padre quedó en 0 durante el agarre. Luego se hundió.
- El peso de la distorsión subió de 0 a 0.93 mientras se acercaba y volvió a 0 al hundirse.
- Con el rezo, con el agua bendita y con una veladora colocada, en cada caso se hundió al instante.
- Al completar el ritual se disolvió (bajó 2 m y se ocultó), la distorsión volvió a 0 y apareció su nota.
- Consola sin errores.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Por qué no usa NavMesh como el Cultista? | Flota sobre el agua, y el NavMesh solo cubre la tierra. Moverla en línea recta es más simple y queda con la leyenda. |
| ¿Cómo sabe el ritual que el agarre es un golpe fuerte? | El agarre quita 15 de un solo golpe; `RitualController` escucha `Health.Damaged` y retrocede la barra con cualquier golpe de 15 o más. |
| ¿Por qué no se le puede matar? | El GDD dice que las entidades se vencen con crafteo y rezo. Si recibe daño, se cura y huye. |
| ¿Cómo se ve que está cerca? | `EntityPresence` cambia el peso de un Volume de posprocesado según la distancia, y muestra un subtítulo por si no hay sonido. |

##### Invisible, solo los ojos rojos (#148)

**Qué hace.** Mientras acecha o persigue al Padre, cada 15 a 30 s (al azar) la Llorona se vuelve invisible durante 7 s. De su cuerpo solo quedan dos ojos rojos que brillan en la niebla, a la altura de su cara. Al desaparecer se oye su llanto ("¡Ay, mis hijos!"): la versión lejana si está a más de 15 m y la cercana si está más cerca. Sigue moviéndose y puede agarrar al Padre; al agarrarlo, al hundirse o al disolverse vuelve a verse.

![Solo sus ojos en la niebla](img/ui/llorona_invisible.png)

**Cómo funciona.** Todo está en `LloronaEntity`:
- `BuildEyes()` crea una vez, al empezar, el objeto `OjosInvisible`. Son dos esferas pequeñas con el material `M_OjosLlorona` (rojo sin sombras, más brillante que 1 para que atraviese la niebla) y una luz roja tenue. Van pegadas al hueso de la cabeza del modelo, así que siguen sus movimientos.
- `UpdateInvisibility()` corre cada cuadro. Si ya pasó el tiempo y está en `Stalk` o `Chase`, llama a `SetInvisible(true)` y reproduce la llamada. Pasados 7 s, o si cambia a otro estado, la vuelve visible y sortea la próxima vez.
- `SetInvisible()` apaga solo los *renderers* y luces del cuerpo, no sus colisionadores: la sal, el rezo, el agua bendita y los golpes la siguen alcanzando.
- Los tiempos (`invisibleEvery`, `invisibleSeconds`) se ajustan en el Inspector de `PF_Llorona`.

**Cómo se probó (Play Mode, `I1_Xochimilco`).** Se puso al Padre a 12 m y se forzó la desaparición: el cuerpo quedó apagado y solo se veían los ojos (captura de arriba); ella lo persiguió y, al agarrarlo, volvió a verse. A 45 m se quedó invisible acechando y reapareció a los 7 s. Consola sin errores.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué no se desactiva el objeto entero? | Porque también se apagarían sus scripts y colisionadores: dejaría de moverse y de recibir sal o agua bendita. Solo se esconde lo que se dibuja. |
| ¿Por qué los ojos brillan tanto? | Su color tiene valores mayores que 1 (HDR); así la niebla no los apaga y el *bloom* les da halo. |
| ¿Por qué suena al desaparecer? | Para que el jugador sepa que sigue ahí aunque no la vea: cada acción importante tiene aviso visual o sonoro. |

##### Modelo nuevo (#179)

**Qué cambió.** La Llorona ahora es una mujer pálida de vestido blanco roto y cabello negro largo que le tapa la cara. Se hizo igual que el cultista nuevo (ver 5.4, "Modelo nuevo del cultista"): imagen de Gemini → TRELLIS → reducida a 6,000 caras en Blender → rig y animaciones en Mixamo → importada como **Humanoid**. Su código no cambió.

| Animación de Mixamo | Estado en `AC_Llorona` | Cuándo se ve |
|---|---|---|
| Crying | `Locomotion` (Speed 0) | Quieta, sollozando |
| Sad Walk (In Place) | `Locomotion` (Speed 0.8) | Acechando lenta y encorvada |
| Zombie Walk (In Place) | `Locomotion` (Speed 2) | Persiguiendo con los brazos al frente |
| Zombie Biting, Zombie Scream, Kneeling Down o Dying | `Grab`, `Scream`, `Vanish` | Listas en el controlador para cuando el código las dispare |

- **El modelo vive en `PF_Llorona/Visuals/Modelo`** y mide 1.8 m escalado ×1.1 (≈2 m), porque ella es más alta que un hombre (su cápsula mide 2.1 m).
- **Los ojos rojos siguieron funcionando sin tocar código:** `BuildEyes()` pide al Animator el hueso de la cabeza con `GetBoneTransform(HumanBodyBones.Head)`. Como el modelo nuevo también es Humanoid, Unity sabe cuál es (`mixamorig:Head`) y los ojos quedan sobre su cara.
- **Vanish de Mixamo se desplaza 2 m de lado:** a ese clip no se le hornea la posición en la pose, así que Unity descarta ese avance y ella se hunde en su lugar.

**Cómo se probó (Play Mode, `I1_Xochimilco`).** Se vio acechando en la orilla con la animación Sad Walk; con una cámara frente a su cara se forzó `SetInvisible(true)`: el cuerpo desapareció y los dos ojos quedaron justo donde estaba su rostro.

#### El Charro Negro (instancia 2)

**Qué hace.** El Charro trota detrás del Padre a 5 m/s, un poco más lento que correr (5.5). Cuando el Padre está a menos de 14 m, embiste: corre en línea recta a 12 m/s hacia donde estaba el Padre y sigue 8 m más. La embestida no gira, así que hacerse a un lado en el último momento la esquiva. Si lo alcanza, quita 25. Después se detiene 1.5 s para dar la vuelta.

- **La capilla:** no puede entrar (los cultistas sí); espera en la puerta.
- **Fase 1:** las armas no le hacen nada; un golpe bendito solo lo frena un momento (#158).
- **Fase final (GDD P2 y P8):** empieza cuando el Padre coloca las 3 monedas del pacto en el pedestal de la capilla. Entonces las 3 canaletas frente a la capilla aceptan agua bendita: con F y 1 agua bendita se llenan, brillan y duran 20 s. Si el Charro embiste y cruza una canaleta llena, queda débil 4 s: se detiene, brilla y aparece "¡El Charro está débil! Golpéalo con la cruz cargada".
- **Cómo se vence:** un golpe cargado de la cruz de plata mientras está débil cuenta como 1 de 3. Con el tercero se disuelve, el portón se abre ("¡Corre al portón!") y el Padre huye a pie hasta la salida.
- **Si el Padre muere:** vuelve la fase 1. Las monedas regresan al mundo, los golpes se reinician y las canaletas se vacían.

![Charro débil sobre la canaleta](img/ui/charro_debil.png)

**Cómo funciona.** También es una máquina de estados:

`Chase` (lo persigue) → `Charge` (embiste) → `Recover` (se detiene) → `Chase`. Si cruza el agua bendita: `Weakened` (débil). Con la vida en 0: `Dissolved` (#158; antes, 3 golpes de cruz). Si el Padre está muerto, en el cuarto seguro o lleva 4 s en la capilla: `Idle` (vuelve a su sitio; #154).

| Pieza | Dónde | Qué hace |
|---|---|---|
| `CharroNegroEntity` | `PF_Charro` | La máquina de estados. Usa NavMeshAgent (va a caballo por tierra). Escucha `PlayerCombat.ChargedHitLanded` (solo la cruz se carga), `Anchor.OfferingsComplete` del pedestal y `PlayerRespawn.Respawned`. |
| `CharroTuning` | `Data/Enemies/CharroTuning.asset` | Velocidades, distancia de embestida, daño, segundos débil y golpes necesarios. |
| `HolyWaterChannel` | cada canaleta | F + 1 agua bendita la llena 20 s (el brillo se apaga en los últimos 3 s). `Crossed` revisa si el Charro pasó por encima en este cuadro. |
| `SpiritBarrier` | capilla | Zona que los espíritus no pueden pisar; a la gente no la afecta. Es otra "barrera" como el círculo de rezo y la sal, así que `SpiritBody` lo saca sin código nuevo. |
| `Anchor` (reutilizado) | pedestal | El mismo script del ancla de la Llorona, pero pidiendo monedas del pacto. |
| `Door` (cambio) | portón | Ahora puede estar con candado (`locked`): F dice "Cerrado" hasta que el Charro se disuelve. |

**Escena de prueba:** `Scenes/Test/CharroArena`. Tiene un campo de 70 × 70 m con:
- la capilla y su pedestal;
- 3 canaletas;
- 3 monedas;
- el cuarto seguro;
- el portón y la salida;
- agua bendita y cruz junto al inicio.

El nivel real de la hacienda es #40.

**Cómo se probó (Play Mode, `CharroArena`).**
- Persiguió al Padre a ~5 m/s. Al estar cerca, embistió y le quitó 25.
- Con el Padre dentro de la capilla, se quedó parado en la puerta (0, 14) y no entró.
- Antes de las monedas, la canaleta respondió "Coloca primero las monedas…" y no gastó agua bendita. Después, se llenó y gastó 1.
- Al cruzar la canaleta llena quedó débil. Tres golpes cargados con la cruz (con el ataque real de `PlayerCombat`) lo disolvieron: el portón se abrió y la salida marcó `Done`.
- Si se quedaba parado sobre la canaleta, la siguiente embestida ya no lo debilitaba: cada golpe pide un cruce nuevo.
- Al morir con 1 golpe dado: golpes = 0, pedestal vacío, canaletas cerradas.
- Consola sin errores.

**Errores que se encontraron en la prueba.**
- Con el Editor en segundo plano (pocos cuadros por segundo), el caballo a 12 m/s "saltaba" la canaleta de 1 m sin tocarla. Ahora `Crossed` revisa todo el tramo que avanzó en el cuadro, no solo dónde terminó.
- Tras un golpe, el Charro quedaba sobre el agua y su siguiente embestida lo debilitaba al instante, así que los 3 golpes salían seguidos. Ahora solo cuenta una embestida que empieza fuera de la canaleta.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Por qué el Charro usa NavMesh y la Llorona no? | Él va a caballo por tierra y debe rodear la capilla y los muros; ella flota sobre el agua. |
| ¿Cómo se sabe que el golpe fue con la cruz cargada? | `PlayerCombat` lanza `ChargedHitLanded` solo con golpes cargados, y la cruz es la única arma que carga. El Charro además revisa que esté débil. |
| ¿Por qué no entra a la capilla? | La capilla tiene un `SpiritBarrier`; `SpiritBody` lo saca de cualquier barrera, igual que del círculo de rezo. |
| ¿Cómo se puede esquivar la embestida? | Apunta a donde estaba el Padre y no gira durante la carrera; basta con moverse de lado. |

##### El Charro invisible y provocado (#166)

**Qué hace.**
- **Se vuelve invisible a ratos.** Mientras trota detrás del Padre o embiste, cada 15 a 30 s el Charro y su caballo desaparecen 6 s.
  - Solo quedan **los ojos rojos del jinete y los del caballo**, brillando en la niebla.
  - Al desaparecer relincha, y los cascos se siguen oyendo: el jugador sabe por dónde viene aunque no lo vea.
  - Débil (tras la canaleta) siempre se ve, porque hay que apuntarle con la cruz.
- **Persigue a quien le dispara.** Si el Padre le pega o le dispara, aunque sea con bala normal que no le hace daño y desde lejos (hasta 80 m), lo persigue 15 s **aunque esté fuera de su terreno y sin la tregua** del cuarto seguro.

**Cómo funciona (`CharroNegroEntity`).**
- **Los ojos:** `BuildEyes()` pone dos esferas con el material `M_OjosLlorona` en el hueso de la cabeza del jinete (`riderHead`) y otras dos en el del caballo (`horseHead`), así siguen la animación. También pone una luz roja tenue.
- **La invisibilidad:** `UpdateInvisibility()` funciona igual que en la Llorona (#148). `SetInvisible()` apaga solo los *renderers*: el Charro sigue chocando, embistiendo y recibiendo golpes.
- **El disparo:** al escuchar `PlayerShotgun.Fired`, el Charro lanza un rayo desde la cámara. Si el rayo lo toca, llama a `Provoke()`; cualquier golpe recibido también lo provoca.
- **Provocado:** mientras dure, `PlayerHuntable()` ignora el terreno, y en `Idle` sale de inmediato sin esperar la tregua.
- **Ajustes:** los tiempos están en `CharroTuning` (`invisibleEvery`, `invisibleSeconds`, `provokedSeconds`).

**Prueba (Play Mode, `I2_Hacienda`).**
- **Invisible:** persiguiendo al Padre, se volvió invisible (las partes del cuerpo quedaron apagadas) y se veían los dos pares de ojos rojos. Al dejar de perseguir volvió a verse.
- **Provocado:** con el Padre fuera de su terreno a 45 m, el Charro estaba quieto en `Idle`. Un disparo de pistola con bala normal lo hizo perseguir al instante: en 6 s pasó de 45 a 16 m.
- **Con una barda en medio:** el disparo pegó en la barda y el Charro no se enteró, como debe ser.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué se enoja con una bala que no le hace daño? | Porque el jugador espera que un disparo tenga consecuencia. Si pudiera dispararle gratis desde lejos, el Charro se sentiría como un objeto. |
| ¿Cómo sabe que le disparaste a él? | Lanza un rayo en la misma dirección del disparo (`Physics.Raycast` desde la cámara) y revisa si lo primero que toca es él. |

##### Modelos nuevos del Charro y su caballo (#188)

**Qué cambió.** El Charro ahora es un esqueleto con traje de charro negro bordado en plata, sombrero ancho y ojos rojos. Su caballo es un corcel negro con montura. Los dos salieron de imágenes de Gemini pasadas por TRELLIS (fuentes: `Tools/Modelos/charro_trellis.glb` y `caballo_trellis.glb`) y tienen **2,000 caras** cada uno. Su código no cambió.

- **El jinete: rig de Mixamo, animaciones nuestras.** A `Charro/charro.fbx` Mixamo solo le puso el esqueleto. Sus animaciones a caballo (RideIdle, RideGallop, Offer, Dissolve) siguen saliendo de `ent_charro.fbx`: los dos son **Humanoid**, así que Unity las traduce al esqueleto nuevo. Va colgado del mismo hueso `Saddle` del caballo que antes.
- **El caballo: sin Mixamo.** Mixamo solo sabe riguear personajes de dos piernas. `Tools/Blender/caballo_trellis.py` corre el mismo `ent_caballo.py` (esqueleto de 4 patas, cuello y cola, y sus animaciones Idle, Gallop, Charge, Hit y Dissolve) pero, justo antes de pegar la malla, cambia el cuerpo de Blender por el de TRELLIS:
  1. lo reduce a 2,000 caras y lo voltea para que mire hacia donde mira el esqueleto;
  2. lo estira a la caja del cuerpo anterior, para que patas, cuello y cola caigan sobre sus huesos;
  3. pega cada vértice a sus **dos huesos más cercanos**, con más peso al más cercano (1/distancia⁴). Es la misma idea del "skin automático".
- **Mismo archivo, mismos nombres de huesos:** se exporta otra vez como `ent_caballo.fbx`. Por eso `PF_Charro`, el hueso `Saddle` donde va el jinete, `AC_Caballo` y los ojos del caballo (#166) siguieron funcionando sin tocarlos. La textura va en `Caballo/T_Caballo.png` con el material `M_Caballo`.

**Prueba.** En una escena de prueba se vio al Charro sentado en la montura con las riendas, quieto y al galope. En Play Mode (`I2_Hacienda`) el caballo reprodujo `Idle` y el jinete `RideIdle`. Al forzar la invisibilidad quedaron solo los ojos del jinete y los del caballo, cada par sobre su cabeza. Sin errores.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué el caballo no usa Mixamo? | Mixamo solo hace rig de personajes de dos piernas (humanoides). Un caballo tiene 4 patas, cuello largo y cola, así que se usó el esqueleto propio que ya teníamos. |
| ¿Qué son los "pesos" de un vértice? | Cuánto sigue cada vértice a cada hueso. Uno en la rodilla sigue mitad al muslo y mitad a la pierna, para que doble suave. |

##### Ajustes del playtest: cuerpos, hordas lejanas, susto, metralleta y arma inicial (#164)

**Qué cambió y por qué.**
- **Los cuerpos desaparecen.** Un cultista muerto se queda 6 s en el suelo y luego se hunde en 2 s y se borra. Con las hordas se juntaban decenas de cuerpos que estorbaban y costaban rendimiento. Lo hace `DeathAnimation.SinkAndRemove()`.
- **Las hordas salen lejos y sin que las veas.** Los puntos de horda ahora están a 40–60 m de la pelea, con un camino caminable hasta ella.
  - Al empezar cada oleada, `WaveSpawner.HiddenPoint()` escoge el primer punto que el Padre **no ve**: fuera de la pantalla, o detrás de una pared o del terreno (un `Physics.Linecast` desde la cámara).
  - Si los ve todos, usa el más lejano. Así la horda se oye y se ve llegar corriendo, en vez de aparecer de la nada a su lado.
  - En la huida de la hacienda ningún punto está del lado del portón: la horda siempre viene por detrás.
- **El susto sale siempre.** Antes estaba apagado a propósito durante el ritual de la Llorona y en la fase final del Charro, que es justo cuando más atrapan al Padre. Ahora sale cada vez que la Llorona lo agarra o el Charro lo atropella. Los 8 s de espera de `JumpscareUI` evitan que se repita sin parar.
- **La metralleta recarga en 1.2 s** (antes 2.2), en `WPN_Metralleta`.
- **Se empieza siempre con machete.** Con la escopeta y casi sin munición no se podía hacer nada antes del primer cuarto seguro. La escopeta ahora espera en la mesa de ese cuarto (`StarterWeaponPickup`).

**Prueba (Play Mode, `I2_Hacienda`).**
- **Arma inicial:** el Padre empezó solo con el machete, y la escopeta quedó para la mesa.
- **Horda:** en la fase final, la oleada salió a unos 60 m, por el sur, fuera de la vista, y llegó corriendo a 5 m/s.
- **Cuerpos:** el cuerpo de un cultista muerto desapareció de la escena a los 8 s.
- **Susto:** el código se probó disparándolo en juego: la cara del Charro llena la pantalla.

| Pregunta | Respuesta |
|---|---|
| ¿Cómo sabe el juego si el Padre ve un punto? | Lo convierte a coordenadas de pantalla (`WorldToViewportPoint`). Si cae dentro de la pantalla, traza una línea desde la cámara: si algo la corta, el punto está tapado. |
| ¿Por qué hundir el cuerpo y no borrarlo de golpe? | Si desapareciera de golpe se notaría el corte. Hundirse se ve natural y además deja ver la muerte. |

##### Hordas en las peleas finales y huida con flecha (#162)

**Qué hace.**
- **En las tres peleas finales llegan hordas de cultistas:** el ritual de la Llorona, el de la Tzitzimime y la fase final del Charro.
  - **De una sola dirección:** todos salen juntos del mismo punto, en filas de 3, como una horda.
  - **Corriendo:** van a 1.35 veces su velocidad normal de persecución (unos 4.7 m/s en Xochimilco, 5.0 en la hacienda y 5.3 en el convento), apenas menos que el Padre corriendo (5.5).
  - **Sin perderlo:** siempre saben dónde está el Padre. Al cuarto seguro no entran.
  - **Cuántos:** Llorona, 4 oleadas de 6. Charro, 4 de 5, desde el oeste, por el frente de la capilla. Tzitzimime, 5 de 7.
- **La huida de la hacienda:** al disolverse el Charro, sale de detrás de la capilla una horda de 3 oleadas de 8, una cada 12 s.
  - **La flecha:** una **flecha dorada luminosa** flota en el suelo unos metros delante del Padre y apunta el camino hacia la salida. Sigue el camino real: gira en las esquinas y rodea las paredes.
  - **Si muere en la huida:** reaparece en el cuarto seguro, la horda vieja desaparece y sale una nueva.

![Flecha de la huida](img/ui/flecha_huida.png)

**Cómo funciona.**
- **`WaveSpawner`:** con `singleDirection`, toda la oleada sale del primer punto de la lista, acomodada en filas detrás de él. A cada cultista le llama `MakeHorde(runMultiplier)`.
  - Para la huida, `waveCountOverride`, `waveSizeOverride` y `secondsBetweenOverride` reemplazan los números de la dificultad.
- **`CultistAI.MakeHorde`:** lo vuelve "implacable" (siempre cuenta como que oye al Padre, así que nunca pasa a buscar ni a regresar) y multiplica su velocidad de persecución.
- **`CharroNegroEntity`:** al empezar la fase final llama a `waves.Begin()`; al disolverse, a `Stop()`. Cada vez que el Padre muere, la horda se borra con `ResetWaves()`.
- **`EscapeRun`:** escucha `Defeated` del Charro. Entonces arranca la horda de la huida y muestra la `GuideArrow`. Si el Padre reaparece, reinicia la horda.
- **`GuideArrow`:** cada 0.25 s pide al NavMesh el camino del Padre a la salida (`NavMesh.CalculatePath`). Recorre 3.5 m de ese camino y pone ahí la flecha, apuntando a la siguiente esquina.
  - La flecha es una malla plana creada por código, con el material `M_FlechaGuia` (dorado más brillante que 1, para que el *bloom* le dé halo) y una luz cálida.
- **Los números de cada horda:** están en `DIF_Instancia1/2/3` y en el objeto `Huida` de la hacienda.

**Prueba (Play Mode).**
- **Hacienda, fase final:** salieron 5 cultistas juntos del oeste, todos persiguiendo a 5.0.
- **Hacienda, al vencer al Charro:** aparecieron la flecha y una horda de 8 desde el noreste. Con el Padre quieto, la horda lo mató en unos segundos: hay presión de verdad.
- **Hacienda, al reaparecer:** se borraron los 16 cultistas que había y salió una horda nueva de 8.
- **La flecha:** apuntó en la dirección del camino a la salida (captura).
- **Xochimilco y convento:** al iniciar las oleadas, 6 cultistas (a 4.7) y 7 (a 5.3) salieron de un solo punto, todos persiguiendo.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué de una sola dirección? | Así el jugador puede leer la amenaza y prepararse: ve de dónde vienen, se pone de frente o usa una línea de sal. Si salieran de todos lados, sería caótico y no se podría planear. |
| ¿Por qué la flecha sigue el NavMesh y no apunta directo a la salida? | Una línea recta atravesaría muros. El NavMesh da el camino que de verdad se puede caminar. |
| ¿No es demasiado difícil? | Los cultistas van un poco más lento que el Padre corriendo, así que con resistencia se escapa. Los números están en assets y se ajustan en el playtest. |

##### Barra de vida y daño bendito (#158)

**Qué hace.**
- **Ya no es solo la cruz.** En la fase final, después de colocar las monedas, aparece arriba la barra **«Charro Negro»** con 360 de vida.
- **Qué le baja vida:** solo lo **bendito**:
  - las balas de sal de cualquier arma;
  - el agua bendita;
  - la cruz de plata, la chancla y el martillo;
  - **cualquier arma**, incluso el machete o las balas normales, mientras dura el escudo del rezo (10 s).
- **Qué no le hace nada:** las balas normales y el machete sin rezo, igual que con la Llorona y la Tzitzimime.
- **La cruz sigue siendo lo mejor.** Cuando cruza una canaleta llena queda **débil 4 s** y recibe el **triple**. Un cruzazo cargado le quita entonces 120: con 3, se disuelve. Un tiro de escopeta con sal le quita 18, o 54 si está débil.
- **Antes de colocar las monedas no se le puede vencer.** Un golpe bendito solo lo frena 1.2 s. Así no se salta el reto del pedestal y las canaletas.
- **Las botellas en la canaleta.** Una botella de agua bendita que pasa por encima de una canaleta abierta cae en ella y la llena. El tiro hace un arco: antes pasaba por encima de la canaleta y caía 4 o 5 m más allá.

**Cómo funciona.**
- **`Health.TakeDamage(cantidad, bendito)`:** guarda en `LastHitBlessed` si el golpe fue bendito. Así lo marca cada arma:
  - `PlayerShotgun`: bendito si la bala es de sal o si hay escudo;
  - `PlayerCombat`: bendito si el arma tiene `blessed` (cruz, chancla, martillo) o si hay escudo;
  - `HolyWaterSplash`: siempre bendito.
- **`CharroNegroEntity.OnHurt`:**
  - Si el golpe no es bendito, o aún no es la fase final, se cura lo que perdió.
  - Si está débil, aplica el daño extra (×`weakDamageMultiplier`). La bandera `addingWeakBonus` evita que ese daño extra se multiplique otra vez.
  - Al llegar a 0, se disuelve.
- **La barra:** es la misma `RitualBarUI` de los otros niveles; la hacienda no tiene ritual. `SetTitle("Charro Negro")` le cambia el título.
- **Las botellas:** `ThrownFlask.Update` le pregunta a cada canaleta `Catches(posición)`. Si la botella va por encima de la canaleta, a menos de 2 m del borde, se rompe ahí.

**Prueba (Play Mode, `I2_Hacienda`).**
- **Antes de las monedas:** sal y daño normal → la vida siguió en 360.
- **En la fase final:** la barra apareció. La sal le bajó la vida de 360 a 342; un golpe normal no le hizo nada.
- **Débil:** un cruzazo cargado lo bajó de 342 a 222. Con 2 más llegó a 0, se disolvió y la barra se ocultó.
- **Disparo real:** con la escopeta cargada de sal a 5 m, 360 → 342.
- **Botellas reales:** lanzadas desde la puerta de la capilla a la canaleta de enfrente, con tres inclinaciones distintas. Las tres la llenaron; antes caían 4 m más allá.

| Pregunta | Respuesta |
|---|---|
| ¿Cómo sabe el Charro si el golpe fue bendito? | Cada arma lo dice al hacer daño (`TakeDamage(daño, bendito)`) y `Health` lo guarda en `LastHitBlessed`. El Charro lo lee al recibir el golpe. |
| ¿Por qué no se le puede matar antes de las monedas? | Porque el reto del nivel es el pedestal y las canaletas. Si bastaran 20 tiros de sal, nadie haría el resto. |
| ¿Por qué el rezo vuelve bendita cualquier arma? | Para que el rezo sirva en la pelea y el jugador sin balas de sal tenga una salida, con el costo de los 20 s de enfriamiento. |

##### Monedas que no se pierden, pila sin límite y canaletas a botellazos (#156)

**Qué pasaba.** En el playtest pasaron dos cosas:
- **Las monedas desaparecían.** Jesús colocó las monedas, entró al cuarto seguro (se guardó la partida) y luego reinició. Las monedas desaparecieron: ni estaban en su bolsa ni en el mapa.
- **La pila se agotaba.** Daba solo 3 aguas benditas. Con una canaleta fallada, la pelea ya no se podía terminar.

**Qué hace ahora.**
- **Las ofrendas vuelven.** Al reiniciar o morir, el pedestal se vacía y las ofrendas que tenía vuelven a la bolsa del Padre. Solo hay que volver a colocarlas con F. Sirve igual para las muñecas, las monedas y los fragmentos.
- **La pila no se acaba.** Da agua bendita las veces que haga falta; el único límite es el espacio del inventario.
- **Las canaletas también se llenan a botellazos.** Además de F junto a la canaleta, sirve lanzar una botella de agua bendita (teclas 1–4): si se rompe dentro de la canaleta o a 1.5 m o menos, la llena. Una botella llena una sola canaleta, y solo después de colocar las monedas.

**Cómo funciona.**
- **Por qué se perdían:** el guardado recuerda qué monedas del mapa ya se recogieron (`KeyItemBag.Collected`) y cuántas lleva el Padre. Si se guardó después de colocarlas, la partida decía "recogidas: 3, en la bolsa: 0". Al reiniciar, el pedestal se vaciaba y las 3 monedas quedaban en ningún lado.
- **`Anchor.ResetOfferings()`:** corre después de cargar la partida. Cuenta las monedas del mapa ya recogidas y le devuelve a la bolsa las que no están en ella (`KeyItemBag.Return`). Si la partida ya las tenía en la bolsa, la cuenta da 0 y no se duplican.
- **`HolyWaterFont`:** ya no lleva cuenta de usos.
- **`HolyWaterSplash`:** al romperse, le pregunta a cada canaleta `TryFillFromSplash(punto, 1.5 m)`. Usa `Bounds.SqrDistance` para medir la distancia a la caja de la canaleta.

**Prueba (Play Mode, `I2_Hacienda`).**
- **El caso del error:** se recogieron y colocaron las 3 monedas, se entró al cuarto seguro (guardado: 3 recogidas, 0 en la bolsa) y se reinició. Volvieron 3 monedas a la bolsa, el pedestal quedó en 0 y las canaletas se bloquearon otra vez.
- **Guardando con las monedas en la bolsa:** al colocarlas y reiniciar quedaron 3, no 6.
- **La pila:** dio 6 aguas seguidas.
- **Las botellas:** una botella rota en la canaleta del centro la llenó; otra a 5 m de las canaletas no llenó ninguna.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué devolverlas a la bolsa y no al mapa? | Ya las había encontrado: obligarlo a buscarlas otra vez después de morir sería castigo doble. Volver a colocarlas es rápido. |
| ¿No se vuelve muy fácil con agua ilimitada? | El reto es que el Charro cruce la canaleta mientras está llena (dura 20 s) y pegarle con la cruz cargada en 4 s. El agua solo evita quedarse atorado sin salida. |

##### Ya no acampa el cuarto seguro ni la capilla (#154)

**Qué pasaba.** En el playtest, el Charro se quedaba parado en la puerta de la capilla esperando al Padre. Cuando el Padre salía del cuarto seguro, el Charro lo veía de inmediato y lo atropellaba. No había forma de escapar.

**Qué hace ahora.**
- **En la capilla o en un círculo de rezo:** si el Padre está en un lugar al que el Charro no puede entrar, el Charro espera en la orilla **4 s**. Después se rinde y vuelve a su sitio, al este de la hacienda.
- **Al salir de un refugio:** cuando el Padre sale del cuarto seguro, de la capilla o del círculo, hay **8 s de tregua** antes de que el Charro vuelva a cazar. El Charro sale desde su sitio, a unos 30 m, y trota más lento de lo que corre el Padre, así que da tiempo de moverse.

**Cómo funciona (`CharroNegroEntity`).**
- **`edgeSince`:** guarda desde cuándo espera en la orilla. Cuando pasan `maxEdgeWaitSeconds`, el Charro llama a `GoHome()`, que pasa a `Idle` y lo manda a su sitio.
- **`huntAfter`:** en `Idle`, mientras el Padre sigue refugiado (cuarto seguro o `SpiritWards`), se recorre a "ahora + `refugeGraceSeconds`". Por eso la tregua cuenta desde que el Padre sale.
- **Ajustes:** los dos tiempos están en `CharroTuning` y se pueden cambiar en el playtest sin tocar código.

**Prueba (Play Mode, `I2_Hacienda`).**
- **Capilla:** con el Charro persiguiendo, el Padre entró a la capilla. El Charro esperó en la puerta unos 4 s (de `Chase` pasó a `Idle`) y se fue a su sitio. Al salir el Padre, siguió en `Idle` 8 s y luego volvió a perseguirlo.
- **Cuarto seguro:** pasó lo mismo con el cuarto seguro: 8 s quieto tras salir el Padre.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué no se queda esperando para siempre? | Porque el jugador quedaría atrapado. Un enemigo debe dar presión, no dejar sin salida. |
| ¿Por qué la tregua cuenta desde que sale y no desde que entra? | Mientras sigue adentro, `huntAfter` se vuelve a poner en "ahora + 8 s" cada cuadro. Así siempre tiene 8 s completos al salir, sin importar cuánto tiempo estuvo dentro. |

#### La Tzitzimime (instancia 3, jefe final)

**Qué hace.** Sigue la barra del mismo ritual de la Llorona (`RitualController`), en tres fases:

1. **Fase 1:** se colocan los 3 fragmentos de obsidiana en el ancla y se reza con R. Solo llegan oleadas de cultistas (tabla de la instancia 3: 4 oleadas de 4).
2. **Fase 2, a la mitad de la barra:** aparece colgada del techo de la catacumba, invisible ("Algo se arrastra por el techo… Revélala con copal"). Sigue al Padre por arriba y cada 7 s ataca un área: primero aparece un círculo rojo en el piso y 1.5 s después golpea con 20. Si el Padre sale del círculo a tiempo, no le pasa nada; si no, el golpe hace retroceder la barra.
   - La barra **no avanza** mientras ella es invisible ("La barra no avanza: usa copal para revelarla").
   - Con el humo del copal queda revelada 15 s y la barra avanza normal.
   - Si además la alumbra con la linterna, avanza al doble: "luz y rezo" (GDD P9).
3. **Fase 3, barra llena:** baja al piso en su forma final, con brillo rojo, y camina tras el Padre atacando cada 4 s mientras él huye a la salida. Llegar a la salida termina la campaña y muestra la victoria final (#48).

Las armas no la dañan. Si el Padre muere, ella vuelve a dormir y el ritual empieza de nuevo.

![Tzitzimime revelada en el techo](img/ui/tzitzimime_revelada.png)

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `TzitzimimeEntity` | `PF_Tzitzimime` | Estados `Dormant` → `Ceiling` → `FinalForm`. Lee el avance del ritual para pasar a la fase 2 y le dice a la barra qué tan rápido llenarse. Escucha `RitualController.Completed` y `PlayerRespawn.Respawned`. |
| `TzitzimimeTuning` | `Data/Enemies/TzitzimimeTuning.asset` | Dónde empieza la fase 2 (50 %), velocidades de llenado, altura del techo, ataques (cada 7 s / 4 s, 1.5 s de aviso, 3 m, 20 de daño) y velocidad en la huida. |
| `RitualController.FillMultiplier` (cambio) | ritual | Multiplica la velocidad de la barra. Vale 1 normalmente; la Tzitzimime lo pone en 0, 1 o 2. |
| `Flashlight.Illuminates` (nuevo) | linterna | Dice si un objeto está dentro del haz: distancia, ángulo del cono y que no haya pared en medio. |
| Copal (ya existía, #31) | `PF_HumoCopal` | Revela espíritus 15 s (`SpiritBody.Reveal`). |

Mientras está en el techo cuelga de cabeza: el modelo se gira 180°.

**Escena de prueba:** `Scenes/Test/TzitzimimeArena`. Es una catacumba de 24 × 20 m con techo a 5 m, antorchas, el ancla y las oleadas. También tiene:
- 3 fragmentos de obsidiana, copal y agua bendita;
- el cuarto seguro;
- la salida.

El nivel real del convento es #46.

**Cómo se probó (Play Mode, `TzitzimimeArena`).**
- **Fase 1:** con las ofrendas colocadas y R mantenida (simulada), la barra llegó a 0.5 y apareció en el techo.
- **Barra detenida:** sin copal, la barra se quedó fija en 0.51.
- **Ataque:** el círculo rojo apareció sobre el Padre; él no se movió, perdió 20 y la barra bajó a 0.41. En otro ataque se movió 3.6 m durante el aviso y no perdió vida.
- **Copal y linterna:** con copal el multiplicador pasó a 1; con la linterna apuntándole, a 2; al apagarla volvió a 1.
- **Fase 3:** con la barra llena bajó al piso y siguió al Padre (atacándolo una vez) hasta la salida, que marcó `Done`.
- **Muerte:** al morir en la fase 2 volvió a `Dormant`, con la barra en 0 y el multiplicador en 1.
- Consola sin errores. Las oleadas se apagaron en esta prueba porque ya se probaron en #34.

**Errores que se encontraron en la prueba.**
- De pie en el techo, desde abajo solo se le veían los pies. Ahora cuelga de cabeza.
- La linterna nunca "la alumbraba": el rayo para revisar paredes chocaba con su propio cuerpo. Ahora `Illuminates` acepta que lo primero que toque el rayo sea ella misma.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Cómo se "daña" con luz y rezo si no tiene vida? | Su "vida" es la barra del ritual: el rezo la llena, la luz la llena más rápido, y sin copal no se llena. |
| ¿Por qué no se reutilizó el código de la Llorona? | Comparten piezas (`SpiritBody`, `RitualController`, `EntityPresence`), pero cada entidad tiene fases distintas según el GDD. Un script por entidad es más fácil de explicar que uno lleno de condiciones. |
| ¿Cómo se esquiva el ataque? | El círculo rojo avisa 1.5 s antes; basta con salir de él. |

##### Solo sus ojos (#168)

**Qué hace.**
- **En el techo:** mientras es invisible (antes del copal), ahora se ven **sus dos ojos rojos** y un resplandor rojo en el techo. Así el jugador sabe dónde está, pero la barra sigue sin avanzar hasta revelarla con copal.
- **En la forma final:** durante la huida, cada 15 a 30 s desaparece 6 s con un chillido. Sigue caminando y atacando, pero solo se ven sus ojos.

![Ojos en el techo y en la forma final](img/ui/tzitzimime_ojos.png)

**Cómo funciona (`TzitzimimeEntity`).**
- **Los ojos:** `BuildEyes()` crea los ojos como objeto aparte, `OjosInvisible`, porque en el techo el modelo entero se apaga con `SetActive`. En `LateUpdate` copian la posición del hueso de la cabeza (`head`) después de la animación, así que siguen a la Tzitzimime aunque esté de cabeza.
- **En la forma final:** `UpdateVanish()` funciona igual que en la Llorona y el Charro. Apaga solo los *renderers* y la luz final.
- **Ajustes:** los tiempos están en `TzitzimimeTuning` (`invisibleEvery`, `invisibleSeconds`).

**Prueba (Play Mode, `I3_Convento`).**
- **En el techo:** sin copal, el cuerpo quedó apagado y los ojos encendidos (captura izquierda).
- **En la forma final:** al forzar la desaparición, se vieron solo los ojos (captura derecha). A los 6 s el cuerpo volvió y los ojos se apagaron.

| Pregunta | Respuesta |
|---|---|
| ¿Ver los ojos no hace inútil el copal? | No: el copal sigue siendo lo único que la revela y deja avanzar la barra. Los ojos solo dicen dónde está, para que el jugador sepa a dónde lanzarlo. |

##### Modelo nuevo y animaciones conectadas (#186)

**Qué cambió.** La Tzitzimime ahora es un demonio esquelético de piel negra, cráneo agrietado, penacho de plumas negras y rojas, falda con calaveras y ojos en rodillas y codos. Salió de una imagen de Gemini pasada por TRELLIS (fuente: `Tools/Modelos/tzitzimime_trellis.glb`), se redujo a **2,000 caras** con `Tools/Blender/preparar_mixamo.py` y en Mixamo se le puso **solo el esqueleto** (65 huesos), sin animaciones de su biblioteca.

- **Sus animaciones son las nuestras:** CeilingCrawl, CeilingAttack, Reveal, FinalIdle, FinalAttack y Defeat siguen saliendo de `ent_tzitzimime.fbx`. Las dos versiones son **Humanoid**, así que Unity traduce cada clip del esqueleto viejo al nuevo (*retargeting*): sabe que "la cabeza" de uno es `mixamorig:Head` en el otro.
- **Se encontró y corrigió un error viejo:** el `Animator` del prefab no tenía controlador y `TzitzimimeEntity` nunca le hablaba, así que en el juego la Tzitzimime **no se animaba**. Ahora el prefab usa `AC_Tzitzimime` y el código lo maneja:

| Momento en el código | Lo que le dice al Animator |
|---|---|
| `Enter(State)` y cada cuadro revelada en el techo | `OnCeiling` = verdadero en el techo (gatea); falso en el suelo |
| `BeginStrike()` (aparece el círculo rojo) | `CeilingAttack` si está en el techo, `FinalAttack` en la forma final |
| `EnterFinalForm()` | `Reveal`: se despliega y pasa a `FinalIdle` |

- **¿Por qué se pide `OnCeiling` cada cuadro?** En el techo el modelo se apaga y se prende según el copal. Al prenderse, un `Animator` vuelve a su estado inicial y olvida sus parámetros; repetir el valor lo devuelve a gatear.
- **Tamaño y ojos:** el modelo mide 1.8 m y se escaló ×1.4 (≈2.5 m, como el anterior con su penacho). Por eso la cara queda más lejos del hueso de la cabeza: la distancia de los ojos ahora es un campo del Inspector, `eyeOffset` (0.21 m al frente, 0.11 m arriba), en vez de un número fijo en el código.

**Prueba (Play Mode, `I3_Convento`).** Forzando cada paso: dormida → en el techo (revelada: `CeilingCrawl`) → ataque (`CeilingAttack`) → forma final (`Reveal` y luego `FinalIdle`) → ataque (`FinalAttack`). Al desvanecerse en la forma final quedaron solo los ojos a la altura de su cara. Sin errores.

| Pregunta | Respuesta |
|---|---|
| ¿Cómo usa animaciones hechas para otro modelo? | Con el sistema Humanoid de Unity: cada modelo tiene un *Avatar* que dice qué hueso es cada parte del cuerpo, y Unity traduce los movimientos de un Avatar al otro. |
| ¿Por qué no se notó antes que no se animaba? | El modelo viejo tenía una pose de reposo encorvada que parecía intencional; con el de Mixamo se habría quedado en T, y así se descubrió. |

#### Susto al ser atrapado (#137)

**Qué hace.** Si la Llorona te atrapa, o el Charro te arrolla, **antes** del enfrentamiento final, su cara pálida de ojos rojos se lanza contra la cámara y llena la pantalla:
- **Duración:** medio segundo, y luego se desvanece.
- **Sonido:** un golpe disonante muy fuerte.
- **Cámara:** una sacudida.

**Cuándo no sale:** durante el ritual de la Llorona y en la fase final del Charro (con las monedas en el pedestal), para no estorbar la pelea. Después de un susto hay 8 s sin otro.

![Susto de la Llorona](img/ui/susto.png)

**Cómo funciona.**
| Pieza | Qué hace |
|---|---|
| `EntityScare` | Un evento estático (`Caught`). Las entidades lo disparan y el HUD lo escucha, así ninguna conoce a la otra (igual que `SafeRoom.Saved`). |
| `LloronaEntity.StartGrab` | Dispara el susto si el ritual aún no está en `Praying`. |
| `CharroNegroEntity` | Al conectar la embestida, dispara el susto si el pedestal no está completo. |
| `JumpscareUI` | Muestra la imagen: crece de 115 % a 100 % en 0.08 s (se "lanza"), se queda 0.55 s y se desvanece. Usa tiempo sin escala (`unscaledTime`) y lanza `PlayerLook.AddShake`. |
| Las caras | Se capturaron en Unity con una cámara frente al hueso de la cabeza, con luz fría, y se trataron con `Tools/Iconos/procesar_sustos.py`: casi sin color salvo los rojos, contraste duro, viñeta, ondulación y grano. En #174 se volvieron a capturar la Llorona, la muñeca y el chaneque con sus modelos nuevos (#179, #181, #183), y se agregó la araña. |
| El sonido | `Tools/Audio/sintetizar_sustos.py`: ruido, retumbo grave y voces agudas desafinadas que caen. |

**Prueba (Play Mode).**
- **Llorona antes del ritual:** el susto apareció y se fue solo en menos de 1.5 s.
- **Llorona durante el ritual:** no apareció.
- **Charro:** su embestida lo disparó.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué un evento estático? | La Llorona y el Charro están en escenas distintas del HUD. Con un evento solo avisan "atrapé al Padre" y el HUD decide qué mostrar. |

#### Chaneques (hacienda y Xochimilco, #173)

**Qué hacen.** Son duendecillos traviesos de la leyenda mexicana, de 75 cm, con sombrero de palma, orejas puntiagudas, sonrisa llena de dientes y ojos amarillos. Hay 5 en la hacienda y 3 en Xochimilco.
- **No atacan de frente:** rondan al Padre a 7–13 m, dando vueltas a su alrededor y **riéndose**.
- **La risa delata su distancia:** mientras más cerca están, más seguido se ríen, y el sonido 3D dice de qué lado vienen.
- **El ataque:** de pronto **corren** hacia él. Si lo atrapan, aparece su cara en la pantalla de susto, le quitan 5 de vida y **le roban un objeto** de los espacios del inventario (una venda, un agua bendita…). Después huyen riéndose y desaparecen.
- **Si lo matas antes de que escape**, suelta lo que robó. La munición, los materiales y los objetos clave están a salvo, porque no viven en los espacios.

![El susto del chaneque](img/ui/susto_chaneque.png)

**Cómo funciona (`ChanequeAI`).** Es una máquina de estados:
- **`Idle`:** espera hasta que el Padre se acerca a 25 m o menos.
- **`Stalk`:** da vueltas al Padre. Busca un punto a 35° a un lado de él, dentro de su rango de distancia. Si choca con agua o una pared, cambia de sentido.
- **`Dash`:** corre directo al Padre; si en 4 s no lo alcanza, vuelve a rondar.
- **`Flee`:** tras robar, corre en dirección contraria y a los 7 s se borra.
- **El robo:** `TakeRandomItem()` escoge al azar un espacio ocupado del inventario y quita 1 con `Inventory.Remove`. Al morir, `Inventory.SpawnPickup` deja ese objeto en el suelo.
- **El salto:** no tiene esqueleto. Un rebote del modelo (`Hop`, con un seno según su velocidad) hace que se vea saltando.
- **Sus números:** están en `ChanequeTuning`.
- **El modelo y los sonidos:** el modelo sale de `Tools/Blender/ent_chaneque.py`. Las 3 risas, el robo y el chillido de muerte salen de `Tools/Audio/sintetizar_enemigos.py`: espeak dice "je je je" y luego se sube de tono, se desafina en tres voces y se ensucia.

**Prueba (Play Mode, `I1_Xochimilco`).**
- **El robo:** con 2 vendas, el chaneque rondó al Padre (de 10 a 7 m), corrió, lo atrapó (vida −5) y le robó una venda (quedó 1). Huyó y a los 7 s ya no estaba.
- **Al matarlo:** otro chaneque que robó una venda y luego murió la dejó en el suelo.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué roba en vez de solo pegar? | Es lo que hace el chaneque en la leyenda: es travieso. Obliga al jugador a decidir si lo persigue para recuperar lo robado. |
| ¿Cómo se oye "más cerca"? | El `AudioSource` es 3D (más fuerte si está cerca, y de qué lado), y además la pausa entre risas se acorta con la distancia (`Mathf.Lerp`). |

##### Modelo nuevo (#183)

**Qué cambió.** El chaneque ahora es un duende de piel verdosa y arrugada, orejas puntiagudas, sonrisa llena de dientes, sombrero de paja y calzón de manta con faja roja. Salió de una imagen de Gemini pasada por TRELLIS (fuente: `Tools/Modelos/chaneque_trellis.glb`) y se redujo a **2,500 caras** con la misma altura de antes, 0.85 m.

- **Sin Mixamo, a propósito:** el chaneque no camina, salta. `ChanequeAI.Hop()` sube y baja el objeto `Modelo` con un seno mientras se mueve, así que basta un modelo fijo (`Chaneque/chaneque.fbx`, textura `T_Chaneque` de 512 px sin filtrado, material `M_Chaneque`).
- **Misma estructura para el código:** `Modelo` es ahora un objeto vacío con dos hijos, `Cuerpo` (el FBX) y `Ojos`. El campo `model` de `ChanequeAI` apunta a `Modelo`, así que el salto mueve cuerpo y ojos juntos.
- **Ojos amarillos en su cara nueva:** posiciones medidas en Blender (±4 cm, a 0.67 m). Su luz se alejó a 50 cm y bajó a 0.25 por la misma razón que la de la muñeca: cerca de la cara la teñía toda.

**Prueba (Play Mode, `I1_Xochimilco`).** Los 3 chaneques usan el modelo nuevo; de cerca se ven los ojos encendidos y la textura. Sin errores.

#### Muñecas poseídas (Xochimilco, #172)

**Qué hacen.** En la Isla de las Muñecas y en dos islas más hay muñecas del tamaño de una niña pequeña, con los brazos estirados, la cara rota y ojos rojos.
- **Mientras el Padre las mira, no se mueven.** En cuanto les da la espalda, corren hacia él (más rápido que caminando) riéndose.
- **Si lo alcanzan:** aparece su cara en la pantalla de susto y le quitan 15 de vida. Después reaparecen quietas en su lugar, como si nada, y descansan 10 s.
- **Se pueden romper:** cualquier arma las rompe (30 de vida: dos machetazos), con un sonido de porcelana.
- **No tienen animación, a propósito:** nunca se las ve moverse, solo dejan de estar donde estaban.

![El susto de la muñeca](img/ui/susto_muneca.png)

**Cómo funciona.**
- **`HauntedDoll`:** cada cuadro pregunta si el Padre la ve, con `CameraSight.CanSee`. Su cabeza debe estar dentro de la pantalla y sin nada en medio; un `Physics.Linecast` desde la cámara lo comprueba.
  - **Si la ve:** detiene su `NavMeshAgent` al instante (`isStopped` y velocidad en 0).
  - **Si no la ve:** va hacia el Padre y gira de golpe para mirarlo. Así siempre está de frente cuando él voltea.
- **Al atraparlo:** usa el mismo susto que la Llorona y el Charro (`EntityScare.Trigger`). Luego `agent.Warp` la regresa a su sitio.
- **Sus números:** están en `DollTuning`: distancia para despertar, velocidad, distancia para atrapar, daño, descanso y risa.
- **El modelo y los sonidos:** el modelo sale de `Tools/Blender/ent_muneca.py`. La risa es la de MBROLA aprobada en #123. La porcelana rota sale de `Tools/Audio/sintetizar_enemigos.py`.

**Prueba (Play Mode, `I1_Xochimilco`).**
- **Mirándola a 4 m:** se quedó quieta (`Seen` en verdadero, `Moving` en falso).
- **De espaldas:** avanzó, atrapó al Padre (vida de 100 a 85) y volvió a su sitio.
- **El susto:** se vio la pantalla con su cara (captura).
- **Al romperla:** con dos golpes de 20 desapareció.

| Pregunta | Respuesta |
|---|---|
| ¿Cómo sabe la muñeca que la estás viendo? | Convierte la posición de su cabeza a coordenadas de pantalla. Si está dentro, traza una línea desde la cámara: si lo primero que toca es ella misma o nada, la estás viendo. |
| ¿Por qué no tiene animación de caminar? | Da más miedo así: el jugador nunca la ve moverse, solo nota que está más cerca. |
| ¿Por qué regresa a su sitio después de atraparte? | Para que no te persiga sin fin y vuelvas a encontrarla quieta, como al principio. |

##### Modelo nuevo (#181)

**Qué cambió.** La muñeca ahora es de porcelana agrietada, con cuencas vacías que lloran sangre, cabello negro enmarañado y vestido sucio. Salió de una imagen de Gemini pasada por TRELLIS (fuente: `Tools/Modelos/muneca_trellis.glb`) y en Blender se redujo a **2,500 caras** (es pequeña y hay cinco) con la misma altura de antes, 0.95 m. Su código no cambió.

- **Sin Mixamo, a propósito:** la muñeca nunca se anima (solo se mueve cuando no la ves), así que basta un modelo fijo: `MunecaPoseida/muneca_poseida.fbx`, textura `T_MunecaPoseida` (512 px, sin filtrado) y material `M_MunecaPoseida`.
- **Los ojos rojos van dentro de las cuencas:** sus posiciones (±4 cm del centro, a 0.80 m, en la superficie de la cara) se midieron en Blender sobre la malla.
- **La luz roja se alejó de la cara:** la luz de un foco baja con el cuadrado de la distancia; a 20 cm de la porcelana pálida la pintaba toda de rojo. Ahora está a 50 cm al frente y muy tenue (0.12): solo tiñe el suelo, y los ojos brillan por su material emisivo.

**Prueba (Play Mode, `I1_Xochimilco`).** Las 5 muñecas usan el modelo nuevo; con una cámara frente a una se ven los ojos encendidos en las cuencas, las lágrimas y la textura. Sin errores.

#### Arañas del techo (ex-convento, #174)

**Qué hacen.** En las bóvedas del ex-convento hay cinco arañas negras del tamaño de un perro grande, con una calavera pálida en el abdomen y ojos rojos.
- **Esperan arriba, quietas.** Cuando el Padre pasa debajo (a menos de 2.2 m, medido en el suelo) sisean y bajan por su hilo directo a su cabeza.
- **Lo agarran y lo suben al techo:** pantalla de susto, aviso "¡Una araña te sube al techo! Golpéala o presiona F para soltarte", 4 de vida por segundo mientras sube a 0.6 m/s.
- **Dos salidas:** golpearla con cualquier arma (un golpe basta para que suelte) o presionar F 8 veces.
- **Si llega al techo:** un golpe fuerte de 25 y lo deja caer. Luego ella vuelve a su bóveda y espera 8 s antes de poder bajar otra vez.
- **Se pueden matar:** 30 de vida (dos machetazos).

![Atrapado por una araña](img/ui/arana_agarre.png)

**Cómo funciona.** `CeilingSpider` es una máquina de estados con cuatro estados:

| Estado | Qué hace |
|---|---|
| `Waiting` | Quieta en el punto del techo donde se colocó. Cada cuadro mide la distancia horizontal al Padre. |
| `Dropping` | Baja con `Vector3.MoveTowards` hacia la cabeza del Padre a 9 m/s. |
| `Holding` | Apaga el `PlayerController` (su movimiento y su gravedad) y mueve al Padre con `CharacterController.Move` hacia arriba. Cuenta las veces que se presiona la acción *Interact* (F). |
| `Climbing` | Suelta al Padre (le devuelve su movimiento) y regresa al techo a la mitad de velocidad. |

- **El hilo:** un `LineRenderer` de dos puntos, del techo a la araña, que se actualiza cada cuadro.
- **Sonidos:** `arana_patas` en bucle mientras baja o sube, `arana_siseo` al caer y `arana_muere` al morir (de `Tools/Audio/sintetizar_enemigos.py`).
- **Sus números:** en `Data/Enemies/SpiderTuning.asset` (radio, velocidades, daño, presiones de F y espera).
- **Un detalle de física:** su collider es sólido (los golpes ignoran los *triggers*), pero mientras sube al Padre está sobre su cabeza. `Physics.IgnoreCollision` entre la araña y el `CharacterController` del Padre evita que choquen y que él no pueda subir.

**El modelo.** Salió de una imagen de Gemini pasada por TRELLIS (fuente: `Tools/Modelos/arana_trellis.glb`; script de arreglo: `Tools/Blender/arreglar_arana.py`), pero TRELLIS le fundió el cuarto par de patas: tenía 6 y una pieza suelta. En Blender se hizo simétrica (`symmetrize`, que quitó la pieza), se duplicó el par trasero y se giró 38° hacia atrás desde donde sale del cuerpo, para que tenga 8. Se redujo a 3,000 caras y 1 m de ancho. En el prefab `PF_Arana` el hijo `Modelo` va girado 180° para colgar del techo con las patas arriba y la calavera hacia abajo. No necesita Mixamo: Mixamo solo hace rig a personajes de dos piernas, y la araña se mueve completa por código.

**Dónde están.** Cinco en `I3_Convento` (grupo `Aranas_Techo`), en bóvedas de 4.4 a 6 m: dos sobre la ruta del NavMesh del inicio al cuarto seguro y tres en pasillos angostos (a menos de 1.6 m de una pared), por donde hay que pasar. Todas a más de 12 m del inicio, del cuarto seguro y del ancla.

**Prueba (Play Mode, `I3_Convento`).**
- **Bajo `Arana_1`:** bajó, lo agarró (vida 100 → 97, movimiento apagado), lo subió de 0.5 a 3.8 m, le quitó 4 por segundo y en el techo le dio 25 y lo soltó; esperó los 8 s antes de volver a bajar.
- **Bajo `Arana_2`:** a media subida un golpe de 5 la hizo soltarlo (estado `Climbing`, movimiento devuelto) y volvió a su bóveda.
- **Al matarla:** con 99 de daño desapareció. Consola sin errores.
- **Falta probarlo con teclado:** soltarse presionando F 8 veces (la prueba automática no puede presionar teclas).

| Pregunta | Respuesta |
|---|---|
| ¿Cómo sabe que el Padre pasa por debajo? | Compara su posición con la del techo: el Padre tiene que estar más abajo (hasta 8 m) y a menos de 2.2 m en horizontal. |
| ¿Por qué se apaga el `PlayerController` al agarrarlo? | Porque si no, su gravedad lo jalaría hacia abajo mientras la araña lo sube. Al soltarlo se vuelve a encender. |
| ¿Por qué no tiene animación? | Su movimiento es bajar y subir en línea recta por el hilo; lo hace el código. El sonido de patas da la sensación de que se mueve. |

### 5.13 Niveles: las tres instancias
*Planos: issues #5, #30 y #38. Blockout de la instancia 1: #16. Niveles de las instancias 2 y 3: #40 y #46. Arte de la instancia 1: #36.*

**Qué hay.** Un plano por instancia, visto desde arriba, con el recorrido numerado en orden, los 3 objetos clave, el inicio y la salida, el altar del cuarto seguro, los grupos de cultistas (con cuántos son), las notas y los alijos secretos, el ancla de la entidad, por dónde ronda la entidad, las luces y las zonas oscuras, y la escala (10 m y la altura del Padre, 1.8 m). Todos siguen la misma estructura del GDD: **sección 1 → cuarto seguro → sección 2 → final de la entidad → huida**.

![Instancia 1](img/niveles/instancia1_xochimilco.png)
![Instancia 2](img/niveles/instancia2_hacienda.png)
![Instancia 3](img/niveles/instancia3_convento.png)

**Resumen de cada una.**
| Instancia | Sección 1 | Cuarto seguro | Sección 2 y final | Huida |
|---|---|---|---|---|
| 1. Xochimilco | Embarcadero y cruce en trajinera por guion; 2 muñecas | Choza del cuidador | La isla con la Llorona rondando los canales; 3.ª muñeca; ritual en el ancla con 3 veladoras (3 oleadas de 3) | En trajinera, por guion |
| 2. Hacienda | Trojes y casa grande; 2 monedas | Tienda de raya | Campo abierto con el Charro a caballo y panteón (3.ª moneda); capilla con pedestal, pila y 3 canaletas | A pie por el camino hasta el portón |
| 3. Ex-convento | Templo, coro alto (+5 m) y claustro; 2 fragmentos | Celda del prior | Criptas (−4 m) a oscuras (3.er fragmento) y catacumbas (−9 m) con el ritual (4 oleadas de 4) | Túnel que sube a la barranca |

**Cómo se hicieron.** Con el script `Tools/Planos/dibujar_planos.py`, que dibuja cada plano a partir de coordenadas en metros (x al este, y al norte). Así, cambiar el nivel es cambiar unos números y volver a correr el script, y el blockout en Unity copia las mismas coordenadas (1 unidad = 1 m). La leyenda calcula sola cuánto se camina.

**Por qué así.**
- **Recorrido en orden y legible sin explicación** (criterio del issue #5): números grandes en el mapa y la descripción de cada paso al lado.
- **Objetos clave a la vista:** el jugador no debe perderse buscando; el reto son los cultistas, la oscuridad y la entidad.
- **Dificultad creciente:** grupos de 2–3 cultistas en la instancia 1, de 3–4 en la 2 y de 4–5 en la 3, como dice la tabla de balance del GDD.
- **La entidad marca el ritmo de la sección 2:** la Llorona en los canales, el Charro en el campo abierto (no entra a la capilla) y la Tzitzimime en las catacumbas.

**Blockout de la instancia 1** (*issue #16*). La escena `Scenes/Levels/I1_Xochimilco` arma el plano con formas simples y las mismas coordenadas:
- las chinampas son cajas y el agua no tiene colisión;
- barandales invisibles impiden caer a los canales;
- la choza es el cuarto seguro, con dos puertas, altar y veladoras;
- hay marcadores para las 3 muñecas, las notas y el ancla con sus 3 veladoras;
- los alijos son objetos reales que se pueden recoger;
- las 4 zonas de encuentro (G1 a G4) usan `DIF_Instancia1`, y las oleadas del ritual salen desde la orilla de la isla;
- hay dos trajineras (el cruce y la huida) y la salida;
- la noche se arma con luz de luna fría, niebla blanca y fondo oscuro.

![Blockout: la choza](img/niveles/i1_blockout_choza.png)

| Pieza nueva | Qué hace |
|---|---|
| `TrajineraRide` | El viaje por guion (GDD P1): F para subir; la trajinera sigue su ruta sola y deja al Padre en la otra orilla. Arriba no puede caminar, pero sí mirar, atacar y usar objetos rápidos. La de la huida se puede bloquear hasta que termine el ritual (#34). Si el Padre muere arriba, la trajinera vuelve a su muelle. |
| `LevelExit` | Cuando el Padre llega vivo a la salida, avisa "Escapaste de Xochimilco" y lanza `Reached`. La pantalla de victoria (#48) guarda y muestra el resumen. |
| `SafeRoom` (cambio) | Ahora acepta varias puertas y cierra todas al entrar. |
| `PathWalker` (pruebas) | Camina al Padre por el NavMesh moviendo su `CharacterController`, como un jugador, para probar recorridos completos de forma automática. |

**Un detalle del NavMesh:** se hornea desde los colliders (no desde las mallas visibles); si no, el agua contaba como piso. Las zonas invisibles (encuentros, cuarto seguro, salida) se excluyen del horneado porque tapaban el puente.

**Cómo se probó (Play Mode, recorrido automático a velocidad ×3).** El Padre caminó del inicio al muelle (38 m; se activó el encuentro G1) y subió a la trajinera. Llegó a la chinampa de las muñecas, caminó a la choza y al entrar se guardó en `I1_Choza` con las puertas cerradas. Salió por la puerta este, cruzó el puente a la isla hasta el muelle norte y subió a la trajinera de huida. Llegó a la salida. Sin la trajinera, el NavMesh no une el embarcadero con la chinampa (correcto: ahí se cruza en trajinera). Consola sin errores.

**Arte de la instancia 1** (*issue #36*). El blockout de Xochimilco se vistió con un kit propio, `Tools/Blender/env_xochimilco.py`: 10 piezas low-poly (de 56 a 730 triángulos) en `Art/Models/Environment/Xochimilco`.
- **Trajineras:** el casco, el toldo y el arco pintado de colores. El modelo es hijo de la trajinera, así que viaja con ella por la ruta.
- **La choza del cuidador** (el cuarto seguro): adobe y techo de zacate, con las puertas en el mismo lugar que las del nivel.
- **Ahuejotes:** 71 en las orillas de las chinampas, con tule a la orilla del agua, como en los canales reales.
- **El ahuehuete** de la isla, con heno colgando.
- **Embarcaderos y puente:** 4 embarcaderos donde se sube o se baja de la trajinera, y el puente de madera hacia la isla.
- **Postes:** los 10 postes de madera donde cuelgan las muñecas.
- **El ancla de la Llorona:** un altar de piedra con cempasúchil. Sus 3 veladoras fijas son ahora el modelo de veladora.

**Cómo se cambió sin romper nada.** Las cajas grises se ocultaron (su `MeshRenderer` se apagó), pero sus colliders siguen ahí. Por eso el Padre choca y camina exactamente igual que antes y el modelo solo se pone encima. El ahuehuete sí cambió su caja de 5 × 8 m por un collider de tronco, y cada ahuejote tiene uno delgado. El NavMesh se volvió a hornear con los árboles como obstáculos.

**Luz y niebla.** De noche el agua salía casi blanca: el material era muy liso y reflejaba la luna. Ahora es oscura, sin reflejos, y la niebla es gris azulado oscuro, para que el horizonte no brille. Las texturas, el cielo y el agua en movimiento quedan para #101, #102 y #103.

![Xochimilco: embarcadero, muñecas, choza e isla](img/niveles/i1_arte.png)

**Cómo se probó (Play Mode).**
- Se tomaron capturas desde el embarcadero, la chinampa de las muñecas, la choza y la isla.
- La trajinera del cruce viajó con su modelo y dejó al Padre en la otra orilla (57.5, 46).
- En el NavMesh siguen completos los caminos: inicio → embarcadero, chinampa B → choza, puerta de la choza → ancla, y ancla → trajinera de huida.
- Consola sin errores.

**Ambientación de terror** (*issue #109, pedido de Jesús*). Las tres instancias se hicieron más tétricas:
- **Niebla:** más densa, con un tono por instancia: gris verdoso en Xochimilco, ocre en la hacienda y casi negra en el convento. Además hay **niebla baja** (`PF_NieblaBaja` + `GroundFog`): grandes manchas de partículas que nacen alrededor del Padre y se quedan en su lugar, así que al caminar se atraviesan como neblina real.
- **Vegetación** (`Tools/Blender/env_terror.py`): pasto verde en Xochimilco y seco en la hacienda, arbustos y árboles secos de ramas torcidas, que se recortan contra la niebla. Hay unos 1 100 manojos de pasto en Xochimilco, 750 en la hacienda y 260 en el convento (atrio y jardín del claustro).
- **Camino de tierra** en Xochimilco: une el embarcadero, la chinampa de las muñecas, la choza, el puente, el ancla y la trajinera de huida, y guía al jugador en la niebla.
- **Muñecas tétricas.** La muñeca ahora tiene:
  - cuencas negras sin ojos y manchas rojas de lágrimas;
  - grietas, la cabeza ladeada, el pelo apelmazado y el vestido con lodo.

  Hay tres variantes de decoración: colgada del cuello (sin un brazo), un hilo con cabezas y una rota en el lodo. En Xochimilco hay 111 colgando de ahuejotes y árboles secos (8 de ellas clavadas en la choza) y 55 tiradas. La muñeca ofrenda (objeto clave) usa el mismo modelo, pero sigue siendo clara para que se vea de lejos.

![Xochimilco con niebla, camino, árboles secos y muñecas](img/niveles/terror_xochimilco.png)
![Xochimilco, hacienda, panteón y convento con niebla](img/niveles/terror_mapas.png)

**Cómo se repartió.** Un script del Editor pone cada objeto en un punto al azar, pero solo si:
- el suelo es el correcto (la chinampa, la terracería o el jardín);
- está lejos del camino, de los cuartos seguros y de todo lo que se usa con F;
- no hay ninguna pared ahí.

Los árboles secos llevan un collider delgado y el NavMesh se volvió a hornear en las tres instancias. Los pisos de la hacienda y el convento se veían casi blancos (eran lisos y reflejaban el sol bajo); se hicieron mates y más oscuros.

**Cómo se probó.**
- Capturas en Play Mode de las tres instancias.
- En el NavMesh de Xochimilco siguen completos todos los caminos del recorrido.
- En el Editor el juego corre a 55–58 FPS con la vegetación; en la build, de 332 a 431 FPS (ver 5.18).

**Nivel de la instancia 2: la hacienda** (*issue #40*). La escena `Scenes/Levels/I2_Hacienda` arma el plano de 180 × 130 m con formas simples. Las coordenadas son las mismas del plano; los planos dibujan "y" y en Unity es "z".

**Sección 1.**
- El Padre llega por el campo de agave, entre hileras de agaves.
- **Trojes** a oscuras, con techo: un muro interior, puertas al este y al oeste, la primera moneda y el encuentro G1 (3 cultistas).
- **Casa grande:** muros de 4.5 m alrededor de un patio abierto con fuente. El encuentro G2 (4 cultistas) está en el patio. La segunda moneda está en el despacho y la nota de la chancla bendita en la cocina, con dos lámparas.

**Cuarto seguro:** la **tienda de raya**. Es la misma choza de la instancia 1 movida aquí, con el id `I2_TiendaRaya`, altar y dos puertas.

**Sección 2.**
- Campo abierto donde cabalga el Charro (`Charro_Territorio`).
- **Panteón:** bardas bajas y filas de tumbas. Tiene el encuentro G3 (4 cultistas), la tercera moneda y una nota nueva que explica cómo vencer al Charro.
- **Capilla:** techo, 3 veladoras, el pedestal de las monedas, la **pila de agua bendita** y la barrera que el Charro no cruza. Enfrente están las **3 canaletas**.

**Huida.** Un camino de tierra lleva al **portón**, que está con candado hasta vencer al Charro. En el camino está el encuentro G4 (3 cultistas) y la salida queda afuera.

**Luz.** Un atardecer que se apaga: sol naranja muy bajo, niebla café y luces cálidas solo en la casa y la capilla (GDD §22: ocre, negro y rojo apagado).

![Hacienda: la capilla y sus canaletas](img/niveles/i2_blockout_capilla.png)
![Hacienda: de las trojes a la casa grande](img/niveles/i2_blockout_casa.png)

| Pieza nueva | Qué hace |
|---|---|
| `HolyWaterFont` | La pila de la capilla (GDD §18): F da 1 agua bendita, sin límite de usos desde #156. Si no hay espacio en el inventario, avisa y no da nada. |
| `CharroNegroEntity.territory` (cambio) | Una caja opcional con el terreno donde cabalga el Charro (como en el plano). Si el Padre sale de ella, el Charro lo deja y regresa a su lugar. Así no persigue al Padre por las trojes desde el primer minuto. |
| `NOTE_I2_Capilla` | Nota del panteón: pedestal, canaletas y tres golpes de cruz. |

**Cómo se probó (Play Mode, recorrido automático con `PathWalker` a velocidad ×4; enemigos apagados para probar la geometría).**
1. Inicio → trojes (moneda 1) → despacho (moneda 2) → cocina.
2. Tienda de raya: se guardó `I2_TiendaRaya` con 2 monedas.
3. Panteón: nota y moneda 3 (estaba sobre una tumba; se movió al pasillo) → pedestal de la capilla con las 3.
4. Pila: dio 3 aguas benditas y quedó vacía.
5. Canaleta llena y el Charro despierto: 3 embestidas sobre el agua y 3 golpes de cruz cargada. Se disolvió y el portón se abrió.
6. Camino → portón → salida: victoria "Escapaste de la hacienda" (2:10 a velocidad ×4).

**Con los enemigos encendidos:**
- G1, G2 y G3 aparecieron con 3, 4 y 4 cultistas, todos sobre el NavMesh y patrullando.
- El Charro esperó quieto mientras el Padre estaba en la sección 1. Cuando entró a su terreno, embistió (−25), y al salir el Padre regresó a su lugar.
- Consola sin errores.

**Detalles que salieron en la prueba.**
- La choza se movió de su posición original. Al hornear el NavMesh hay que sincronizar la física (`Physics.SyncTransforms`); si no, los muros cuentan donde estaban antes. Se volvieron a hornear `I2_Hacienda`, `CharroArena` y `TzitzimimeArena`.
- Las puertas del cuarto seguro cuentan como muro en el NavMesh porque empiezan cerradas: los cultistas no deben entrar. El Padre no usa el NavMesh, así que no le afecta.

**Nivel de la instancia 3: el ex-convento** (*issue #46*). La escena `Scenes/Levels/I3_Convento` (160 × 130 m) es la única con **cuatro alturas**, como pide el plano:

| Altura | Zona | Qué hay |
|---|---|---|
| +5 m | Coro alto del templo | Se sube por una rampa junto al muro este (en el plano, la escalera de caracol). Ahí está el primer fragmento. |
| 0 m | Atrio, templo, claustro, celda | Templo con bancas, altar mayor y antorchas. Claustro de galerías techadas alrededor de un jardín con columnas, con G1 (4) y G2 (5). La sala capitular está a oscuras y guarda el segundo fragmento. La nota del copal está en el claustro y el alijo de resina y brasas, en una esquina. La celda del prior es el cuarto seguro (`I3_CeldaPrior`). |
| −4 m | Criptas | Bajo tierra, por una escalera desde el patio de la celda. Filas de osarios, el encuentro G3 (4), el tercer fragmento y un alijo de sal y botellas (GDD P5). |
| −9 m | Catacumbas | Por un pasillo en rampa desde las criptas. Aquí están el ancla, el ritual con 4 oleadas de 4 (`DIF_Instancia3`) y la Tzitzimime: el techo está a 5 m del piso, justo donde ella cuelga. |

**Huida.** Un túnel de 100 m sube de −9 a 0 hasta la barranca, donde está la salida. La reja del túnel tiene candado y el ritual la abre al completarse. No hay checkpoint en la huida y el derrumbe (deseable) no se hizo.

![Ex-convento: el templo y el coro alto](img/niveles/i3_blockout_templo.png)

| Pieza nueva | Qué hace |
|---|---|
| `RitualController.escapeDoor` (cambio) | Una puerta opcional que el ritual desbloquea y abre al terminar. Es la reja del túnel, igual que la trajinera de huida en la instancia 1. |
| `RitualAtmosphere` | La "niebla roja durante el ritual" del GDD (§9): mientras se reza en el ancla, la niebla se vuelve roja y más densa en 4 s. Al terminar o reiniciar el ritual, regresa a la niebla del nivel. |

**Cómo se probó (Play Mode, `PathWalker` a ×4; cultistas apagados para probar la geometría).**
1. Atrio → rampa → coro alto (+5 m): fragmento 1.
2. Claustro → sala capitular: fragmento 2. Luego la nota del copal.
3. Celda del prior: se guardó con 2 fragmentos.
4. Escalera → criptas (−4 m): fragmento 3.
5. Pasillo → catacumbas (−9 m): las 3 ofrendas en el ancla.
6. Ritual: la Tzitzimime subió al techo a la mitad de la barra. Con copal y linterna se llenó; tomó su forma final, la reja se abrió y la niebla se puso roja durante el rezo.
7. Túnel → barranca: "¡La Tzitzimime ha sido sellada!".

**Con cultistas:** G1, G2 y G3 aparecieron con 4, 5 y 4, y la primera oleada del ritual con 4. Todos estaban sobre el NavMesh en su piso (0, 0, −4 y −9). Consola sin errores.

**Detalles que salieron en la prueba.**
- La rampa de las criptas a las catacumbas pasaba bajo el techo de las catacumbas con 1.5 m libres y nadie cabía. Ahora es un pasillo que baja a lo largo y entra cuando ya está abajo.
- Las bancas del templo estaban pegadas a la rampa del coro y el Padre se atoraba en su orilla. Se separaron 2 m.
- La reja del túnel abría hacia adentro del túnel y lo tapaba (y la Tzitzimime alcanzaba al Padre atorado). Ahora abre hacia las catacumbas.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Cómo saben que dura unos 10 minutos? | Cada plano camina entre 150 y 470 m; a 3 m/s eso son 1 a 3 minutos de puro caminar, y el resto se va en explorar, pelear, craftear y el final. Se confirmará en los playtests (#21). |
| ¿Dónde se guarda el progreso? | Al entrar y al salir del cuarto seguro de cada instancia; la huida no tiene checkpoint (GDD §5). |
| ¿Son definitivos? | Son la base para el blockout; si un playtest muestra que algo es muy largo o difícil, se mueven los números en el script y se redibuja. |

#### Decoración de la hacienda (#170)

**Qué se agregó.** La hacienda se veía vacía, así que ahora tiene 34 piezas de decoración, todas modeladas por código en `Tools/Blender/env_hacienda.py`:
- **En el campo del Charro:** una **caballeriza** de 3 corrales con techo de teja, paja en el piso y comederos, con su corral de **cercas**. Junto a ella hay un **bebedero**, **pacas de heno** sueltas y apiladas, **trinches** recargados, una **carreta** y **barriles**. Tiene sentido ahí: es donde duerme el caballo del Charro.
- **Junto a la tienda de raya y el camino:** un **pozo** con techito y cubeta, barriles y heno con un trinche.
- **Junto a la casa grande y las trojes:** otro bebedero, un montón de **leña**, otra carreta y más heno.
- **Junto al campo de agave:** cercas rotas.
- **En el campo donde embiste el Charro:** dos pacas que sirven de cobertura.

![Vista previa de los modelos](img/props/hacienda.png)
![La caballeriza y su corral en el juego](img/props/hacienda_juego.png)

**Cómo se hizo.**
- **Los modelos:** se generan con el mismo estilo que los demás (`lowpoly_props.py`): low-poly, colores planos y tamaño real.
- **La colocación:** un script del Editor pone cada pieza sobre el suelo. Como el FBX trae la altura en el eje Z, se giran −90° en X, igual que los árboles. Cada pieza es estática.
- **Las colisiones:** las piezas compactas (heno, barriles, pozo, carreta) llevan `BoxCollider`. La caballeriza y las cercas llevan `MeshCollider`, porque son formas abiertas: se puede entrar a los corrales. Los trinches no estorban, así que no tienen.
- **El NavMesh:** se volvió a hornear desde los colliders. Ahora cultistas y Charro rodean las piezas, y el camino de la tienda a la capilla sigue completo.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué la caballeriza tiene colisión de malla y no de caja? | Una caja la cerraría entera y no se podría entrar a los corrales. La malla respeta los huecos. |
| ¿Afecta el rendimiento? | Son 34 objetos low-poly y estáticos (Unity los agrupa para dibujarlos), sin luces propias. |

### 5.14 UI: HUD, menús, pausa, derrota, victoria y créditos
*HUD e inventario: issue #22. Menús, pausa, derrota y créditos: #47. Victoria y flujo entre instancias: #48.*

**Qué hace el HUD.** Siguiendo el GDD (sección 16): abajo a la izquierda, la barra de vida (roja, con el número) y la de resistencia (dorada); abajo al centro, los 4 espacios rápidos con su tecla (1–4) y cuántos hay. Con poca vida (30 o menos) la barra parpadea; cuando el Padre se agota, la resistencia se pone gris hasta que puede volver a correr. Arriba al centro aparece la barra del ritual solo durante el ritual, y abajo, los subtítulos de lo que dice el Padre. El punto del centro y el "[F] …" ya existían (5.1).

Con **Tab** se abre el inventario: los 8 espacios (los 4 primeros son los rápidos), el nombre y la descripción del objeto elegido, los botones **Usar** y **Tirar**, y la lista de materiales. Mientras está abierto, el mouse queda libre y el Padre no puede mirar, atacar ni interactuar; el juego **no se pausa**, así que abrirlo en plena pelea es arriesgado (la pausa es Esc, #47).

![HUD](img/ui/hud.png)
![Inventario](img/ui/inventario.png)

**Cómo funciona.**
| Script | Dónde | Qué hace |
|---|---|---|
| `HUDController` | prefab `PF_HUD` | Escucha `Health.Changed`, `PlayerStamina.Changed` e `Inventory.Changed` y redibuja las barras y los espacios rápidos solo cuando algo cambia. |
| `StatBar` | cada barra | Calcula vida actual ÷ vida máxima y ajusta el relleno de la imagen (`fillAmount`). Si el máximo es 0, no divide. |
| `ItemSlotView` | cada espacio | Muestra el icono del objeto (o su nombre mientras no haya iconos), la cantidad y la tecla. |
| `InventoryUI` | prefab `PF_HUD` | Abre y cierra con la acción `Inventory` (Tab); al abrir apaga `PlayerLook`, `PlayerCombat` e `Interactor`, y al cerrar los vuelve a encender. Si el Padre muere con el inventario abierto, lo cierra sin volver a encender los controles. |
| `SubtitleUI` | prefab `PF_HUD` | `Show(texto)`: lo deja en pantalla según su largo (mínimo 2 s). Lo usan las frases del Padre (`PadreVoice`, `SubtitleTrigger`, #33) y el llanto de la Llorona. |
| `RitualBarUI` | prefab `PF_HUD` | `Begin`, `SetProgress(0–1)` y `End`, para el ritual (#34). |

**Paleta de la interfaz** (*issue #2*). Son 9 colores. La base es el fondo casi negro de los paneles (#0E0F12) y el texto color hueso (#E8E1D3), que se lee bien sin ser blanco puro. El acento es dorado de veladora (#DBAD54) y la vida es rojo sangre (#B3261E), con una alerta más clara (#FF4536). La resistencia es dorada (#C9A327) y el ritual, azul pálido (#8CBFF2). Cada instancia tiene una variante (fondo, tono, niebla y acento) que acompaña al HUD sin cambiarlo. Los colores están en el Inspector de `HUDController` y de los menús, así que se ajustan sin código.

![Paleta](img/bocetos/paleta.png)

**Bocetos** (*issues #6 y #7*). Hay un PNG de 1920×1080 por pantalla, con notas numeradas: HUD, inventario, altar, menú principal, selección de instancia, pausa, opciones, derrota, victoria y créditos. No se dibujaron a mano. En Play Mode se midió la posición, el color y el texto de cada elemento de las pantallas reales (`Tools/Bocetos/layouts/*.json`), y `Tools/Bocetos/dibujar_bocetos.py` los redibuja planos con su leyenda. Por eso el boceto siempre coincide con el juego: si una pantalla cambia, se mide otra vez y se corre el script.

| HUD | Inventario | Altar |
|---|---|---|
| ![HUD](img/bocetos/boceto_hud.png) | ![Inventario](img/bocetos/boceto_inventario.png) | ![Altar](img/bocetos/boceto_altar.png) |

| Menú principal | Selección | Pausa |
|---|---|---|
| ![Menú](img/bocetos/boceto_menu_principal.png) | ![Selección](img/bocetos/boceto_menu_seleccion.png) | ![Pausa](img/bocetos/boceto_pausa.png) |

| Opciones | Derrota | Victoria | Créditos |
|---|---|---|---|
| ![Opciones](img/bocetos/boceto_menu_opciones.png) | ![Derrota](img/bocetos/boceto_derrota.png) | ![Victoria](img/bocetos/boceto_victoria.png) | ![Créditos](img/bocetos/boceto_menu_creditos.png) |

**Por qué así.**
- **Eventos y no revisar cada cuadro:** la rúbrica y la arquitectura piden que la UI reaccione al juego; el HUD no pregunta 60 veces por segundo cuánta vida hay, se entera cuando cambia.
- **Un prefab con todo:** cada escena solo arrastra `PF_HUD` y le asigna al jugador.
- **Minimalista:** el GDD pide una UI discreta para no romper la tensión; solo se ve lo necesario.

**Cómo se probó (Play Mode, `EnemyArena`).** Daño 100 → 65: la barra bajó al 65 %; resistencia gastada: la barra bajó y se recuperó; objetos de prueba: aparecieron en los espacios 1–4; en el inventario, **Usar** en una venda curó 25 → 55 y **Tirar** dejó el agua bendita en el suelo; al cerrar, el cursor se volvió a bloquear; morir con el inventario abierto lo cerró y dejó los controles apagados. Consola sin errores.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Cómo se actualiza la barra de vida? | `Health` lanza el evento `Changed(actual, máximo)`; `HUDController` lo escucha y le pasa los números a `StatBar`, que llena la imagen en proporción. |
| ¿Por qué el inventario no pausa? | Elegir objetos tiene un costo: si te persiguen, abrirlo te deja vulnerable. Para detener el juego está la pausa. |
| ¿Qué pasa si el Padre muere con el inventario abierto? | `InventoryUI` escucha `Died` y lo cierra sin devolver los controles, para no interferir con `PlayerDeathHandler`. |

#### Menús, pausa, opciones y derrota (#47)

**Qué hay.** Todo se maneja con el mouse o con el teclado (flechas, Enter y Esc).
- **Menú principal** (escena `MainMenu`, la primera del build):
  - **Nueva partida:** abre la selección de instancia.
  - **Continuar:** carga la escena guardada y pone al Padre en el cuarto seguro donde se guardó. Está apagado si no hay partida guardada.
  - **Opciones**, **Créditos** y **Salir**.
- **Selección de instancia:** las 3 instancias en orden. Las que no se han desbloqueado dicen "(bloqueada)" y no se pueden elegir. Al pasar el mouse o el teclado por una, abajo aparece su descripción.
- **Opciones** (GDD §17): sensibilidad del mouse (×0.25 a ×3), invertir eje Y, volumen general, música, efectos, voces y subtítulos sí/no. Se guardan al momento y sirven igual desde el menú y desde la pausa.
- **Pausa (Esc):** Continuar · Reiniciar (vuelve al último cuarto seguro, igual que Reintentar) · Opciones · Salir al menú. El juego se congela.
- **Derrota:** 1.5 s después de morir aparece "Has caído" con **Reintentar** y **Salir al menú**. Reemplaza la reaparición automática de 3 s que había desde #26.
- **Créditos:** proyecto, los 6 integrantes del equipo, herramientas, fuente y la nota de respeto a las leyendas.

![Menú principal](img/ui/menu_principal.png)
![Selección de instancia](img/ui/menu_instancias.png)
![Opciones](img/ui/menu_opciones.png)
![Pausa](img/ui/pausa.png)
![Derrota](img/ui/derrota.png)
![Créditos](img/ui/menu_creditos.png)

**Cómo funciona.**
| Script | Dónde | Qué hace |
|---|---|---|
| `MainMenu` | escena `MainMenu` | Muestra un panel a la vez (principal, selección, opciones, créditos) y deja seleccionado el primer botón para que el teclado funcione. Esc regresa al panel principal. |
| `InstanceCatalog` | `Data/InstanceCatalog.asset` | La lista de instancias: nombre, descripción y escena. Cada instancia carga su nivel (`I1_Xochimilco`, `I2_Hacienda`, `I3_Convento`); cambiar de escena es cambiar un nombre en el Inspector. |
| `GameProgress` | estático | Qué instancias están abiertas (la 1 siempre). La pantalla de victoria (#48) abre la siguiente. |
| `SceneFlow` | estático | Cargar menú, empezar instancia o continuar. Siempre devuelve el tiempo a velocidad normal antes de cambiar de escena. |
| `GameSettings` | estático | Los valores de Opciones en `PlayerPrefs` (aparte de la partida). Lanza `Changed` y cada sistema se actualiza solo: `PlayerLook` (sensibilidad e invertir Y), `SubtitleUI` (no muestra nada si están apagados), `AudioListener` (volumen general) y `AudioVolume` (música, efectos y voces). |
| `OptionsUI` | prefab `PF_OptionsPanel` | Lee los valores al abrirse y escribe cada cambio en `GameSettings`. |
| `PauseMenu` | prefab `PF_PauseMenu` | Con Esc pone `Time.timeScale = 0` y pausa el audio. Apaga todas las acciones del Padre menos la pausa y apaga `PlayerLook`, lo que suelta el mouse. Si hay un inventario, altar o nota abierto, Esc cierra eso y no pausa. |
| `DeathScreen` | prefab `PF_DeathScreen` | Escucha `Health.Died`, espera y aparece con un fundido. Reintentar llama a `PlayerRespawn.Respawn()`; si aún no se llegó a ningún cuarto seguro, recarga la instancia. |
| `SafeRoom.FindById` y `PlayerRespawn.Start` (cambios) | — | Para Continuar: al cargar la escena, buscan el cuarto seguro guardado y ponen ahí al Padre. |

**Por qué así.**
- Las opciones van en `PlayerPrefs` y no en la partida: borrar o empezar una partida no debe cambiar la sensibilidad de nadie.
- Los menús son prefabs: cada escena con el Padre solo arrastra `PF_PauseMenu` y `PF_DeathScreen` y les asigna al jugador.
- Pausar apagando las acciones del Input System, y no script por script, evita olvidar alguno: ni ataque, ni rezo, ni inventario funcionan con el menú abierto.

**Cómo se probó (Play Mode).**
- **Menú:** con las flechas se pasó por Nueva partida → Continuar → Opciones y de regreso; Enter abrió la selección (solo la instancia 1 abierta, con su descripción) y Esc volvió.
- **Opciones:** con la flecha derecha la sensibilidad pasó a ×1.55. Volumen general 0.5 → `AudioListener.volume` 0.5. Subtítulos apagados → guardado. Luego se regresaron a sus valores.
- **Pausa en I1:** Esc → `timeScale` 0, ataque apagado, mouse libre. Opciones y Esc regresaron a la pausa. Continuar devolvió todo.
- **Esc con el inventario abierto:** lo cerró y no pausó.
- **Derrota:**
  - Sin cuarto seguro: Reintentar recargó la instancia (vida 100).
  - Después de pasar por la choza: Reintentar y Reiniciar pusieron al Padre en la choza.
- **Salir y continuar:** Salir al menú → menú con tiempo normal y mouse libre. Continuar → I1, en la choza guardada.
- Sin errores en la consola en las sesiones limpias.

**Un error que salió en la prueba.** El inventario no se cerraba con Esc, así que había que cerrarlo con Tab antes de poder pausar. Ahora Esc también lo cierra.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Cómo se pausa el juego? | `Time.timeScale = 0`: todo lo que usa `Time.deltaTime` se detiene. Además se apagan las acciones del Padre y se pausa el audio. |
| ¿Dónde se guardan las opciones? | En `PlayerPrefs`, el almacén pequeño de Unity para configuraciones, separado de `partida.json`. |
| ¿Cómo se navega con teclado? | El `EventSystem` con `InputSystemUIInputModule` mueve la selección entre botones según su posición; cada menú deja seleccionado su primer botón al abrirse. |
| ¿Qué pasa si das Reintentar sin haber llegado a un cuarto seguro? | `Respawn()` devuelve `false` y la instancia se carga desde el principio. |

##### Menú de terror, controles y entrada del Padre (#198)

**Qué cambió.** Detrás de los botones ya no hay un color plano: hay una pequeña escena 3D de noche. Niebla espesa, luna fría, cruces, árboles secos y muñecas colgadas; el **Padre completo** (su modelo de TRELLIS) de pie y de espaldas entre cinco veladoras; y la **Llorona** sollozando al fondo. El menú se movió a la izquierda para dejar ver la escena y tiene un botón nuevo, **Controles**.

![Menú, controles y entrada del Padre](img/ui/menu_terror.png)

| Pieza | Dónde | Qué hace |
|---|---|---|
| `MenuAtmosphere` | `Escenario_Menu/Ambientacion` | Mece la cámara muy despacio con ruido Perlin (como si alguien observara), hace parpadear cada veladora por separado, hace latir el rojo del título con un temblor ocasional y, cada 14–24 s, **apaga las veladoras un instante**: al volver, la Llorona está mucho más cerca con su "¡Ay, mis hijos!"; el siguiente apagón la regresa lejos. |
| `MenuButtonFx` | cada botón | Al pasar el mouse (o elegirlo con el teclado) la letra se pone rojo sangre, parpadea un momento y suena un latido. |
| `HumanStandPose` | el Padre del menú | Lo pone de pie con los brazos abajo y respirando **sin un clip de animación**: escribe los "músculos" del sistema Humanoid (por ejemplo `Left Arm Down-Up`) con un `HumanPoseHandler` cada cuadro. La cadera se deja donde se colocó el modelo. |
| `MenuIntro` | `MenuCanvas` | Al elegir una instancia, el panel se desvanece, la cámara se desliza hasta detrás del hombro del Padre, aparece "Padre Anselmo Quiroz · exorcista" y la pantalla funde a negro; entonces `MainMenu` carga el nivel. |
| `MainMenu` (cambios) | `MenuCanvas` | Botón y panel de **Controles** (WASD, mouse, Shift, Ctrl, clics, C, Q/rueda, F, E, R, 1–4, Tab, Esc) y la llamada a `MenuIntro` antes de `SceneFlow.StartInstance`. |
| `VP_Menu` (Volume) | `Art/Materials/Menu` | Post-proceso solo del menú: viñeta, grano de película, aberración cromática y colores lavados. |
| Sonido | escena | Música del menú, viento (`amb_xochimilco`) y el llanto de la Llorona en 3D desde donde está. |

**Prueba (Play Mode, `MainMenu`).** Se vio la escena con el Padre entre las veladoras y la Llorona al fondo; un apagón la trajo cerca. Controles abrió y Volver regresó. Al elegir Xochimilco, la cámara llegó al Padre, salió su nombre, fundió a negro y cargó `I1_Xochimilco`. Sin errores.

| Pregunta | Respuesta |
|---|---|
| ¿Cómo se anima el Padre sin animaciones? | Con el sistema Humanoid: una pose son números por músculo; el script baja los brazos y hace subir y bajar el pecho con un seno. |
| ¿Por qué la cámara se mueve sola? | Ruido Perlin: valores suaves que cambian poco a poco, así el movimiento no se ve mecánico ni repetitivo. |

#### Victoria, paso entre instancias y créditos finales (#48)

**Qué hace.** Al llegar **vivo** a la salida de una instancia, el juego se detiene y aparece el resumen:
- el título: "Escapaste de Xochimilco", "Escapaste de la hacienda"…;
- tiempo, muertes y notas leídas;
- los botones **Siguiente instancia** y **Salir al menú**.

En ese momento:
- se desbloquea la siguiente instancia en la selección;
- se guarda el **equipaje**: los 8 espacios, los materiales, las recetas y las notas pasan completos (GDD P4). No pasan los objetos clave, porque cada instancia tiene los suyos, y la vida empieza en 100.
- **Continuar** en el menú queda apuntando al inicio de la siguiente instancia.

Al escapar del ex-convento llega la **victoria final**:
- dice "¡La Tzitzimime ha sido sellada!" con un cierre de la historia;
- **Ver créditos** lleva al menú con los créditos abiertos;
- se borra la partida, porque ya no hay nada que continuar; la selección de instancias sigue abierta.

![Victoria de instancia](img/ui/victoria_instancia.png)
![Victoria final](img/ui/victoria_final.png)

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `VictoryScreen` | prefab `PF_VictoryScreen` en cada nivel | Escucha `LevelExit.Reached`. Busca en `InstanceCatalog` qué instancia es; si hay siguiente, la desbloquea y guarda el equipaje; si es la última, borra la partida. Detiene el juego (`timeScale` 0 y acciones del Padre apagadas) y cuenta las muertes con `Health.Died`. |
| `PlayerPersistence.CaptureForNextInstance` | Padre | Hace una foto del Padre para la siguiente instancia: inventario, materiales, recetas y notas, sin objetos clave y con la vida completa. |
| `SaveSystem.SaveCarry` / `LoadCarry` | estático | El equipaje va en su propio archivo (`equipaje_<escena>.json`), aparte de `partida.json`. Así elegir la instancia 2 desde la selección también te da lo que llevabas al terminar la 1. |
| `PlayerRespawn.Start` (cambio) | Padre | Al cargar un nivel: con Continuar, va al cuarto seguro guardado (o a la entrada con el equipaje); al empezar una instancia, aplica su equipaje si existe. |
| `SceneFlow` (cambio) | estático | `StartInstance` marca "instancia nueva". Siempre vuelve a encender las acciones del Padre al cambiar de escena, porque viven en un asset que sobrevive entre escenas. `ShowCreditsOnMenu` abre los créditos al volver al menú. |
| `LevelExit` (cambio) | salida | Ya no guarda (eso lo hace la victoria) y no cuenta a un Padre muerto. |

**Por qué así.**
- El equipaje va aparte de la partida: si el jugador vuelve a elegir una instancia desde el menú, empieza con lo que llevaba al terminar la anterior, y no vacío ni con cosas de otra partida.
- Los objetos clave no pasan: las muñecas de Xochimilco no sirven en la hacienda, y cada ancla pide sus propias ofrendas.

**Cómo se probó (Play Mode, desde el menú).**
1. Se borraron la partida, el equipaje y el progreso. Nueva partida → I1. Se le dieron al Padre 2 vendas, 3 aguas benditas, 7 de sal, 1 muñeca y 30 de daño, y se le llevó a la salida.
2. Victoria: "Escapaste de Xochimilco", juego detenido, instancia 2 desbloqueada.
3. **Siguiente instancia** → `CharroArena` con las vendas, el agua bendita y la sal, 0 muñecas y vida 100.
4. Salida → "Siguiente instancia". Luego Salir al menú → **Continuar** → `TzitzimimeArena` con el mismo equipaje.
5. Desde la pausa, Salir al menú → selección → instancia 2 → salida → siguiente → `TzitzimimeArena` con equipaje.
6. Salida final: "¡La Tzitzimime ha sido sellada!" → **Ver créditos** → menú con los créditos abiertos, sin partida guardada y con las 3 instancias abiertas.

**Errores que se encontraron en la prueba.**
- Si el Padre moría y su cuerpo terminaba en la zona de salida, contaba como escape. Ahora solo cuenta un Padre vivo.
- Decía "Escapaste de el ex-convento". Ahora cada nivel escribe su propio "de"/"del".

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Cómo pasa el inventario a la siguiente instancia? | La victoria guarda un `SaveData` con el inventario en `equipaje_<escena>.json`. Al cargar la siguiente escena, `PlayerRespawn` lo lee y se lo devuelve al Padre con `PlayerPersistence.Restore`. |
| ¿Cómo se sabe cuál es la siguiente instancia? | `InstanceCatalog` tiene las 3 en orden; se busca la escena actual y se toma la que sigue. |
| ¿Qué pasa al terminar el juego? | Victoria final, créditos y menú. Se borra la partida, pero la selección de instancias sigue abierta para rejugar. |

#### Contador de ofrendas (#160)

**Qué hace.** Arriba a la izquierda del HUD aparece el icono de la ofrenda de la instancia, con la cuenta **0/3**:
- **Xochimilco:** muñecas.
- **Hacienda:** monedas.
- **Convento:** fragmentos de obsidiana.

Cada vez que el Padre recoge una, la cuenta sube. Con las 3, se pone dorada. Colocarlas en el ancla no baja la cuenta, porque cuenta las que ya **encontró**. Mientras no tiene ninguna, el icono se ve apagado.

![Contador de ofrendas](img/ui/hud_ofrendas.png)

**Cómo funciona.**
- **`OfferingCounterUI`:** busca el `Anchor` de la escena para saber qué ofrenda es y cuántas pide (`Offering`, `Required`). Así sirve en las 3 instancias sin configurar nada. Si una escena no tiene ancla, como el cuarto de prueba, el contador se oculta.
- **La cuenta:** `encontradas = en la bolsa + colocadas en el ancla`. Se vuelve a dibujar con los eventos `KeyItemBag.Changed` y `Anchor.OfferingPlaced`, no en cada cuadro.

**Prueba (Play Mode, `I2_Hacienda`).** El contador:
- empezó en 0/3 con el icono de la moneda;
- subió a 2/3 al recoger 2 monedas;
- siguió en 2/3 al colocarlas;
- llegó a 3/3 en dorado con la tercera.

En el Editor se revisó que Xochimilco (muñeca), la hacienda (moneda) y el convento (obsidiana) tienen su ancla con 3 ofrendas.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué no baja al colocarlas? | Porque muestra cuántas encontró, que es lo que el jugador quiere saber para avanzar. El ancla muestra aparte cuántas lleva colocadas. |
| ¿Cómo sabe qué icono usar? | Lo toma del `ItemDefinition` de la ofrenda del ancla (`icon`). |

### 5.15 Audio y feedback
*Feedback visual: #44. Sonido: #115. Pendiente: #50 y las voces grabadas (#8, #9).*

#### Feedback visual y partículas (#44)

**Qué hace.**
- **Daño:** al recibir un golpe, los bordes de la pantalla se ponen rojos (una viñeta, ya no un recuadro completo) y la cámara tiembla. Las dos cosas son proporcionales al daño, así que un drenado pequeño casi no se nota y una embestida sí. Con 30 de vida o menos, los bordes laten en rojo como un corazón.
- **Golpes del Padre:** cada golpe que conecta suelta una ráfaga: rojo oscuro en personas, azul pálido en espíritus.
- **Objetos de fe:**
  - el agua bendita salpica gotas azules;
  - la veladora tiene flama y chispas;
  - la línea de sal destella;
  - la molotov arde con llamas y humo;
  - el copal echa humo de verdad, en lugar de la esfera blanca.
- **Luces de fuego:** todas titilan (veladoras, antorchas, lámparas y velas de las tres instancias y de los objetos).

![Efectos: fuego, humo y veladora · agua bendita · daño · golpe](img/ui/efectos_feedback.png)

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `PlayerLook.AddShake` | Padre | Un temblor con ruido de Perlin (suave, no saltos al azar) que se apaga con `Time.deltaTime`. Solo mueve la cámara, no hacia dónde mira el cuerpo. |
| `DamageFlashUI` (cambio) | `PF_DamageFlash` | Usa la viñeta `UI_Vineta.png` y llama a `AddShake` en cada golpe. El latido de vida baja usa un seno sobre el tiempo. |
| `HitEffects` | Padre | Escucha `PlayerCombat.HitLanded` y crea `VFX_GolpeHumano` o `VFX_GolpeEspiritu` según el tipo de `Health`. |
| `LightFlicker` | luces de fuego | Cambia la intensidad con ruido de Perlin; cada luz empieza en un punto distinto para que no titilen todas juntas. |
| Partículas | `Prefabs/VFX` y los prefabs de efectos | Sistemas de partículas de Unity con dos materiales: aditivo (fuego, chispas, gotas) y con transparencia (humo, sangre). Todos usan la textura `vfx_punto.png`, un punto suave. |

**Un error viejo que salió en la prueba.** El componente `DamageFlashUI` estaba apagado dentro del prefab desde #13, así que el destello rojo nunca había funcionado en ninguna escena. Se encendió y ahora se ve.

**Cómo se probó (Play Mode, `EnemyArena`).**
- Se crearon el fuego, la veladora, la línea de sal y el copal frente al Padre, y una salpicadura de agua bendita.
- Al recibir 25 de daño, la viñeta llegó a 0.78 de opacidad y la cámara tembló (inclinación de 11.5°, que se recupera).
- Un golpe de machete a un cultista soltó la ráfaga roja.
- En una sesión limpia no hubo errores nuevos en la consola.

#### Sonido sintetizado y música dinámica (#115)

**Qué hace.** Todo el juego suena, y casi todo el sonido está hecho **con código**, sin grabaciones. Son 53 archivos:
- **Armas:** el disparo y la recarga de la escopeta, el clic vacío, el machetazo y el golpe al conectar, la chancla y la cruz.
- **El Padre:** pasos en tierra, madera y piedra (4 de cada uno, para que no se repitan), un quejido al recibir daño, el latido con 30 de vida o menos y el jadeo al quedarse sin resistencia.
- **Objetos y altar:** la campanita del altar, el rezo (un coro bajo que crece mientras se mantiene R) y su final, el agua bendita, el cerillo de la veladora, el vidrio que se rompe, el fuego de la molotov, la sal, la venda y las puertas que rechinan.
- **Enemigos:** el cultista avisa con un **silbato de la muerte** azteca, un sonido real de la época mexica que suena a grito humano. La Llorona llora y grita, el caballo del Charro relincha y la Tzitzimime chilla con voces que desafinan entre sí.
- **Ambiente:** cada instancia tiene su fondo en loop. En Xochimilco hay grillos, ranas, agua y viento; en la hacienda, viento seco y cuervos; en el convento, un zumbido de piedra y gotas con eco, y además cada antorcha chisporrotea.
- **Música:** menú, tensión, ritual, aviso de horda, victoria y derrota (el corazón se detiene).

**Como en Left 4 Dead, la música avisa.** Normalmente solo se oye el ambiente. Cuando un cultista **persigue o ataca** al Padre, entra la música de tensión (cuerdas graves a 120 pulsos por minuto que chocan medio tono) y se va 4 s después de que lo pierden. Cuando empieza un encuentro suena el aviso de horda, unos metales que crecen y un tambor. Durante el ritual suenan tambores huehuetl, un teponaztli y un coro. Al morir, todo se apaga y suena la música de derrota.

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `Tools/Audio/sintetizar_sonidos.py` | herramientas | Genera los 53 WAV con numpy. Usa la síntesis clásica: ruido filtrado (viento, pasos, disparo), senos con envolvente (golpes, latido), parciales inarmónicos (campanas, metal) y una reverberación hecha por convolución con ruido que se apaga (cuartos, eco del convento). Los loops cruzan su final con su inicio para no tener corte. Con la misma semilla salen los mismos archivos. |
| `MusicDirector` | objeto `Audio_Director` de cada nivel | Cuatro capas: ambiente, tensión, ritual y horda. Cada medio segundo revisa si algún `CultistAI` está en `Chase` o `Attack`, escucha `Encounter.Started` y la etapa del `RitualController`, y sube o baja cada capa con `Mathf.MoveTowards` (fundido, nunca un corte). |
| `PlayerFootsteps` + `FootstepSurface` | Padre / pisos | Un paso cada 1.6 m caminando (2.3 m corriendo), medido por distancia, así que al estar quieto no suena. Un rayo hacia abajo busca `FootstepSurface` en el piso; si no hay, usa el suelo por defecto de la escena (piedra en el convento). Nunca repite el mismo clip seguido y varía un poco el tono. |
| `PlayerAudio` | Padre | Quejido con `Health.Damaged`, latido y jadeo en loop con fundido, y el sonido de cada objeto usado (`ItemDefinition.useClip`, avisado por el nuevo evento `Inventory.Used`). |
| `ThrownFlask.breakClip` | frascos | El vidrio al romperse, con `PlayClipAtPoint` porque el frasco se destruye. |
| `AudioVolume` | cada fuente | Las fuentes siguen el volumen de Efectos o Música de las Opciones. |

**Cómo se probó (Play Mode, Xochimilco y convento).**
- **Ambiente:** suena desde el inicio.
- **Pasos:** al caminar con W sonaron con tonos distintos (0.97, 1.01, 1.06…).
- **Persecución:** con un cultista persiguiendo, la tensión subió a su volumen y sonó la horda.
- **Poca vida:** al bajar a 25 de vida empezó el latido.
- **Convento:** el suelo por defecto es piedra y las 12 antorchas suenan.
- **Consola:** sin excepciones.
- **Archivos:** un script revisó que ningún WAV salga en silencio y que los loops cierren sin salto.

**El disparo de la escopeta se rehízo.** El primero sonaba raro: estaba muy saturado. Jesús escuchó cinco versiones y eligió la «pesada sostenida» (C1), de unos 4.5 s:
- **Las tres capas de un disparo real:** un chasquido muy corto, un estallido de cuerpo y un empuje grave de aire.
- **El trueno:** después del disparo rueda un trueno grave.
- **El final:** se oye el clic del cañón.
- **Más fuerte sin cambiar el volumen:** está comprimida para que el cuerpo y el trueno queden casi tan fuertes como el golpe inicial; suena más fuerte aunque su volumen máximo sea el mismo.

La genera `Tools/Audio/sintetizar_escopeta.py`, que crea las cinco candidatas siempre iguales y guarda la elegida.

**Lo que no se puede sintetizar** (queda en los issues #8 y #9 para grabarlo o conseguirlo con licencia):
- las voces con palabras: el Padre, el "¡Ay, mis hijos!" de la Llorona y los cultistas gritando;
- el rezo en latín;
- las risas de las muñecas.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿De dónde salieron los sonidos? | Los generó un script de Python con fórmulas de síntesis; no se descargó nada, por eso la licencia es propia. Se pueden cambiar y volver a generar. |
| ¿Cómo sabe la música cuándo ponerse tensa? | `MusicDirector` revisa el estado de los cultistas (`CultistAI.Current`). Si alguno persigue o ataca, sube la capa de tensión; si no, baja. |
| ¿Por qué los pasos van por distancia y no por tiempo? | Así coinciden con la velocidad (corriendo suenan más seguido) y no suenan al estar quieto o rezando. |
| ¿Por qué un silbato de la muerte para el cultista? | Es un instrumento mexica real usado en rituales, encaja con la secta y da miedo. Además se puede sintetizar con ruido filtrado, cosa que un grito humano no. |

#### Cambiar los sonidos por versiones de ElevenLabs (#210)

**Qué es.** `docs/AUDIOS_ELEVENLABS.md` lista los 118 sonidos del juego: qué son, cuándo suenan, cuánto duran y qué escribirle a ElevenLabs (una página que genera efectos, música y voces con inteligencia artificial) para obtener una versión más realista. Para las 24 frases del Padre da el texto exacto, porque el subtítulo dice eso mismo.

**Cómo funciona.** Unity no guarda "el sonido del machete" sino una referencia al archivo `machete_golpe.wav`. Si ese archivo se reemplaza por otro con el mismo nombre, todo lo que lo usaba suena con el nuevo, sin tocar escenas ni prefabs. `Tools/Audio/importar_elevenlabs.py` hace ese reemplazo: toma una carpeta con las descargas renombradas, las convierte con `ffmpeg` al formato del juego (WAV mono de 44.1 kHz, mono porque los sonidos 3D lo necesitan), recorta el silencio de los sonidos cortos (los loops de ambiente y música se dejan enteros para que empaten al repetirse) y al final corre `nivelar.py` para que el nuevo suene tan fuerte como los demás de su tipo.

**Por qué así.** Los sonidos actuales los sintetizamos nosotros con código; sirven, pero las voces suenan robóticas. Cambiarlos archivo por archivo permite mejorar primero lo que más se nota y regresar a cualquier original con Git.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Se pueden usar en el juego? | Con el plan gratis sí, porque el proyecto no se vende, pero hay que dar crédito a ElevenLabs en los créditos y en `LICENCIAS.md`. |
| ¿Por qué no se cambian a mano en Unity? | Porque habría que reasignar cada sonido en cada prefab y escena. Sobrescribir el archivo actualiza todas las referencias a la vez. |

### 5.16 Arte: modelos, animaciones e iluminación
*Cultista: issues #3 y #4. La Llorona: issues #17 y #18. El Charro Negro y su caballo: issues #17 y #37. La Tzitzimime: issues #17 y #41. Objetos clave: #29. Props: #19. Brazos del Padre: #28. Pendiente: iluminación, texturas (#101), cielo (#102) y ambiente (#103).*

**Qué hace.** Los personajes se diseñan en una **ficha** (`docs/personajes/`) y se construyen en Blender **con código**: un script arma el modelo low-poly con formas simples, le pone esqueleto, lo anima y lo exporta a Unity. El Cultista es el primero: túnica negra plisada, capucha de tela honda, máscara ritual de hueso con la estrella de ocho puntas en la frente y ojos rojos, la estrella plana en el pecho y un machete. Tiene unos 1 620 triángulos y 5 animaciones: `Idle`, `Walk`, `Run`, `Attack` y `Death`.

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| Ficha | `docs/personajes/cultista.md` | Silueta, medidas en metros, paleta en hex, presupuesto de polígonos, huesos y lista de animaciones. Es el "concept art" en texto. |
| Renders de la ficha | `docs/personajes/img/chr_cultista_frente.png` y `_perfil.png` | Vista de frente y de perfil en postura en T, generadas por el script. |
| `Tools/Blender/lowpoly_humanoid.py` | herramientas compartidas | Crea materiales con los colores de la ficha, el esqueleto humanoide con nombres estándar, las piezas (tubos, cajas, esferas, tela plisada por revolución, la estrella, la hoja del machete) y las animaciones; exporta el FBX. |
| `Tools/Blender/chr_cultista.py` | el personaje | Usa esas herramientas para armar al Cultista pieza por pieza y definir sus 5 animaciones. Se ejecuta con `blender -b --factory-startup --python Tools/Blender/chr_cultista.py`. |
| `chr_cultista.fbx` | `Art/Models/Characters` | Malla, materiales, esqueleto y animaciones. Unity lo importa como **Humanoid** y separa cada animación en un clip. |
| `AC_Cultista.controller` | `Art/Animations` | Animator: un *blend tree* "Locomotion" pasa de `Idle` a `Walk` y `Run` según el parámetro `Speed`; los triggers `Attack` y `Die` lanzan esas animaciones. Lo usará la IA del Cultista (#15). |

**Por qué así.**
- **Modelar con código en vez de IA 3D y Mixamo:** no dependemos de planes gratis, cuentas externas ni licencias de terceros; el modelo se puede regenerar al cambiar la ficha; y el estilo low-poly encaja con el arte del GDD. Para la defensa, el script es una explicación paso a paso de cómo se construyó.
- **Pesado rígido:** cada pieza sigue a un solo hueso. En personajes low-poly con ropa holgada se ve bien y nunca deforma raro. La túnica cubre las piernas, así que al caminar solo se ven las sandalias.
- **Humanoid en Unity:** los huesos usan los nombres estándar (`Hips`, `Spine`, `LeftUpperArm`…), así que Unity los reconoce. Ser Humanoid permite reutilizar el mismo Animator con otros personajes humanos.
- **Animaciones en el sitio:** el personaje no se desplaza dentro de la animación; lo mueve el `NavMeshAgent`. Así la velocidad real y la del dibujo no se pelean.
- **Rotaciones en ejes del mundo:** el script describe las poses como "el brazo apunta hacia adelante y abajo", no con ángulos locales de cada hueso, que son difíciles de razonar.

**La Llorona** (`Tools/Blender/ent_llorona.py`, ficha `docs/personajes/llorona.md`) se hizo con el mismo método: muy delgada y de 2.20 m (más alta que el Padre), vestido blanco suelto hasta el suelo con el borde en jirones (parece flotar), cabello negro en mechones largos que casi siempre le tapa la cara, brazos huesudos con codos marcados y dedos largos; unos 2 330 triángulos. Entre los mechones a veces se ve su cara demacrada con ojos rojos que brillan. Cada mechón está partido: arriba sigue a la cabeza y abajo al pecho, para que no atraviese el vestido cuando se encorva. Sus animaciones son `Idle` (solloza encorvada), `Stalk` (se desliza lenta), `Walk` (se acerca con los brazos al frente), `Grab` (abre los brazos y los cierra sobre el jugador) `Vanish` (se dobla y se hunde en el suelo; el desvanecido lo hará el material en el #35) y `Scream` (echa la cabeza atrás y se le ve la cara). Su Animator es `AC_Llorona`.

**El Charro Negro y su caballo** (`Tools/Blender/ent_charro.py` y `ent_caballo.py`, ficha `docs/personajes/charro.md`) son dos modelos. El caballo no es humano, así que su esqueleto es **Generic** (no Humanoid): 21 huesos propios, con las patas traseras en ángulo como un caballo real, y clips `Idle`, `Gallop`, `Charge` (se encabrita y arremete), `Hit` y `Dissolve`. El caballo se modela con un **loft**: anillos a lo largo del cuerpo, cada uno pegado a su hueso, que forman una sola pieza (cruz, lomo y grupa) en vez de esferas sueltas; igual el cuello y la cabeza. El caballo es un caballo de guerra escalado ×1.15 (cruz a ~1.9 m), musculoso, con patas de cilindros gruesos, cabeza ancha y crin corta; monta a pelo (sin silla). El jinete sí es Humanoid y robusto: chaqueta de charro entallada con solapas y bordado de plata, guantes con dedos, moño rojo oscuro, sombrero de ala ancha asentado sobre una calavera con brasas rojas en los ojos. Las riendas llegan a sus manos: cada rienda tiene un extremo pegado a la cabeza del caballo y el otro al hueso donde va montado, justo donde quedan sus manos en `RideIdle` (se midió en Blender). Se modela de pie y la postura de montar sale de sus clips (`RideIdle`, `RideGallop`, `Offer`, `Dissolve`). En el prefab `PF_CharroNegro`, el jinete es hijo del hueso `Saddle` del caballo, así que va pegado a la silla en cualquier movimiento.

**La Tzitzimime** (`Tools/Blender/ent_tzitzimime.py`, ficha `docs/personajes/tzitzimime.md`) es el jefe final: una figura de 3.2 m inspirada en los seres de las estrellas del mito mexica, encorvada, con cráneo de ojos rojos y mandíbula abierta, un sol negro de obsidiana detrás de la cabeza (tocado ceremonial), cuerpo esquelético oscuro como el cielo con puntos de luz, taparrabo de tiras y huesos, púas en la espalda y garras muy largas. Sus clips son `CeilingCrawl` (gatea; el código la pone en el techo), `CeilingAttack`, `Reveal` (el copal la quema), `FinalIdle`, `FinalAttack` y `Defeat`.

**Los objetos clave** (*issue #29*) se hicieron con el mismo método, pero sin esqueleto. `Tools/Blender/lowpoly_props.py` tiene las piezas para objetos fijos: revolución, cilindro, caja, esfera, prisma y "casco convexo" para piedras. `obj_objetos_clave.py` arma los tres:

| Objeto | Tamaño | Cómo se reconoce de lejos | Triángulos |
|---|---|---|---|
| Muñeca ofrenda (`obj_muneca.fbx`) | 0.40 m | Porcelana blanca sucia, pelo negro largo y listón rojo, como las muñecas colgadas de Xochimilco; brilla blanco | ~700 |
| Moneda del pacto (`obj_moneda.fbx`) | Ø 0.26 m en el juego | Oro viejo con la estrella de ocho puntas del culto en rojo por ambas caras; brillo dorado | ~300 |
| Fragmento de obsidiana (`obj_obsidiana.fbx`) | 0.38 m en el juego | Esquirla negra brillante con vetas rojas que emiten luz; brillo rojo | ~70 |

![Objetos clave](img/props/objetos_clave.png)

En Unity cada uno tiene su prefab (`Prefabs/Items/ObjetosClave/PF_ObjetoClave_*`) con:
- `KeyItemPickup`;
- un collider fijo para que F siempre lo encuentre;
- una luz pequeña de su color;
- `PickupSpin`, que gira el modelo y lo hace flotar 5 cm para que llame la atención en la oscuridad.

Al tomarlo se apagan el modelo, el collider y la luz. Los mismos modelos aparecen sobre cada ancla al colocar las ofrendas. Las 10 muñecas colgadas de Xochimilco también son ahora el modelo de la muñeca.

![Muñeca a 8 m](img/props/muneca_8m.png)

**Los props de crafteo y combate** (*issue #19*) salen de `Tools/Blender/obj_props.py`. Son 11 modelos de 40 a 260 triángulos, a tamaño real:
- machete;
- escopeta de dos cañones;
- tres botellas que se distinguen por el color del vidrio: verde vacía, azul pálido con una cruz para el agua bendita y ámbar con trapo para la molotov;
- veladora roja con flama;
- costal de sal;
- cruz de plata;
- chancla;
- sahumerio de copal con brasas;
- venda.

![Props](img/props/props.png)

**Dónde se usan.**
- **En el suelo:** `ItemDefinition` tiene un campo nuevo, `model`. `PickupItem` oculta su caja y muestra ese modelo un poco más grande (×1.4) para que lo pequeño se vea. Así un solo prefab de pickup sirve para todo: alijos, botín de cultistas y objetos tirados.
- **Efectos:** el frasco que se lanza (agua bendita o molotov) es la botella, y la veladora colocada y el sahumerio del copal usan sus modelos.
- **Primera persona:** la escopeta es el modelo nuevo. El machete, la cruz y la chancla se verán en la mano cuando existan los brazos del Padre (#28).

![Escopeta, veladoras y copal en el juego](img/props/escopeta_vela_copal.png)

**Detalles que salieron en la prueba.**
- La linterna estaba en el mismo lugar que la escopeta (abajo a la derecha) y le daba de frente a centímetros: la culata salía blanca. Ahora la linterna va a la izquierda (la mano libre) y la escopeta es de metal mate.
- El humo del copal era una esfera blanca opaca que tapaba la vista; ahora es semitransparente. El efecto final del humo queda para #44.

**Los brazos del Padre** (*issue #28*, `Tools/Blender/chr_brazos_padre.py`) son el único modelo que el jugador ve todo el tiempo:
- mangas de sotana negra con puño blanco y un rosario de madera en la muñeca izquierda; desde el issue #111 las manos son **cubos sin dedos** (un estilo low-poly más simple que se lee mejor de lejos; ~780 triángulos);
- se modelaron **desde la cámara**: la cámara está en el origen y los hombros quedan justo detrás y abajo de ella, así que en Unity el modelo cuelga de la cámara sin acomodarlo;
- esqueleto Generic de 8 huesos, uno de ellos `RightGrip` en la palma, donde se sujeta el arma;
- 5 clips: `Idle` (respiración), `Attack` (sube el brazo y corta en diagonal), `Pray` (manos juntas), `Throw` (atrás del hombro y al frente) y `PickUp` (se estira al frente).

**Brazos recortados del Padre completo (#190).** Desde este issue las mangas y manos ya no son tubos y cubos: son las del Padre real, un modelo completo de TRELLIS (sotana, alzacuello, estola; fuente `Tools/Modelos/padre_trellis.glb`) al que Mixamo le puso esqueleto (`Characters/Padre/padre.fbx`). El esqueleto de brazos, los 5 clips, `RightGrip` y todo el sistema de arriba **no cambiaron**. `Tools/Blender/brazos_padre_trellis.py` corre `chr_brazos_padre.py` y solo cambia la malla:
1. abre el cuerpo rigueado y se queda con los vértices que siguen sobre todo a un hueso del brazo (brazo, antebrazo, mano, dedos); la sotana y el pecho se descartan;
2. cada hueso del brazo de Mixamo tiene un "marco" (a lo largo del hueso y hacia afuera, donde queda el dorso de la mano) y su pareja en nuestro esqueleto también. Cada vértice se mueve del brazo en pose A al brazo de primera persona conservando su lugar respecto a sus huesos, mezclado por sus pesos de Mixamo;
3. se pega a nuestros huesos por cercanía (dos huesos más cercanos), igual que el caballo del Charro.

Quedan ~1,750 triángulos con la textura del Padre (`T_Padre`, 1024 px porque se ven a 30 cm, sin filtrado; material `M_Padre`). ¿Por qué no se usó Mixamo para animarlos? Mixamo anima cuerpos completos; habría que rehacer el sistema de primera persona (cámara en la cabeza, máscaras de avatar, una animación por arma). Recortar los brazos da el aspecto real sin tocar lo que ya funciona.

![Brazos del Padre real en el juego](img/ui/brazos_padre_trellis.png)

**Machete, escopeta y ballesta de TRELLIS (#192).** Las tres armas que más se ven en la mano son ahora modelos de TRELLIS (fuentes en `Tools/Modelos/*_trellis.glb`), con textura de 512 px sin filtrado (`Props/Armas/T_*.png`, materiales `M_Machete`, `M_Escopeta`, `M_Ballesta`). Cada `PF_Vista_*` se había acomodado a mano para que el arma quedara en la palma (`RightGrip`) o frente a la cámara; para no perder ese trabajo, `Tools/Blender/armas_trellis.py` pone cada arma nueva **en el mismo marco que la vieja**:
- mismo eje largo y el mango o la culata en el mismo extremo (la escopeta y la ballesta se giraron 180°; el machete viejo estaba acostado, así que se giró para que el lomo recto y el filo curvo queden del mismo lado);
- mismo largo y mismo centro que el modelo anterior;
- reducido a 800 caras (machete), 1,200 (escopeta) y 1,500 (ballesta).

En Unity solo se cambió la malla y el material dentro de cada `PF_Vista_*`; su posición, giro y escala no se tocaron. La escopeta nueva es más alta que la anterior (tiene culata y martillos reales), así que se ve más grande en pantalla.

![Machete, escopeta y ballesta nuevos en la mano](img/ui/armas_trellis.png)

**Machete vertical, recarga visible y revisar el arma (#196).**
- **Machete:** antes cruzaba la pantalla de lado. Ahora va vertical, con la punta hacia arriba e inclinada 55° al frente, el filo hacia adelante y el mango en el puño; se ve de canto (delgado) y casi no tapa la vista. Solo cambió el transform del modelo dentro de `PF_Vista_Machete`.
- **`ViewModelMotion`** (`Scripts/Player`): mueve un solo Transform (el modelo de los brazos, o `Shotgun_View`, donde aparecen las armas de fuego) un poco fuera de su pose y lo regresa, encima de su animación, sin pelear con el Animator (que mueve los huesos de adentro).
  - **Al recargar** (`PlayerShotgun.IsReloading`): el arma baja y se inclina hacia la esquina; antes la recarga solo sonaba, ahora también se ve (la rúbrica pide aviso visual o sonoro en cada acción).
  - **AFK:** si en 8 s no se mueve, no mira ni presiona nada, el Padre revisa el arma: la acerca al centro, la gira para verla (1.4 s) y la regresa; se repite cada 12 s. Cualquier tecla o movimiento del mouse lo interrumpe al instante.
  - Las poses y tiempos son campos del Inspector (los brazos giran menos que las armas de fuego porque su pivote está en la cámara).

![Revisando el machete (AFK) y recargando la escopeta](img/ui/arma_afk_recarga.png)

**Puño cerrado y render PS1 (#200).**
- **El machete atravesaba la mano** porque la mano de TRELLIS está abierta. `close_right_hand()` en `Tools/Blender/brazos_padre_trellis.py` cierra la mano derecha: cada vértice más allá de los nudillos gira hacia la palma alrededor de la línea de los nudillos, más mientras más lejos está (las puntas de los dedos se doblan 105°). Después, en Play Mode se midió el centro del puño (el promedio de los vértices alrededor de `RightGrip`) y el mango del machete se movió ahí. La mano izquierda sigue abierta.
- **Aspecto PS1 en todo el juego:** en `Assets/Settings/PC_RPAsset` el *Render Scale* bajó a **0.4** y el escalado es **Point**. Unity dibuja el 3D a 40 % de la resolución y lo agranda sin suavizar, así que los bordes salen pixelados como en la PlayStation 1, y combina con las texturas de 128 px sin filtrado. La interfaz no se ve afectada porque se dibuja encima a resolución completa. De paso el juego corre más rápido (dibuja menos de una quinta parte de los píxeles).

![Machete en el puño, con render PS1](img/ui/psx_puno_machete.png)

![Brazos en el juego](personajes/img/brazos_juego.png)
![Machete, ataque, cruz y chancla en la mano](personajes/img/brazos_armas.png)
![Las 5 poses vistas desde la cámara (render de Blender)](personajes/img/brazos_hoja.png)

| Pieza | Dónde | Qué hace |
|---|---|---|
| `AC_BrazosPadre` | `Art/Animations` | `Idle` ↔ `Pray` con el bool `Praying`. Los triggers `Attack`, `Throw` y `PickUp` saltan desde cualquier estado y regresan a `Idle`. |
| `FirstPersonArms` | cámara del Padre | No decide nada, solo escucha lo que otros sistemas ya avisan: `PlayerCombat.Swung` → `Attack`; `PlayerPrayer.ProgressChanged` y R en el ritual → `Praying`; `ItemUser.Threw` → `Throw`; `ItemUser.Placed` e `Interactor.Interacted` → `PickUp`. Pone en la mano el `viewModel` del arma cuerpo a cuerpo y se oculta con la escopeta, que tiene su propio modelo. |
| `MeleeWeaponDefinition.viewModel` | `WPN_*` | El modelo en la mano: `PF_Vista_Machete`, `PF_Vista_Cruz` y `PF_Vista_Chancla`. |
| Eventos nuevos | `Interactor`, `ItemUser`, `ThrowEffect`, `PlaceEffect` | Avisos de "usó F", "lanzó" y "colocó", para que los brazos reaccionen sin que esos scripts conozcan a los brazos. |

**Detalles que salieron en la prueba.**
- En reposo, las manos apenas asomaban abajo, y el ataque y el recoger sacaban el brazo del cuadro: el hombro está debajo de la cámara, así que el antebrazo tiene que subir para verse. Se subieron los brazos (las manos quedan unos 18° abajo del centro) y se ajustaron las poses viendo cada cuadro desde la cámara.
- **Issue #111:** el machete se alargó a 0.85 m (hoja de 0.66 m) y llega a 2.4 m; la escopeta en primera persona se ve un 20 % más grande.
- **Issue #113:** aún parecía cuchillo porque la hoja apuntaba al frente y se veía de canto. Ahora mide 1.2 m, se ensancha hacia la punta, va casi vertical y muestra su cara plana a la cámara (un script calculó el giro desde la cámara). Golpea cada 0.4 s y llega a 2.8 m. La escopeta se ve 2.4 veces su tamaño y más cerca de la cámara.
- **Issue #117:** vertical y de frente parecía una espada enorme. Ahora va **inclinado** hacia el centro de la pantalla (arriba, a la izquierda y un poco al frente), con el mango dentro del puño y al 70 % de tamaño. Un script en Play Mode calculó la rotación desde la cámara: primero apunta la hoja en esa dirección, luego la gira sobre su eje para mostrar la cara plana, y coloca el centro del mango en el hueso `RightGrip`.

![Machete inclinado: reposo y golpe](img/ui/machete_agarre.png)

![Puño, machetazo y escopeta nueva](img/ui/armas_nuevas.png)

- Las armas salían apuntando a un lado. En vez de adivinar ángulos, un script mide el eje largo de cada modelo y lo gira hacia la dirección deseada vista desde la cámara: el machete arriba y al frente, la cruz casi vertical.

**Cómo se probó.** En Blender se renderizaron cuadros de cada animación desde el FBX exportado. En Unity, el avatar es Humanoid válido con los 19 huesos mapeados, el personaje mira hacia +Z, y en Play Mode pasa por `Locomotion`, `Attack` (0.87 s) y `Death` (termina tirado en el suelo) sin errores.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Por qué no usaron Mixamo como decía el plan? | Mixamo pide cuenta de Adobe y subir el modelo; con código el esqueleto y las animaciones son nuestros, se regeneran y no dependen de un servicio. |
| ¿Qué es un rig? | El esqueleto: huesos dentro del modelo. Al girar un hueso, la parte del modelo pegada a él se mueve. |
| ¿Cómo sabe el brazo cuándo atacar? | `FirstPersonArms` escucha el evento `Swung` de `PlayerCombat` y activa el trigger `Attack` del Animator. El combate no sabe que existen los brazos. |
| ¿Por qué los brazos desaparecen con la escopeta? | La escopeta ya tiene su propio modelo en primera persona; mostrar ambos taparía la pantalla. |
| ¿Por qué tan pocos polígonos? | El GDD pide low-poly y en una oleada hay varios cultistas a la vez; unos 1 620 triángulos dejan rendimiento de sobra. |
| ¿Cómo camina la Tzitzimime por el techo si su animación es en el suelo? | La animación es un gateo normal; en el juego el código gira el modelo 180° y lo pega al techo. Así una sola animación sirve y no hay que hacer física de techo. |
| ¿Por qué el caballo no es Humanoid? | Humanoid es solo para cuerpos humanos (cabeza, dos brazos, dos piernas). Un cuadrúpedo usa un esqueleto Generic con sus propios huesos y sus clips se reproducen tal cual. |
| ¿Por qué a veces un modelo se veía hueco? | Unity dibuja cada cara de un solo lado (por fuera). Si un tubo queda abierto y dos piezas se separan al moverse, por la abertura se ve el interior y el modelo parece vacío. Se arregló cerrando las piezas del torso y haciéndolas traslapar. |
| ¿Por qué la manga empieza en el hombro y no dentro del cuerpo? | Con pesado rígido, la parte de la manga que quedara dentro del torso giraría hacia arriba al bajar el brazo y saldría por el hombro. Por eso la manga empieza en la articulación y una esfera redondea el hombro. |
| ¿Cómo va el jinete arriba del caballo? | Es hijo del hueso `Saddle` del caballo: Unity mueve a los hijos con su padre, así que cuando el caballo galopa o se encabrita, la silla se mueve y el jinete con ella. Cada uno tiene su propio Animator. |
| ¿Por qué casi no se le ve la cara a la Llorona? | Da más miedo lo que se ve a medias: el cabello la tapa casi siempre y solo a veces, entre los mechones o cuando grita, aparecen la cara y los ojos rojos. Los ojos son un material emisivo, así que brillan en la oscuridad sin necesitar luz. |
| ¿Cómo "flota" la Llorona? | El vestido toca el suelo y las piernas casi no se mueven al deslizarse, así que el movimiento se lee como un deslizamiento, no como pasos. |
| ¿Por qué una máscara y no una cara? | Se ve de lejos con la linterna en la oscuridad, refuerza la identidad del culto (la estrella en la frente) y evita modelar y animar un rostro. |
| ¿Cómo sabe Unity qué animación poner? | El Animator Controller tiene estados y transiciones: `Speed` elige entre quieto, caminar y correr; los triggers `Attack` y `Die` saltan a esas animaciones. |
| ¿Qué es Humanoid? | Un tipo de esqueleto que Unity entiende como cuerpo humano (cabeza, brazos, piernas). Permite compartir animaciones entre personajes humanos. |

#### La mezcla (#50)

**Qué hace.** Que nada tape lo importante: las voces y los enemigos se oyen claros, el ambiente queda de fondo y todos los pasos suenan igual de fuerte en cualquier suelo. Cuando el Padre habla, la música y el ambiente bajan un poco y regresan al terminar.

**Cómo funciona, en dos capas.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `Tools/Audio/nivelar.py` | herramientas | **Iguala los sonidos del mismo tipo.** Los scripts de síntesis normalizan por el pico, y eso no corresponde con qué tan fuerte se siente un sonido: entre el más bajo y el más alto había 23 dB. Este script mide el volumen percibido (los 400 ms más fuertes, en dBFS) y ajusta la ganancia de cada WAV a la meta de su tipo: pasos −24, voces −16, enemigos −13, ambientes de fondo −22, disparo −10. Sin pasar de 0.97, para no saturar. Se corre después de generar los sonidos. |
| `AM_Principal` (AudioMixer) | `Audio/Mixers` | **Balancea los tipos entre sí.** Cuatro grupos bajo Master: Música (−3 dB), Ambiente (−4 dB), Efectos (0) y Voces (0). Cada `AudioSource` del juego sale por su grupo (`outputAudioMixerGroup`). |
| `VoiceDucking` | HUD | Mientras suena la voz del Padre, baja 8 dB los dos volúmenes expuestos del mixer (`VolMusica` y `VolAmbiente`) y los regresa al terminar. |
| `AudioVolume` | cada fuente | Los controles de Música, Efectos y Voces de las Opciones (#47) siguen escalando cada fuente. |

**Cómo se probó (Play Mode, Xochimilco).**
- **Ducking:** antes de hablar, música −3 dB y ambiente −4 dB; mientras habla el Padre, −11 y −12; al terminar regresan solos.
- **Ruteo:** el ambiente de la escena sale por el grupo Ambiente.
- **Consola:** sin errores.

**Música en cada pantalla:** el menú tiene su tema. En el juego suena el ambiente, y la música de tensión entra cuando hay peligro (#115). El ritual tiene sus tambores, y la derrota y la victoria su propia música.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Qué es un AudioMixer? | Una consola de sonido dentro de Unity: los sonidos se agrupan en canales y cada canal tiene su volumen y sus efectos. Cambiar un canal afecta a todos sus sonidos. |
| ¿Por qué nivelar los archivos si ya hay mixer? | El mixer ajusta categorías completas. Si dentro de una categoría un paso suena 7 dB más bajo que otro, el mixer no lo arregla; nivelar sí. |
| ¿Qué es el "ducking"? | Bajar un sonido para que otro se oiga. Aquí la música se agacha cuando el Padre habla, igual que en Left 4 Dead. |

#### Voces y sonidos que faltaban (#123)

**Qué hace.** El Padre ya habla: sus 24 frases suenan con voz cuando salen los subtítulos, y también con los subtítulos apagados. Además:
- **Rezo:** al rezar murmura en latín sobre el coro.
- **La Llorona:**
  - al salir del agua llama «¡Ay, mis hijos!»: lejos con eco o cerca susurrado, según dónde esté el Padre;
  - cuando lo persigue, lo grita.
- **El cultista:** gruñe en cada machetazo y grita al morir.
- **El caballo del Charro:**
  - galopa cuando embiste y va al paso cuando lo sigue;
  - las espuelas suenan al embestir;
  - quieto, no suena.
- **La Tzitzimime:** vibra cuando está cerca.
- **Xochimilco:** en la chinampa de las muñecas se oyen risas de niña, lentas y desafinadas; a lo lejos suenan campanas de pueblo, y el remo de la trajinera suena mientras avanza.
- **Hacienda:** la campana de la capilla dobla de vez en cuando, y las monedas tintinean al recogerlas.
- **Convento:** junto al ancla canta la secta, y una campana muy grave marca el inicio del ritual.

**Cómo se hicieron las voces.** No hay grabaciones: se generan con código y Jesús las aprobó una por una en una página para escucharlas.

| Herramienta | Qué hace |
|---|---|
| **espeak-ng** | Programa que convierte texto en voz. Decide los sonidos, su duración y la melodía de cada frase. |
| **MBROLA**, voz **mx2** | Pone el timbre de una voz mexicana grabada en pedacitos. |
| `Tools/Audio/sintetizar_faltantes.py` | Lo demás: la voz cansada del Padre, que sostiene la última palabra de cada frase; la "melodía viva", con variaciones de tono y ritmo para que no suene a robot; las copias desafinadas de la Llorona y las muñecas; el eco y la distorsión. |

La risa de las muñecas se escribió sonido por sonido (duración y tono), con la voz más aguda y la garganta más chica para que suene a niña. Los efectos (galope, campanas, remo…) se sintetizan igual que en #115.

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `VoiceLines` | `Data/Textos/VoiceLines.asset` | Lista de frase → audio. `SubtitleUI.Show` busca ahí el texto y reproduce su voz, así `PadreVoice` y los `SubtitleTrigger` no cambiaron. |
| `AmbientOneShots` | objetos `Audio_123` de cada nivel | Cada cierto tiempo al azar (por ejemplo, de 15 a 30 s) toca un sonido de su lista, sin repetir el mismo dos veces, y solo si el Padre está cerca. |
| Cambios en entidades | `LloronaEntity`, `CultistAI`, `CharroNegroEntity`, `PlayerPrayer`, `TrajineraRide`, `MusicDirector` | Cada script reproduce su sonido en el momento que ya conocía: al salir del agua, al atacar, al morir, según la velocidad del caballo, al rezar, mientras la trajinera avanza, al empezar el ritual. |
| Pasos en agua | `FootstepSurface.Water` | Listos para cualquier charco u orilla pisable; hoy no hay agua donde caminar. |

**Cómo se probó (Play Mode).**
- **Voz del Padre:** «Levántate, Anselmo» sonó con su voz. Todas las frases de `PadreLines` y de los letreros encontraron su audio.
- **Cultista:** al atacar sonó el gruñido y al morir su grito.
- **Charro:** galope al embestir, herraduras al seguir y silencio al detenerse.
- **Llorona:** su llamado al salir del agua.
- **Trajinera:** el remo suena solo mientras avanza. Había dos trajineras y al principio solo una tenía remo; se corrigió.
- **Consola:** sin errores del juego.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Cómo sabe el juego qué audio va con cada frase? | `VoiceLines` guarda pares texto-audio. Cuando se muestra un subtítulo, se busca su texto sin las comillas « ». |
| ¿Qué es MBROLA? | Un sintetizador de voz de la Universidad de Mons que arma la voz con pedacitos de grabaciones reales. espeak le dice qué decir y con qué melodía. |
| ¿Por qué la voz suena un poco irregular? | A propósito: una voz real nunca sostiene un tono exacto ni un ritmo de metrónomo. Se agregaron pequeñas variaciones al azar. |

#### Texturas de los niveles (#101)

**Qué hace.** Los pisos y paredes de las tres instancias ya no son colores planos. Hay tierra con piedritas en los caminos, pasto en las chinampas, tablones en la madera, adobe con aplanado caído en la hacienda, mampostería de piedra en el convento y las tumbas, lajas en el piso del convento y ondas en el agua. Cada textura trae un **mapa de normales**, así que la linterna marca las juntas y las vetas.

![Texturas: color arriba, relieve abajo](img/texturas.png)
![Xochimilco, hacienda y convento con texturas](img/niveles_texturas.png)

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `Tools/Texturas/generar_texturas.py` | herramientas | Genera 7 texturas de 512 × 512 con numpy. Usa ruido fractal hecho en frecuencias (se repite sin costura), Voronoi que da la vuelta (piedras, grietas) y patrones de ladrillos y tablones. De cada una sale el color y el mapa de normales, calculado desde una altura. |
| Color casi blanco | materiales `M_BO_*` | La textura **multiplica** el color del material, así que cada material conserva su color de la paleta y solo gana detalle. |
| `WorldUVBaker` | `Assets/_Project/Editor` (menú *Ánimas → Texturas*) | Los niveles están hechos con cubos de Unity, cuyos UV van de 0 a 1 en cada cara sin importar su tamaño: la textura se estiraría en un muro de 20 m. La herramienta crea una copia de la malla con UV **en metros**: cada cara usa los dos ejes que cubre (proyección de caja). La repetición del material dice cuántos metros abarca una copia de la textura (2 a 3 m). Las copias se reutilizan por tamaño: 167 mallas para 309 objetos. |

**Cómo se probó.**
- **Play Mode:** se recorrieron las tres instancias sin errores en la consola.
- **FPS:** en el Editor, el promedio fue de 52 en Xochimilco y 59 en hacienda y convento. El costo lo ponen los modelos de vegetación, no las texturas. La medición formal en el build es el issue #65.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿De dónde salieron las texturas? | Las generó un script con fórmulas de ruido; la licencia es propia. |
| ¿Por qué no se estiran en las paredes largas? | Porque `WorldUVBaker` les da UV medidos en metros. Si un muro mide el doble, la textura se repite el doble de veces. |
| ¿Qué es un mapa de normales? | Una imagen que le dice a la luz hacia dónde apunta cada punto de la superficie. Así una pared plana parece tener juntas y relieve sin agregar polígonos. |

#### Props, items y armas de Meshy (#202)

**Qué cambió.** 17 objetos que se habían hecho en Blender por script, más la trajinera, ahora son modelos de **Meshy** (imagen → 3D, modo *Smart Topology*, ~1,500 caras, textura *Meshy N1* de solo color): agua bendita, molotov, copal, moneda, caja de balas, muñeca (objeto clave), obsidiana, costal de sal, veladora, venda, virotes, pistola, metralleta, chancla, martillo chillón y cruz. Los cartuchos de escopeta tenían el modelo del costal de sal; ahora tienen su propia caja (`obj_cartuchos`). Las fuentes están en `Tools/Modelos/Meshy/`.

![Chancla, cruz, martillo y metralleta en la mano](img/ui/armas_meshy.png)

**Cómo se hizo sin tocar prefab por prefab.** Cada modelo viejo (`obj_*.fbx`) lo usan muchas cosas a la vez: el item del inventario (`ITM_*`, campo `model`), lo que se lanza o se coloca (`PF_FrascoAguaBendita`, `PF_VeladoraColocada`…), el arma en la mano (`PF_Vista_*`) y los niveles (monedas, muñecas, obsidiana, veladoras, la trajinera). `Tools/Blender/props_meshy.py` escribe el modelo nuevo **dentro del FBX viejo**:
1. lo pone en el **marco del modelo anterior**: los que están de pie (botellas, vela, cruz…) se ajustan a la misma altura y se paran en el mismo piso; los alargados (pistola, metralleta, virotes, martillo, trajinera) se giran para que su eje largo coincida y el extremo correcto (la empuñadura, la cabeza del martillo) quede del mismo lado; las cajas y la venda se ajustan a su medida mayor;
2. le deja **el mismo nombre de objeto y de malla**. Unity identifica las piezas de un FBX por su nombre, así que todas las referencias siguen apuntando a "la misma" malla y se actualizan solas.

En Unity, cada FBX tomó su textura (`Art/Textures/Meshy/T_*.png`, 512 px, filtro Point) y un material URP Lit (`Art/Materials/Meshy/M_*.mat`).

**Detalles.**
- **Aros sueltos:** la chancla y el martillo venían con un aro delgado alrededor (un defecto de la generación). El script borra las piezas sueltas planas que son huecas, que ocupan casi todo el modelo a lo largo y a lo ancho, o que están lejos de su centro; y en el martillo, además, las caras de un plano que quedan fuera de su silueta. Solo se aplica a esos dos: en una caja o un costal las paredes delgadas son parte del objeto.
- **Chancla en el puño:** tomada del talón dentro del puño cerrado, con la punta hacia arriba y la tira hacia el Padre (`PF_Vista_Chancla`). **Cruz:** al 70 % (la nueva tiene brazos anchos) y con algo de brillo metálico para que la linterna la haga ver plateada.
- **Para repetirlo:** el script toma como marco el FBX que esté en el disco, así que antes de volver a correrlo hay que regresar los `obj_*.fbx` a su versión anterior con git (o pasarle solo el nombre del modelo a rehacer: `-- chancla`).

**Prueba (Play Mode, `I1_Xochimilco`).** Se equiparon pistola, metralleta, chancla, martillo y cruz y se vieron en su lugar en la mano. Sin errores.

| Pregunta | Respuesta |
|---|---|
| ¿Por qué no se cambió cada prefab a mano? | Porque cada objeto se usa en 3–6 lugares; cambiar el contenido del FBX conservando nombres actualiza todos a la vez y no se olvida ninguno. |
| ¿Qué es "Smart Topology"? | Un modo de Meshy que genera mallas limpias y ligeras pensadas para juegos, en vez de mallas muy densas para imprimir. |

#### Prueba completa del juego (#208)

Después de cambiar todos los modelos, el HUD y los menús, se recorrió el juego entero en Play Mode, manejándolo desde código con las mismas funciones que usa el jugador (`Interact` de ofrendas, ancla y veladoras; el `Finish()` del ritual en vez de esperar sus 60 s; daño bendito al Charro; entrar a la zona de `LevelExit`), con el Padre curado en cada paso:

| Tramo | Resultado |
|---|---|
| Menú → Nueva partida → Xochimilco | La entrada al Padre y la carga funcionaron |
| Xochimilco | Ofrendas 3/3, veladoras 3/3, ritual completo, salida, pantalla de victoria → hacienda |
| Hacienda | Monedas 3/3, Charro derrotado con daño bendito, huida activada, salida, victoria → convento |
| Convento | Ofrendas 3/3, veladoras 3/3, ritual completo (Tzitzimime en forma final), salida, "¡La Tzitzimime ha sido sellada!" → menú en Créditos |
| Derrota | Morir mostró la pantalla de derrota; Reintentar devolvió al Padre con 100 de vida |
| Pausa | Pausa (tiempo en 0), Continuar, Reiniciar y Salir al menú funcionaron |

**Consola sin errores ni excepciones en todo el recorrido.** Lo que esta prueba no cubre (y queda para el playtest con teclado y mouse): la dificultad real de cada pelea, las 60 s del ritual con las hordas, y el build de Windows (#58).

Los **créditos** ahora nombran también las herramientas de los modelos: TRELLIS (Microsoft, MIT), Meshy, Mixamo (Adobe) y Gemini para las imágenes de referencia.

![Victoria final y créditos](img/ui/prueba_completa.png)

#### Interfaz y HUD de terror, armas de una mano como la pistola, susto del Charro (#206)

![HUD de terror y el nuevo susto del Charro](img/ui/hud_terror.png)

- **Armas de una mano (machete, chancla, cruz, martillo):** ya no se ven a la altura de la mano escondida, sino abajo a la derecha, donde se ve la pistola. Se midió en Play Mode el centro de la pistola en el espacio de la cámara y cada arma se movió (dentro de su `PF_Vista_*`) para que su centro caiga ahí. Siguen colgando del hueso de la mano, así que el golpe se sigue animando.
- **`UiTheme`** (menú *Ánimas → Aplicar estilo de terror a la interfaz*, `Scripts/Editor`): da al HUD y a los menús (pausa, muerte, victoria, opciones, avisos) los colores de la portada:
  - cambia la paleta vieja color por color: el dorado de teclas y botones → rojo sangre; el blanco frío → hueso; los paneles grises → negro rojizo; los botones dorados → rojo oscuro con letra hueso;
  - los títulos grandes en rojo y espaciados, como el título del juego;
  - un borde rojo oscuro (componente `Outline`) en barras y espacios, con fondos casi opacos (un `Outline` dibuja copias de la imagen detrás; con un fondo transparente se verían como relleno rojo);
  - los colores que ponen los scripts al jugar: la vida en rojo sangre (parpadea más brillante cuando queda poca), la resistencia en color hueso, el espacio seleccionado en rojo;
  - una viñeta oscura permanente detrás de todo el HUD (`Vineta_Terror`).
  Los colores que no son de la paleta vieja (iconos, el azul del ritual, el papel de las notas) no se tocan.
- **Susto del Charro:** se volvió a capturar con su modelo nuevo (calavera con ojos rojos) y se trató con `procesar_sustos.py`. Ya todas las pantallas de susto usan los modelos nuevos.

#### Arreglos del playtest: mano, objetos en el suelo, arañas, valla y antorchas (#204)

![Machete con la mano izquierda visible, antorcha de pie y araña grande](img/ui/arreglos_visuales.png)

- **Armas de una mano (machete, chancla, cruz, martillo):** la mano derecha atravesaba los mangos. Ahora el brazo derecho se oculta y solo se ve el arma; **la mano izquierda se queda**. Para eso `Tools/Blender/brazos_padre_trellis.py` exporta los brazos como dos mallas, `BrazoDerecho` y `BrazoIzquierdo` (mismo esqueleto y animaciones), y `FirstPersonArms` apaga solo el *renderer* del derecho mientras hay un arma cuerpo a cuerpo. Los huesos siguen animándose, así que el arma se mueve igual al golpear. La mano derecha vuelve al rezar, lanzar o recoger algo. Las armas de fuego (de dos manos) siguen sin brazos.
- **Objetos aplastados en el suelo (las vendas):** `PickupItem` dividía la escala del modelo eje por eje para deshacer la escala del cubito recogible; como los modelos de Blender vienen girados 90°, los ejes no coincidían y quedaban aplastados. Ahora un objeto intermedio sin girar deshace la escala del cubo y el modelo va adentro con su giro y escala propios.
- **Machete enorme en el suelo:** los items tienen un campo nuevo, `modelSize` (tamaño en el suelo). El machete, la escopeta y la ballesta usan ahora su modelo de TRELLIS al 35 %, 60 % y 100 %.
- **Arañas:** 2.5 veces más grandes (el hijo `Modelo` y su collider en `PF_Arana`; la raíz no se escala porque cada copia en la escena guarda su propia escala).
- **Hacienda:** dos tramos de cerca de `Decoracion_Hacienda` estaban a 3 m de altura junto al inicio; se bajaron al suelo como el resto de la fila.
- **Convento:** las 12 antorchas eran solo luz y fuego, flotando en medio de los cuartos (a 3.7–4.7 m de la pared). Ahora cada una tiene la antorcha (`Tools/Blender/env_antorcha.py`: mango de madera, copa de hierro y trapo) sobre un poste de hierro con base que llega al suelo, como un candelabro de iglesia.

**Prueba (Play Mode y vistas en el Editor).** Machete equipado: solo el arma y la mano izquierda. Venda, botella, veladora, copal, escopeta y machete tirados al suelo a tamaño normal. Antorcha de pie y araña grande vistas en el convento. Sin errores.

#### Texturas tipo PS1 para objetos y escenarios (#194)

**Qué cambió.** Los objetos y escenarios hechos en Blender por script (trajinera, choza, carreta, pozo, barriles, cruz, veladora, armas que no se cambiaron, etc.: 47 modelos) solo tenían colores planos. Ahora tienen textura estilo PlayStation 1: veta en la madera, grietas en la piedra, rayones en el metal, tejido en la tela, hojas y paja en lo vegetal, pintura descarapelada en lo pintado y mugre suave en lo demás.

![Objetos con texturas PS1](img/props/texturas_psx.png)

| Pieza | Dónde | Qué hace |
|---|---|---|
| `Tools/Texturas/texturas_psx.py` | herramientas | Genera 7 texturas de **128 × 128** con numpy. Son casi blancas, con pocos tonos de gris y *dithering* ordenado (matriz de Bayer 4×4), como las consolas de esa época. |
| `T_PSX_*.png` | `Art/Textures/PSX` | Importadas con filtro **Point** y sin mipmaps: los píxeles se ven, que es justo el estilo PS1. |
| `BoxProjectionUV` | `Scripts/Editor` | Al importar un modelo de `Environment/` o `Props/` **sin UV**, le calcula UV por "proyección de caja": mira hacia dónde apunta cada cara (su normal) y usa los otros dos ejes como U y V, en metros. Los modelos de TRELLIS y Mixamo ya traen UV y no se tocan. |
| `PsxMaterials` (menú *Ánimas → Aplicar texturas PS1*) | `Scripts/Editor` | Para cada material del FBX crea un material URP Lit en `Art/Materials/PSX` con **el mismo color** y la textura según su nombre (Madera, Tabla → madera; Piedra, Adobe → piedra; Acero, Plata → metal; Costal, Cuerda → tela; Follaje, Heno → vegetal; Pintura → pintura; lo demás → mugre), y le dice al FBX que lo use (un *remap*). Los materiales que brillan (ojos, flamas, agua bendita) se quedan como estaban. |

- **¿Por qué la textura no cambia el color?** Porque en URP la textura se **multiplica** por el color del material; como la textura es casi blanca, el rojo sigue rojo y solo se oscurecen las vetas, grietas y manchas.
- **Repetición:** en los objetos chicos la textura se repite cada 25 cm (`PropTiling` 4) y en los escenarios cada ~67 cm (`SceneryTiling` 1.5), para que el detalle se vea del mismo tamaño en pantalla.
- **Es repetible:** si se agrega un objeto nuevo hecho en Blender, se vuelve a correr el menú y solo crea lo que falta.

**Prueba.** 47 modelos reimportados con UV y 70 materiales creados. En una escena de prueba y en Play Mode (`I2_Hacienda`, carreta junto a la casa) se vio la textura con su color original. Sin errores.

| Pregunta | Respuesta |
|---|---|
| ¿Qué hace que se vea "de PS1"? | Texturas muy pequeñas, pocos colores con *dithering* y sin suavizado (filtro Point): cada píxel de la textura se ve como un cuadrito. |
| ¿Qué es una UV? | La coordenada que dice qué punto de la imagen va en cada punto del modelo. Estos modelos no tenían, así que se las calcula el script al importarlos. |

#### Cielo de cada instancia (#102)

**Qué hace.** El fondo ya no es negro: cada instancia tiene su cielo de 360°.
- **Xochimilco:** noche fría con una luna grande y pálida entre nubes delgadas, y estrellas.
- **Hacienda:** atardecer que se apaga, rojo y naranja hacia el sol, violeta arriba, y la noche que ya llega por el otro lado.
- **Ex-convento:** noche cerrada con nubes pesadas, estrellas rojizas entre los huecos y una **estrella negra de ocho puntas** con borde rojo, el símbolo de la secta.
- **Catacumbas:** no se ve el cielo porque tienen techo.

![Cielos: Xochimilco, hacienda y convento](img/cielos.png)

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `Tools/Texturas/generar_cielos.py` | herramientas | Genera tres panorámicas de 4096 × 2048 (latitud-longitud) con numpy: degradados por altura, nubes de ruido fractal que da la vuelta sin costura, estrellas, y la luna o el sol. |
| La luna o el sol en su lugar | el mismo script | Se dibujan exactamente en la dirección de donde viene la luz direccional de la escena (`Moon`, `Sol_Atardecer`, `Luna`). Así el brillo del cielo y las sombras coinciden. |
| Horizonte = color de la niebla | el mismo script | La niebla de Unity no toca el cielo. Por eso, debajo del horizonte y unos grados arriba, el cielo es **exactamente** el color de la niebla de esa escena y se mezcla hacia arriba: el borde de la niebla se funde con el cielo y no queda un corte. |
| `M_Cielo_*` | `Art/Materials` | Materiales con el shader `Skybox/Panoramic` de Unity, puestos en *Lighting → Skybox* de cada escena. La cámara del Padre limpia con *Skybox* en los tres niveles. |

**Cómo se probó.**
- **Play Mode:** en cada nivel se miró hacia la luna, el sol o la estrella negra. Se ven en su lugar y el horizonte se funde con la niebla.
- **Consola:** sin errores.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Qué es un skybox? | Una imagen que Unity dibuja detrás de todo, como si el mundo estuviera dentro de una esfera pintada. |
| ¿Por qué ya no se ve el corte negro? | Porque la parte baja del cielo tiene el mismo color que la niebla: donde la niebla termina, empieza un cielo del mismo color. |
| ¿Cómo sabían dónde poner la luna? | Con la rotación de la luz direccional de la escena: la luna va en la dirección opuesta a hacia donde apunta la luz. |

#### Animaciones ambientales (#103)

**Qué hace.** Los niveles ya no están congelados:
| Instancia | Qué se mueve |
|---|---|
| Xochimilco | Las muñecas y las cabezas colgadas se mecen en sus cuerdas, el pasto y el tule se doblan con ráfagas de viento, los árboles se balancean apenas y el agua de los canales corre. |
| Hacienda | El pasto seco, el agave y los árboles se mueven con el viento, y hay polvo ocre que el viento arrastra. |
| Ex-convento | Polvo flotando en el aire (brilla con la linterna), flamas en las 12 antorchas y el pasto del jardín que se mueve. |
| Las tres | La niebla baja ya no está quieta: avanza despacio con el viento. Las luces de fuego titilan desde el #44. |

![Xochimilco, hacienda y convento con ambiente animado](img/ambiente_animado.png)

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `AmbientSway` | objeto `Ambiente_Animado` de cada nivel | **Un solo** componente mueve un grupo entero, por ejemplo 1 171 matas de pasto en Xochimilco, en un solo `Update`, en vez de un script por objeto. Al iniciar busca los objetos cuyo nombre de malla o material empieza con lo indicado ("Pasto", "MunecaColgada", "M_BO_Agave") y guarda su rotación original. Cada cuadro gira solo los que están a menos de 45 m del Padre (la niebla oculta el resto): un empuje en la dirección del viento más un temblor más chico y rápido de lado, para que no parezca un péndulo perfecto. Con `wave` = 1 la fase depende de la posición, así el viento pasa como ola por el campo; las muñecas usan fases al azar. |
| `TextureScroll` | agua de Xochimilco | Desliza poco a poco la textura de ondas (#101), así el agua parece correr. Usa una copia del material para no modificar el archivo mientras se juega. |
| Partículas de polvo | `Polvo_Viento`, `Polvo_Flotante` | Sistemas de partículas en espacio de mundo que siguen al Padre con el mismo componente de la niebla (`GroundFog`): siempre hay polvo cerca y se queda en su lugar al caminar. |
| Flamas de antorcha | antorchas del convento | Copia de la flama de la veladora (#44). |
| Niebla que avanza | `PF_NieblaBaja` | Se activó la velocidad de las partículas hacia la dirección del viento. |

**Cómo se probó (Play Mode).**
- **Objetos que se mueven:** en Xochimilco, 1 171 de pasto, 111 muñecas y 169 árboles; en la hacienda, 750 de pasto, 45 agaves y 79 árboles; en el convento, 260 de pasto y 20 árboles.
- **Prueba de movimiento:** en un segundo el agua avanzó (desplazamiento de 0.027 a 0.056) y la muñeca más cercana cambió de ángulo.
- **FPS:** con el ambiente animado encendido y apagado dio 60 en las tres instancias. Es el tope de la sincronía vertical, así que el costo no se nota a ese nivel, pero no sabemos cuánto margen queda. La medición en el build es el issue #65.
- **Consola:** sin errores.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Por qué un solo script para todo el pasto? | Unity llama a `Update` de cada componente por separado; con más de mil matas son más de mil llamadas por cuadro. Un administrador hace un solo recorrido por una lista. |
| ¿Por qué solo se mueve lo cercano? | Lo lejano está tapado por la niebla; moverlo sería trabajo que nadie ve. |
| ¿Por qué el pasto se mueve como ola? | La fase de cada mata depende de su posición en la dirección del viento: las vecinas se mueven casi juntas y la ráfaga se ve pasar. |

### 5.18 Rendimiento
*Issue #65.*

**Qué hace.** El juego trae un modo de prueba que mide los FPS en la build real, porque en el Editor el número miente: el Editor carga sus propias ventanas y además topa en 60. La build se abre con `-benchmark` y entonces el juego:
1. abre las tres instancias, una tras otra;
2. pone al Padre en la zona más pesada de cada una: el ancla con sus veladoras o el terreno del Charro;
3. empieza todos los encuentros y trae 6 cultistas a su alrededor;
4. lo mantiene con vida para que la prueba no se corte;
5. mide 10 segundos sin sincronía vertical;
6. guarda el resultado en `benchmark.txt` y se cierra.

En el juego normal nada de esto existe.

**Resultado (RX 6600 + Ryzen 3 3200G, 1366 × 768):**
- **Promedio:** de 332 a 431 FPS.
- **1 % más lento:** de 141 a 201 FPS.
- **Tirones:** ninguno de más de 50 ms.

Muy por encima de los 60 FPS que pide la rúbrica. El detalle está en `docs/BITACORA_RENDIMIENTO.md`.

**Cómo funciona.**
| Pieza | Dónde | Qué hace |
|---|---|---|
| `BuildBenchmark` | `Scripts/Core` | Con `[RuntimeInitializeOnLoadMethod]` revisa al arrancar si existe el argumento `-benchmark`; solo entonces crea su objeto. Usa `Encounter.Begin()` para crear a los cultistas igual que en una partida, mide con `Time.unscaledDeltaTime` y calcula el promedio y el "1 % más lento" (el FPS de los peores cuadros, que es lo que se siente como tirón). |
| `Application.runInBackground` | solo en la prueba | Unity pausa el juego cuando su ventana pierde el foco. La prueba lo desactiva para no congelarse si otra ventana queda encima. |

**La build de la demo (#64).** En el menú *Ánimas → Build → Windows (demo)*, `BuildTools` (en `Assets/_Project/Editor`) compila todas las escenas de *Build Settings* en `Builds/Windows/AnimasMexicanas_<fecha>/`. Después borra la carpeta de depuración que Unity agrega (`_DoNotShip`) y lo comprime en un `.zip` para llevarlo a otra computadora. La primera build de Windows se probó con Proton: corrió a 258–301 FPS de promedio y sin errores. Los pasos están en `docs/BUILD.md`.

**La build final (#58).** Para la entrega, en *Build Settings* quedaron activas solo cinco escenas: `MainMenu` y las tres instancias. Las de prueba (`Sandbox`, `EnemyArena`, `CharroArena` y `TzitzimimeArena`) siguen en el proyecto, pero desactivadas, así que no viajan en el ejecutable ni se pueden abrir desde él. La build pesa 54 MB comprimida y, probada con Proton, corrió a 205–247 FPS de promedio y sin excepciones (ver `docs/BITACORA_RENDIMIENTO.md`). Cómo instalarla y jugarla está en el `README.md`. También hay una build para Mac (*Ánimas → Build → Mac*): un `.app` universal de 62 MB comprimido. Se comprime con la herramienta `zip` del sistema porque la de .NET borra el permiso de ejecución que la Mac necesita para abrir el juego.

**Preguntas probables.**
| Pregunta | Respuesta |
|---|---|
| ¿Cómo se genera el ejecutable? | Con el menú *Ánimas → Build → Windows (demo)*, que llama a `BuildPipeline.BuildPlayer` con las escenas de *Build Settings*. Se guarda con la fecha, para tener una build por cada demo. |
| ¿Por qué las escenas de prueba no están en el ejecutable? | Solo sirven para probar enemigos sueltos durante el desarrollo. Si se incluyen, pesan más y el jugador no las necesita. Se desactivan en *Build Settings* en vez de borrarlas para poder seguir usándolas en el Editor. |
| ¿Corre en Mac? | El `.exe` no, pero hay una versión para Mac: *Ánimas → Build → Mac* genera un `.app` universal (Intel y Apple Silicon). Unity la compila desde Linux con el módulo *Mac Build Support (Mono)*; el código del juego es el mismo, solo cambia la plataforma de destino. |
| ¿Por qué la Mac pide permiso para abrirlo? | Porque no está firmado por Apple; eso requiere una cuenta de desarrollador de pago. Se abre con clic derecho → Abrir. |
| ¿Por qué medir en la build y no en el Profiler del Editor? | El Editor gasta recursos en sí mismo y limita a 60 FPS; la build es lo que juega el usuario. El Profiler sirve para buscar qué es lento, pero aquí nada lo era. |
| ¿Qué es el "1 % más lento"? | Se ordenan los cuadros de más lento a más rápido y se toma el 1 % peor. Un promedio alto con un 1 % bajo significa tirones. |
| ¿Las luces de veladoras y antorchas no pesan? | Hay de 12 a 25 por nivel, pero URP solo calcula 4 por objeto y únicamente 2 proyectan sombra. |

### 5.17 Cuarto de prueba de enemigos
*Issue #77. Solo para desarrollo: no forma parte de los niveles.*

**Qué es.** La escena `Scenes/Test/EnemyArena` es un cuarto para probar enemigos, combate y objetos sin jugar un nivel completo. Tiene tres zonas:
- **Cuarto de inicio (sur):** el Padre aparece aquí. En la pared izquierda hay botones rojos que se usan con F: aparecer un cultista, quitar los cultistas extra, curar al Padre, recibir 20 de daño, recibir objetos de prueba y apagar/encender las luces (para probar con la linterna). En la mesa de la derecha hay vendas, agua bendita, sal y botellas para recoger a mano. Una pared con una puerta de 3 m tapa la vista de los cultistas hasta que el Padre sale.
- **Zona de cultistas (centro):** dos cultistas patrullan entre pilares y cajas, que sirven para probar que no ven a través de las paredes.
- **Galería (norte):** la Llorona, el Charro Negro con su caballo y la Tzitzimime, detrás de un muro bajo. Frente a cada uno hay un atril: cada F reproduce la siguiente animación (caminar, agarrar, gritar, desvanecerse, ataque desde el techo…). Así se revisan las animaciones antes de que exista su IA.

Arriba a la izquierda, un texto muestra la vida y la resistencia del Padre, sus 8 espacios de objetos y el estado de cada cultista (patrulla, persigue, ataca, busca), su vida y su distancia.

**Cómo funciona.**
| Script | Qué hace |
|---|---|
| `TestButton` | Un `IInteractable` con un `UnityEvent`: lo que hace se conecta en el Inspector, sin código nuevo por cada botón. |
| `EnemyArenaTools` | Las acciones de los botones. Los cultistas aparecen con `Instantiate` y reciben su ruta con `CultistAI.SetPatrol` (máximo 6, para no llenar el cuarto). |
| `AnimationTestStation` | Recorre una lista de pasos: `Grab` dispara un trigger, `Speed=2` cambia un número, `OnCeiling=true` un booleano y `Reset` regresa a la pose inicial. |
| `DebugOverlay` | El texto de depuración. El HUD real es otra cosa (#22). |

**Por qué existe.** Probar a un enemigo dentro de un nivel obliga a recorrerlo cada vez. Aquí todo está a pocos pasos, y el NavMesh (`NavMesh-Arena.asset`) y los prefabs son los mismos que usarán los niveles, así que lo que funciona aquí funciona allá.

**Cómo se probó (Play Mode).** Los botones aparecieron cultistas, dañaron y dieron objetos; un cultista extra persiguió al Padre y le bajó la vida de 80 a 60; los atriles dispararon las animaciones de las tres entidades; las luces se apagaron y prendieron; sin errores en la consola.

## 6. Decisiones de diseño importantes
Las 16 decisiones que cerraron los huecos del GDD están en `docs/PENDIENTES_DISENO.md` (sección "Decididas"). Las que más preguntan:
- **El inventario pasa de una instancia a otra:** así lo que fabricaste en Xochimilco te sirve en la hacienda, y es más simple de guardar.
- **La trajinera no es un vehículo:** avanza sola por una ruta fija; el jugador solo se defiende desde ella. El alcance del curso no incluye vehículos.
- **El rezo del ritual es distinto al rezo normal:** en el ancla, mantener R llena la barra sin enfriamiento; un golpe fuerte la hace retroceder.
- **El Charro Negro no usa la barra del ritual:** se vence con 3 golpes de cruz cuando cruza la línea de agua bendita. Así la segunda instancia se siente distinta (la rúbrica pide un nivel que cambie la experiencia).
- **Al morir** se vuelve al último cuarto seguro con 60 de vida; se guarda al entrar y al salir del cuarto para no perder lo fabricado.

## 7. Cómo cumple la rúbrica
La tabla "Cobertura en el plan" de `docs/RUBRICA.md` dice, rubro por rubro, qué parte del juego lo cubre. Al final del proyecto esta sección resume dónde se ve cada criterio dentro del juego (qué mostrar en la demo).

*Pendiente — se completa en el issue #52.*

## 8. Preguntas probables del profesor
| Pregunta | Respuesta corta |
|---|---|
| ¿Por qué Unity y no otro motor? | Es el que pide el curso, tiene NavMesh, URP y herramientas de IA integradas, y Claude puede controlarlo con Unity CLI. |
| ¿Por qué usaron IA? ¿Quién decidió? | La IA escribió borradores de código y documentos; Jesús revisó, probó en Play Mode y decidió cada cambio. Todo cambio pasó por un pull request. |
| ¿Por qué `Time.deltaTime`? | Para que la velocidad no dependa de los FPS de la computadora. |
| ¿Qué es un ScriptableObject y para qué lo usaron? | Un archivo de datos de Unity; ahí viven los valores de balance (daño, vida, recetas) para ajustarlos sin cambiar código. |
| ¿Cómo evitan que el proyecto se rompa entre versiones? | Git con ramas y pull requests, `main` protegida, una sola versión de Unity fija en el README y `Force Text` para que los cambios se puedan comparar. |

*Se agregan preguntas con cada sistema.*

**Armería de prueba (#147).** Frente al Padre hay una mesa con las seis armas: machete, escopeta, pistola, metralleta, ballesta y martillo. Delante, en el suelo, munición de sobra: 24 balas de sal, 60 normales y 12 virotes. Así se prueba cualquier arma contra los cultistas y espíritus del cuarto sin recorrer los niveles.

![Armería de prueba](img/ui/armeria_prueba.png)
