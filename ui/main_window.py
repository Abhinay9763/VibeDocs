from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QTextEdit, QPushButton,
    QFrame, QMessageBox, QSpacerItem, QSizePolicy,
    QFileDialog
)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal
from core.wps_controller import WPSController
from core.ai_engine import MODEL, SYSTEM_PROMPT, GROQ_API_KEY
from groq import Groq

class StreamWorker(QThread):
    chunk_received = pyqtSignal(str)
    finished = pyqtSignal()
    error = pyqtSignal(str)

    def __init__(self, api_key: str, project_title: str, context: str, request_topic: str):
        super().__init__()
        self.api_key = api_key
        self.project_title = project_title
        self.context = context
        self.request_topic = request_topic

    def run(self):
        try:
            client = Groq(api_key=self.api_key)
            prompt = (
                f"You are writing a section of a formal project report.\n\n"
                f"Project Title: {self.project_title}\n"
                f"Project Description:\n{self.context}\n\n"
                f"The user has requested you to write the following section/topic:\n"
                f"\"{self.request_topic}\"\n\n"
                f"Write the content formally. Do NOT include the heading. Write only the body paragraphs."
            )

            response = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=1024,
                stream=True,
            )

            for chunk in response:
                if chunk.choices[0].delta.content:
                    self.chunk_received.emit(chunk.choices[0].delta.content)

            self.finished.emit()

        except Exception as e:
            self.error.emit(str(e))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VibeDocs")
        self.setMinimumSize(400, 700)
        self.resize(420, 760)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)

        self._wps = WPSController()
        self._worker = None

        self.buildUi()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.checkWpsStatus)
        self._timer.start(1000)

    def buildUi(self):
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        title = QLabel("VibeDocs")
        title.setObjectName("titleLabel")
        subtitle = QLabel("Keep this window next to WPS Writer. Click in your document, then hit Generate.")
        subtitle.setObjectName("subtitleLabel")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        self._status_card = QFrame()
        self._status_card.setObjectName("card")
        status_layout = QHBoxLayout(self._status_card)
        
        self._status_icon = QLabel("🔴")
        self._status_text = QLabel("WPS Writer: Not Detected")
        self._status_text.setStyleSheet("font-weight: 600; color: #e05c5c;")
        
        status_layout.addWidget(self._status_icon)
        status_layout.addWidget(self._status_text)
        status_layout.addStretch()
        layout.addWidget(self._status_card)

        layout.addWidget(self.buildLabel("1. Project Title"))
        self._title_input = QLineEdit()
        self._title_input.setPlaceholderText("e.g. Real-Time Emotion Recognition")
        layout.addWidget(self._title_input)

        context_layout = QHBoxLayout()
        context_layout.addWidget(self.buildLabel("2. Context (Set once)"))
        context_layout.addStretch()
        
        self._load_file_btn = QPushButton("Load from File")
        self._load_file_btn.setObjectName("secondaryBtn")
        self._load_file_btn.clicked.connect(self.onLoadContextFile)
        self._load_file_btn.setStyleSheet("padding: 4px 12px; font-size: 12px;")
        context_layout.addWidget(self._load_file_btn)
        
        layout.addLayout(context_layout)

        self._context_input = QTextEdit()
        self._context_input.setPlaceholderText("Describe the project, technologies, and goals...")
        self._context_input.setFixedHeight(120)
        layout.addWidget(self._context_input)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(line)

        layout.addWidget(self.buildLabel("3. What should I write here?"))
        self._topic_input = QLineEdit()
        self._topic_input.setPlaceholderText("e.g. Introduction, Methodology, Conclusion...")
        self._topic_input.setStyleSheet("font-size: 16px; padding: 12px;")
        layout.addWidget(self._topic_input)

        self._generate_btn = QPushButton("✦ Generate at Cursor")
        self._generate_btn.setObjectName("primaryBtn")
        self._generate_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._generate_btn.clicked.connect(self.onGenerate)
        layout.addWidget(self._generate_btn)

        self._stream_status = QLabel("")
        self._stream_status.setObjectName("statusLabel")
        layout.addWidget(self._stream_status)

        layout.addSpacerItem(QSpacerItem(0, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

    def buildLabel(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet("font-size: 13px; font-weight: 600; color: #b0b4cc;")
        return lbl

    def checkWpsStatus(self):
        if not self._wps.isConnected():
            self._wps.connect()
            
        doc_name = self._wps.getActiveDocumentName()
        
        if doc_name:
            self._status_icon.setText("🟢")
            self._status_text.setText(f"Connected: {doc_name}")
            self._status_text.setStyleSheet("font-weight: 600; color: #4caf7d;")
            self._generate_btn.setEnabled(True)
        else:
            self._status_icon.setText("🔴")
            self._status_text.setText("WPS Writer: No document open")
            self._status_text.setStyleSheet("font-weight: 600; color: #e05c5c;")

    def onLoadContextFile(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Context File", "", "Text Files (*.txt);;All Files (*.*)"
        )
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    self._context_input.setPlainText(f.read().strip())
            except Exception as e:
                QMessageBox.warning(self, "Error Reading File", str(e))

    def onGenerate(self):
        title = self._title_input.text().strip()
        context = self._context_input.toPlainText().strip()
        topic = self._topic_input.text().strip()

        if not all([title, context, topic]):
            QMessageBox.warning(self, "Missing Fields", "Please fill out all fields before generating.")
            return

        if not GROQ_API_KEY:
            QMessageBox.warning(self, "Missing API Key", "Please hardcode your GROQ_API_KEY in core/ai_engine.py")
            return

        if not self._wps.isConnected() or not self._wps.getActiveDocumentName():
            QMessageBox.critical(self, "Not Connected", "Could not detect an active WPS Writer document.")
            return

        self._generate_btn.setEnabled(False)
        self._generate_btn.setText("Generating...")
        self._stream_status.setText("Streaming text to WPS...")

        self._worker = StreamWorker(GROQ_API_KEY, title, context, topic)
        self._worker.chunk_received.connect(self.onChunk)
        self._worker.finished.connect(self.onFinished)
        self._worker.error.connect(self.onError)
        self._worker.start()

    def onChunk(self, chunk: str):
        try:
            parts = chunk.split("\n")
            for i, part in enumerate(parts):
                if part:
                    self._wps.typeTextAtCursor(part)
                if i < len(parts) - 1:
                    self._wps.typeParagraph()
        except RuntimeError as e:
            self._worker.terminate()
            self.onError(str(e))

    def onFinished(self):
        self._generate_btn.setEnabled(True)
        self._generate_btn.setText("✦ Generate at Cursor")
        self._stream_status.setText("Done!")
        self._topic_input.clear()

    def onError(self, error: str):
        self._generate_btn.setEnabled(True)
        self._generate_btn.setText("✦ Generate at Cursor")
        self._stream_status.setText("Error!")
        QMessageBox.critical(self, "Generation Error", error)
