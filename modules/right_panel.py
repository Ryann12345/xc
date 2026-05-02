import os
from typing import Optional, Set, List
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QFrame, QScrollArea, QSizePolicy, QLineEdit,
    QMessageBox, QFileDialog
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont, QPixmap, QImage
from PIL import Image

from modules.models import ImageInfo


class TagEditor(QWidget):
    tag_added = Signal(str)
    tag_removed = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._tags: Set[str] = set()
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        add_layout = QHBoxLayout()
        add_layout.setSpacing(8)
        
        self._tag_input = QLineEdit(self)
        self._tag_input.setPlaceholderText("输入新标签...")
        self._tag_input.setStyleSheet("""
            QLineEdit {
                background-color: #1e1e1e;
                color: #cccccc;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 8px 12px;
                font-size: 12px;
            }
            QLineEdit:focus {
                border: 1px solid #4a90d9;
            }
        """)
        self._tag_input.returnPressed.connect(self._add_tag)
        add_layout.addWidget(self._tag_input)
        
        self._add_btn = QPushButton("添加", self)
        self._add_btn.setStyleSheet("""
            QPushButton {
                background-color: #4a90d9;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 16px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #5aa0e9;
            }
            QPushButton:pressed {
                background-color: #3a80c9;
            }
        """)
        self._add_btn.clicked.connect(self._add_tag)
        add_layout.addWidget(self._add_btn)
        
        layout.addLayout(add_layout)
        
        self._tags_container = QWidget(self)
        self._tags_container.setStyleSheet("background-color: transparent;")
        self._tags_layout = QVBoxLayout(self._tags_container)
        self._tags_layout.setContentsMargins(0, 0, 0, 0)
        self._tags_layout.setSpacing(4)
        self._tags_layout.setAlignment(Qt.AlignTop)
        
        layout.addWidget(self._tags_container, 1)
    
    def _add_tag(self):
        tag = self._tag_input.text().strip()
        if not tag:
            return
        
        if tag in self._tags:
            self._tag_input.clear()
            return
        
        self._tags.add(tag)
        self._tag_input.clear()
        self._refresh_tags()
        self.tag_added.emit(tag)
    
    def _remove_tag(self, tag: str):
        if tag in self._tags:
            self._tags.discard(tag)
            self._refresh_tags()
            self.tag_removed.emit(tag)
    
    def set_tags(self, tags: Set[str]):
        self._tags = set(tags)
        self._refresh_tags()
    
    def _refresh_tags(self):
        for i in reversed(range(self._tags_layout.count())):
            item = self._tags_layout.itemAt(i)
            if item is None:
                continue
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        
        if not self._tags:
            empty_label = QLabel("暂无标签", self._tags_container)
            empty_label.setStyleSheet("color: #888888; font-size: 12px; padding: 10px;")
            self._tags_layout.addWidget(empty_label)
            return
        
        for tag in sorted(self._tags):
            tag_widget = QWidget(self._tags_container)
            tag_layout = QHBoxLayout(tag_widget)
            tag_layout.setContentsMargins(4, 4, 4, 4)
            tag_layout.setSpacing(8)
            
            tag_label = QLabel(f"🏷️  {tag}", tag_widget)
            tag_label.setStyleSheet("""
                QLabel {
                    background-color: #3d3d3d;
                    color: #cccccc;
                    border-radius: 4px;
                    padding: 6px 10px;
                    font-size: 12px;
                }
            """)
            tag_layout.addWidget(tag_label, 1)
            
            remove_btn = QPushButton("×", tag_widget)
            remove_btn.setFixedSize(24, 24)
            remove_btn.setStyleSheet("""
                QPushButton {
                    background-color: #c0392b;
                    color: white;
                    border: none;
                    border-radius: 12px;
                    font-size: 14px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #e74c3c;
                }
            """)
            remove_btn.clicked.connect(lambda checked, t=tag: self._remove_tag(t))
            tag_layout.addWidget(remove_btn)
            
            self._tags_layout.addWidget(tag_widget)


