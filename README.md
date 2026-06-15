# WhispersaZ

A desktop application for audio transcription and image processing, built with Electron and Python.

## Overview

WhispersaZ is a comprehensive media processing tool that combines:
- **Audio Transcription**: Convert audio files to text using OpenAI's Whisper model with multi-language support
- **Image Processing**: Apply watermarks, resize images, crop images, and batch process operations

Originally developed during an internship at MITMYNID to transcribe audio files from auction houses to text, WhispersaZ has evolved into a multi-purpose media utility.

## Features

### Audio Transcription
- Supports multiple languages
- Adjustable model sizes (tiny to large) for accuracy vs. performance trade-off
- Chunked processing for improved performance and lower CPU usage
- Works on low-end computers with smaller models
- Real-time progress tracking

### Image Processing
- Image watermarking (with position and opacity control)
- Text watermarking on images
- Image resizing with aspect ratio preservation
- Image cropping with multiple crop modes
- Batch processing capabilities

## System Requirements

- **Node.js** (v14 or higher) - for running the Electron app
- **Python** (v3.10 or higher) - for backend processing
- **RAM**: 4GB minimum (8GB+ recommended for larger models)
- **Disk Space**: ~2GB for model files

## Installation

### Development Setup (Windows)

1. **Install Node.js**
   ```
   winget install --id OpenJS.NodeJS.LTS -e
   ```
   Or download from https://nodejs.org/

2. **Install Python**
   - Download from https://www.python.org/
   - Ensure Python is added to PATH

3. **Clone/Open the project**
   ```
   cd WhispersaZ
   ```

4. **Install dependencies**
   ```
   npm install
   ```

5. **Run the development version**
   ```
   npm start
   ```

## Building as Executable

To create a Windows .exe installer and portable executable:

```bash
npm run build:win
```

This generates:
- **WhispersaZ-1.0.0.exe**: NSIS installer (installs to Program Files)
- **WhispersaZ.exe**: Portable version (runs without installation)

Both files are located in the `dist/` folder after building.

**Note**: Administrator permissions are required during the build process.

## Usage Guide

### Audio Transcription
1. Launch the application
2. Click **Browse** to select an audio file
3. Choose an output folder for the generated text file
4. Select the model size based on your accuracy/speed preference
5. (Optional) Select the audio language
6. Click **Transcribe** and wait for completion
7. Check your output folder for the generated `.docx` file

### Image Processing
1. Select the operation type (watermark, resize, crop, etc.)
2. Choose input image(s)
3. Configure operation parameters (position, opacity, dimensions, etc.)
4. Select output folder
5. Click **Process** and wait for completion

## Model Size Reference

The transcription model size affects accuracy, processing time, and resource usage:

| Size  | Parameters | Accuracy | Speed | VRAM |
|-------|:----------:|:--------:|:-----:|:----:|
| tiny  | 39M        | Low      | Fast  | ~1GB |
| base  | 74M        | Medium   | Good  | ~1GB |
| small | 244M       | High     | Fair  | ~2GB |
| medium| 769M       | Very High| Slow  | ~5GB |
| large | 1550M      | Excellent| Slower| ~10GB|
| turbo | 798M       | High     | Good  | ~6GB |

## Technical Details

- **Audio Processing**: Uses FFmpeg to chunk large audio files for improved performance
- **Transcription Engine**: OpenAI Whisper with faster-whisper optimization
- **GPU Support**: Requires Python 3.13+ for DirectML/ROCm support (CPU-only currently)
- **UI Framework**: Electron with custom renderer
- **Python Backends**: Modular CLI scripts for each operation

## References

- [OpenAI Whisper](https://github.com/openai/whisper/)
- [Faster-Whisper](https://huggingface.co/collections/Systran/faster-whisper)
- [FFmpeg](https://ffmpeg.org/)
- [Pillow (PIL)](https://python-pillow.org/)

## Notes

This project is primarily for personal/internal use and may not be actively maintained for public distribution.
