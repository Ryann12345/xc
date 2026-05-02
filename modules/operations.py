import os
import shutil
from typing import List, Optional
from pathlib import Path

from PySide6.QtWidgets import (
    QMessageBox, QFileDialog, QInputDialog, QProgressDialog
)
from PySide6.QtCore import Qt

from send2trash import send2trash


class OperationManager:
    def __init__(self, parent=None):
        self._parent = parent
    
    def confirm_delete(self, count: int) -> bool:
        if count == 0:
            return False
        
        msg = QMessageBox(self._parent)
        msg.setIcon(QMessageBox.Warning)
        msg.setWindowTitle("确认删除")
        msg.setText(f"确定要删除选中的 {count} 张图片吗？")
        msg.setInformativeText("图片将被移动到回收站，您可以在需要时恢复。")
        msg.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        msg.setDefaultButton(QMessageBox.No)
        
        return msg.exec() == QMessageBox.Yes
    
    def delete_to_trash(self, filepaths: List[str]) -> tuple:
        success_count = 0
        failed_files = []
        
        for filepath in filepaths:
            try:
                if os.path.exists(filepath):
                    send2trash(filepath)
                    success_count += 1
            except Exception as e:
                failed_files.append((filepath, str(e)))
        
        return success_count, failed_files
    
    def select_destination_folder(self, default_dir: str = "") -> Optional[str]:
        folder = QFileDialog.getExistingDirectory(
            self._parent,
            "选择目标文件夹",
            default_dir or ""
        )
        return folder if folder else None
    
    def move_files(self, source_files: List[str], dest_folder: str) -> tuple:
        success_count = 0
        failed_files = []
        
        dest_path = Path(dest_folder)
        if not dest_path.exists():
            try:
                dest_path.mkdir(parents=True)
            except Exception as e:
                return 0, [(dest_folder, f"无法创建目标文件夹: {str(e)}")]
        
        for filepath in source_files:
            try:
                source_path = Path(filepath)
                if not source_path.exists():
                    continue
                
                dest_file = dest_path / source_path.name
                
                if dest_file.exists():
                    base = dest_file.stem
                    ext = dest_file.suffix
                    counter = 1
                    while dest_file.exists():
                        dest_file = dest_path / f"{base}_{counter}{ext}"
                        counter += 1
                
                shutil.move(str(source_path), str(dest_file))
                success_count += 1
            except Exception as e:
                failed_files.append((filepath, str(e)))
        
        return success_count, failed_files
    
    def copy_files(self, source_files: List[str], dest_folder: str) -> tuple:
        success_count = 0
        failed_files = []
        
        dest_path = Path(dest_folder)
        if not dest_path.exists():
            try:
                dest_path.mkdir(parents=True)
            except Exception as e:
                return 0, [(dest_folder, f"无法创建目标文件夹: {str(e)}")]
        
        for filepath in source_files:
            try:
                source_path = Path(filepath)
                if not source_path.exists():
                    continue
                
                dest_file = dest_path / source_path.name
                
                if dest_file.exists():
                    base = dest_file.stem
                    ext = dest_file.suffix
                    counter = 1
                    while dest_file.exists():
                        dest_file = dest_path / f"{base}_{counter}{ext}"
                        counter += 1
                
                shutil.copy2(str(source_path), str(dest_file))
                success_count += 1
            except Exception as e:
                failed_files.append((filepath, str(e)))
        
        return success_count, failed_files
    
    def get_new_tag(self) -> Optional[str]:
        tag, ok = QInputDialog.getText(
            self._parent,
            "添加标签",
            "输入标签名称:",
            flags=Qt.WindowFlags(Qt.WindowCloseButtonHint)
        )
        
        if ok and tag.strip():
            return tag.strip()
        return None
    
    def show_operation_result(self, title: str, success_count: int, failed_files: List):
        if not failed_files:
            QMessageBox.information(
                self._parent,
                title,
                f"操作成功！\n已处理 {success_count} 个文件。"
            )
        else:
            error_msg = f"操作完成，但有 {len(failed_files)} 个文件处理失败：\n\n"
            for filepath, error in failed_files[:5]:
                error_msg += f"- {Path(filepath).name}: {error}\n"
            if len(failed_files) > 5:
                error_msg += f"... 还有 {len(failed_files) - 5} 个错误\n"
            
            QMessageBox.warning(
                self._parent,
                title,
                error_msg
            )
    
    def show_info(self, title: str, message: str):
        QMessageBox.information(self._parent, title, message)
    
    def show_warning(self, title: str, message: str):
        QMessageBox.warning(self._parent, title, message)
    
    def show_error(self, title: str, message: str):
        QMessageBox.critical(self._parent, title, message)
    
    def confirm(self, title: str, message: str) -> bool:
        result = QMessageBox.question(
            self._parent,
            title,
            message,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        return result == QMessageBox.Yes
