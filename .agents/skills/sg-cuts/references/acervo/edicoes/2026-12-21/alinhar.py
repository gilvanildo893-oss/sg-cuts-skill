import argparse
import difflib
import json
import re
import unicodedata
from pathlib import Path

import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parent
RATE = 24000
TOKEN = re.compile(r"[\w]+(?:[-’'][\w]+)*[.,!?;:]?", re.UNICODE)

def simplify(value):
    value = unicodedata.normalize("NFKD", value.lower())
    return "".join(char for char in value if char.isascii() and char.isalnum())

def add_captions(text, words, start, end):
    tokens = TOKEN.findall(text)
    observed = [simplify(word.word) for word in words]
    expected = [simplify(token) for token in tokens]
    comparison = difflib.SequenceMatcher(None, expected, observed, autojunk=False)
    starts = np.full(len(tokens), np.nan)
    for match in comparison.get_matching_blocks():
        for k in range(match.size):
            starts[match.a+k] = words[match.b+k].start
    if np.isnan(starts[0]):
        starts[0] = words[0].start if words else start
    anchors = np.flatnonzero(np.isfinite(starts))
    starts = np.interp(np.arange(len(tokens)), np.r_[anchors, len(tokens)], np.r_[starts[anchors], end])
    captions = []
    left = 0
    for right, token in enumerate(tokens, 1):
        phrase = " ".join(tokens[left:right])
        if right == len(tokens) or right-left >= 6 or len(phrase) >= 30 or (right-left >= 3 and token[-1] in '.!?'):
            stop = starts[right] if right < len(tokens) else end
            captions.append([float(starts[left]), float(stop), phrase])
            left = right
    return captions, comparison.ratio()

def word_stamps(words):
    return [[word.start, word.end, word.word.strip()] for word in words]

def main(show, partial=False):
    blocks = json.loads((ROOT / "roteiros.json").read_text(encoding="utf-8-sig"))[show]
    model = WhisperModel("small", local_files_only=True, device="cpu", compute_type="int8", cpu_threads=4)
    timeline, all_audio = [], []
    elapsed = 0
    local = ROOT / "locucao" / show
    for i, text in enumerate(blocks):
        if partial and not (local / f"{i:02d}.wav").exists(): break
        audio, rate = sf.read(local / f"{i:02d}.wav", dtype="float32")
        if rate != RATE or len(audio) <= RATE:
            raise ValueError(f"Invalid PCM block {i}")
        cached = local / f"{i:02d}.words.json"
        if cached.exists() and cached.stat().st_mtime >= (local / f"{i:02d}.wav").stat().st_mtime:
            transcript, rows = json.loads(cached.read_text(encoding="utf-8"))
            from types import SimpleNamespace
            words = [SimpleNamespace(start=a,end=b,word=c) for a,b,c in rows]
        else:
            segments, _ = model.transcribe(resample_poly(audio, 2, 3), language="pt",
                                           beam_size=4, word_timestamps=True,
                                           condition_on_previous_text=False)
            sections = list(segments)
            words = [word for seg in sections for word in seg.words if simplify(word.word)]
            transcript = " ".join(seg.text.strip() for seg in sections)
            cached.write_text(json.dumps([transcript,word_stamps(words)], ensure_ascii=False), encoding="utf-8")
        if not words:
            raise ValueError(f"Missing speech in {show}/{i}")
        captions, ratio = add_captions(text, words, words[0].start, words[-1].end)
        print(f"{show} {i:02d} {ratio:.2f} {transcript}", flush=True)
        lead = max(0, int((words[0].start-0.12)*RATE))
        tail = min(len(audio), int((words[-1].end+0.30)*RATE))
        payload = audio[lead:tail].copy()
        peak = float(np.max(np.abs(payload)))
        active = payload[np.abs(payload) > 0.028]
        rms = float(np.sqrt(np.mean(active**2))) if active.size else 0.1
        payload *= min(0.77 / max(0.01, peak), 0.16 / max(0.02, rms))
        ramp = min(round(RATE*0.012), len(payload)//2)
        payload[:ramp] *= np.linspace(0,1,ramp)
        payload[-ramp:] *= np.linspace(1,0,ramp)
        pad = np.zeros(round(RATE*(0.15 if i+1 < len(blocks) else 0.48)), np.float32)
        length = (len(payload)+len(pad)) / RATE
        row = {"start":elapsed,"end":elapsed+length,"captions": [
               [max(0,a-lead/RATE),max(0,b-lead/RATE),line] for a,b,line in captions],
               "transcript":transcript,"match":ratio}
        timeline.append(row)
        all_audio.extend([payload,pad])
        elapsed += length
    if partial: return
    combined = np.concatenate(all_audio)
    sf.write(ROOT / f"{show}-mix.wav", combined, RATE, subtype="PCM_16")
    (ROOT / f"{show}-timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("show", choices=["mundo","curiosidade"])
    parser.add_argument("--partial",action="store_true")
    arguments=parser.parse_args()
    main(arguments.show,arguments.partial)
