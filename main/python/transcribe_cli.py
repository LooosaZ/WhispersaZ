#!/usr/bin/env python
import argparse
import json
import sys
import os

# ensure local python/ folder is in sys.path so imports work when spawned from root
sys.path.insert(0, os.path.dirname(__file__))

from transcribe import transcribe_audio_in_chunks

def main():
    parser = argparse.ArgumentParser(description='CLI wrapper for transcribe.py')
    parser.add_argument('--input', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--model', default='medium')
    parser.add_argument('--chunk', type=int, default=30)
    args = parser.parse_args()

    def progress_cb(done, total):
        print(json.dumps({'type': 'progress', 'done': done, 'total': total}), flush=True)

    try:
        path = transcribe_audio_in_chunks(args.input, args.output, chunk_length_sec=args.chunk, progress_callback=progress_cb, model_name=args.model)
        if path:
            print(json.dumps({'type': 'done', 'path': path}), flush=True)
            return 0
        else:
            print(json.dumps({'type': 'error', 'message': 'transcription failed'}), flush=True)
            return 1
    except Exception as e:
        print(json.dumps({'type': 'error', 'message': str(e)}), flush=True)
        return 2

if __name__ == '__main__':
    sys.exit(main())
