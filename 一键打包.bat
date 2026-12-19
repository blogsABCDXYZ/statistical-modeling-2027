@echo off
rem = """
setlocal
python -X utf8 -x "%~f0"
set "rc=%errorlevel%"
if /i not "%~1"=="--no-pause" pause
exit /b %rc%
"""

# 双击运行。使用项目已有的 Python 3，仅依赖标准库。
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / f"{ROOT.name}_分享版.zip"
REVIEW = ROOT / "数据审计" / "交稿复核"

# 只过滤指定位置的影像和下载片段，保留目录、说明、统计结果和其他压缩包。
RAW_IMAGES = {
    REVIEW / "EOG校准" / "月图": ("????.zip", "*.tif", "*.tiff"),
    REVIEW / "NASA试查" / "原始影像": ("*.h5", "*.h5.part*", "*.h5.whole"),
    REVIEW / "Zenodo试查" / "原始影像": ("*.tif", "*.tiff", "*.partial"),
    REVIEW / "Zenodo试查" / "原片段": ("*.bin",),
}


def raise_error(error):
    raise error


def pack():
    print(f"正在打包 {ROOT.name}，请稍候……", flush=True)
    included = skipped = 0
    temp = NamedTemporaryFile(dir=ROOT, prefix=OUTPUT.name + ".", suffix=".tmp", delete=False)
    try:
        with temp, ZipFile(temp, "w", ZIP_DEFLATED) as archive:
            for folder, dirs, files in os.walk(ROOT, onerror=raise_error):
                folder = Path(folder)
                dirs[:] = [d for d in dirs if d != ".git"]
                relative = folder.relative_to(ROOT)
                for name in dirs:
                    archive.write(folder / name, relative / name)
                for name in files:
                    path = folder / name
                    if path == OUTPUT or (folder == ROOT and path.match(OUTPUT.name + ".*.tmp")):
                        continue
                    if any(path.match(pattern) for pattern in RAW_IMAGES.get(folder, ())):
                        skipped += 1
                        continue
                    archive.write(path, relative / name)
                    included += 1

        print(f"已打包 {included} 个文件，跳过 {skipped} 个原始影像及片段。正在校验……", flush=True)
        with ZipFile(temp.name) as archive:
            bad = archive.testzip()
            if bad is not None:
                raise ValueError(f"校验失败，文件为 {bad}")
        os.replace(temp.name, OUTPUT)
    finally:
        Path(temp.name).unlink(missing_ok=True)

    print(f"校验通过，压缩包大小为 {OUTPUT.stat().st_size / 1024**2:.1f} MiB")
    print(OUTPUT)


if __name__ == "__main__":
    try:
        pack()
    except Exception as error:
        print(f"打包失败，{error}")
        raise SystemExit(1)
