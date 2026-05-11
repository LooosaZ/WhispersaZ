from faster_whisper import WhisperModel
import os
import tempfile
import subprocess
import glob
import shutil
import re
import unicodedata
import threading
import json
import sys
import logging
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from docx import Document

# Setup logging
LOG_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'logs')
os.makedirs(LOG_DIR, exist_ok=True)

log_file = os.path.join(LOG_DIR, f"transcribe_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stderr)
    ]
)
logger = logging.getLogger(__name__)

_MODEL_CACHE = {}
_cache_lock = threading.Lock()

# Loads the whisper model with caching (thread-safe)
def get_model(model_name="medium"):
    with _cache_lock:
        if model_name in _MODEL_CACHE:
            logger.debug(f"Using cached model: {model_name}")
            return _MODEL_CACHE[model_name]

        logger.info(f"Loading model: {model_name}")
        model = WhisperModel(
            model_name,
            device="cpu",
            compute_type="int8"
        )

        _MODEL_CACHE[model_name] = model
        logger.info(f"Model {model_name} loaded successfully")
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

    logger.debug(f"Split text into {len(parts)} parts")
    
    entry_number = 1  # Sequential counter for entries
    
    for i in range(1, len(parts), 2):
        num = parts[i]  # Original verba number from audio
        content = parts[i + 1] if i + 1 < len(parts) else ""
        content = content.strip()

        value_match = re.search(r"(\d+[.,]?\d*\s?€)", content)
        value = value_match.group(1) if value_match else "N/A"

        description = content.replace(value, "").strip() if value_match else content
        
        logger.debug(f"Found Verba {num} (assigned as entry {entry_number}) - Value: {value}, Description: {description[:50]}...")

        entries.append({
            "verba": entry_number,  # Use sequential number starting from 1
            "original_verba": num,  # Keep original for reference
            "descricao": description,
            "valor": value
        })
        entry_number += 1

    if not entries:
        logger.warning("No verba entries found in text, creating default entry")
        entries.append({
            "verba": 1,
            "original_verba": "N/A",
            "descricao": text,
            "valor": "N/A"
        })

    logger.info(f"Extracted {len(entries)} verba entries")
    return entries

def save_structured_docx(entries, output_path):
    doc = Document()

    for entry in entries:
        # Add heading with sequential number
        verba_title = f"Verba {entry['verba']}"
        # Add original verba number if it's different from sequential number
        if entry.get('original_verba') != 'N/A' and entry.get('original_verba') != str(entry['verba']):
            verba_title += f" (Original: {entry['original_verba']})"
        
        doc.add_heading(verba_title, level=1)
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
def transcribe_chunk(model, chunk, language="pt"):
    try:
        logger.debug(f"Transcribing chunk: {os.path.basename(chunk)}")
        segments, _ = model.transcribe(
            chunk,
            language=language,
            initial_prompt=AUCTION_VOCAB,
            beam_size=5
        )

        text = " ".join(seg.text for seg in segments)
        text = sanitize_text(text)
        text = remove_fillers(text)
        
        logger.debug(f"Successfully transcribed {os.path.basename(chunk)}")
        return text
    except Exception as e:
        logger.error(f"Error transcribing chunk {os.path.basename(chunk)}: {str(e)}")
        raise

def transcribe_audio_in_chunks(input_file, output_folder, chunk_length_sec=30, progress_callback=None, model_name="medium", language="pt"):
    temp_dir = tempfile.mkdtemp()
    
    logger.info(f"Starting transcription: input={input_file}, output={output_folder}, model={model_name}, language={language}")

    try:
        logger.debug(f"Splitting audio into {chunk_length_sec}s chunks")
        chunks = split_audio_into_chunks(input_file, chunk_length_sec, temp_dir)
        logger.info(f"Created {len(chunks)} chunks")
        
        model = get_model(model_name)

        texts = [None] * len(chunks)
        total = len(chunks)

        with ThreadPoolExecutor(max_workers=os.cpu_count()) as executor:
            futures = {
                executor.submit(transcribe_chunk, model, chunk, language): idx
                for idx, chunk in enumerate(chunks)
            }

            done_count = 0

            for future in as_completed(futures):
                idx = futures[future]
                try:
                    texts[idx] = future.result()
                except Exception as e:
                    error_msg = f"Failed to transcribe chunk {idx}: {str(e)}"
                    logger.error(error_msg)
                    print(json.dumps({"type": "warning", "message": error_msg}), flush=True)
                    texts[idx] = ""

                done_count += 1
                if progress_callback:
                    progress_callback(done_count, total)

        logger.debug("Finalizing transcription output")
        final_text = sanitize_text(" ".join(t for t in texts if t))
        final_text = remove_repetitions(final_text)
        final_text = remove_fillers(final_text)

        entries = extract_auction_structure(final_text)

        base = os.path.splitext(os.path.basename(input_file))[0]
        output_path = os.path.join(output_folder, f"{base}_{model_name}.docx")

        save_structured_docx(entries, output_path)
        
        logger.info(f"Transcription completed successfully. Output: {output_path}")
        return output_path

    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)