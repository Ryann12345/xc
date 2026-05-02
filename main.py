import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from modules.main_window import MainWindow

def main():
    QApplication.setApplicationName("PhotoManager")
    QApplication.setApplicationDisplayName("照片整理工具")
    QApplication.setOrganizationName("PhotoManager")
    
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
