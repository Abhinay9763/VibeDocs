import win32com.client
import pywintypes

class WPSController:
    def __init__(self):
        self._app = None
        self.connect()

    def connect(self):
        try:
            self._app = win32com.client.GetActiveObject("KWPS.Application")
        except pywintypes.com_error:
            self._app = None

    def isConnected(self) -> bool:
        return self._app is not None

    def getActiveDocumentName(self) -> str | None:
        if not self.isConnected():
            return None
        try:
            doc = self._app.ActiveDocument
            return doc.Name if doc else None
        except pywintypes.com_error:
            return None

    def typeTextAtCursor(self, text: str):
        if not self.isConnected():
            raise RuntimeError("Not connected to WPS Writer.")
        try:
            self._app.Selection.TypeText(text)
        except pywintypes.com_error as e:
            raise RuntimeError(f"Failed to insert text: {str(e)}")

    def typeParagraph(self):
        if not self.isConnected():
            raise RuntimeError("Not connected to WPS Writer.")
        try:
            self._app.Selection.TypeParagraph()
        except pywintypes.com_error as e:
            raise RuntimeError(f"Failed to insert paragraph break: {str(e)}")
