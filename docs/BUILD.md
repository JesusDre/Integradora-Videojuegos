# Cómo sacar la build (issue #64)

## Build de la demo del viernes
1. Abre el proyecto en Unity.
2. En el menú, elige **Ánimas → Build → Windows (demo)**.
3. Espera. La primera vez tarda unos 8 minutos, porque Unity prepara la plataforma Windows; después, menos de un minuto.
4. Busca el resultado en `Builds/Windows/`:
   - `AnimasMexicanas_<fecha>/`: la carpeta del juego. Se abre con `AnimasMexicanas.exe`.
   - `AnimasMexicanas_<fecha>.zip`: la misma carpeta comprimida, para copiarla a otra computadora.

Solo se compilan las escenas activas en *Build Settings*: `MainMenu` y las tres instancias. Las de `Scenes/Test/` están desactivadas para que no viajen en el ejecutable.

`Builds/` no se sube a git. Cada build se guarda con su fecha, así que se puede comparar una demo con otra. También existen **Ánimas → Build → Mac** y **Ánimas → Build → Linux**.

## Build de Mac
- Necesita el módulo **Mac Build Support (Mono)** (694 MB): `unity install-modules -e 6000.3.27f1 -m mac-mono --accept-eula`. Después hay que reiniciar Unity.
- Genera un `.app` universal (Intel y Apple Silicon) para macOS 12 o superior, en `Builds/Mac/`. La primera vez tarda unos 11 minutos, porque compila los shaders para Metal.
- El `.zip` se hace con la herramienta `zip` del sistema y no con la de .NET, porque esta última borra el permiso de ejecución y la Mac ya no puede abrir el juego.
- No está firmada por Apple: la primera vez se abre con clic derecho → Abrir.

## Probar el rendimiento
Abre la build desde una terminal con el argumento `-benchmark`:

```
AnimasMexicanas.exe -benchmark
```

El juego recorre las tres instancias, mide los FPS y se cierra solo. El resultado queda en `benchmark.txt`:
- **Windows:** en `%USERPROFILE%\AppData\LocalLow\DefaultCompany\Ánimas mexicanas\`.
- **Linux:** en `~/.config/unity3d/DefaultCompany/Ánimas mexicanas/`.

Anótalo en `docs/BITACORA_RENDIMIENTO.md`.

## En otra computadora (sprints 5 y 8)
1. Copia el `.zip` y descomprímelo.
2. Juega una instancia completa.
3. Si puedes, corre también `-benchmark`.
4. Anota en la bitácora cualquier error que solo pase en la build.
