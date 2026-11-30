# Audios del juego para rehacer en ElevenLabs

Lista de los **118 sonidos** del juego (`Assets/_Project/Audio`): qué son, dónde suenan, cuánto duran y qué pedirle a ElevenLabs para cada uno. Hoy todos están sintetizados por nosotros con los scripts de `Tools/Audio/`; esta guía sirve para cambiarlos por versiones más realistas sin tocar Unity.

## Cómo funciona el reemplazo (léelo primero)

Unity guarda cada sonido por su archivo, no por su contenido. Si un archivo nuevo **se llama igual** que el viejo y lo sobrescribe, todas las escenas, prefabs y datos que usaban ese sonido pasan a usar el nuevo, sin cambiar nada más.

1. En ElevenLabs genera el sonido con el prompt de la tabla y descárgalo (MP3 está bien).
2. **Renómbralo con el nombre del juego**, sin carpeta: `machete_golpe.mp3`, `padre_07.mp3`, `amb_hacienda.mp3`… Guarda todos en una misma carpeta, por ejemplo `~/Descargas/audios_elevenlabs`.
3. Desde la raíz del repo ejecuta:
   ```bash
   python3 Tools/Audio/importar_elevenlabs.py ~/Descargas/audios_elevenlabs
   ```
   El script convierte cada archivo a WAV mono de 44.1 kHz y recorta el silencio de los sonidos cortos (no de los loops). Luego sobrescribe el WAV viejo y nivela el volumen con `nivelar.py`, para que suene igual de fuerte que los demás de su tipo.
4. Regresa a Unity para que reimporte y pruébalo en Play Mode.

No hace falta cambiarlos todos: lo que no reemplaces sigue sonando como hoy. Si algo queda peor, recupera el original con `git checkout -- Assets/_Project/Audio/<ruta>.wav`.

### Qué herramienta de ElevenLabs usar

| Tipo | Herramienta | Notas |
|---|---|---|
| Efectos (armas, pasos, puertas, enemigos) | **Sound Effects** | Escribe el prompt en inglés; funciona mejor. Pon la duración de la tabla (el mínimo es 0.5 s). Genera 2–4 variantes y quédate con la mejor. |
| Ambientes en loop | **Sound Effects** con la opción **Loop** activada | Así el final empata con el inicio y no se oye el corte cuando se repite. El máximo son 30 s. |
| Música | **Music** (o Sound Effects a 30 s si no está disponible) | Instrumental, sin voz. |
| Voces del Padre | **Text to Speech**, modelo *Eleven v3* o *Multilingual v2* | Usa **la misma voz para las 24 frases**. El texto debe ser **exactamente** el de la tabla, porque el subtítulo del juego dice eso. |
| Llorona, cultistas, risas | **Text to Speech** con una voz diseñada (*Voice Design*) o **Sound Effects** | Ver cada fila. |

**Voz del Padre (sugerencia).** En *Voice Library* busca "Mexican Spanish male, mature, deep" o créala en *Voice Design*: "Hombre mexicano de unos 60 años, sacerdote, voz grave y cansada, habla bajo y con miedo contenido, ligeramente ronco". Con Eleven v3 puedes poner etiquetas antes del texto, como `[whispers]`, `[tired]` o `[scared]`. **No se leen en voz alta.**

### Licencia (importante para la entrega)

- **Plan gratis:** solo uso no comercial y **hay que dar crédito** ("Sonidos generados con ElevenLabs"). Como el juego es un proyecto escolar sin venta, sí se puede usar.
- Cuando metas audios de ElevenLabs, avísame y los anoto en `docs/LICENCIAS.md` y en los créditos del juego, igual que hicimos con TRELLIS y Meshy.
- Con el plan Starter o superior el uso comercial queda permitido.

## Prioridad: los que más se notan

Si tienes pocos créditos, empieza por estos 15; son los que el jugador oye todo el tiempo o en los momentos clave:

1. `padre_01` … `padre_24` (la voz robótica es lo que más delata la síntesis)
2. `llorona_ayhijos_lejos`, `llorona_ayhijos_cerca`, `llorona_ayhijos_grito`, `llorona_grito`
3. `amb_xochimilco`, `amb_hacienda`, `amb_convento`
4. `escopeta_disparo`, `pistola_disparo`, `machete_golpe`
5. `susto`, `charro_relincho`, `tzitzimime_chillido`
6. `pasos_tierra_1–4` y `pasos_piedra_1–4`

## Voces del Padre (`Audio/Voices`, 24)

Suenan con subtítulo cuando pasa algo (curarse, morir, entrar a un lugar). Se configuran en `Data/VoiceLines.asset`. Texto exacto:

