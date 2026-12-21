import sys

from PySide6.QtWidgets import QApplication
from src.ui import CyperVisionWindow


def main():
    app = QApplication(sys.argv)

    app.setApplicationName("CyperVision")

    window = CyperVisionWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
