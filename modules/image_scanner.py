import os
import traceback
from pathlib import Path
from typing import List, Optional, Set, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock

from PySide6.QtCore import QThread, Signal, QObject, QMutex
from PySide6.QtGui import QImage, QPixmap

from PIL import Image, ImageFile
from PIL.ExifTags import TAGS
import imagehash

from modules.models import ImageInfo

ImageFile.LOAD_TRUNCATED_IMAGES = True

SUPPORTED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}


def is_supported_image(filepath: str) -> bool:
    ext = Path(filepath).suffix.lower()
    return ext in SUPPORTED_EXTENSIONS


def scan_images_in_folder(folder_path: str) -> List[str]:
    image_files = []
    folder = Path(folder_path)
    if not folder.exists() or not folder.is_dir():
        return image_files
    try:
        for root, dirs, files in os.walk(folder_path):
            for filename in files:
                if is_supported_image(filename):
                    image_files.append(os.path.join(root, filename))
    except (PermissionError, OSError):
        pass
    return image_files


def load_image_info(filepath: str) -> ImageInfo:
    path = Path(filepath)
    stat = path.stat()
    
    info = ImageInfo(
        filepath=filepath,
        filename=path.name,
        size=stat.st_size,
        modified_time=stat.st_mtime,
    )
    
    try:
        with Image.open(filepath) as img:
            info.width, info.height = img.size
            info.format = img.format or ""
            
            try:
                phash = imagehash.phash(img, hash_size=8)
                info.phash = str(phash)
            except Exception:
                info.phash = ""
            
    except Exception as e:
        info.is_corrupted = True
        info.phash = ""
    
    return info


class ImageScannerWorker(QThread):
    scan_started = Signal()
    scan_progress = Signal(int, int)
    scan_finished = Signal(list)
    scan_error = Signal(str)
    scan_empty = Signal()
    
    def __init__(self, folder_path: str, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.folder_path = folder_path
        self._is_cancelled = False
        self._mutex = QMutex()
    
    def run(self):
        self.scan_started.emit()
        
        folder = Path(self.folder_path)
        if not folder.exists():
            self.scan_error.emit(f"目录不存在: {self.folder_path}")
            return
        
        if not folder.is_dir():
            self.scan_error.emit(f"不是有效的目录: {self.folder_path}")
            return
        
        try:
            image_files = scan_images_in_folder(self.folder_path)
        except PermissionError:
            self.scan_error.emit(f"没有权限访问目录: {self.folder_path}")
            return
        except Exception as e:
            self.scan_error.emit(f"扫描目录时出错: {str(e)}")
            return
        
        if not image_files:
            self.scan_empty.emit()
            return
        
        total = len(image_files)
        results = []
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(load_image_info, filepath): filepath for filepath in image_files}
            
            for idx, future in enumerate(as_completed(futures)):
                if self._is_cancelled:
                    executor.shutdown(wait=False, cancel_futures=True)
                    return
                
                try:
                    image_info = future.result()
                    results.append(image_info)
                except Exception as e:
                    pass
                
                self.scan_progress.emit(idx + 1, total)
        
        self.scan_finished.emit(results)
    
    def cancel(self):
        self._mutex.lock()
        self._is_cancelled = True
        self._mutex.unlock()


class ThumbnailLoader(QThread):
    thumbnail_ready = Signal(str, QPixmap)
    load_finished = Signal()
    
    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)
        self._queue: List[str] = []
        self._is_running = True
        self._mutex = QMutex()
        self._target_size = (200, 200)
    
    def set_target_size(self, width: int, height: int):
        self._mutex.lock()
        self._target_size = (width, height)
        self._mutex.unlock()
    
    def add_to_queue(self, filepath: str):
        self._mutex.lock()
        if filepath not in self._queue:
            self._queue.append(filepath)
        self._mutex.unlock()
    
    def add_multiple(self, filepaths: List[str]):
        self._mutex.lock()
        for fp in filepaths:
            if fp not in self._queue:
                self._queue.append(fp)
        self._mutex.unlock()
    
    def clear_queue(self):
        self._mutex.lock()
        self._queue.clear()
        self._mutex.unlock()
    
    def stop(self):
        self._mutex.lock()
        self._is_running = False
        self._queue.clear()
        self._mutex.unlock()
    
    def run(self):
        while True:
            self._mutex.lock()
            if not self._is_running:
                self._mutex.unlock()
                break
            
            if not self._queue:
                self._mutex.unlock()
                self.msleep(100)
                continue
            
            filepath = self._queue.pop(0)
            target_size = self._target_size
            self._mutex.unlock()
            
            try:
                pixmap = self._load_thumbnail(filepath, target_size)
                if pixmap and not pixmap.isNull():
                    self.thumbnail_ready.emit(filepath, pixmap)
            except Exception:
                pass
        
        self.load_finished.emit()
    
    def _load_thumbnail(self, filepath: str, target_size: tuple) -> Optional[QPixmap]:
        try:
            with Image.open(filepath) as img:
                img.thumbnail(target_size, Image.Resampling.LANCZOS)
                
                if img.mode == 'RGBA':
                    img = img.convert('RGB')
                
                qimage = QImage(img.tobytes(), img.width, img.height, img.width * 3, QImage.Format_RGB888)
                pixmap = QPixmap.fromImage(qimage)
                return pixmap
        except Exception:
            return None


class DuplicateDetector:
    @staticmethod
    def detect_duplicates(images: List[ImageInfo], similarity_threshold: int = 5) -> List[List[str]]:
        hash_groups: dict = {}
        
        for img in images:
            if not img.phash:
                continue
            
            found = False
            for existing_hash, group in hash_groups.items():
                try:
                    dist = DuplicateDetector._hamming_distance(img.phash, existing_hash)
                    if dist <= similarity_threshold:
                        group.append(img.filepath)
                        found = True
                        break
                except Exception:
                    continue
            
            if not found:
                hash_groups[img.phash] = [img.filepath]
        
        duplicates = []
        for group in hash_groups.values():
            if len(group) > 1:
                duplicates.append(group)
        
        return duplicates
    
    @staticmethod
    def _hamming_distance(hash1: str, hash2: str) -> int:
        try:
            i1 = int(hash1, 16)
            i2 = int(hash2, 16)
            return bin(i1 ^ i2).count('1')
        except Exception:
            return float('inf')


class DuplicateDetectorWorker(QThread):
    detection_started = Signal()
    detection_progress = Signal(int, int)
    detection_finished = Signal(list)
    
    def __init__(self, images: List[ImageInfo], similarity_threshold: int = 5, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.images = images
        self.similarity_threshold = similarity_threshold
    
    def run(self):
        self.detection_started.emit()
        self.detection_progress.emit(0, 1)
        
        duplicates = DuplicateDetector.detect_duplicates(self.images, self.similarity_threshold)
        
        self.detection_progress.emit(1, 1)
        self.detection_finished.emit(duplicates)