class RightPanel(QWidget):
    favorite_toggled = Signal(str, bool)
    tag_added = Signal(str, str)
    tag_removed = Signal(str, str)
    notes_changed = Signal(str, str)
    open_folder_requested = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_image: Optional[ImageInfo] = None
        self._init_ui()
    
    def _init_ui(self):
        self.setFixedWidth(320)
        self.setStyleSheet("background-color: #252526;")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #252526;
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
        """)
        
        container = QWidget()
        container.setStyleSheet("background-color: #252526;")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)
        
        header = QLabel("🖼️ 图片信息")
        header_font = QFont()
        header_font.setBold(True)
        header_font.setPointSize(12)
        header.setFont(header_font)
        header.setStyleSheet("color: #ffffff;")
        layout.addWidget(header)
        
        self._preview_label = QLabel(container)
        self._preview_label.setFixedSize(290, 200)
        self._preview_label.setAlignment(Qt.AlignCenter)
        self._preview_label.setStyleSheet("""
            QLabel {
                background-color: #1e1e1e;
                border-radius: 6px;
                border: 1px solid #3d3d3d;
            }
        """)
        layout.addWidget(self._preview_label)
        
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(8)
        
        self._favorite_btn = QPushButton("⭐ 收藏", container)
        self._favorite_btn.setCheckable(True)
        self._favorite_btn.setStyleSheet("""
            QPushButton {
                background-color: #2d2d2d;
                color: #cccccc;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 8px 16px;
                font-size: 12px;
            }
            QPushButton:checked {
                background-color: #f1c40f;
                color: #2d2d2d;
                border: 1px solid #f39c12;
            }
            QPushButton:hover:!checked {
                background-color: #3d3d3d;
            }
        """)
        self._favorite_btn.clicked.connect(self._toggle_favorite)
        actions_layout.addWidget(self._favorite_btn)
        
        self._open_folder_btn = QPushButton("📂 打开目录", container)
        self._open_folder_btn.setStyleSheet("""
            QPushButton {
                background-color: #2d2d2d;
                color: #cccccc;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 8px 16px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #3d3d3d;
            }
        """)
        self._open_folder_btn.clicked.connect(self._open_folder)
        actions_layout.addWidget(self._open_folder_btn)
        
        layout.addLayout(actions_layout)
        
        info_group = QFrame(container)
        info_group.setStyleSheet("""
            QFrame {
                background-color: #2d2d2d;
                border-radius: 6px;
            }
        """)
        info_layout = QVBoxLayout(info_group)
        info_layout.setContentsMargins(12, 12, 12, 12)
        info_layout.setSpacing(8)
        
        info_header = QLabel("📋 基本信息", info_group)
        info_header.setStyleSheet("color: #ffffff; font-weight: bold; font-size: 11px;")
        info_layout.addWidget(info_header)
        
        self._info_labels = {}
        info_items = [
            ("文件名", "filename"),
            ("格式", "format"),
            ("分辨率", "resolution"),
            ("文件大小", "size"),
            ("修改时间", "modified"),
        ]
        
        for label_text, key in info_items:
            item_layout = QHBoxLayout()
            item_layout.setSpacing(8)
            
            label = QLabel(f"{label_text}:", info_group)
            label.setStyleSheet("color: #888888; font-size: 12px;")
            label.setMinimumWidth(70)
            item_layout.addWidget(label)
            
            value = QLabel("-", info_group)
            value.setStyleSheet("color: #cccccc; font-size: 12px;")
            value.setWordWrap(True)
            value.setTextInteractionFlags(Qt.TextSelectableByMouse)
            item_layout.addWidget(value, 1)
            
            info_layout.addLayout(item_layout)
            self._info_labels[key] = value
        
        layout.addWidget(info_group)
        
        tags_group = QFrame(container)
        tags_group.setStyleSheet("""
            QFrame {
                background-color: #2d2d2d;
                border-radius: 6px;
            }
        """)
        tags_layout = QVBoxLayout(tags_group)
        tags_layout.setContentsMargins(12, 12, 12, 12)
        tags_layout.setSpacing(8)
        
        tags_header = QLabel("🏷️ 标签", tags_group)
        tags_header.setStyleSheet("color: #ffffff; font-weight: bold; font-size: 11px;")
        tags_layout.addWidget(tags_header)
        
        self._tag_editor = TagEditor(tags_group)
        self._tag_editor.tag_added.connect(self._on_tag_added)
        self._tag_editor.tag_removed.connect(self._on_tag_removed)
        tags_layout.addWidget(self._tag_editor)
        
        layout.addWidget(tags_group)
        
        notes_group = QFrame(container)
        notes_group.setStyleSheet("""
            QFrame {
                background-color: #2d2d2d;
                border-radius: 6px;
            }
        """)
        notes_layout = QVBoxLayout(notes_group)
        notes_layout.setContentsMargins(12, 12, 12, 12)
        notes_layout.setSpacing(8)
        
        notes_header = QLabel("📝 备注", notes_group)
        notes_header.setStyleSheet("color: #ffffff; font-weight: bold; font-size: 11px;")
        notes_layout.addWidget(notes_header)
        
        self._notes_edit = QTextEdit(notes_group)
        self._notes_edit.setPlaceholderText("输入备注信息...")
        self._notes_edit.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #cccccc;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 8px;
                font-size: 12px;
            }
            QTextEdit:focus {
                border: 1px solid #4a90d9;
            }
        """)
        self._notes_edit.setMinimumHeight(80)
        self._notes_edit.textChanged.connect(self._on_notes_changed)
        notes_layout.addWidget(self._notes_edit)
        
        layout.addWidget(notes_group)
        
        layout.addStretch(1)
        
        scroll.setWidget(container)
        main_layout.addWidget(scroll)
        
        self._clear_display()
    
    def _clear_display(self):
        self._current_image = None
        self._preview_label.setText("选择图片以查看详情")
        self._preview_label.setStyleSheet("""
            QLabel {
                background-color: #1e1e1e;
                border-radius: 6px;
                border: 1px solid #3d3d3d;
                color: #888888;
                font-size: 13px;
            }
        """)
        
        for key in self._info_labels:
            self._info_labels[key].setText("-")
        
        self._tag_editor.set_tags(set())
        self._notes_edit.blockSignals(True)
        self._notes_edit.clear()
        self._notes_edit.blockSignals(False)
        
        self._favorite_btn.blockSignals(True)
        self._favorite_btn.setChecked(False)
        self._favorite_btn.blockSignals(False)
        
        self._favorite_btn.setEnabled(False)
        self._open_folder_btn.setEnabled(False)
        self._tag_editor.setEnabled(False)
        self._notes_edit.setEnabled(False)
    
    def set_image(self, image: Optional[ImageInfo]):
        if image is None:
            self._clear_display()
            return
        
        self._current_image = image
        
        self._load_preview(image.filepath)
        
        self._info_labels["filename"].setText(image.filename)
        self._info_labels["filename"].setToolTip(image.filepath)
        self._info_labels["format"].setText(image.format or "未知")
        self._info_labels["resolution"].setText(image.resolution)
        self._info_labels["size"].setText(image.file_size_str)
        self._info_labels["modified"].setText(image.modified_date_str)
        
        self._tag_editor.set_tags(image.tags)
        
        self._notes_edit.blockSignals(True)
        self._notes_edit.setText(image.notes or "")
        self._notes_edit.blockSignals(False)
        
        self._favorite_btn.blockSignals(True)
        self._favorite_btn.setChecked(image.favorite)
        self._favorite_btn.blockSignals(False)
        
        self._favorite_btn.setEnabled(True)
        self._open_folder_btn.setEnabled(True)
        self._tag_editor.setEnabled(True)
        self._notes_edit.setEnabled(True)
    
    def _load_preview(self, filepath: str):
        try:
            with Image.open(filepath) as img:
                img.thumbnail((290, 200), Image.Resampling.LANCZOS)
                
                if img.mode == 'RGBA':
                    img = img.convert('RGB')
                
                qimage = QImage(img.tobytes(), img.width, img.height, img.width * 3, QImage.Format_RGB888)
                pixmap = QPixmap.fromImage(qimage)
                
                self._preview_label.setPixmap(pixmap)
                self._preview_label.setStyleSheet("""
                    QLabel {
                        background-color: #1e1e1e;
                        border-radius: 6px;
                        border: 1px solid #3d3d3d;
                    }
                """)
        except Exception:
            self._preview_label.setText("无法加载预览")
            self._preview_label.setStyleSheet("""
                QLabel {
                    background-color: #1e1e1e;
                    border-radius: 6px;
                    border: 1px solid #c0392b;
                    color: #e74c3c;
                    font-size: 13px;
                }
            """)
    
    def _toggle_favorite(self, checked: bool):
        if self._current_image:
            self.favorite_toggled.emit(self._current_image.filepath, checked)
    
    def _on_tag_added(self, tag: str):
        if self._current_image:
            self.tag_added.emit(self._current_image.filepath, tag)
    
    def _on_tag_removed(self, tag: str):
        if self._current_image:
            self.tag_removed.emit(self._current_image.filepath, tag)
    
    def _on_notes_changed(self):
        if self._current_image:
            self.notes_changed.emit(self._current_image.filepath, self._notes_edit.toPlainText())
    
    def _open_folder(self):
        if self._current_image:
            self.open_folder_requested.emit(self._current_image.filepath)
