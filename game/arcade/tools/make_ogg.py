"""Converts every .wav in game/ to .ogg and deletes the .wav. The games only load .ogg, as it's the only format web builds
accept. The make_audio scripts write .wav, so run this after them, from the repo root, with the path of a libsndfile.dll
(DaVinci Resolve and many audio programs include one). Needs numpy.
    python game/arcade/tools/make_ogg.py "C:/Program Files/Blackmagic Design/DaVinci Resolve/libsndfile.dll" """
import ctypes
import os
import sys
import wave
from pathlib import Path

import numpy as np

WRITE, OGG_VORBIS, SET_QUALITY = 0x20, 0x200000 | 0x0060, 0x1300
QUALITY = 0.5


class Info(ctypes.Structure):
    _fields_ = [("frames", ctypes.c_int64), ("rate", ctypes.c_int), ("channels", ctypes.c_int), ("format", ctypes.c_int),
                ("sections", ctypes.c_int), ("seekable", ctypes.c_int)]


def Load(path):
    os.add_dll_directory(os.path.dirname(os.path.abspath(path)))
    library = ctypes.CDLL(path)
    library.sf_open.restype = ctypes.c_void_p
    library.sf_open.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.POINTER(Info)]
    library.sf_command.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    library.sf_writef_short.restype = ctypes.c_int64
    library.sf_writef_short.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64]
    library.sf_close.argtypes = [ctypes.c_void_p]
    return library


def Convert(library, source, target):
    with wave.open(str(source)) as file:
        if file.getsampwidth() != 2:
            raise ValueError(f"{source} isn't 16 bit")
        rate, channels = file.getframerate(), file.getnchannels()
        samples = np.frombuffer(file.readframes(file.getnframes()), "<i2").reshape(-1, channels)
    if rate == 32000 or rate == 22050 and len(samples) % 1024 == 0:
        # SDL loses the end of these when it resamples the .ogg, so loops would skip and drift off the beat.
        length = round(len(samples) * 44100 / rate)
        resampled = np.fft.irfft(np.fft.rfft(samples, axis=0), length, axis=0) * (length / len(samples))
        rate, samples = 44100, np.clip(resampled, -32768, 32767).round().astype("<i2")
    samples = np.ascontiguousarray(samples)
    info = Info(0, rate, channels, OGG_VORBIS)
    output = library.sf_open(str(target).encode(), WRITE, ctypes.byref(info))
    if not output:
        raise OSError(f"libsndfile can't write {target}")
    quality = ctypes.c_double(QUALITY)
    library.sf_command(output, SET_QUALITY, ctypes.byref(quality), 8)
    address, frames = samples.ctypes.data, len(samples)
    done = 0
    while done < frames:    # In pieces, as the encoder can overflow the stack on long ones.
        count = min(4096, frames - done)
        if library.sf_writef_short(output, address + done * info.channels * 2, count) != count:
            raise OSError(f"Stopped part way through {source}")
        done += count
    library.sf_close(output)


if __name__ == "__main__":
    sndfile = Load(sys.argv[1])
    keep = "--keep" in sys.argv
    for wav in sorted(Path("game").rglob("*.wav")):
        Convert(sndfile, wav, wav.with_suffix(".ogg"))
        if not keep:
            wav.unlink()
