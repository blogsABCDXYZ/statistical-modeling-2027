"""上轮北京审计与当时发布的输入绑定，避免读取后续各省修订结果。"""
import tempfile,hashlib,zipfile
from pathlib import Path
def frozen():
    z=Path(__file__).resolve().parents[1]/'地方资本/北京修订后正式版.zip'
    assert hashlib.sha256(z.read_bytes()).hexdigest()=='4902e4529bd930fbb0ff5e81b2fbd71f6dd801c6d2fd11c04500607933c40fcb'
    global _temp
    _temp=tempfile.TemporaryDirectory()
    with zipfile.ZipFile(z) as a:a.extractall(_temp.name)
    return Path(_temp.name)
