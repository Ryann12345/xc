import os
from typing import List, Set, Optional, Dict
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QScrollArea, QGridLayout, QLabel, 
    QFrame, QMenu, QApplication, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QSize, QPoint, QTimer
from PySide6.QtGui import QPixmap, QPainter, QColor, QPen, QFont, QCursor, QAction

from modules.models import ImageInfo
from modules.image_scanner import ThumbnailLoader


class ThumbnailItem(QFrame):
    clicked = Signal(str)
    double_clicked = Signal(str)
    right_clicked = Signal(str, QPoint)
    
    def __init__(self, image_info: ImageInfo, thumbnail_size: int = 160, parent=None):
        super().__init__(parent)
        self._filepath = image_info.filepath
        self._filename = image_info.filename
        self._is_selected = False
        self._is_favorite = image_info.favorite
        self._is_corrupted = image_info.is_corrupted
        self._thumbnail_size = thumbnail_size
        self._pixmap: Optional[QPixmap] = None
        
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Plain)
        self.setLineWidth(2)
        self.setFixedSize(thumbnail_size + 20, thumbnail_size + 60)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("""
            ThumbnailItem {
                background-color: #2d2d2d;
                border: 2px solid #3d3d3d;
                border-radius: 6px;
            }
            ThumbnailItem:hover {
                background-color: #3d3d3d;
                border: 2px solid #5d5d5d;
            }
        """)
        
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(8, 8, 8, 8)
        self._layout.setSpacing(4)
        
        self._image_label = QLabel(self)
        self._image_label.setAlignment(Qt.AlignCenter)
        self._image_label.setFixedSize(thumbnail_size, thumbnail_size)
        self._image_label.setStyleSheet("background-color: #1e1e1e; border-radius: 4px;")
        self._layout.addWidget(self._image_label, alignment=Qt.AlignCenter)
        
        self._name_label = QLabel(self._elide_text(self._filename, 18), self)
        self._name_label.setAlignment(Qt.AlignCenter)
        self._name_label.setStyleSheet("color: #cccccc; font-size: 11px;")
        self._name_label.setToolTip(self._filename)
        self._layout.addWidget(self._name_label, alignment=Qt.AlignCenter)
        
        self._show_placeholder()
    
    def _elide_text(self, text: str, max_chars: int) -> str:
        if len(text) <= max_chars:
            return text
        name, ext = os.path.splitext(text)
        if len(ext) > 4:
            ext = ext[:4]
        keep_chars = max_chars - len(ext) - 3
        if keep_chars <= 0:
            return "..." + ext
        return name[:keep_chars] + "..." + ext
    
    def _show_placeholder(self):
        placeholder = QPixmap(self._thumbnail_size, self._thumbnail_size)
        placeholder.fill(QColor("#1e1e1e"))
        
        painter = QPainter(placeholder)
        painter.setRenderHint(QPainter.Antialiasing)
        
        pen = QPen(QColor("#555555"), 2)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        
        margin = 20
        painter.drawRect(margin, margin, self._thumbnail_size - 2 * margin, self._thumbnail_size - 2 * margin)
        
        painter.setPen(QColor("#555555"))
        font = QFont()
        font.setPointSize(20)
        painter.setFont(font)
        painter.drawText(placeholder.rect(), Qt.AlignCenter, "📷")
        
        painter.end()
        self._image_label.setPixmap(placeholder)
    
    def set_thumbnail(self, pixmap: QPixmap):
        if pixmap.isNull():
            return
        
        self._pixmap = pixmap
        
        scaled = pixmap.scaled(
            self._thumbnail_size, self._thumbnail_size,
            Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        
        result = QPixmap(self._thumbnail_size, self._thumbnail_size)
        result.fill(QColor("#1e1e1e"))
        
        painter = QPainter(result)
        x = (self._thumbnail_size - scaled.width()) // 2
        y = (self._thumbnail_size - scaled.height()) // 2
        painter.drawPixmap(x, y, scaled)
        
        if self._is_favorite:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#ffd700"))
            points = [
                QPoint(self._thumbnail_size - 25, 10),
                QPoint(self._thumbnail_size - 18, 20),
                QPoint(self._thumbnail_size - 8, 22),
                QPoint(self._thumbnail_size - 15, 30),
                QPoint(self._thumbnail_size - 13, 40),
                QPoint(self._thumbnail_size - 25, 35),
                QPoint(self._thumbnail_size - 37, 40),
                QPoint(self._thumbnail_size - 35, 30),
                QPoint(self._thumbnail_size - 42, 22),
                QPoint(self._thumbnail_size - 32, 20),
            ]
            painter.drawPolygon(points)
        
        if self._is_corrupted:
            painter.setPen(QColor("#ff4444"))
            font = QFont()
            font.setPointSize(10)
            painter.setFont(font)
            painter.drawText(10, self._thumbnail_size - 10, "损坏")
        
        painter.end()
        self._image_label.setPixmap(result)
    
    def set_selected(self, selected: bool):
        self._is_selected = selected
        if selected:
            self.setStyleSheet("""
                ThumbnailItem {
                    background-color: #4a90d9;
                    border: 2px solid #6ab0ff;
                    border-radius: 6px;
                }
            """)
            self._name_label.setStyleSheet("color: #ffffff; font-size: 11px;")
        else:
            self.setStyleSheet("""
                ThumbnailItem {
                    background-color: #2d2d2d;
                    border: 2px solid #3d3d3d;
                    border-radius: 6px;
                }
                ThumbnailItem:hover {
                    background-color: #3d3d3d;
                    border: 2px solid #5d5d5d;
                }
            """)
            self._name_label.setStyleSheet("color: #cccccc; font-size: 11px;")
    
    def is_selected(self) -> bool:
        return self._is_selected
    
    def filepath(self) -> str:
        return self._filepath
    
    def set_favorite(self, favorite: bool):
        self._is_favorite = favorite
        if self._pixmap:
            self.set_thumbnail(self._pixmap)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self._filepath)
        elif event.button() == Qt.RightButton:
            self.right_clicked.emit(self._filepath, event.globalPos())
        super().mousePressEvent(event)
    
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit(self._filepath)
        super().mouseDoubleClickEvent(event)


