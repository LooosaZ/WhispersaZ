import whisper
import os
import threading
import tempfile
import subprocess
import glob
import shutil
from tkinter import *
from tkinter import filedialog
from tkinter import messagebox
from tkinter import ttk

# Simple model cache to avoid reloading for each chunk/run
_MODEL_CACHE = {}

def get_model(model_name="medium"):
    if model_name in _MODEL_CACHE:
        return _MODEL_CACHE[model_name]
    try:
        model = whisper.load_model(model_name)
    except Exception:
        model = whisper.load_model("medium")
    _MODEL_CACHE[model_name] = model
    return model

def transcribe_audio(input_file, output_folder, model_name="medium"):
    try:
        model = get_model(model_name)
        result = model.transcribe(input_file)
        base, _ = os.path.splitext(os.path.basename(input_file))
        output_filename = f"{base}_{model_name}.txt"
        output_path = os.path.join(output_folder, output_filename)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(result.get("text", ""))
        print(f"Transcribed '{input_file}' and saved to '{output_path}'")
        return output_path
    except Exception as e:
        messagebox.showerror("Error", f"Error transcribing '{input_file}': {e}")
        return None

def split_audio_into_chunks(input_file, chunk_length_sec, temp_dir):
    try:
        out_pattern = os.path.join(temp_dir, "chunk%03d.wav")
        cmd = [
            "ffmpeg", "-y", "-i", input_file,
            "-ar", "16000", "-ac", "1",
            "-f", "segment", "-segment_time", str(chunk_length_sec),
            out_pattern
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        chunks = sorted(glob.glob(os.path.join(temp_dir, "chunk*.wav")))
        if not chunks:
            single = os.path.join(temp_dir, "chunk000.wav")
            cmd2 = ["ffmpeg", "-y", "-i", input_file, "-ar", "16000", "-ac", "1", single]
            subprocess.run(cmd2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            chunks = [single]
        return chunks
    except Exception:
        return None

def transcribe_audio_in_chunks(input_file, output_folder, chunk_length_sec=30, progress_callback=None, model_name="medium"):
    temp_dir = tempfile.mkdtemp(prefix="whisper_chunks_")
    try:
        chunks = split_audio_into_chunks(input_file, chunk_length_sec, temp_dir)
        if not chunks:
            return transcribe_audio(input_file, output_folder, model_name=model_name)

        model = get_model(model_name)
        texts = []
        for i, chunk in enumerate(chunks):
            try:
                res = model.transcribe(chunk)
                texts.append(res.get("text", ""))
            except Exception:
                texts.append("")
            if progress_callback:
                progress_callback(i + 1, len(chunks))

        final_text = " ".join(t.strip() for t in texts if t)
        base, _ = os.path.splitext(os.path.basename(input_file))
        output_filename = f"{base}_{model_name}.txt"
        output_path = os.path.join(output_folder, output_filename)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(final_text)
        print(f"Transcribed '{input_file}' in {len(chunks)} chunks and saved to '{output_path}'")
        return output_path
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

def browse_input_file():
    filename = filedialog.askopenfilename(
        initialdir=".",
        title="Select Audio File",
        filetypes=(("Audio Files", "*.mp3;*.wav;*.m4a;*.ogg"), ("All Files", "*.*"))
    )
    input_file_entry.delete(0, END)
    input_file_entry.insert(0, filename)

def browse_output_folder():
    folder_path = filedialog.askdirectory(initialdir=".", title="Select Output Folder")
    output_folder_entry.delete(0, END)
    output_folder_entry.insert(0, folder_path)

def start_transcription():
    input_file = input_file_entry.get()
    output_folder = output_folder_entry.get()

    if not input_file or not output_folder:
        messagebox.showwarning("Warning", "Please select both an input file and an output folder.")
        return

    if not os.path.exists(output_folder):
        messagebox.showerror("Error", f"Output folder '{output_folder}' does not exist.")
        return

    # selected model size from UI
    model_choice = model_var.get()
    transcribe_button.config(state=DISABLED)
    progress_bar.start(10)

    def _background():
        first_call = {"done": False}

        def progress_cb(done, total):
            def _update():
                if not first_call["done"]:
                    progress_bar.stop()
                    progress_bar.config(mode="determinate", maximum=total, value=0)
                    first_call["done"] = True
                progress_bar['value'] = done
            root.after(0, _update)

        output_path = transcribe_audio_in_chunks(input_file, output_folder, chunk_length_sec=30, progress_callback=progress_cb, model_name=model_choice)

        def _on_done():
            progress_bar.stop()
            progress_bar.config(mode="indeterminate", value=0)
            transcribe_button.config(state=NORMAL)
            if output_path:
                messagebox.showinfo("Transcription Complete", f"Transcription of '{input_file}' saved to '{output_path}'")
                open_file_choice = messagebox.askyesno("Open File?", f"Do you want to open the transcription file?")
                if open_file_choice:
                    try:
                        os.startfile(output_path)  # Windows only - use subprocess for cross-platform
                    except OSError as e:
                        messagebox.showerror("Error", f"Could not open file: {e}")

        root.after(0, _on_done)

    thread = threading.Thread(target=_background, daemon=True)
    thread.start()

# Main application setup (UI)
if __name__ == "__main__":
    root = Tk()
    root.title("Audio Transcription with OpenAI Whisper")

    # Input File Selection
    input_frame = LabelFrame(root, text="Input Audio File:")
    input_frame.pack(pady=(10, 5))
    input_file_label = Label(input_frame, text="File:")
    input_file_label.grid(row=0, column=0, padx=5)
    input_file_entry = Entry(input_frame, width=50)
    input_file_entry.grid(row=0, column=1, padx=5)
    browse_button = Button(input_frame, text="Browse", command=browse_input_file)
    browse_button.grid(row=0, column=2, padx=5)

    # Output Folder Selection
    output_frame = LabelFrame(root, text="Output Text File:")
    output_frame.pack(pady=(10, 5))
    output_folder_label = Label(output_frame, text="Folder:")
    output_folder_label.grid(row=0, column=0, padx=5)
    output_folder_entry = Entry(output_frame, width=50)
    output_folder_entry.grid(row=0, column=1, padx=5)
    browse_button = Button(output_frame, text="Browse", command=browse_output_folder)
    browse_button.grid(row=0, column=2, padx=5)

    # Model size selection
    model_frame = LabelFrame(root, text="Model Size:")
    model_frame.pack(pady=(5, 5))
    model_label = Label(model_frame, text="Model:")
    model_label.grid(row=0, column=0, padx=5)
    model_var = StringVar(value="medium")
    model_options = ["tiny", "base", "small", "medium", "large", "turbo"]
    model_menu = ttk.Combobox(model_frame, textvariable=model_var, values=model_options, state="readonly", width=28)
    model_menu.grid(row=0, column=1, padx=5)

    # Transcription Button
    transcribe_button = Button(root, text="Transcribe", command=start_transcription)
    transcribe_button.pack(pady=10)

    # Progress bar (indeterminate) shown during transcription
    progress_bar = ttk.Progressbar(root, mode="indeterminate", length=400)
    progress_bar.pack(pady=(0, 10))

    root.mainloop()
