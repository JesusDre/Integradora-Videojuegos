"""Puts sounds downloaded from ElevenLabs into the game, replacing the synthesized ones.

Every game sound is referenced by its file (GUID in the .meta), so a new sound only has to overwrite the
old WAV under the same name: every scene, prefab and ScriptableObject that used it gets the new one.
Run from the repo root, with a folder where the downloads were saved and RENAMED to the game's names
(padre_01.mp3, machete_golpe.mp3, amb_hacienda.mp3...):
    python3 Tools/Audio/importar_elevenlabs.py ~/Descargas/audios_elevenlabs
For each download whose name matches a game sound it:
  1. converts it with ffmpeg to what the game uses: WAV, 16 bit, 44.1 kHz, mono (3D sounds need mono);
  2. trims the silence at the start and end of short sounds (an ElevenLabs effect can't be shorter than
     0.5 s, and a click with silence after it would sound late). Loops (ambience, music) keep their
     length so they still join without a jump;
  3. overwrites the old WAV, and at the end runs nivelar.py so the new sound has the same loudness as
     the rest of its kind.
Downloads with an unknown name are listed and left alone.
"""

import glob
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "..", "..", "Assets", "_Project", "Audio")
LOOPS = ("Ambiente/", "Music/")


def game_sounds():
    """Name without extension -> path of the game's WAV."""
    return {os.path.splitext(os.path.basename(p))[0]: p
            for p in glob.glob(os.path.join(AUDIO, "**", "*.wav"), recursive=True)}


def clean_name(path):
    # Browsers add " (1)" to repeated downloads; names are compared in lower case.
    stem = os.path.splitext(os.path.basename(path))[0].lower()
    return re.sub(r"\s*\(\d+\)$", "", stem).strip()


def convert(src, dst, trim):
    filters = []
    if trim:
        # Remove silence (below -50 dB) at the start, then reverse, remove it again and reverse back:
        # the usual way to trim both ends with ffmpeg.
        cut = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.02"
        filters = [cut, "areverse", cut, "areverse"]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", src]
    if filters:
        cmd += ["-af", ",".join(filters)]
    cmd += ["-ac", "1", "-ar", "44100", "-sample_fmt", "s16", dst]
    subprocess.run(cmd, check=True)


def main():
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit("Uso: python3 Tools/Audio/importar_elevenlabs.py <carpeta con los audios descargados>")
    sounds = game_sounds()
    replaced, unknown = 0, []
    for src in sorted(glob.glob(os.path.join(sys.argv[1], "*"))):
        if os.path.splitext(src)[1].lower() not in (".mp3", ".wav", ".ogg", ".flac", ".m4a"):
            continue
        name = clean_name(src)
        if name not in sounds:
            unknown.append(os.path.basename(src))
            continue
        dst = sounds[name]
        rel = os.path.relpath(dst, AUDIO).replace(os.sep, "/")
        convert(src, dst, trim=not rel.startswith(LOOPS))
        print(f"  reemplazado {rel}")
        replaced += 1
    for n in unknown:
        print(f"  (sin pareja en el juego, no se usó) {n}")
    if replaced:
        subprocess.run([sys.executable, os.path.join(HERE, "nivelar.py")], check=True)
    print(f"{replaced} sonidos reemplazados. Vuelve a Unity para que los reimporte.")


if __name__ == "__main__":
    main()