| Archivo | Dura | Cuándo suena | Texto (tal cual) | Tono sugerido |
|---|---|---|---|---|
| padre_01 | 3.7 s | Vida muy baja | Todavía no, Señor. Todavía no. | `[pained]` jadeando |
| padre_02 | 3.5 s | Herido sin vendas | Necesito una venda… o un milagro. | `[tired]` ironía cansada |
| padre_03 | 2.9 s | Al terminar el rezo (círculo) | Que este círculo sea muralla. | firme, solemne |
| padre_04 | 4.3 s | Al reaparecer tras morir | Otra vez de pie. Él no ha terminado conmigo. | `[exhausted]` |
| padre_05 | 2.8 s | Al reaparecer (variante) | Levántate, Anselmo. | para sí mismo, bajo |
| padre_06 | 5.3 s | Entrar al cuarto seguro | Aquí no entran. Respira. | alivio, respira hondo al final |
| padre_07 | 3.0 s | Ver un altar | Un altar. Gracias a Dios. | alivio |
| padre_08 | 4.6 s | 1ª ofrenda del ritual | Una ofrenda. Me la llevo antes de que alguien la use. | `[whispers]` |
| padre_09 | 2.1 s | 2ª ofrenda | Otra. Ya casi. | rápido, tenso |
| padre_10 | 3.4 s | 3ª ofrenda | Las tres. Ahora, al ancla. | decidido |
| padre_11 | 4.1 s | Inicio del ritual | Padre nuestro, que estás en el cielo… | rezando, lento |
| padre_12 | 3.5 s | Ritual completo | Se acabó. Ahora hay que salir de aquí. | urgente |
| padre_13 | 5.7 s | Llegar a Xochimilco | Xochimilco… dicen que de noche nadie navega estos canales. | `[whispers]` inquieto |
| padre_14 | 4.6 s | Ver las muñecas | Cuántas muñecas. Y todas me están mirando. | `[scared]` |
| padre_15 | 5.3 s | Choza del cuidador (cuarto seguro I1) | La choza del cuidador. Aquí puedo descansar un momento. | cansado |
| padre_16 | 4.4 s | El árbol viejo (I1) | El árbol viejo. El ancla debe estar cerca. | atento |
| padre_17 | 4.0 s | Llegar a la hacienda | La hacienda. Atardece y ya huele a azufre. | grave |
| padre_18 | 3.7 s | Granero (I2) | Alguien guardó algo más que maíz aquí. | sospecha |
| padre_19 | 3.5 s | Casa principal (cuarto seguro I2) | Su casa. Aquí el jinete no entra. | alivio contenido |
| padre_20 | 3.7 s | Cementerio (I2) | Descansen en paz… si los dejan. | humor negro, bajo |
| padre_21 | 5.4 s | Llegar al ex-convento | El convento. Ignacio vino aquí hace veinte años y no salió. | triste |
| padre_22 | 5.0 s | Coro del convento (I3) | Desde aquí cantaban las monjas. Ahora solo hay polvo. | melancólico |
| padre_23 | 3.6 s | Bajar a la cripta (I3) | Más abajo. Siempre más abajo. | `[tired]` |
| padre_24 | 3.8 s | Antes de la Tzitzimime | Aquí la esperan. Que Dios me acompañe. | `[whispers]` miedo |

Puede durar un poco más o menos que el original; el subtítulo se ajusta solo.

## Enemigos (`Audio/SFX/Enemigos`, 28)

