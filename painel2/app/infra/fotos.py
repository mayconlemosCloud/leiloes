"""Fotos de um lote que o usuário colou/arrastou na ficha (o site do leiloeiro só mostra as fotos para quem está logado).
Ficam em painel2/fotos/<leilão>/<lote>/ e a IA da análise profunda abre cada uma."""
import os, re, time

TIPOS = {b'\xff\xd8\xff': '.jpg', b'\x89PNG': '.png', b'RIFF': '.webp'}
MAXIMO = 8 * 1024 * 1024          # 8 MB por foto
NOME = re.compile(r'^\d{10,}_\d+s?\.(jpg|png|webp)$')       # '...s.jpg' = foto que veio do site pela ponte


class Fotos:
    def __init__(self, pasta):
        self.pasta = pasta

    def _dir(self, lid, n):
        return os.path.join(self.pasta, str(int(lid)), str(int(n)))

    def salvar(self, lid, n, dados, do_site=False):
        if not dados: raise ValueError('nenhuma imagem recebida')
        if len(dados) > MAXIMO: raise ValueError('foto grande demais (máximo 8 MB)')
        ext = next((e for m, e in TIPOS.items() if dados.startswith(m)), None)
        if not ext or (ext == '.webp' and dados[8:12] != b'WEBP'): raise ValueError('só aceito foto JPG, PNG ou WEBP')
        d = self._dir(lid, n); os.makedirs(d, exist_ok=True)
        nome = f'{int(time.time() * 1000)}_{len(os.listdir(d)) + 1}{"s" if do_site else ""}{ext}'
        with open(os.path.join(d, nome), 'wb') as f: f.write(dados)
        return nome

    def listar(self, lid, n):
        d = self._dir(lid, n)
        return sorted(x for x in os.listdir(d) if NOME.match(x)) if os.path.isdir(d) else []

    def caminho(self, lid, n, nome):
        if not NOME.match(nome or ''): return None
        p = os.path.join(self._dir(lid, n), nome)
        return p if os.path.isfile(p) else None

    def caminhos(self, lid, n):
        return [os.path.join(self._dir(lid, n), x) for x in self.listar(lid, n)]

    def apagar(self, lid, n, nome):
        p = self.caminho(lid, n, nome)
        if p: os.remove(p)
        return bool(p)

    def apagar_do_site(self, lid, n):
        """tira as fotos que vieram do site (a ponte vai mandar as atuais). As que você colou ficam."""
        fs = [x for x in self.listar(lid, n) if re.search(r's\.(jpg|png|webp)$', x)]
        for x in fs: self.apagar(lid, n, x)
        return len(fs)
