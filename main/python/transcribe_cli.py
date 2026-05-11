#!/usr/bin/env python
import argparse
import json
import sys
import os
import logging
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))

from transcribe import transcribe_audio_in_chunks

# Setup logging
LOG_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'logs')
os.makedirs(LOG_DIR, exist_ok=True)

log_file = os.path.join(LOG_DIR, f"cli_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stderr)
    ]
)
logger = logging.getLogger(__name__)

def validate_inputs(args):
    """Validate input parameters"""
    logger.debug(f"Validating inputs: input={args.input}, output={args.output}, model={args.model}, language={args.language}")
    
    # Check if input file exists
    if not os.path.isfile(args.input):
        raise ValueError(f"Input file does not exist: {args.input}")
    logger.info(f"Input file verified: {args.input}")
    
    # Check if input file is readable
    if not os.access(args.input, os.R_OK):
        raise ValueError(f"Input file is not readable: {args.input}")
    
    # Check if output folder exists or can be created
    if not os.path.isdir(args.output):
        try:
            os.makedirs(args.output, exist_ok=True)
            logger.info(f"Created output folder: {args.output}")
        except Exception as e:
            raise ValueError(f"Cannot create output folder: {str(e)}")
    
    # Validate model name
    valid_models = ['tiny', 'base', 'small', 'medium', 'large', 'turbo']
    if args.model not in valid_models:
        raise ValueError(f"Invalid model '{args.model}'. Valid options: {', '.join(valid_models)}")
    logger.info(f"Model validated: {args.model}")
    
    # Validate chunk size
    if args.chunk < 1 or args.chunk > 300:
        raise ValueError(f"Chunk size must be between 1 and 300 seconds, got {args.chunk}")
    
    # Validate language code (basic check)
    if len(args.language) != 2:
        raise ValueError(f"Language code must be 2 characters (e.g., 'pt', 'en'), got '{args.language}'")
    logger.info(f"Language validated: {args.language}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True, help='Path to input audio file')
    parser.add_argument('--output', required=True, help='Path to output folder')
    parser.add_argument('--model', default='medium', help='Model size: tiny, base, small, medium, large, turbo')
    parser.add_argument('--chunk', type=int, default=30, help='Chunk length in seconds (1-300)')
    parser.add_argument('--language', default='pt', help='Language code (e.g., pt, en, es, fr)')

    args = parser.parse_args()
    
    # Validate inputs
    try:
        validate_inputs(args)
    except ValueError as e:
        print(json.dumps({"type": "error", "message": str(e)}), flush=True)
        sys.exit(1)

    def progress_cb(done, total):
        print(json.dumps({
            "type": "progress",
            "done": done,
            "total": total
        }), flush=True)

    try:
        logger.info(f"Starting transcription process")
        output = transcribe_audio_in_chunks(
            args.input,
            args.output,
            chunk_length_sec=args.chunk,
            progress_callback=progress_cb,
            model_name=args.model,
            language=args.language
        )

        logger.info(f"Transcription completed successfully. Output: {output}")
        print(json.dumps({
            "type": "done",
            "path": output
        }), flush=True)

    except Exception as e:
        logger.error(f"Transcription failed: {str(e)}", exc_info=True)
        print(json.dumps({
            "type": "error",
            "message": str(e)
        }), flush=True)
        sys.exit(1)

if __name__ == "__main__":
    main()