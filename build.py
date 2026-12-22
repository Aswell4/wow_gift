"""
Скрипт автоматической сборки build.py
Берёт исходные HTML-файлы из подпапки orig/, кодирует локальные картинки в Base64
и сохраняет готовые автономные файлы в корень проекта.

Запуск:
    python build.py
"""

import base64
import hashlib
import mimetypes
import re
from pathlib import Path

# Папка с исходными HTML-файлами и (при необходимости) картинками
ORIG_DIR = Path("orig")

# Список страниц для сборки (без расширения .html)
INPUT_HTML_LIST = ["cucumber", "luchok", "secret_code"]

# Поддерживаемые расширения ресурсов (автоматический поиск без хардкода)
SUPPORTED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".webp",
    ".svg",
    ".mp3",
    ".ogg",
}


def get_mime_type(file_path: Path) -> str:
    """Определение MIME-типа по расширению файла."""
    ext = file_path.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg"
    if ext == ".png":
        return "image/png"
    if ext == ".gif":
        return "image/gif"
    if ext == ".webp":
        return "image/webp"
    if ext == ".svg":
        return "image/svg+xml"
    if ext == ".mp3":
        return "audio/mpeg"
    if ext == ".ogg":
        return "audio/ogg"
    mime, _ = mimetypes.guess_type(str(file_path))
    return mime or "application/octet-stream"


def preload_assets(base_dir: Path, orig_dir: Path) -> dict[str, str]:
    """Автоматически находит все ресурсы с поддерживаемыми расширениями и кодирует их в Base64."""
    encoded_assets: dict[str, str] = {}

    # Сначала сканируем orig/, затем корень проекта (приоритет у файлов в orig/)
    for search_dir in (orig_dir, base_dir):
        if not search_dir.exists():
            continue
        for asset_path in sorted(search_dir.iterdir()):
            if not asset_path.is_file():
                continue
            if asset_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue
            if asset_path.name in encoded_assets:
                continue

            raw_bytes = asset_path.read_bytes()
            encoded = base64.b64encode(raw_bytes).decode("ascii")
            mime = get_mime_type(asset_path)
            encoded_assets[asset_path.name] = f"data:{mime};base64,{encoded}"

    return encoded_assets


def build() -> None:
    base_dir = Path(__file__).resolve().parent
    orig_dir = base_dir / ORIG_DIR

    if not orig_dir.exists():
        print(f"❌ Не найдена папка с исходниками: {ORIG_DIR}")
        raise SystemExit(1)

    try:
        encoded_assets = preload_assets(base_dir, orig_dir)

        for name in INPUT_HTML_LIST:
            base_name = name[:-5] if name.endswith(".html") else name
            input_filename = f"{base_name}.html"
            hashed_name = hashlib.md5(base_name.encode("utf-8")).hexdigest()
            output_filename = f"{hashed_name}.html"

            input_path = orig_dir / input_filename
            output_path = base_dir / output_filename

            print(f"\n--- Сборка: {input_filename} -> {output_filename} ---")
            if not input_path.exists():
                print(f"❌ Не найден исходный файл: {ORIG_DIR / input_filename}")
                continue

            html = input_path.read_text(encoding="utf-8")
            replaced_count = 0

            for asset, data_uri in encoded_assets.items():
                # Заменяем все точные вхождения имени файла в кавычках ('...' или "...")
                pattern = re.compile(rf"""(['"]){re.escape(asset)}\1""")
                html, count = pattern.subn(rf"\1{data_uri}\1", html)

                if count > 0:
                    print(f"✅ Зашито в Base64: {asset} (вхождений: {count})")
                    replaced_count += 1

            output_path.write_text(html, encoding="utf-8")
            print(f"📦 Готово: {output_filename} (зашито файлов: {replaced_count})")

        print("\n🎉 Все доступные сборки завершены!")
    except Exception as exc:
        print(f"❌ Ошибка сборки: {exc}")
        raise SystemExit(1)


if __name__ == "__main__":
    build()