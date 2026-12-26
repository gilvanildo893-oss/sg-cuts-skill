import argparse
import json
import os
import subprocess
from pathlib import Path
import soundfile as sf

root = Path(__file__).resolve().parent
user = Path.home() / ".codex/tools"
pocket = user / "pocket-tts-local"
qwen = user / "qwen-tts-local/gguf"
engine = pocket / "crispasr-windows-x86_64-vulkan/crispasr.exe"
reference_text = (
    "O que fez José tirar Jesus de Belém no meio da noite? Os magos já tinham ido embora. "
    "Herodes esperava que eles voltassem para contar onde o menino estava. "
    "Mas eles voltaram para casa por outro caminho."
)
parser = argparse.ArgumentParser()
parser.add_argument("show", choices=["mundo", "curiosidade"])
parser.add_argument("--index", type=int)
parser.add_argument("--seed", type=int, default=413)
parser.add_argument("--spoken")
options = parser.parse_args()
blocks = json.loads((root / "roteiros.json").read_text(encoding="utf-8-sig"))[options.show]
folder = root / "locucao" / options.show
folder.mkdir(parents=True, exist_ok=True)
env = dict(os.environ)
env.update(CRISPASR_QWEN3_TTS_CP_BACKEND="cpu", CRISPASR_QWEN3_TTS_CP_DIRECT="0",
           CRISPASR_QWEN3_TTS_CODEC_CPU="1")
is_news = options.show == "mundo"
common = ["--gpu-backend", "vulkan", "-dev", "1", "-t", "4", "--i-have-rights",
          "--no-spoken-disclaimer", "--accept-marking-responsibility"]
if is_news:
    model = ["--backend", "qwen3-tts", "-m", str(qwen / "qwen3-tts-12hz-0.6b-base-q4_k.gguf"),
             "--codec-model", str(qwen / "qwen3-tts-tokenizer-12hz-q8_0.gguf"), "--ref-text", reference_text]
else:
    model = ["--backend", "pocket-tts", "-m", str(pocket / "pocket-tts-portuguese-q8_0.gguf"), "-l", "pt"]
ref = str(pocket / ("Referencia 2.wav" if is_news else "Referencia 3.wav"))
for i, text in enumerate(blocks):
    if options.index is not None and options.index != i:
        continue
    out = folder / f"{i:02d}.wav"
    if options.spoken and options.index == i: text = options.spoken
    if out.exists() and options.index is None and sf.info(out).frames > 24000:
        continue
    stage = folder / f"{i:02d}.raw.wav"
    log = folder / f"{i:02d}.log"
    print(f"{options.show} {i+1}/{len(blocks)}", flush=True)
    with log.open("wb") as handle:
        args = [str(engine), *common, *model, "--voice", ref, "--tts", text,
                "--tts-output", str(stage), "--seed", str(options.seed + i)]
        subprocess.run(args, env=env, stdout=handle, stderr=subprocess.STDOUT, check=True)
    if is_news:
        stage.replace(out)
    else:
        subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(stage),
                        "-af","atempo=0.94","-c:a","pcm_s16le",str(out)], check=True)
        stage.unlink()
    print(f"{out.name} {sf.info(out).duration:.2f} s", flush=True)
