"""Fetch + prepare the local Kokoro TTS model (no paid APIs, no HuggingFace/GitHub needed).

Sources (npm registry, Apache-2.0):
  * kokoro-q8-shards : onnx-community/Kokoro-82M-v1.0-ONNX `model_quantized.onnx`, split in 6 shards.
                       Verified against sha256 fbae9257e1e05ffc727e951ef9b9c98418e6d79f1c9b6b13bd59f5c9028a1478
  * kokoro-js        : official hexgrad package; ships voices/*.bin (510x256 float32 style vectors)

Steps: download -> join -> verify -> expose the duration predictor as an extra "duration" output
(`/encoder/Cast_output_0`, frames per phoneme token) so kokoro-onnx returns phoneme timings -> pack voices
into an npz that kokoro-onnx can load.

Usage (from kw/): python -m src.setup_models
"""
import hashlib, io, json, tarfile, urllib.request
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"
SHA = "fbae9257e1e05ffc727e951ef9b9c98418e6d79f1c9b6b13bd59f5c9028a1478"


def npm_tarball(pkg):
    meta = json.load(urllib.request.urlopen(f"https://registry.npmjs.org/{pkg}/latest"))
    return tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(meta["dist"]["tarball"]).read()), mode="r:gz")


def main():
    MODELS.mkdir(exist_ok=True)
    raw = MODELS / "kokoro-q8.onnx"
    if not raw.exists():
        tf = npm_tarball("kokoro-q8-shards")
        parts = sorted((m for m in tf.getmembers() if m.name.endswith(".bin")), key=lambda m: m.name)
        raw.write_bytes(b"".join(tf.extractfile(m).read() for m in parts))
    digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    assert digest == SHA, f"model hash mismatch: {digest}"
    import onnx
    m = onnx.load(str(raw))
    if "duration" not in [o.name for o in m.graph.output]:
        m.graph.node.append(onnx.helper.make_node("Identity", ["/encoder/Cast_output_0"], ["duration"], name="expose_duration"))
        m.graph.output.append(onnx.helper.make_tensor_value_info("duration", onnx.TensorProto.INT64, None))
    onnx.save(m, str(MODELS / "kokoro-q8-dur.onnx"))
    voices = MODELS / "voices-en.npz"
    if not voices.exists():
        tf = npm_tarball("kokoro-js")
        d = {}
        for mem in tf.getmembers():
            name = Path(mem.name).name
            if mem.name.startswith("package/voices/") and name[:2] in ("af", "am", "bf", "bm"):
                d[name[:-4]] = np.frombuffer(tf.extractfile(mem).read(), dtype=np.float32).reshape(510, 1, 256)
        np.savez(voices, **d)
    print("ok:", MODELS / "kokoro-q8-dur.onnx", voices)


if __name__ == "__main__":
    main()
