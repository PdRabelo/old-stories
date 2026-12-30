"""Cliente RCON mínimo (protocolo do servidor do Minecraft), para conduzir o servidor de laboratório."""
from __future__ import annotations

import socket
import struct

LOGIN, COMANDO, RESPOSTA = 3, 2, 0
NADA = 0                    # um tipo de pedido que o servidor não conhece: ele só responde que não conhece
PEDACO = 4096               # o tamanho em que o servidor corta uma resposta comprida


class Rcon:
    def __init__(self, host: str = "127.0.0.1", porta: int = 25598, senha: str = "lab", timeout: float = 30.0):
        self.sock = socket.create_connection((host, porta), timeout=timeout)
        self._id = 0
        rid, _, _ = self._troca(LOGIN, senha)
        if rid == -1:
            raise PermissionError("RCON: senha recusada")

    def _manda(self, tipo: int, texto: str) -> int:
        self._id += 1
        corpo = struct.pack("<ii", self._id, tipo) + texto.encode("utf-8") + b"\x00\x00"
        self.sock.sendall(struct.pack("<i", len(corpo)) + corpo)
        return self._id

    def _recebe(self) -> tuple[int, int, str]:
        tam = struct.unpack("<i", self._exato(4))[0]
        dados = self._exato(tam)
        rid, tipo = struct.unpack("<ii", dados[:8])
        return rid, tipo, dados[8:-2].decode("utf-8", errors="replace")

    def _exato(self, n: int) -> bytes:
        buf = b""
        while len(buf) < n:
            parte = self.sock.recv(n - len(buf))
            if not parte:
                raise ConnectionError("RCON: conexão fechada")
            buf += parte
        return buf

    def _troca(self, tipo: int, texto: str) -> tuple[int, int, str]:
        self._manda(tipo, texto)
        return self._recebe()

    def comando(self, texto: str) -> str:
        _, _, parte = self._troca(COMANDO, texto)
        if len(parte) < PEDACO:
            return parte
        fim = self._manda(NADA, "")              # resposta em pedaços: o servidor não diz qual é o último, mas responde a este depois dele
        resposta = parte
        while True:
            rid, _, parte = self._recebe()
            if rid == fim:
                return resposta
            resposta += parte

    def fechar(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass

    def __enter__(self) -> "Rcon":
        return self

    def __exit__(self, *exc) -> None:
        self.fechar()
