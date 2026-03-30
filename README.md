### OpenAI Whisper Transcriber
A project made during my internship at MITMYNID to transcribe audio files from auction houses to text.

## WARNING
This repository is most likely private, but in case it isnt. It is most likely useless for you since I don't mean it to be usable to the open public.

# Speaking about choices
Using OpenAI Whisper open-source model as a python library and a Electron wrapper I've designed this application to be able to handle audio files with multiple languages support. Using ffmpeg to break the audio files in smaller chunks, I was able to greatly improve performance and CPU usage, although, it still requires a strong CPU to run the largers models, with an option for you to choose your model size, the accuraccy of the program may vary accordingly, but besides this downside, you can run this on low-end computers.

OpenAI Whisper is compatible with GPUs, but Python 3.14 does not allow the usage of DirectML or ROCm yet, and since I do not own an NVIDIA GPU, I can't use CUDA.
GPU usage implementation would greatly improve perfomance, meaning that depending on file size/quantity and/or model size, the program would be able to transcript mulitple audio files at once.

# How to use it
Development steps (Windows):

1. Install Node.js (LTS) so `npm` is available, or use `winget install --id OpenJS.NodeJS.LTS -e`.
2. From the .\main\js folder run: `npm run start`
3. The Electron UI will spawn the Python CLI `transcribe_cli.py`, which calls the existing `transcribe.py` functions.
4. Input the audio file in the first box, using the browse button.
5. Choose your output folder, using the browse button.
6. Choose your model size. I've included a table with some specifications on how the model size system works at the end of this file.
7. Click the Transcribe button and wait. Once the file is ready you will be noticed that the transcription ended, check the selected output folder to see your generated txt file.

# Model size table
The table below showcase how the model size act relactively to the parameters, the more parameters it uses to perform the transcription, meaning more time and resources are used to do so.

|  Size  | Parameters |
|:------:|:----------:|
|  tiny  |    39 M    |
|  base  |    74 M    |
| small  |   244 M    |
| medium |   769 M    |
| large  |   1550 M   |
| turbo  |   798 M    |

# References:
-  https://github.com/openai/whisper/
- https://huggingface.co/collections/Systran/faster-whisper
- https://github.com/microsoft/Olive (DirectML)
- https://www.loosaz.com/en/ (UI Design + it's me the dev)