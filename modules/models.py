import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Set, Optional, Dict
from pathlib import Path


@dataclass
class ImageInfo:
    filepath: str
    filename: str
    size: int
    modified_time: float
    width: int = 0
    height: int = 0
    format: str = ""
    tags: Set[str] = field(default_factory=set)
    notes: str = ""
    favorite: bool = False
    is_corrupted: bool = False
    thumbnail: Optional[object] = None
    phash: str = ""
    
    @property
    def resolution(self) -> str:
        if self.width and self.height:
            return f"{self.width} x {self.height}"
        return "未知"
    
    @property
    def file_size_str(self) -> str:
        for unit in ['B', 'KB', 'MB', 'GB']:
            if self.size < 1024.0:
                return f"{self.size:.1f} {unit}"
            self.size /= 1024.0
        return f"{self.size:.1f} TB"
    
    @property
    def modified_date_str(self) -> str:
        dt = datetime.fromtimestamp(self.modified_time)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    
    def to_dict(self) -> dict:
        return {
            "filepath": self.filepath,
            "filename": self.filename,
            "size": self.size,
            "modified_time": self.modified_time,
            "width": self.width,
            "height": self.height,
            "format": self.format,
            "tags": list(self.tags),
            "notes": self.notes,
            "favorite": self.favorite,
            "is_corrupted": self.is_corrupted,
            "phash": self.phash,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "ImageInfo":
        info = cls(
            filepath=data["filepath"],
            filename=data["filename"],
            size=data["size"],
            modified_time=data["modified_time"],
            width=data.get("width", 0),
            height=data.get("height", 0),
            format=data.get("format", ""),
            notes=data.get("notes", ""),
            favorite=data.get("favorite", False),
            is_corrupted=data.get("is_corrupted", False),
            phash=data.get("phash", ""),
        )
        info.tags = set(data.get("tags", []))
        return info
    
    def __eq__(self, other):
        if isinstance(other, ImageInfo):
            return self.filepath == other.filepath
        return False
    
    def __hash__(self):
        return hash(self.filepath)


@dataclass
class TagInfo:
    name: str
    image_count: int = 0
    
    def __eq__(self, other):
        if isinstance(other, TagInfo):
            return self.name == other.name
        return False
    
    def __hash__(self):
        return hash(self.name)


class ImageDatabase:
    def __init__(self):
        self._images: Dict[str, ImageInfo] = {}
        self._tags: Dict[str, Set[str]] = {}
        self._favorites: Set[str] = set()
        self._duplicates: List[List[str]] = []
    
    def add_image(self, image: ImageInfo):
        self._images[image.filepath] = image
        for tag in image.tags:
            if tag not in self._tags:
                self._tags[tag] = set()
            self._tags[tag].add(image.filepath)
        if image.favorite:
            self._favorites.add(image.filepath)
    
    def remove_image(self, filepath: str):
        if filepath not in self._images:
            return
        image = self._images[filepath]
        for tag in image.tags:
            if tag in self._tags:
                self._tags[tag].discard(filepath)
                if not self._tags[tag]:
                    del self._tags[tag]
        self._favorites.discard(filepath)
        del self._images[filepath]
    
    def get_image(self, filepath: str) -> Optional[ImageInfo]:
        return self._images.get(filepath)
    
    def get_all_images(self) -> List[ImageInfo]:
        return list(self._images.values())
    
    def get_images_by_tag(self, tag: str) -> List[ImageInfo]:
        if tag not in self._tags:
            return []
        return [self._images[fp] for fp in self._tags[tag] if fp in self._images]
    
    def get_favorites(self) -> List[ImageInfo]:
        return [self._images[fp] for fp in self._favorites if fp in self._images]
    
    def get_all_tags(self) -> List[TagInfo]:
        tags = []
        for tag_name, image_paths in self._tags.items():
            valid_count = sum(1 for fp in image_paths if fp in self._images)
            if valid_count > 0:
                tags.append(TagInfo(name=tag_name, image_count=valid_count))
        return sorted(tags, key=lambda t: t.image_count, reverse=True)
    
    def add_tag_to_image(self, filepath: str, tag: str):
        if filepath not in self._images:
            return
        image = self._images[filepath]
        if tag not in image.tags:
            image.tags.add(tag)
            if tag not in self._tags:
                self._tags[tag] = set()
            self._tags[tag].add(filepath)
    
    def remove_tag_from_image(self, filepath: str, tag: str):
        if filepath not in self._images:
            return
        image = self._images[filepath]
        if tag in image.tags:
            image.tags.discard(tag)
            if tag in self._tags:
                self._tags[tag].discard(filepath)
                if not self._tags[tag]:
                    del self._tags[tag]
    
    def set_favorite(self, filepath: str, favorite: bool):
        if filepath not in self._images:
            return
        image = self._images[filepath]
        image.favorite = favorite
        if favorite:
            self._favorites.add(filepath)
        else:
            self._favorites.discard(filepath)
    
    def set_notes(self, filepath: str, notes: str):
        if filepath not in self._images:
            return
        self._images[filepath].notes = notes
    
    def set_duplicates(self, duplicates: List[List[str]]):
        self._duplicates = duplicates
    
    def get_duplicates(self) -> List[List[str]]:
        return self._duplicates
    
    def get_duplicate_count(self) -> int:
        count = 0
        for group in self._duplicates:
            count += len(group) - 1
        return count
    
    def get_total_count(self) -> int:
        return len(self._images)
    
    def get_tag_count(self) -> int:
        return len(self._tags)
    
    def clear(self):
        self._images.clear()
        self._tags.clear()
        self._favorites.clear()
        self._duplicates.clear()
    
    def to_dict(self) -> dict:
        return {
            "images": [img.to_dict() for img in self._images.values()],
            "duplicates": self._duplicates,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "ImageDatabase":
        db = cls()
        for img_data in data.get("images", []):
            db.add_image(ImageInfo.from_dict(img_data))
        db.set_duplicates(data.get("duplicates", []))
        return db
