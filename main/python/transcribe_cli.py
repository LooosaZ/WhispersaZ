#!/usr/bin/env python
import argparse
import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from transcribe import transcribe_audio_in_chunks

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--model', default='medium')
    parser.add_argument('--chunk', type=int, default=30)

    args = parser.parse_args()

    def progress_cb(done, total):
        print(json.dumps({
            "type": "progress",
            "done": done,
            "total": total
        }), flush=True)

    try:
        output = transcribe_audio_in_chunks(
            args.input,
            args.output,
            chunk_length_sec=args.chunk,
            progress_callback=progress_cb,
            model_name=args.model
        )

        print(json.dumps({
            "type": "done",
            "path": output
        }), flush=True)

    except Exception as e:
        print(json.dumps({
            "type": "error",
            "message": str(e)
        }), flush=True)
        sys.exit(1)

if __name__ == "__main__":
    main()