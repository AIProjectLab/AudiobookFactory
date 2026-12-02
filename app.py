import os, threading, tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "AudiobookFactory")
MODEL_DIR = os.path.join(APP_DIR, "Libra-TTS")
os.makedirs(MODEL_DIR, exist_ok=True)
os.environ["HF_HOME"] = os.path.join(APP_DIR, "hf_cache")

NEEDED = ["onnx/talker.onnx", "onnx/predictor.onnx", "onnx/decoder.onnx",
          "tokenizer.json", "config.json"]

def model_ready():
    return all(os.path.exists(os.path.join(MODEL_DIR, f)) for f in NEEDED) \
        and os.path.isdir(os.path.join(MODEL_DIR, "frontend"))

def download_model():
    from huggingface_hub import snapshot_download
    snapshot_download("Ekam/Libra-TTS", local_dir=MODEL_DIR,
                      allow_patterns=["onnx/*", "tokenizer.json", "config.json", "frontend/*"])

def read_text(path):
    if path.lower().endswith(".pdf"):
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
    return open(path, encoding="utf-8", errors="ignore").read()

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Offline Audiobook Factory")
        self.geometry("460x300")
        self.tts = None
        self.path = tk.StringVar()
        self.voice = tk.StringVar(value="nina")
        self.style_ = tk.StringVar(value="warm")
        self.status = tk.StringVar(value="Starting...")

        ttk.Button(self, text="Choose file (PDF or TXT)", command=self.pick).pack(pady=10)
        ttk.Label(self, textvariable=self.path, wraplength=420).pack()
        row = ttk.Frame(self); row.pack(pady=10)
        ttk.Combobox(row, textvariable=self.voice, width=10, state="readonly",
            values=["nina","sofia","aliya","maya","omar","jon","bob","sam"]).pack(side="left", padx=5)
        ttk.Combobox(row, textvariable=self.style_, width=12, state="readonly",
            values=["warm","cheerful","excited","sad","calm","serious","wry",
                    "tender","whispering","dramatic","documentary"]).pack(side="left", padx=5)
        self.btn = ttk.Button(self, text="Make Audio", command=self.make, state="disabled")
        self.btn.pack(pady=10)
        self.bar = ttk.Progressbar(self, mode="indeterminate", length=380); self.bar.pack(pady=5)
        ttk.Label(self, textvariable=self.status).pack()
        threading.Thread(target=self.setup, daemon=True).start()

    def setup(self):
        self.bar.start(12)
        try:
            if not model_ready():
                self.status.set("First run: downloading voice model (about 1.7 GB)...")
                download_model()
            self.status.set("Loading model...")
            from libra_tts import LibraTTS
            self.tts = LibraTTS()
            self.status.set("Ready. Works offline.")
            self.btn.config(state="normal")
        except Exception as e:
            self.status.set("Setup failed")
            messagebox.showerror("Error", str(e))
        self.bar.stop()

    def pick(self):
        p = filedialog.askopenfilename(filetypes=[("Documents", "*.pdf *.txt")])
        if p: self.path.set(p)

    def make(self):
        if not self.path.get(): return
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        self.btn.config(state="disabled"); self.bar.start(12)
        try:
            self.status.set("Creating audio...")
            audio = self.tts.synthesize(read_text(self.path.get()),
                                        voice=self.voice.get(), style=self.style_.get())
            out = self.path.get().rsplit(".", 1)[0] + ".wav"
            self.tts.save(out, audio)
            self.status.set("Saved: " + out)
        except Exception as e:
            messagebox.showerror("Error", str(e))
        self.bar.stop(); self.btn.config(state="normal")

App().mainloop()
