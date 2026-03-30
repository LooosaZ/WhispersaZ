from faster_whisper import WhisperModel
import os
import tempfile
import subprocess
import glob
import shutil
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from docx import Document

_MODEL_CACHE = {}

# Loads the whisper model with caching
def get_model(model_name="medium"):
    if model_name in _MODEL_CACHE:
        return _MODEL_CACHE[model_name]

    model = WhisperModel(
        model_name,
        device="cpu",
        compute_type="int8"
    )

    _MODEL_CACHE[model_name] = model
    return model

AUCTION_VOCAB = """
leilão verba licitação arrematação arrematante valor base lance
comissão comprador vendedor adjudicação martelo catálogo peça obra
arte coleção estimativa praça leiloeira euros €
"""

FILLER_WORDS = [
    "uh", "um", "hã", "é", "tipo", "assim", "ok", "okay",
    "portanto", "então", "basicamente", "pronto", "tipo assim"
]

# sanitization function to clean up transcribed text, removing non-printable characters and normalizing whitespace
def sanitize_text(text):
    if not text:
        return ""

    text = unicodedata.normalize("NFKC", text)
    text = "".join(c for c in text if c.isprintable())

    text = re.sub(r"[^\w\sÀ-ÿ.,;:!?€$%-]", "", text)
    text = re.sub(r"[.,;:!?]{2,}", lambda m: m.group(0)[0], text)
    text = re.sub(r"\s+", " ", text).strip()

    return text

def remove_repetitions(text):
    words = text.split()
    cleaned = []
    for i, w in enumerate(words):
        if i == 0 or w != words[i - 1]:
            cleaned.append(w)
    return " ".join(cleaned)

def remove_fillers(text):
    pattern = r'\b(' + '|'.join(re.escape(w) for w in FILLER_WORDS) + r')\b'
    text = re.sub(pattern, '', text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    return text

# auction structure extraction based on "verba" patterns and value recognition
def extract_auction_structure(text):
    entries = []
    parts = re.split(r"\b[Vv]erba\s*(?:n[ºo]\s*|número\s*)?(\d+)", text)

    for i in range(1, len(parts), 2):
        num = parts[i]
        content = parts[i + 1] if i + 1 < len(parts) else ""
        content = content.strip()

        value_match = re.search(r"(\d+[.,]?\d*\s?€)", content)
        value = value_match.group(1) if value_match else "N/A"

        description = content.replace(value, "").strip() if value_match else content

        entries.append({
            "verba": num,
            "descricao": description,
            "valor": value
        })

    if not entries:
        entries.append({
            "verba": "N/A",
            "descricao": text,
            "valor": "N/A"
        })

    return entries

def save_structured_docx(entries, output_path):
    doc = Document()

    for entry in entries:
        doc.add_heading(f"Verba {entry['verba']}", level=1)
        doc.add_paragraph(f"Descrição:\n{entry['descricao']}")
        doc.add_paragraph(f"Valor: {entry['valor']}")
        doc.add_paragraph("-" * 40)

    doc.save(output_path)

def split_audio_into_chunks(input_file, chunk_length_sec, temp_dir):
    out_pattern = os.path.join(temp_dir, "chunk%03d.wav")

    cmd = [
        "ffmpeg", "-y", "-i", input_file,
        "-ar", "16000", "-ac", "1",
        "-f", "segment", "-segment_time", str(chunk_length_sec),
        out_pattern
    ]

    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return sorted(glob.glob(os.path.join(temp_dir, "chunk*.wav")))

# single chunk transcription with post-processing
def transcribe_chunk(model, chunk):
    segments, _ = model.transcribe(
        chunk,
        language="pt",
        initial_prompt=AUCTION_VOCAB,
        beam_size=5
    )

    text = " ".join(seg.text for seg in segments)
    text = sanitize_text(text)
    text = remove_fillers(text)

    return text

def transcribe_audio_in_chunks(input_file, output_folder, chunk_length_sec=30, progress_callback=None, model_name="medium"):
    temp_dir = tempfile.mkdtemp()

    try:
        chunks = split_audio_into_chunks(input_file, chunk_length_sec, temp_dir)
        model = get_model(model_name)

        texts = [None] * len(chunks)
        total = len(chunks)

        with ThreadPoolExecutor(max_workers=os.cpu_count()) as executor:
            futures = {
                executor.submit(transcribe_chunk, model, chunk): idx
                for idx, chunk in enumerate(chunks)
            }

            done_count = 0

            for future in as_completed(futures):
                idx = futures[future]
                try:
                    texts[idx] = future.result()
                except:
                    texts[idx] = ""

                done_count += 1
                if progress_callback:
                    progress_callback(done_count, total)

        final_text = sanitize_text(" ".join(t for t in texts if t))
        final_text = remove_repetitions(final_text)
        final_text = remove_fillers(final_text)

        entries = extract_auction_structure(final_text)

        base = os.path.splitext(os.path.basename(input_file))[0]
        output_path = os.path.join(output_folder, f"{base}_{model_name}.docx")

        save_structured_docx(entries, output_path)

        return output_path

    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)