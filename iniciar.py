#!/usr/bin/env python3
"""
Inicializador do Estoque IA — instala tudo e abre o sistema com UM comando.

    python iniciar.py          (Windows: dê duplo clique em iniciar-windows.bat)

O que ele faz:
  1. Cria um ambiente virtual isolado em backend/.venv
  2. Instala as dependências do backend (somente na primeira vez)
  3. Cria o banco de dados com dados de demonstração (somente na primeira vez)
  4. Inicia a API (porta 8000) e a interface (porta 5173)
  5. Abre o navegador

Requisitos: apenas Python 3.10 a 3.13 (recomendado 3.12). Não precisa de Node.js,
pois a interface já vem compilada em frontend/dist.
"""
import http.server
import os
import socket
import socketserver
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from functools import partial
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
BACKEND = RAIZ / "backend"
DIST = RAIZ / "frontend" / "dist"
VENV = BACKEND / ".venv"
PORTA_API = 8000
PORTA_WEB = 5173
WINDOWS = os.name == "nt"


def titulo(msg):
    print(f"\n==> {msg}", flush=True)


def erro_fatal(msg):
    print(f"\n[ERRO] {msg}\n", flush=True)
    sys.exit(1)


def porta_livre(porta):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", porta)) != 0


def python_do_venv():
    return VENV / ("Scripts/python.exe" if WINDOWS else "bin/python")


def preparar_ambiente():
    if sys.version_info < (3, 10):
        erro_fatal(f"Python {sys.version_info.major}.{sys.version_info.minor} é antigo demais. Instale o Python 3.12.")
    if sys.version_info >= (3, 14):
        print("[AVISO] Python 3.14 ou mais novo pode não ter pacotes prontos. Se a instalação falhar, use o Python 3.12.")

    if not python_do_venv().exists():
        titulo("Criando ambiente virtual (backend/.venv)...")
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])

    marcador = VENV / ".dependencias_ok"
    if not marcador.exists():
        titulo("Instalando dependências (pode levar alguns minutos na primeira vez)...")
        py = str(python_do_venv())
        subprocess.check_call([py, "-m", "pip", "install", "--quiet", "--upgrade", "pip"])
        try:
            subprocess.check_call([py, "-m", "pip", "install", "-r", "requirements.txt"], cwd=BACKEND)
        except subprocess.CalledProcessError:
            erro_fatal(
                "Falha ao instalar as dependências. Verifique a internet e use o Python 3.12 "
                "(https://www.python.org/downloads/)."
            )
        marcador.write_text("ok")

    if not (BACKEND / "estoque_ia.db").exists():
        titulo("Criando banco de dados com dados de demonstração e treinando os modelos de IA...")
        subprocess.check_call([str(python_do_venv()), "-m", "app.seed"], cwd=BACKEND)


class ServidorFrontend(http.server.SimpleHTTPRequestHandler):
    """Serve a interface compilada; rotas do React (/produtos, /vendas...) caem no index.html."""

    def do_GET(self):
        caminho = self.translate_path(self.path)
        if not os.path.exists(caminho) or os.path.isdir(caminho) and not os.path.exists(os.path.join(caminho, "index.html")):
            self.path = "/index.html"
        return super().do_GET()

    def log_message(self, *args):
        pass  # silencia o log de cada arquivo


def iniciar_frontend():
    if not (DIST / "index.html").exists():
        erro_fatal("Pasta frontend/dist não encontrada. Rode 'npm install && npm run build' dentro de frontend/.")
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    servidor = socketserver.ThreadingTCPServer(("127.0.0.1", PORTA_WEB), partial(ServidorFrontend, directory=str(DIST)))
    threading.Thread(target=servidor.serve_forever, daemon=True).start()


def esperar_api():
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORTA_API}/", timeout=2)
            return True
        except Exception:
            time.sleep(1)
    return False


def main():
    os.chdir(RAIZ)
    print("Estoque IA — iniciando...")
    for porta, nome in ((PORTA_API, "a API"), (PORTA_WEB, "a interface")):
        if not porta_livre(porta):
            erro_fatal(f"A porta {porta} já está em uso (necessária para {nome}). Feche outro programa ou o terminal anterior do sistema.")

    preparar_ambiente()

    titulo("Iniciando a API...")
    api = subprocess.Popen(
        [str(python_do_venv()), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(PORTA_API)],
        cwd=BACKEND,
    )
    try:
        if not esperar_api():
            erro_fatal("A API não respondeu. Veja as mensagens acima.")
        titulo("Iniciando a interface...")
        iniciar_frontend()
        url = f"http://localhost:{PORTA_WEB}"
        print(f"\n  Sistema pronto: {url}")
        print(f"  Documentação da API: http://localhost:{PORTA_API}/docs")
        print("  Login: admin@estoqueia.com.br / admin123")
        print("\n  Para encerrar, feche esta janela ou pressione Ctrl+C.\n", flush=True)
        webbrowser.open(url)
        api.wait()
    except KeyboardInterrupt:
        pass
    finally:
        if api.poll() is None:
            api.terminate()
            try:
                api.wait(timeout=5)
            except subprocess.TimeoutExpired:
                api.kill()
        print("Sistema encerrado.")


if __name__ == "__main__":
    main()
