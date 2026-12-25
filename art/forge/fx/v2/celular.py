"""Uma página de prévia num arquivo só, para abrir no celular: imagens, vídeos e sons embutidos.

    python -m forge.fx.v2.celular art/forge/out/fx/<pasta>/index.html <saida>.html"""
import base64
import re
import sys
from pathlib import Path

MIME = {".mp4": "video/mp4", ".m4a": "audio/mp4", ".png": "image/png"}
BLOBS = ("<script>document.querySelectorAll('[data-b]').forEach(e=>{const s=atob(e.dataset.b),a=new Uint8Array(s.length);"
         "for(let i=0;i<s.length;i++)a[i]=s.charCodeAt(i);e.src=URL.createObjectURL(new Blob([a],{type:e.dataset.m}));"
         "e.removeAttribute('data-b')})</script>")


def pack(page: Path, out: Path):
    def put(m):
        f = page.parent / m.group(1)
        mime, b = MIME[f.suffix], base64.b64encode(f.read_bytes()).decode()
        return f'src="data:{mime};base64,{b}"' if f.suffix == ".png" else f'data-m="{mime}" data-b="{b}"'
    html = re.sub(r'src="([^":]+)"', put, page.read_text(encoding="utf-8"))
    out.write_text(html.replace("</html>", BLOBS + "</html>"), encoding="utf-8")
    return out.stat().st_size


if __name__ == "__main__":
    print(pack(Path(sys.argv[1]), Path(sys.argv[2])))
