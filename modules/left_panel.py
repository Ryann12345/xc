import os
from typing import List, Optional, Set
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QFrame, QSplitter,
    QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QIcon

from modules.models import TagInfo


class TagListWidget(QListWidget):
    tag_selection_changed = Signal(list)
    favorites_toggled = Signal(bool)
    duplicates_requested = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._tags: List[TagInfo] = []
        self._selected_tags: Set[str] = set()
        self._show_favorites = False
        self._show_duplicates = False
        
        self.setStyleSheet("""
            QListWidget {
                background-color: #2d2d2d;
                border: none;
                color: #cccccc;
                font-size: 13px;
            }
            QListWidget::item {
                padding: 8px 12px;
                border-bottom: 1px solid #3d3d3d;
            }
            QListWidget::item:selected {
                background-color: #4a90d9;
                color: #ffffff;
            }
            QListWidget::item:hover:!selected {
                background-color: #353535;
            }
        """)
        
        self.itemClicked.connect(self._on_item_clicked)
    
    def set_tags(self, tags: List[TagInfo]):
        self._tags = tags
        self._refresh_display()
    
    def _refresh_display(self):
        self.clear()
        
        all_item = QListWidgetItem("📁 全部图片")
        all_item.setData(Qt.UserRole, "_all_")
        self.addItem(all_item)
        
        fav_item = QListWidgetItem("⭐ 收藏")
        fav_item.setData(Qt.UserRole, "_favorites_")
        self.addItem(fav_item)
        
        dup_item = QListWidgetItem("🔄 重复图片")
        dup_item.setData(Qt.UserRole, "_duplicates_")
        self.addItem(dup_item)
        
        separator = QListWidgetItem("━━━━━━ 标签 ━━━━━━")
        separator.setFlags(Qt.NoItemFlags)
        separator.setForeground(Qt.gray)
        self.addItem(separator)
        
        for tag in self._tags:
            item = QListWidgetItem(f"🏷️  {tag.name} ({tag.image_count})")
            item.setData(Qt.UserRole, tag.name)
            self.addItem(item)
        
        self._update_selection_visual()
    
    def _on_item_clicked(self, item: QListWidgetItem):
        tag_name = item.data(Qt.UserRole)
        
        if tag_name == "_all_":
            self._selected_tags.clear()
            self._show_favorites = False
            self._show_duplicates = False
            self.tag_selection_changed.emit([])
            self.favorites_toggled.emit(False)
        elif tag_name == "_favorites_":
            self._selected_tags.clear()
            self._show_favorites = True
            self._show_duplicates = False
            self.tag_selection_changed.emit([])
            self.favorites_toggled.emit(True)
        elif tag_name == "_duplicates_":
            self._selected_tags.clear()
            self._show_favorites = False
            self._show_duplicates = True
            self.duplicates_requested.emit()
            self.favorites_toggled.emit(False)
        else:
            self._show_favorites = False
            self._show_duplicates = False
            if tag_name in self._selected_tags:
                self._selected_tags.discard(tag_name)
            else:
                self._selected_tags.add(tag_name)
            self.favorites_toggled.emit(False)
            self.tag_selection_changed.emit(list(self._selected_tags))
        
        self._update_selection_visual()
    
    def _update_selection_visual(self):
        for i in range(self.count()):
            item = self.item(i)
            tag_name = item.data(Qt.UserRole)
            
            if tag_name == "_all_":
                is_selected = not self._selected_tags and not self._show_favorites and not self._show_duplicates
                item.setSelected(is_selected)
            elif tag_name == "_favorites_":
                item.setSelected(self._show_favorites)
            elif tag_name == "_duplicates_":
                item.setSelected(self._show_duplicates)
            else:
                item.setSelected(tag_name in self._selected_tags)
    
    def clear_selection(self):
        self._selected_tags.clear()
        self._show_favorites = False
        self._show_duplicates = False
        self._update_selection_visual()


