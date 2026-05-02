import os
import json
from typing import List, Optional, Set
from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QMenuBar, QMenu, QToolBar, QStatusBar,
    QMessageBox, QFileDialog, QProgressDialog, QInputDialog
)
from PySide6.QtCore import Qt, QSize, QSettings, QPoint
from PySide6.QtGui import QAction, QIcon, QKeySequence

from modules.models import ImageDatabase, ImageInfo, TagInfo
from modules.image_scanner import ImageScannerWorker, DuplicateDetectorWorker
from modules.left_panel import LeftPanel
from modules.thumbnail_grid import ThumbnailGrid
from modules.right_panel import RightPanel
from modules.status_bar import StatusBar
from modules.operations import OperationManager


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._db = ImageDatabase()
        self._scanner: Optional[ImageScannerWorker] = None
        self._detector: Optional[DuplicateDetectorWorker] = None
        self._current_filter: List[str] = []
        self._show_favorites_only = False
        self._show_duplicates_only = False
        self._settings = QSettings("PhotoManager", "PhotoManager")
        
        self._init_ui()
        self._connect_signals()
        self._load_settings()
    
    def _init_ui(self):
        self.setWindowTitle("照片整理工具")
        self.setMinimumSize(1200, 800)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1e1e1e;
            }
            QMenuBar {
                background-color: #2d2d2d;
                color: #cccccc;
                border-bottom: 1px solid #3d3d3d;
                padding: 2px;
            }
            QMenuBar::item {
                padding: 5px 12px;
                background-color: transparent;
            }
            QMenuBar::item:selected {
                background-color: #4a90d9;
                color: white;
            }
            QMenu {
                background-color: #2d2d2d;
                color: #cccccc;
                border: 1px solid #3d3d3d;
            }
            QMenu::item {
                padding: 6px 25px;
            }
            QMenu::item:selected {
                background-color: #4a90d9;
                color: white;
            }
            QMenu::separator {
                background-color: #3d3d3d;
                height: 1px;
                margin: 4px 10px;
            }
        """)
        
        self._op_manager = OperationManager(self)
        
        self._create_menu_bar()
        self._create_tool_bar()
        self._create_central_widget()
        self._create_status_bar()
    
    def _create_menu_bar(self):
        menubar = self.menuBar()
        
        file_menu = menubar.addMenu("文件(&F)")
        
        open_action = QAction("打开文件夹...", self)
        open_action.setShortcut(QKeySequence("Ctrl+O"))
        open_action.triggered.connect(self._open_folder)
        file_menu.addAction(open_action)
        
        rescan_action = QAction("重新扫描", self)
        rescan_action.setShortcut(QKeySequence("F5"))
        rescan_action.triggered.connect(self._rescan_folder)
        file_menu.addAction(rescan_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出", self)
        exit_action.setShortcut(QKeySequence("Ctrl+Q"))
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        edit_menu = menubar.addMenu("编辑(&E)")
        
        select_all_action = QAction("全选", self)
        select_all_action.setShortcut(QKeySequence("Ctrl+A"))
        select_all_action.triggered.connect(self._select_all)
        edit_menu.addAction(select_all_action)
        
        select_none_action = QAction("取消全选", self)
        select_none_action.setShortcut(QKeySequence("Ctrl+D"))
        select_none_action.triggered.connect(self._select_none)
        edit_menu.addAction(select_none_action)
        
        invert_action = QAction("反选", self)
        invert_action.setShortcut(QKeySequence("Ctrl+I"))
        invert_action.triggered.connect(self._select_invert)
        edit_menu.addAction(invert_action)
        
        edit_menu.addSeparator()
        
        add_tag_action = QAction("添加标签...", self)
        add_tag_action.setShortcut(QKeySequence("Ctrl+T"))
        add_tag_action.triggered.connect(self._add_tag_to_selected)
        edit_menu.addAction(add_tag_action)
        
        edit_menu.addSeparator()
        
        delete_action = QAction("删除", self)
        delete_action.setShortcut(QKeySequence("Delete"))
        delete_action.triggered.connect(self._delete_selected)
        edit_menu.addAction(delete_action)
        
        tools_menu = menubar.addMenu("工具(&T)")
        
        detect_duplicates_action = QAction("检测重复图片", self)
        detect_duplicates_action.triggered.connect(self._detect_duplicates)
        tools_menu.addAction(detect_duplicates_action)
        
        view_menu = menubar.addMenu("视图(&V)")
        
        thumb_small_action = QAction("小缩略图", self)
        thumb_small_action.triggered.connect(lambda: self._set_thumbnail_size(100))
        view_menu.addAction(thumb_small_action)
        
        thumb_medium_action = QAction("中缩略图", self)
        thumb_medium_action.triggered.connect(lambda: self._set_thumbnail_size(160))
        view_menu.addAction(thumb_medium_action)
        
        thumb_large_action = QAction("大缩略图", self)
        thumb_large_action.triggered.connect(lambda: self._set_thumbnail_size(220))
        view_menu.addAction(thumb_large_action)
        
        help_menu = menubar.addMenu("帮助(&H)")
        
        about_action = QAction("关于", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _create_tool_bar(self):
        toolbar = self.addToolBar("主工具栏")
        toolbar.setMovable(False)
        toolbar.setStyleSheet("""
            QToolBar {
                background-color: #2d2d2d;
                border-bottom: 1px solid #3d3d3d;
                padding: 5px;
                spacing: 5px;
            }
            QToolButton {
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 4px;
                padding: 6px 12px;
                color: #cccccc;
                font-size: 12px;
            }
            QToolButton:hover {
                background-color: #3d3d3d;
                border: 1px solid #4d4d4d;
            }
        """)
        
        open_btn = toolbar.addAction("📂 打开")
        open_btn.triggered.connect(self._open_folder)
        
        rescan_btn = toolbar.addAction("🔄 刷新")
        rescan_btn.triggered.connect(self._rescan_folder)
        
        toolbar.addSeparator()
        
        move_btn = toolbar.addAction("📁 移动")
        move_btn.triggered.connect(self._move_selected)
        
        copy_btn = toolbar.addAction("📋 复制")
        copy_btn.triggered.connect(self._copy_selected)
        
        delete_btn = toolbar.addAction("🗑️ 删除")
        delete_btn.triggered.connect(self._delete_selected)
        
        toolbar.addSeparator()
        
        tag_btn = toolbar.addAction("🏷️ 标签")
        tag_btn.triggered.connect(self._add_tag_to_selected)
        
        toolbar.addSeparator()
        
        favorite_btn = toolbar.addAction("⭐ 收藏")
        favorite_btn.triggered.connect(self._toggle_favorite_selected)
    
    def _create_central_widget(self):
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        splitter = QSplitter(Qt.Horizontal, central_widget)
        splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #3d3d3d;
                width: 3px;
            }
        """)
        
        self._left_panel = LeftPanel(splitter)
        splitter.addWidget(self._left_panel)
        
        self._thumbnail_grid = ThumbnailGrid(splitter)
        splitter.addWidget(self._thumbnail_grid)
        
        self._right_panel = RightPanel(splitter)
        splitter.addWidget(self._right_panel)
        
        splitter.setSizes([280, 600, 320])
        
        main_layout.addWidget(splitter)
    
    def _create_status_bar(self):
        self._status_bar = StatusBar(self)
        self.setStatusBar(self._status_bar)
    
    def _connect_signals(self):
        self._left_panel.directory_changed.connect(self._on_directory_changed)
        self._left_panel.tag_filter_changed.connect(self._on_tag_filter_changed)
        self._left_panel.favorites_toggled.connect(self._on_favorites_toggled)
        self._left_panel.duplicates_requested.connect(self._on_show_duplicates)
        
        self._thumbnail_grid.selection_changed.connect(self._on_selection_changed)
        self._thumbnail_grid.image_double_clicked.connect(self._on_image_double_clicked)
        self._thumbnail_grid.context_menu_requested.connect(self._on_single_context_menu)
        self._thumbnail_grid.batch_context_menu_requested.connect(self._on_batch_context_menu)
        
        self._right_panel.favorite_toggled.connect(self._on_favorite_toggled)
        self._right_panel.tag_added.connect(self._on_tag_added)
        self._right_panel.tag_removed.connect(self._on_tag_removed)
        self._right_panel.notes_changed.connect(self._on_notes_changed)
        self._right_panel.open_folder_requested.connect(self._on_open_folder)
    
    def _open_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, "选择相册目录", self._left_panel.current_directory()
        )
        if folder:
            self._left_panel.set_directory(folder)
    
    def _on_directory_changed(self, directory: str):
        self._db.clear()
        self._thumbnail_grid.clear()
        self._right_panel.set_image(None)
        self._status_bar.clear()
        self._current_filter = []
        self._show_favorites_only = False
        self._show_duplicates_only = False
        self._left_panel.clear_filters()
        
        self._scan_directory(directory)
    
    def _scan_directory(self, directory: str):
        if self._scanner and self._scanner.isRunning():
            self._scanner.cancel()
            self._scanner.wait()
        
        self._scanner = ImageScannerWorker(directory, self)
        self._scanner.scan_started.connect(self._on_scan_started)
        self._scanner.scan_progress.connect(self._on_scan_progress)
        self._scanner.scan_finished.connect(self._on_scan_finished)
        self._scanner.scan_error.connect(self._on_scan_error)
        self._scanner.scan_empty.connect(self._on_scan_empty)
        self._scanner.start()
        
        self._status_bar.set_status("正在扫描图片...")
    
    def _on_scan_started(self):
        pass
    
    def _on_scan_progress(self, current: int, total: int):
        self._status_bar.set_status(f"正在扫描... {current}/{total}")
    
    def _on_scan_finished(self, images: List[ImageInfo]):
        for img in images:
            self._db.add_image(img)
        
        self._update_display()
        self._status_bar.set_status(f"扫描完成，共 {len(images)} 张图片")
        self._update_tags()
    
    def _on_scan_error(self, error: str):
        self._op_manager.show_error("扫描错误", error)
        self._status_bar.set_status("扫描失败")
    
    def _on_scan_empty(self):
        self._op_manager.show_warning(
            "空目录",
            "所选目录中没有找到支持的图片文件。\n\n支持的格式: JPG, PNG, WebP"
        )
        self._status_bar.set_status("目录中没有图片")
    
    def _rescan_folder(self):
        directory = self._left_panel.current_directory()
        if directory:
            self._on_directory_changed(directory)
    
    def _update_display(self):
        images = self._get_filtered_images()
        self._thumbnail_grid.set_images(images)
        self._update_status_stats()
    
    def _get_filtered_images(self) -> List[ImageInfo]:
        if self._show_duplicates_only:
            duplicates = set()
            for group in self._db.get_duplicates():
                duplicates.update(group)
            return [img for img in self._db.get_all_images() if img.filepath in duplicates]
        
        if self._show_favorites_only:
            images = self._db.get_favorites()
        elif self._current_filter:
            images = []
            for tag in self._current_filter:
                tag_images = self._db.get_images_by_tag(tag)
                for img in tag_images:
                    if img not in images:
                        images.append(img)
        else:
            images = self._db.get_all_images()
        
        return images
    
    def _update_tags(self):
        tags = self._db.get_all_tags()
        self._left_panel.set_tags(tags)
    
    def _update_status_stats(self):
        total = self._db.get_total_count()
        tags = self._db.get_tag_count()
        duplicates = self._db.get_duplicate_count()
        selected = len(self._thumbnail_grid.get_selected_files())
        self._status_bar.update_stats(total, tags, duplicates, selected)
    
    def _on_tag_filter_changed(self, tags: List[str]):
        self._current_filter = tags
        self._show_favorites_only = False
        self._show_duplicates_only = False
        self._update_display()
    
    def _on_favorites_toggled(self, show_favorites: bool):
        self._show_favorites_only = show_favorites
        self._show_duplicates_only = False
        self._current_filter = []
        self._update_display()
    
    def _on_show_duplicates(self):
        self._show_duplicates_only = True
        self._show_favorites_only = False
        self._current_filter = []
        self._update_display()
    
    def _on_selection_changed(self, selected: List[str]):
        self._update_status_stats()
        
        if len(selected) == 1:
            image = self._db.get_image(selected[0])
            self._right_panel.set_image(image)
        else:
            self._right_panel.set_image(None)
    
    def _on_image_double_clicked(self, filepath: str):
        import subprocess
        import platform
        
        if platform.system() == 'Windows':
            os.startfile(filepath)
        elif platform.system() == 'Darwin':
            subprocess.run(['open', filepath])
        else:
            subprocess.run(['xdg-open', filepath])
    
    def _on_single_context_menu(self, filepath: str, global_pos):
        menu = QMenu(self)
        
        open_action = menu.addAction("打开图片")
        open_action.triggered.connect(lambda: self._on_image_double_clicked(filepath))
        
        open_folder_action = menu.addAction("打开所在文件夹")
        open_folder_action.triggered.connect(lambda: self._on_open_folder(filepath))
        
        menu.addSeparator()
        
        favorite_status = self._db.get_image(filepath)
        is_favorite = favorite_status.favorite if favorite_status else False
        favorite_action = menu.addAction("取消收藏" if is_favorite else "添加收藏")
        favorite_action.triggered.connect(lambda: self._toggle_single_favorite(filepath))
        
        add_tag_action = menu.addAction("添加标签...")
        add_tag_action.triggered.connect(lambda: self._add_tag_to_single(filepath))
        
        menu.addSeparator()
        
        move_action = menu.addAction("移动到...")
        move_action.triggered.connect(lambda: self._move_files([filepath]))
        
        copy_action = menu.addAction("复制到...")
        copy_action.triggered.connect(lambda: self._copy_files([filepath]))
        
        delete_action = menu.addAction("删除")
        delete_action.triggered.connect(lambda: self._delete_files([filepath]))
        
        menu.exec(global_pos)
    
    def _on_batch_context_menu(self, filepaths: List[str], global_pos):
        menu = QMenu(self)
        
        count = len(filepaths)
        
        add_tag_action = menu.addAction(f"给 {count} 张图片添加标签...")
        add_tag_action.triggered.connect(self._add_tag_to_selected)
        
        toggle_fav_action = menu.addAction("切换收藏")
        toggle_fav_action.triggered.connect(self._toggle_favorite_selected)
        
        menu.addSeparator()
        
        move_action = menu.addAction(f"移动 {count} 张图片...")
        move_action.triggered.connect(self._move_selected)
        
        copy_action = menu.addAction(f"复制 {count} 张图片...")
        copy_action.triggered.connect(self._copy_selected)
        
        delete_action = menu.addAction(f"删除 {count} 张图片")
        delete_action.triggered.connect(self._delete_selected)
        
        menu.exec(global_pos)
    
    def _on_favorite_toggled(self, filepath: str, favorite: bool):
        self._db.set_favorite(filepath, favorite)
        self._thumbnail_grid.update_item_favorite(filepath, favorite)
    
    def _on_tag_added(self, filepath: str, tag: str):
        self._db.add_tag_to_image(filepath, tag)
        self._update_tags()
    
    def _on_tag_removed(self, filepath: str, tag: str):
        self._db.remove_tag_from_image(filepath, tag)
        self._update_tags()
    
    def _on_notes_changed(self, filepath: str, notes: str):
        self._db.set_notes(filepath, notes)
    
    def _on_open_folder(self, filepath: str):
        import subprocess
        import platform
        
        folder = os.path.dirname(filepath)
        
        if platform.system() == 'Windows':
            subprocess.run(['explorer', '/select,', filepath])
        elif platform.system() == 'Darwin':
            subprocess.run(['open', '-R', filepath])
        else:
            subprocess.run(['xdg-open', folder])
    
    def _select_all(self):
        self._thumbnail_grid.select_all()
    
    def _select_none(self):
        self._thumbnail_grid.select_none()
    
    def _select_invert(self):
        self._thumbnail_grid.select_invert()
    
    def _add_tag_to_selected(self):
        selected = self._thumbnail_grid.get_selected_files()
        if not selected:
            self._op_manager.show_warning("提示", "请先选择图片")
            return
        
        tag = self._op_manager.get_new_tag()
        if tag:
            for filepath in selected:
                self._db.add_tag_to_image(filepath, tag)
            self._update_tags()
            self._op_manager.show_info("完成", f"已为 {len(selected)} 张图片添加标签: {tag}")
    
    def _add_tag_to_single(self, filepath: str):
        tag = self._op_manager.get_new_tag()
        if tag:
            self._db.add_tag_to_image(filepath, tag)
            self._update_tags()
            
            image = self._db.get_image(filepath)
            self._right_panel.set_image(image)
            
            self._op_manager.show_info("完成", f"已添加标签: {tag}")
    
    def _toggle_single_favorite(self, filepath: str):
        image = self._db.get_image(filepath)
        if image:
            new_status = not image.favorite
            self._db.set_favorite(filepath, new_status)
            self._thumbnail_grid.update_item_favorite(filepath, new_status)
            self._right_panel.set_image(self._db.get_image(filepath))
    
    def _toggle_favorite_selected(self):
        selected = self._thumbnail_grid.get_selected_files()
        if not selected:
            self._op_manager.show_warning("提示", "请先选择图片")
            return
        
        count = 0
        for filepath in selected:
            image = self._db.get_image(filepath)
            if image:
                new_status = not image.favorite
                self._db.set_favorite(filepath, new_status)
                self._thumbnail_grid.update_item_favorite(filepath, new_status)
                count += 1
        
        self._op_manager.show_info("完成", f"已切换 {count} 张图片的收藏状态")
    
    def _delete_selected(self):
        selected = self._thumbnail_grid.get_selected_files()
        if not selected:
            self._op_manager.show_warning("提示", "请先选择图片")
            return
        
        self._delete_files(selected)
    
    def _delete_files(self, filepaths: List[str]):
        if not self._op_manager.confirm_delete(len(filepaths)):
            return
        
        success, failed = self._op_manager.delete_to_trash(filepaths)
        
        if success > 0:
            for fp in filepaths:
                self._db.remove_image(fp)
            self._thumbnail_grid.remove_items(filepaths)
            self._update_tags()
            self._update_status_stats()
        
        if failed:
            self._op_manager.show_operation_result("删除结果", success, failed)
        else:
            self._op_manager.show_info("完成", f"已将 {success} 张图片移动到回收站")
    
    def _move_selected(self):
        selected = self._thumbnail_grid.get_selected_files()
        if not selected:
            self._op_manager.show_warning("提示", "请先选择图片")
            return
        
        self._move_files(selected)
    
    def _move_files(self, filepaths: List[str]):
        dest_folder = self._op_manager.select_destination_folder(
            os.path.dirname(filepaths[0]) if filepaths else ""
        )
        
        if not dest_folder:
            return
        
        success, failed = self._op_manager.move_files(filepaths, dest_folder)
        
        if success > 0:
            moved_paths = [fp for fp in filepaths if fp not in [f[0] for f in failed]]
            for fp in moved_paths:
                self._db.remove_image(fp)
            self._thumbnail_grid.remove_items(moved_paths)
            self._update_tags()
            self._update_status_stats()
        
        self._op_manager.show_operation_result("移动结果", success, failed)
    
    def _copy_selected(self):
        selected = self._thumbnail_grid.get_selected_files()
        if not selected:
            self._op_manager.show_warning("提示", "请先选择图片")
            return
        
        self._copy_files(selected)
    
    def _copy_files(self, filepaths: List[str]):
        dest_folder = self._op_manager.select_destination_folder(
            os.path.dirname(filepaths[0]) if filepaths else ""
        )
        
        if not dest_folder:
            return
        
        success, failed = self._op_manager.copy_files(filepaths, dest_folder)
        self._op_manager.show_operation_result("复制结果", success, failed)
    
    def _detect_duplicates(self):
        images = self._db.get_all_images()
        if not images:
            self._op_manager.show_warning("提示", "没有图片可检测")
            return
        
        if self._detector and self._detector.isRunning():
            return
        
        self._detector = DuplicateDetectorWorker(images, 5, self)
        self._detector.detection_started.connect(lambda: self._status_bar.set_status("正在检测重复图片..."))
        self._detector.detection_finished.connect(self._on_duplicates_detected)
        self._detector.start()
    
    def _on_duplicates_detected(self, duplicates: List[List[str]]):
        self._db.set_duplicates(duplicates)
        
        total_duplicates = self._db.get_duplicate_count()
        
        if total_duplicates > 0:
            self._op_manager.show_info(
                "检测完成",
                f"检测到 {len(duplicates)} 组重复图片，共 {total_duplicates} 张\n\n点击左侧\"重复图片\"查看"
            )
            self._update_status_stats()
        else:
            self._op_manager.show_info("检测完成", "没有发现重复图片")
    
    def _set_thumbnail_size(self, size: int):
        self._thumbnail_grid.set_thumbnail_size(size)
    
    def _show_about(self):
        QMessageBox.about(
            self,
            "关于照片整理工具",
            """<h3>照片整理工具</h3>
            <p>版本: 1.0</p>
            <p>一个专业的本地照片整理和相册标注工具</p>
            <p><b>功能特点:</b></p>
            <ul>
                <li>📷 支持 JPG、PNG、WebP 格式</li>
                <li>🏷️ 标签管理和筛选</li>
                <li>⭐ 收藏功能</li>
                <li>🔄 重复图片检测</li>
                <li>📁 批量移动、复制、删除</li>
                <li>📝 图片备注</li>
            </ul>
            <p>使用 Python + PySide6 开发</p>"""
        )
    
    def _load_settings(self):
        geometry = self._settings.value("geometry")
        if geometry:
            self.restoreGeometry(geometry)
        
        state = self._settings.value("windowState")
        if state:
            self.restoreState(state)
        
        last_dir = self._settings.value("lastDirectory", "")
        if last_dir and os.path.isdir(last_dir):
            self._left_panel.set_directory(last_dir)
    
    def _save_settings(self):
        self._settings.setValue("geometry", self.saveGeometry())
        self._settings.setValue("windowState", self.saveState())
        self._settings.setValue("lastDirectory", self._left_panel.current_directory())
    
    def closeEvent(self, event):
        self._save_settings()
        
        if hasattr(self, '_thumbnail_grid') and self._thumbnail_grid:
            self._thumbnail_grid.cleanup()
        
        if self._scanner and self._scanner.isRunning():
            self._scanner.cancel()
            self._scanner.wait()
        
        if self._detector and self._detector.isRunning():
            self._detector.wait()
        
        event.accept()