class ThumbnailGrid(QWidget):
    selection_changed = Signal(list)
    image_double_clicked = Signal(str)
    context_menu_requested = Signal(str, QPoint)
    batch_context_menu_requested = Signal(list, QPoint)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._items: Dict[str, ThumbnailItem] = {}
        self._selected_files: Set[str] = set()
        self._thumbnail_size = 160
        self._columns = 5
        self._last_clicked: Optional[str] = None
        
        self._thumbnail_loader = ThumbnailLoader(self)
        self._thumbnail_loader.thumbnail_ready.connect(self._on_thumbnail_ready)
        self._thumbnail_loader.start()
        
        self._init_ui()
    
    def _init_ui(self):
        self.setStyleSheet("background-color: #1e1e1e;")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(0)
        
        self._scroll_area = QScrollArea(self)
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #1e1e1e;
            }
            QScrollBar:vertical {
                background-color: #2d2d2d;
                width: 12px;
                border-radius: 6px;
            }
            QScrollBar::handle:vertical {
                background-color: #555555;
                border-radius: 6px;
                min-height: 30px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #777777;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar:horizontal {
                background-color: #2d2d2d;
                height: 12px;
                border-radius: 6px;
            }
            QScrollBar::handle:horizontal {
                background-color: #555555;
                border-radius: 6px;
                min-width: 30px;
            }
            QScrollBar::handle:horizontal:hover {
                background-color: #777777;
            }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                width: 0px;
            }
        """)
        
        self._container = QWidget()
        self._container.setStyleSheet("background-color: #1e1e1e;")
        self._grid_layout = QGridLayout(self._container)
        self._grid_layout.setContentsMargins(10, 10, 10, 10)
        self._grid_layout.setSpacing(15)
        self._grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        
        self._scroll_area.setWidget(self._container)
        main_layout.addWidget(self._scroll_area)
    
    def set_thumbnail_size(self, size: int):
        self._thumbnail_size = size
        self._thumbnail_loader.set_target_size(size, size)
        self._refresh_grid()
    
    def set_images(self, images: List[ImageInfo]):
        self._clear_items()
        
        for img in images:
            self._add_item(img)
        
        self._arrange_grid()
        self._start_loading_thumbnails()
    
    def _clear_items(self):
        self._thumbnail_loader.clear_queue()
        
        for filepath, item in self._items.items():
            item.setParent(None)
            item.deleteLater()
        
        self._items.clear()
        self._selected_files.clear()
    
    def _add_item(self, image_info: ImageInfo):
        item = ThumbnailItem(image_info, self._thumbnail_size, self._container)
        item.clicked.connect(self._on_item_clicked)
        item.double_clicked.connect(self._on_item_double_clicked)
        item.right_clicked.connect(self._on_item_right_clicked)
        self._items[image_info.filepath] = item
    
    def _arrange_grid(self):
        for i in reversed(range(self._grid_layout.count())):
            item = self._grid_layout.itemAt(i)
            if item is None:
                continue
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
        
        row = 0
        col = 0
        for filepath, item in self._items.items():
            self._grid_layout.addWidget(item, row, col)
            col += 1
            if col >= self._columns:
                col = 0
                row += 1
    
    def _start_loading_thumbnails(self):
        filepaths = list(self._items.keys())
        self._thumbnail_loader.add_multiple(filepaths)
    
    def _on_thumbnail_ready(self, filepath: str, pixmap: QPixmap):
        if filepath in self._items:
            self._items[filepath].set_thumbnail(pixmap)
    
    def _on_item_clicked(self, filepath: str):
        modifiers = QApplication.keyboardModifiers()
        shift_pressed = modifiers & Qt.ShiftModifier
        ctrl_pressed = modifiers & Qt.ControlModifier
        
        if shift_pressed and self._last_clicked:
            filepaths = list(self._items.keys())
            try:
                start_idx = filepaths.index(self._last_clicked)
                end_idx = filepaths.index(filepath)
                if start_idx > end_idx:
                    start_idx, end_idx = end_idx, start_idx
                
                for idx in range(start_idx, end_idx + 1):
                    fp = filepaths[idx]
                    self._select_item(fp, True)
            except ValueError:
                self._select_single(filepath)
        elif ctrl_pressed:
            is_selected = filepath in self._selected_files
            self._select_item(filepath, not is_selected)
        else:
            self._select_single(filepath)
        
        self._last_clicked = filepath
        self.selection_changed.emit(list(self._selected_files))
    
    def _on_item_double_clicked(self, filepath: str):
        self.image_double_clicked.emit(filepath)
    
    def _on_item_right_clicked(self, filepath: str, global_pos: QPoint):
        if filepath not in self._selected_files:
            self._select_single(filepath)
            self.selection_changed.emit(list(self._selected_files))
        
        if len(self._selected_files) > 1:
            self.batch_context_menu_requested.emit(list(self._selected_files), global_pos)
        else:
            self.context_menu_requested.emit(filepath, global_pos)
    
    def _select_single(self, filepath: str):
        for fp in self._selected_files:
            if fp in self._items:
                self._items[fp].set_selected(False)
        self._selected_files.clear()
        
        if filepath in self._items:
            self._items[filepath].set_selected(True)
            self._selected_files.add(filepath)
    
    def _select_item(self, filepath: str, select: bool):
        if filepath not in self._items:
            return
        
        if select:
            self._items[filepath].set_selected(True)
            self._selected_files.add(filepath)
        else:
            self._items[filepath].set_selected(False)
            self._selected_files.discard(filepath)
    
    def select_all(self):
        for filepath, item in self._items.items():
            item.set_selected(True)
            self._selected_files.add(filepath)
        self.selection_changed.emit(list(self._selected_files))
    
    def select_none(self):
        for filepath, item in self._items.items():
            item.set_selected(False)
        self._selected_files.clear()
        self.selection_changed.emit([])
    
    def select_invert(self):
        for filepath, item in self._items.items():
            if item.is_selected():
                item.set_selected(False)
                self._selected_files.discard(filepath)
            else:
                item.set_selected(True)
                self._selected_files.add(filepath)
        self.selection_changed.emit(list(self._selected_files))
    
    def get_selected_files(self) -> List[str]:
        return list(self._selected_files)
    
    def update_item_favorite(self, filepath: str, favorite: bool):
        if filepath in self._items:
            self._items[filepath].set_favorite(favorite)
    
    def remove_items(self, filepaths: List[str]):
        for fp in filepaths:
            if fp in self._items:
                self._items[fp].setParent(None)
                self._items[fp].deleteLater()
                del self._items[fp]
            self._selected_files.discard(fp)
        
        self._arrange_grid()
        self.selection_changed.emit(list(self._selected_files))
    
    def clear(self):
        self._clear_items()
        self._arrange_grid()
    
    def resizeEvent(self, event):
        super().resizeEvent(event)
        viewport_width = self._scroll_area.viewport().width()
        item_width = self._thumbnail_size + 35
        new_columns = max(1, viewport_width // item_width)
        
        if new_columns != self._columns:
            self._columns = new_columns
            self._arrange_grid()
    
    def cleanup(self):
        self._thumbnail_loader.stop()
        self._thumbnail_loader.wait()
    
    def closeEvent(self, event):
        self.cleanup()
        super().closeEvent(event)
