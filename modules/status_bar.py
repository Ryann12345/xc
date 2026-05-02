from typing import Optional

from PySide6.QtWidgets import QStatusBar, QWidget, QHBoxLayout, QLabel, QFrame
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont


class StatusBar(QStatusBar):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
    
    def _init_ui(self):
        self.setFixedHeight(40)
        self.setStyleSheet("background-color: #007acc;")
        
        container = QWidget(self)
        container.setStyleSheet("background-color: #007acc;")
        
        layout = QHBoxLayout(container)
        layout.setContentsMargins(15, 5, 15, 5)
        layout.setSpacing(20)
        
        self._total_label = self._create_stat_label("📷 图片总数", "0")
        layout.addWidget(self._total_label)
        
        self._add_separator(layout)
        
        self._tag_label = self._create_stat_label("🏷️ 标签数", "0")
        layout.addWidget(self._tag_label)
        
        self._add_separator(layout)
        
        self._duplicate_label = self._create_stat_label("🔄 重复图片", "0")
        layout.addWidget(self._duplicate_label)
        
        self._add_separator(layout)
        
        self._selected_label = self._create_stat_label("✓ 已选择", "0")
        layout.addWidget(self._selected_label)
        
        layout.addStretch(1)
        
        self._status_label = QLabel("就绪", container)
        self._status_label.setStyleSheet("color: #ffffff; font-size: 12px;")
        layout.addWidget(self._status_label)
        
        self.addWidget(container, 1)
    
    def _create_stat_label(self, title: str, value: str) -> QLabel:
        label = QLabel(f"{title}: <b>{value}</b>", self)
        label.setStyleSheet("color: #ffffff; font-size: 12px;")
        return label
    
    def _add_separator(self, layout: QHBoxLayout):
        separator = QFrame(self)
        separator.setFrameShape(QFrame.VLine)
        separator.setStyleSheet("color: rgba(255, 255, 255, 0.5);")
        separator.setFixedWidth(1)
        layout.addWidget(separator)
    
    def update_stats(self, total: int, tags: int, duplicates: int, selected: int = 0):
        self._total_label.setText(f"📷 图片总数: <b>{total}</b>")
        self._tag_label.setText(f"🏷️ 标签数: <b>{tags}</b>")
        self._duplicate_label.setText(f"🔄 重复图片: <b>{duplicates}</b>")
        self._selected_label.setText(f"✓ 已选择: <b>{selected}</b>")
    
    def set_status(self, text: str):
        self._status_label.setText(text)
    
    def clear(self):
        self.update_stats(0, 0, 0, 0)
        self.set_status("就绪")
