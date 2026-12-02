import os
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


APP_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "AudiobookFactory"
MODEL_DIR = APP_DIR / "Libra-TTS"
MODEL_DIR.mkdir(parents=True, exist_ok=True)
os.environ["HF_HOME"] = str(APP_DIR / "hf_cache")

NEEDED = [
    "onnx/talker.onnx",
    "onnx/predictor.onnx",
    "onnx/decoder.onnx",
    "tokenizer.json",
    "config.json",
]

VOICES = ["nina", "sofia", "aliya", "maya", "omar", "jon", "bob", "sam"]
STYLES = [
    "warm", "cheerful", "excited", "sad", "calm", "serious", "wry",
    "tender", "whispering", "dramatic", "documentary",
]

COLORS = {
    "background": "#F3F6FB",
    "card": "#FFFFFF",
    "ink": "#172033",
    "muted": "#65728A",
    "accent": "#315FCE",
    "accent_hover": "#264EAF",
    "line": "#E1E7F0",
    "success": "#247A52",
}


def model_ready():
    return all((MODEL_DIR / name).exists() for name in NEEDED) and (MODEL_DIR / "frontend").is_dir()


def download_model():
    from huggingface_hub import snapshot_download

    snapshot_download(
        "Ekam/Libra-TTS",
        local_dir=str(MODEL_DIR),
        allow_patterns=["onnx/*", "tokenizer.json", "config.json", "frontend/*"],
    )