| Archivo | Dura | Dónde suena | Prompt para ElevenLabs |
|---|---|---|---|
| llorona_ayhijos_lejos | 9.5 s | Llorona emerge lejos (I1) | TTS con voz diseñada ("mujer fantasma mexicana, llanto desgarrado, eco"): `[crying] ¡Aaaaay, mis hijooos!`, o SFX: *Distant ghostly woman wailing "ay mis hijos" in Spanish over water, long echo, night* |
| llorona_ayhijos_cerca | 6.1 s | Llorona cerca del Padre | Misma voz, cercana: `[sobbing] [whispers] Ay… mis hijos…` |
| llorona_ayhijos_grito | 7.3 s | Llorona embiste | Misma voz: `[screams] ¡AY, MIS HIJOS!`; SFX: *Woman ghost screaming in rage, distorted, terrifying* |
| llorona_grito | 6.2 s | Grito de la Llorona | *Banshee-like female scream, piercing, echoing over a canal, horror* |
| muneca_risa_1 / _2 | 4.6 s | Muñecas poseídas (I1) | *Creepy little girl giggle, distorted, slow, horror doll laugh* (haz 2 variantes) |
| muneca_rompe | 2.2 s | Muñeca destruida | *Porcelain doll shattering, ceramic breaking, small pieces scattering* |
| chaneque_risa_1/2/3 | 1.7–2.1 s | Chaneque cerca (risa que lo delata) | *Small mischievous goblin cackle, high pitched, playful and creepy, short* (3 variantes) |
| chaneque_robo | 1.6 s | Chaneque roba un objeto | *Quick small creature snatching an item, rustle and fast scurrying footsteps away* |
| chaneque_muere | 1.4 s | Chaneque muere | *Small creature squeal of pain, short, high pitched* |
| arana_patas | 1.9 s | Araña del techo moviéndose (I3) | *Giant spider legs clicking and skittering on stone ceiling* |
| arana_siseo | 2.1 s | Araña ataca/levanta al Padre | *Giant spider hissing, wet chittering, aggressive* |
| arana_muere | 0.8 s | Araña muere | *Large insect squelch death screech, short* |
| cultista_alerta | 3.1 s | Cultista ve al Padre | *Man shouting in alarm, hoarse cult member yell, echo* (o TTS: `¡Ahí está!`) |
| cultista_ataque_1 / _2 | 1.1–1.2 s | Cultista golpea | *Man grunt of effort while striking, short* (2 variantes) |
| cultista_muerte | 2.8 s | Cultista muere | *Man dying groan, gurgling, falling* |
| charro_galope | 5.0 s | Charro Negro cabalgando (I2) | *Horse galloping fast on dirt, heavy hooves* |
| charro_herraduras | 4.0 s | Charro cerca, caballo trotando | *Horse hooves on cobblestone, slow menacing trot* |
| charro_relincho | 3.7 s | Aparición del Charro | *Demonic horse neighing, distorted and deep, horror* |
| charro_espuelas | 2.0 s | Charro camina | *Metal spurs jingling with boot steps, slow* |
| charro_herido | 3.5 s | Charro recibe daño bendito | *Deep demonic man roar of pain, with sizzling* |
| tzitzimime_chillido | 4.2 s | Tzitzimime grita (I3) | *Skeletal female demon shriek, Aztec death whistle, piercing, horror* |
| tzitzimime_golpe | 3.1 s | Tzitzimime ataca desde el techo | *Heavy creature slam with bones rattling, impact on stone* |
| tzitzimime_vibracion | 10.0 s | Zumbido mientras está cerca (loop) | *Low ominous droning hum with bone rattling, unsettling, seamless loop* (Loop activado) |
| susto | 3.3 s | Pantalla de susto | *Sudden horror jump scare sting, loud screeching orchestral hit* |

## Armas (`Audio/SFX/Armas`, 14)

| Archivo | Dura | Prompt |
|---|---|---|
| machete_swing | 0.5 s | *Machete swoosh through the air, fast* |
| machete_golpe | 0.5 s | *Machete slicing into flesh, wet blade hit* |
| chancla_golpe | 0.7 s | *Rubber flip-flop slap hitting someone hard* |
| cruz_golpe | 2.5 s | *Wooden cross striking a demon, impact with holy shimmer and sizzle* |
| martillo_swing | 0.5 s | *Toy squeaky hammer swinging, whoosh* |
| martillo_chillido | 0.9 s | *Plastic squeaky toy hammer squeak on hit, comedic* |
| escopeta_disparo | 4.6 s | *Pump shotgun blast indoors, loud with echo tail* |
| escopeta_recarga | 1.5 s | *Loading shotgun shell and pumping, mechanical* |
| escopeta_vacia | 0.5 s | *Empty gun dry fire click* |
| pistola_disparo | 1.5 s | *Revolver/pistol gunshot, echo* |
| metralleta_disparo | 0.8 s | *Single submachine gun shot, short and punchy* (suena en ráfaga, uno por bala) |
| cargador_recarga | 1.2 s | *Pistol magazine out and in, slide racked* |
| ballesta_disparo | 0.7 s | *Crossbow firing, string twang and bolt whoosh* |
| ballesta_recarga | 1.8 s | *Crossbow cranking and loading a bolt* |

## Jugador (`Audio/SFX/Jugador`, 26)

| Archivo | Dura | Prompt |
|---|---|---|
| pasos_tierra_1–4 | 0.5 s | *Single footstep on dry dirt, boot* (4 variantes) |
| pasos_piedra_1–4 | 0.8 s | *Single footstep on stone floor in a church, boot, slight echo* (4) |
| pasos_madera_1–4 | 0.5 s | *Single footstep on creaky wooden boards* (4) |
| pasos_agua_1–4 | 0.5 s | *Single footstep in shallow water, splash* (4) |
| jugador_dano | 0.5 s | *Man grunt of pain, hit* (o TTS con la voz del Padre: `[pained] ¡Agh!`) |
| respiracion | 2.0 s | *Tired man breathing heavily after running* |
| latido | 0.8 s | *Single heavy heartbeat, low* (se repite con vida baja) |
| linterna_click | 0.5 s | *Flashlight button click* |
| recoger | 0.5 s | *Picking up a small item, cloth rustle* |
| monedas | 1.2 s | *Handful of old coins clinking* |
| objeto_clave | 5.5 s | *Mysterious item obtained, eerie chime with choir pad, horror* |

