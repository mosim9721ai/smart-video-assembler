import sys, soundfile as sf
from kokoro_onnx import Kokoro
M = sys.argv[1]; out = sys.argv[2]
k = Kokoro(f"{M}/kokoro-v1.0.onnx", f"{M}/voices-v1.0.bin")
print(sorted(k.get_voices()))
t = "In eighteen fifty-eight, the worst smell in London's history ended up saving thousands of lives. You see, back then, everyone believed disease traveled through bad air."
for v in ["am_michael", "am_puck", "am_fenrir", "bm_george", "am_echo"]:
    s, sr = k.create(t, voice=v, speed=1.15, lang="en-us")
    sf.write(f"{out}/test_{v}.wav", s, sr); print(v, len(s)/sr, len(t.split())/(len(s)/sr))