class DirectorySelector(QWidget):
    directory_changed = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_directory: str = ""
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        
        header = QLabel("📂 相册目录")
        header_font = QFont()
        header_font.setBold(True)
        header_font.setPointSize(12)
        header.setFont(header_font)
        header.setStyleSheet("color: #ffffff;")
        layout.addWidget(header)
        
        dir_layout = QHBoxLayout()
        dir_layout.setSpacing(8)
        
        self._dir_label = QLabel("未选择目录")
        self._dir_label.setStyleSheet("""
            QLabel {
                background-color: #1e1e1e;
                color: #aaaaaa;
                padding: 8px 12px;
                border-radius: 4px;
                font-size: 12px;
            }
        """)
        self._dir_label.setWordWrap(True)
        self._dir_label.setToolTip("点击下方按钮选择相册目录")
        dir_layout.addWidget(self._dir_label, 1)
        
        self._browse_btn = QPushButton("选择")
        self._browse_btn.setStyleSheet("""
            QPushButton {
                background-color: #4a90d9;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #5aa0e9;
            }
            QPushButton:pressed {
                background-color: #3a80c9;
            }
        """)
        self._browse_btn.setMinimumWidth(60)
        self._browse_btn.clicked.connect(self._browse_directory)
        dir_layout.addWidget(self._browse_btn)
        
        layout.addLayout(dir_layout)
    
    def _browse_directory(self):
        directory = QFileDialog.getExistingDirectory(
            self, "选择相册目录", self._current_directory or ""
        )
        
        if directory:
            self.set_directory(directory)
    
    def set_directory(self, directory: str):
        self._current_directory = directory
        
        if len(directory) > 40:
            display = directory[:20] + "..." + directory[-17:]
        else:
            display = directory
        
        self._dir_label.setText(display)
        self._dir_label.setToolTip(directory)
        self.directory_changed.emit(directory)
    
    def current_directory(self) -> str:
        return self._current_directory


class LeftPanel(QWidget):
    directory_changed = Signal(str)
    tag_filter_changed = Signal(list)
    favorites_toggled = Signal(bool)
    duplicates_requested = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
    
    def _init_ui(self):
        self.setFixedWidth(280)
        self.setStyleSheet("background-color: #252526;")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        self._dir_selector = DirectorySelector(self)
        self._dir_selector.directory_changed.connect(self._on_directory_changed)
        layout.addWidget(self._dir_selector)
        
        line = QFrame(self)
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("background-color: #3d3d3d;")
        layout.addWidget(line)
        
        filter_label = QLabel("🔍 筛选")
        filter_label_font = QFont()
        filter_label_font.setBold(True)
        filter_label_font.setPointSize(12)
        filter_label.setFont(filter_label_font)
        filter_label.setStyleSheet("color: #ffffff; padding: 10px 10px 5px 10px;")
        layout.addWidget(filter_label)
        
        self._tag_list = TagListWidget(self)
        self._tag_list.tag_selection_changed.connect(self._on_tag_selection_changed)
        self._tag_list.favorites_toggled.connect(self._on_favorites_toggled)
        self._tag_list.duplicates_requested.connect(self._on_duplicates_requested)
        layout.addWidget(self._tag_list)
    
    def _on_directory_changed(self, directory: str):
        self.directory_changed.emit(directory)
    
    def _on_tag_selection_changed(self, tags: List[str]):
        self.tag_filter_changed.emit(tags)
    
    def _on_favorites_toggled(self, show_favorites: bool):
        self.favorites_toggled.emit(show_favorites)
    
    def _on_duplicates_requested(self):
        self.duplicates_requested.emit()
    
    def set_directory(self, directory: str):
        self._dir_selector.set_directory(directory)
    
    def current_directory(self) -> str:
        return self._dir_selector.current_directory()
    
    def set_tags(self, tags: List[TagInfo]):
        self._tag_list.set_tags(tags)
    
    def clear_filters(self):
        self._tag_list.clear_selection()