## Objetos (`Audio/SFX/Objetos`, 18)

| Archivo | Dura | Dónde suena | Prompt |
|---|---|---|---|
| rezo | 5.2 s | Mientras se mantiene R | *Man murmuring a prayer in Spanish under his breath, whispered, with soft holy drone* |
| rezo_completo | 5.5 s | Círculo de rezo activado | *Holy shimmer burst, choir "aah" and bell, protective spell* |
| rezo_latin_1 | 5.0 s | Ritual (murmullo) | TTS voz del Padre: `[whispers] Pater noster, qui es in caelis` |
| rezo_latin_2 | 5.6 s | Ritual (murmullo) | TTS voz del Padre: `[whispers] Exorcizo te, immundissime spiritus` |
| altar_campanita | 4.0 s | Usar el altar | *Small church bell ring, gentle, with reverb* |
| campana_capilla | 10.0 s | Campana de la capilla (I2) | *Old chapel bell tolling slowly, distant* |
| campana_convento | 14.0 s | Campana del convento (I3) | *Large convent bell tolling, heavy, long decay* |
| agua_llenar | 1.6 s | Llenar agua bendita | *Filling a small glass bottle with water* |
| vidrio_romper | 1.0 s | Botella de agua bendita/molotov rompe | *Glass bottle shattering* |
| molotov_fuego | 1.6 s | Molotov enciende | *Fire whoosh igniting, flames burst* |
| sal | 0.9 s | Poner línea de sal | *Pouring coarse salt on stone floor* |
| veladora_encender | 0.9 s | Encender veladora | *Striking a match and lighting a candle* |
| venda | 0.6 s | Usar venda | *Wrapping a cloth bandage, quick* |
| puerta_abrir | 2.2 s | Abrir puerta | *Old heavy wooden door creaking open* |
| puerta_cerrar | 1.4 s | Cerrar puerta | *Old wooden door closing with a thud* |
| trajinera_remo | 4.0 s | Recorrido en trajinera (I1) | *Wooden oar paddling in calm canal water, slow* |

## Ambiente (`Audio/Ambiente`, 7) — activar **Loop**

| Archivo | Dura | Dónde | Prompt |
|---|---|---|---|
| amb_xochimilco | 30 s | Fondo de I1 | *Night canal ambience: still water lapping, frogs, crickets, distant wind, eerie, seamless loop* |
| amb_hacienda | 30 s | Fondo de I2 | *Dusk at an abandoned Mexican hacienda: dry wind, creaking wood, distant dogs, insects, seamless loop* |
| amb_convento | 30 s | Fondo de I3 | *Inside an abandoned stone convent: low wind through corridors, dripping water, distant creaks, seamless loop* |
| antorcha | 10 s | Junto a cada antorcha | *Torch fire crackling, close, seamless loop* |
| campanas_lejanas | 14 s | Lejos en I3 | *Distant church bells tolling in fog, very far, reverb* |
| cantos_secta | 25 s | Cerca de los cultistas | *Group of men chanting a dark ritual in an ancient language, low drone, cult, seamless loop* |
| llorona_llanto | 10 s | Llanto de fondo en I1 | *Distant woman weeping softly, ghostly, echoing over water, seamless loop* |

## Música (`Audio/Music`, 6)

| Archivo | Dura | Dónde | Prompt (instrumental) |
|---|---|---|---|
| mus_menu | 40 s | Menú principal (loop) | *Dark Mexican horror theme, slow requinto guitar, low strings, choir hum, ominous, loopable* |
| mus_tension | 16 s | Persecución/combate | *Tense horror pulse, low percussion, rising strings, loopable* |
| mus_ritual | 16 s | Durante el ritual | *Ritual horror music, pre-Hispanic drums, Aztec death whistle, dark choir, loopable* |
| stg_horda | 5.5 s | Llega una oleada | *Short horror sting, brass hit and drums, alarming* |
| mus_derrota | 9 s | Pantalla de derrota | *Sad horror ending sting, low strings fading, funeral bell* |
| mus_victoria | 22 s | Victoria / créditos | *Bittersweet ending, solo guitar and soft choir, hopeful but melancholic* |

ElevenLabs no hace sonidos de más de 30 s: para `mus_menu` (40 s) usa *Music* o genera 30 s, que también funciona.