def read_text(path):
    if Path(path).suffix.lower() == ".pdf":
        from pypdf import PdfReader

        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    return Path(path).read_text(encoding="utf-8", errors="ignore")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Audiobook Factory")
        self.geometry("760x700")
        self.minsize(660, 640)
        self._center_window()
        self._configure_styles()

        self.tts = None
        self.busy = False
        self.input_path = tk.StringVar()
        self.file_name = tk.StringVar(value="No document selected")
        self.file_detail = tk.StringVar(value="Choose a PDF or text file to get started.")
        self.output_path = tk.StringVar()
        self.voice = tk.StringVar(value="nina")
        self.style_choice = tk.StringVar(value="warm")
        self.model_status = tk.StringVar()
        self.activity_status = tk.StringVar(value="Choose a document to begin.")
        self.last_output = None

        self._build_ui()
        if model_ready():
            self.model_status.set("Your downloaded model was found. Loading it now…")
            self.model_button.configure(text="Loading model…", state="disabled")
            self._start_model_setup()
        else:
            self.model_status.set(
                "Download the voice model once (about 1.7 GB). It stays on this computer."
            )

    def _center_window(self):
        self.update_idletasks()
        width, height = 760, 700
        x = max(0, (self.winfo_screenwidth() - width) // 2)
        y = max(0, (self.winfo_screenheight() - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _configure_styles(self):
        style = ttk.Style(self)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        elif "clam" in style.theme_names():
            style.theme_use("clam")

        self.configure(background=COLORS["background"])
        style.configure("Root.TFrame", background=COLORS["background"])
        style.configure("Card.TFrame", background=COLORS["card"])
        style.configure(
            "TLabel", background=COLORS["background"], foreground=COLORS["ink"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "Card.TLabel", background=COLORS["card"], foreground=COLORS["ink"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "Title.TLabel", background=COLORS["background"], foreground=COLORS["ink"],
            font=("Segoe UI Semibold", 25),
        )
        style.configure(
            "Subtitle.TLabel", background=COLORS["background"], foreground=COLORS["muted"],
            font=("Segoe UI", 11),
        )
        style.configure(
            "Section.TLabel", background=COLORS["card"], foreground=COLORS["ink"],
            font=("Segoe UI Semibold", 12),
        )
        style.configure(
            "Muted.Card.TLabel", background=COLORS["card"], foreground=COLORS["muted"],
            font=("Segoe UI", 9),
        )
        style.configure(
            "Field.TLabel", background=COLORS["card"], foreground=COLORS["muted"],
            font=("Segoe UI Semibold", 9),
        )
        style.configure("TButton", padding=(12, 8), font=("Segoe UI", 10))
        style.configure(
            "Accent.TButton", padding=(18, 11), font=("Segoe UI Semibold", 10),
            foreground="white", background=COLORS["accent"],
        )
        style.map(
            "Accent.TButton",
            background=[("active", COLORS["accent_hover"]), ("disabled", "#AAB8D2")],
            foreground=[("disabled", "#F4F6FA")],
        )
        style.configure("TCombobox", padding=7)
        style.configure("Horizontal.TProgressbar", troughcolor="#E8EDF5")

    def _build_ui(self):
        page = ttk.Frame(self, padding=(28, 24, 28, 22), style="Root.TFrame")
        page.pack(fill="both", expand=True)

        header = ttk.Frame(page, style="Root.TFrame")
        header.pack(fill="x", pady=(0, 20))
        ttk.Label(header, text="Audiobook Factory", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Turn a PDF or text document into natural-sounding speech.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        model_card = ttk.Frame(page, padding=18, style="Card.TFrame")
        model_card.pack(fill="x", pady=(0, 16))
        model_copy = ttk.Frame(model_card, style="Card.TFrame")
        model_copy.pack(side="left", fill="x", expand=True, padx=(0, 16))
        ttk.Label(model_copy, text="Voice model", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            model_copy, textvariable=self.model_status, style="Muted.Card.TLabel",
            wraplength=440, justify="left",
        ).pack(anchor="w", pady=(5, 0))
        self.model_button = ttk.Button(
            model_card, text="Download model · 1.7 GB", style="Accent.TButton",
            command=self._start_model_setup,
        )
        self.model_button.pack(side="right", anchor="center")

        editor = ttk.Frame(page, padding=20, style="Card.TFrame")
        editor.pack(fill="both", expand=True)

        ttk.Label(editor, text="Your document", style="Section.TLabel").pack(anchor="w")
        file_row = ttk.Frame(editor, style="Card.TFrame")
        file_row.pack(fill="x", pady=(12, 3))
        ttk.Button(file_row, text="Choose PDF or TXT…", command=self._choose_input).pack(side="left")
        ttk.Label(
            file_row, textvariable=self.file_name, style="Card.TLabel",
            font=("Segoe UI Semibold", 10),
        ).pack(side="left", padx=(12, 0))
        ttk.Label(
            editor, textvariable=self.file_detail, style="Muted.Card.TLabel",
            wraplength=650, justify="left",
        ).pack(anchor="w", pady=(2, 0))

        ttk.Separator(editor).pack(fill="x", pady=18)

        settings = ttk.Frame(editor, style="Card.TFrame")
        settings.pack(fill="x")
        settings.columnconfigure(0, weight=1)
        settings.columnconfigure(1, weight=1)

        voice_field = ttk.Frame(settings, style="Card.TFrame")
        voice_field.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        ttk.Label(voice_field, text="VOICE", style="Field.TLabel").pack(anchor="w", pady=(0, 6))
        self.voice_box = ttk.Combobox(
            voice_field, textvariable=self.voice, values=VOICES, state="readonly",
        )
        self.voice_box.pack(fill="x")

        style_field = ttk.Frame(settings, style="Card.TFrame")
        style_field.grid(row=0, column=1, sticky="ew", padx=(12, 0))
        ttk.Label(style_field, text="SPEAKING STYLE", style="Field.TLabel").pack(anchor="w", pady=(0, 6))
        self.style_box = ttk.Combobox(
            style_field, textvariable=self.style_choice, values=STYLES, state="readonly",
        )
        self.style_box.pack(fill="x")

        ttk.Label(editor, text="SAVE AUDIO AS", style="Field.TLabel").pack(anchor="w", pady=(18, 6))
        output_row = ttk.Frame(editor, style="Card.TFrame")
        output_row.pack(fill="x")
        ttk.Entry(output_row, textvariable=self.output_path).pack(side="left", fill="x", expand=True)
        ttk.Button(output_row, text="Browse…", command=self._choose_output).pack(side="left", padx=(8, 0))

        footer = ttk.Frame(page, style="Root.TFrame")
        footer.pack(fill="x", pady=(16, 0))
        self.progress = ttk.Progressbar(footer, mode="indeterminate", length=300)
        self.progress.pack(fill="x", pady=(0, 8))

        status_row = ttk.Frame(footer, style="Root.TFrame")
        status_row.pack(fill="x")
        self.activity_label = ttk.Label(
            status_row, textvariable=self.activity_status, style="Subtitle.TLabel",
            wraplength=500, justify="left",
        )
        self.activity_label.pack(side="left", fill="x", expand=True)
        self.open_folder_button = ttk.Button(
            status_row, text="Open output folder", command=self._open_output_folder,
            state="disabled",
        )
        self.open_folder_button.pack(side="right", padx=(10, 0))
        self.generate_button = ttk.Button(
            footer, text="Create audiobook", style="Accent.TButton",
            command=self._create_audio,
        )
        self.generate_button.pack(anchor="e", pady=(14, 0))
        self._update_generate_button()

    def _choose_input(self):
        selected = filedialog.askopenfilename(
            title="Choose a document",
            filetypes=[("PDF or text documents", "*.pdf *.txt"), ("All files", "*.*")],
        )
        if not selected:
            return
        self.input_path.set(selected)
        path = Path(selected)
        self.file_name.set(path.name)
        self.file_detail.set(str(path))
        self.output_path.set(str(path.with_suffix(".wav")))
        self.open_folder_button.configure(state="disabled")
        self.last_output = None
        self.activity_status.set("Document selected. Choose a voice and create your audiobook.")
        self._update_generate_button()

    def _choose_output(self):
        initial = self.output_path.get().strip()
        initial_path = Path(initial) if initial else None
        options = {
            "title": "Save audiobook",
            "defaultextension": ".wav",
            "initialfile": initial_path.name if initial_path else "audiobook.wav",
            "filetypes": [("WAV audio", "*.wav")],
        }
        if initial_path:
            options["initialdir"] = str(initial_path.parent)
        selected = filedialog.asksaveasfilename(**options)
        if selected:
            self.output_path.set(selected)

    def _start_model_setup(self):
        if self.busy or self.tts is not None:
            return
        self.busy = True
        should_download = not model_ready()
        self.model_button.configure(state="disabled", text="Preparing model…")
        self.progress.start(12)
        if should_download:
            self.model_status.set("Downloading the model. This is a one-time download; keep the app open.")
            self.activity_status.set("Downloading voice model…")
        else:
            self.model_status.set("Model files found. Loading the speech engine…")
            self.activity_status.set("Loading voice model…")
        self._update_generate_button()
        threading.Thread(
            target=self._prepare_model, args=(should_download,), daemon=True,
        ).start()

    def _prepare_model(self, should_download):
        try:
            if should_download:
                download_model()
            self.after(0, self.model_status.set, "Download complete. Loading the speech engine…")
            from libra_tts import LibraTTS

            engine = LibraTTS()
            self.after(0, self._model_loaded, engine)
        except Exception as error:
            self.after(0, self._model_setup_failed, str(error))

    def _model_loaded(self, engine):
        self.tts = engine
        self.busy = False
        self.progress.stop()
        self.model_status.set("Ready. The model is saved locally for future offline use.")
        self.model_button.configure(text="Model ready", state="disabled")
        self.activity_status.set("Ready when you are. Choose a document to create an audiobook.")
        self._update_generate_button()

    def _model_setup_failed(self, error):
        self.busy = False
        self.progress.stop()
        self.model_status.set("Setup didn’t finish. Check your connection or available storage, then retry.")
        self.model_button.configure(text="Retry model setup", state="normal")
        self.activity_status.set("The voice model could not be prepared.")
        self._update_generate_button()
        messagebox.showerror("Model setup failed", error, parent=self)

    def _update_generate_button(self):
        ready = self.tts is not None and bool(self.input_path.get()) and not self.busy
        self.generate_button.configure(state="normal" if ready else "disabled")

    def _create_audio(self):
        if self.busy or self.tts is None:
            return
        source = self.input_path.get()
        destination = self.output_path.get().strip()
        if not source:
            return
        if not destination:
            destination = str(Path(source).with_suffix(".wav"))
            self.output_path.set(destination)

        self.busy = True
        self.open_folder_button.configure(state="disabled")
        self.progress.start(12)
        self.activity_status.set("Reading the document and creating audio…")
        self._update_generate_button()
        threading.Thread(
            target=self._generate_worker,
            args=(source, destination, self.voice.get(), self.style_choice.get()),
            daemon=True,
        ).start()

    def _generate_worker(self, source, destination, voice, style):
        try:
            text = read_text(source)
            if not text.strip():
                raise ValueError("No readable text was found in that document.")
            audio = self.tts.synthesize(text, voice=voice, style=style)
            self.tts.save(destination, audio)
            self.after(0, self._audio_saved, destination)
        except Exception as error:
            self.after(0, self._audio_failed, str(error))

    def _audio_saved(self, destination):
        self.busy = False
        self.progress.stop()
        self.last_output = destination
        self.activity_status.set(f"Audiobook saved: {destination}")
        self.open_folder_button.configure(state="normal")
        self._update_generate_button()

    def _audio_failed(self, error):
        self.busy = False
        self.progress.stop()
        self.activity_status.set("Audio creation failed. You can try again.")
        self._update_generate_button()
        messagebox.showerror("Couldn’t create audiobook", error, parent=self)

    def _open_output_folder(self):
        if not self.last_output:
            return
        folder = str(Path(self.last_output).parent)
        try:
            os.startfile(folder)
        except (AttributeError, OSError) as error:
            messagebox.showerror("Couldn’t open folder", str(error), parent=self)


if __name__ == "__main__":
    App().mainloop()

