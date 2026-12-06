"""글꼴·이미지 불러오기 도우미.

실행 파일(PyInstaller)로 만들어도 assets 폴더를 찾을 수 있도록 resource_path()를 거쳐서 연다.
"""
import os
import sys

import pygame

_font_cache: dict[int, pygame.font.Font] = {}
_image_cache: dict[tuple, pygame.Surface | None] = {}

# assets/fonts 안에 글꼴 파일이 없을 때 시도할 시스템 글꼴 (Windows: 맑은 고딕)
_FALLBACK_FONTS = ["malgungothic", "applegothic", "nanumgothic", "notosanscjkkr", "notosanskr"]


def resource_path(*parts: str) -> str:
    """assets 등 리소스의 실제 경로. PyInstaller로 묶었을 때는 임시 폴더(_MEIPASS) 기준."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


def get_font(size: int) -> pygame.font.Font:
    """한글이 나오는 글꼴. assets/fonts/ 의 첫 .ttf/.otf 파일 → 없으면 시스템 글꼴."""
    if size in _font_cache:
        return _font_cache[size]
    font = None
    font_dir = resource_path("assets", "fonts")
    if os.path.isdir(font_dir):
        for name in sorted(os.listdir(font_dir)):
            if name.lower().endswith((".ttf", ".otf")):
                font = pygame.font.Font(os.path.join(font_dir, name), size)
                break
    if font is None:
        font = pygame.font.SysFont(_FALLBACK_FONTS, size)
    _font_cache[size] = font
    return font


def load_image(name: str, size: tuple[int, int] | None = None) -> pygame.Surface | None:
    """assets/images/<name> 을 불러온다. 파일이 없으면 None → 호출한 쪽에서 도형으로 대신 그리기."""
    key = (name, size)
    if key in _image_cache:
        return _image_cache[key]
    path = resource_path("assets", "images", name)
    image = None
    if os.path.exists(path):
        image = pygame.image.load(path).convert_alpha()
        if size:
            image = pygame.transform.smoothscale(image, size)
    _image_cache[key] = image
    return image
