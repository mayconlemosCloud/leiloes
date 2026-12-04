"""Caso de uso: PARECER PROFUNDO DA IA de um lote — SÓ quando a pessoa clica no botão da ficha (nunca sozinho; tem custo).
Junta tudo o que o painel já sabe do lote (ficha do site, análise e conta, parecer por regras, mercado) e pede à IA
(a mesma do "Pedir preço à IA") um parecer com pesquisa na internet. Guarda no banco para ver depois. Não mexe na análise nem no lance."""
import json, threading, time
from ..dominio.parecer import parecer as parecer_regras


class ParecerIA:
    def __init__(self, servico, lotes, leiloeiros, repo, mercado, ia=None, fotos=None):
        self.servico, self.lotes, self.leiloeiros, self.repo, self.mercado, self.ia = servico, lotes, leiloeiros, repo, mercado, ia
        self.fotos = fotos          # fotos que o usuário colou na ficha (infra.fotos.Fotos)
        self.pedidos = {}          # (leilão, lote) -> {'estado': 'na fila'|'pensando'|'pronto'|'erro', 'msg', 'quando'}
        self.fila = {}             # leilão -> andamento da análise profunda em lote (favoritos)

    def dados(self, lid, n):
        """texto com tudo o que o painel sabe deste lote (o que a IA recebe)."""
        l = self.lotes.lote(lid, n)
        a = self.servico.ler(lid, n) or {}
        site, cod = self.leiloeiros.de(lid)
        try: ficha = site.ficha_texto(cod, n, l.get('ref'))
        except Exception as e: ficha = f'(ficha indisponível agora: {str(e)[:100]})'
        r = dict(a, titulo=l['titulo'], ano_site=l['ano'], status=l['status'], mercado=self.mercado.do_leilao(lid).get(n, {}))
        regras = parecer_regras(r) if a else None
        conta = {k: a.get(k) for k in ('fipe', 'modelo_fipe', 'perfil_desconto', 'desconto_aplicado', 'taxa', 'lance_bom', 'lance_medio', 'lance_maximo',
                                       'km', 'defeitos', 'documento', 'gravidade', 'revenda', 'nota', 'chineses_texto', 'aviso', 'logistica') if a.get(k) is not None}
        merc = {t: {k: v for k, v in (x or {}).items() if k in ('mediana', 'n', 'exemplo')} for t, x in r['mercado'].items()}
        linhas = [f'Lote {n}: {l["titulo"]} · ano {l["ano"]} · situação no site: {l["status"]}',
                  f'Link: {site.link_lote(cod, n, l.get("ref"))}',
                  'Análise e conta do sistema (lance_bom = faixa ÓTIMA 70%, lance_medio = faixa BOA 85%, lance_maximo = 100%):',
                  json.dumps(conta, ensure_ascii=False),
                  *(['ATENÇÃO — VERSÃO FIPE INCERTA: o título não diz a versão; o sistema usou a mais barata (ver "aviso"). '
                     'Use as fotos/ficha para dizer qual versão é (motor, rodas, acabamento, câmbio) e qual FIPE vale de verdade.']
                    if 'versão incerta' in (a.get('aviso') or '') else []),
                  'Mercado (OLX, mediana dos anúncios; "leilao" = anúncios de carro de leilão): ' + (json.dumps(merc, ensure_ascii=False) if merc else 'não buscado'),
                  'Parecer por regras do sistema: ' + (json.dumps(regras, ensure_ascii=False) if regras else 'sem análise ainda'),
                  'Ficha do lote no site (texto bruto):', '<ficha>', str(ficha)[:6000], '</ficha>']
        return '\n'.join(linhas)

    def baixar_fotos(self, lid, n):
        """leiloeiro com fotos abertas (Freitas): guarda as do site no lote, uma vez. Falhou = segue com o que tem."""
        if not self.fotos or any(x.rsplit('.', 1)[0].endswith('s') for x in self.fotos.listar(lid, n)): return 0
        site, cod = self.leiloeiros.de(lid)
        if not hasattr(site, 'fotos_do_lote'): return 0
        try: baixadas = site.fotos_do_lote(cod, n)
        except Exception: return 0
        total = 0
        for dados in baixadas:
            try: self.fotos.salvar(lid, n, dados, do_site=True); total += 1
            except ValueError: pass          # não era imagem (ex.: página de bloqueio)
        return total

    def _rodar(self, lid, n, st):
        try:
            self.baixar_fotos(lid, n)
            fotos = self.fotos.caminhos(lid, n) if self.fotos else []
            p = self.ia.parecer_profundo(self.dados(lid, n), fotos=fotos)
            p['_fotos'] = len(fotos)
            self.repo.salvar(lid, n, p, getattr(self.ia, 'nome_profundo', None) or getattr(self.ia, 'nome', 'IA'))
            st.update(estado='pronto', msg='parecer da IA pronto')
        except Exception as e:
            st.update(estado='erro', msg=str(e)[:200])
        st['quando'] = time.time()

    def _checar(self, lid, n):
        if not self.ia or not hasattr(self.ia, 'parecer_profundo'): raise ValueError('não há IA configurada')
        if not self.lotes.lote(lid, n): raise ValueError(f'o lote {n} não existe neste leilão')

    def pedir(self, lid, n):
        lid, n = int(lid), int(n)
        self._checar(lid, n)
        st = self.pedidos.get((lid, n))
        if st and st['estado'] in ('pensando', 'na fila'): return st
        st = self.pedidos[(lid, n)] = {'estado': 'pensando', 'msg': 'a IA está olhando as fotos, pesquisando e escrevendo o parecer (2 a 6 min)…', 'quando': time.time()}
        threading.Thread(target=self._rodar, args=(lid, n, st), daemon=True).start()
        return st

    ESPERA_SITE = 120          # s esperando a ponte mandar a página do lote; depois roda com o que já tem

    def pedir_do_site(self, lid, n, porta=8767):
        """Refazer de um lote cujo site só se lê pela ponte (Sodré): o painel abre a página do lote no Chrome,
        a ponte manda descrição + fotos atuais e SÓ ENTÃO a IA roda. -> pedido + 'abrir' (endereço para a tela abrir)."""
        lid, n = int(lid), int(n)
        self._checar(lid, n)
        st = self.pedidos.get((lid, n))
        if st and st['estado'] in ('pensando', 'na fila', 'buscando'): return dict(st)
        site, cod = self.leiloeiros.de(lid)
        l = self.lotes.lote(lid, n)
        if not getattr(site, 'pela_ponte', False) or not l.get('ref'): return dict(self.pedir(lid, n))
        st = self.pedidos[(lid, n)] = {'estado': 'buscando', 'msg': 'abrindo a página do lote na Sodré para pegar fotos e dados atuais…', 'quando': time.time()}
        def desistir():
            if self.pedidos.get((lid, n)) is st and st['estado'] == 'buscando':
                st['msg'] = 'a página da Sodré não respondeu (a ponte do lote está instalada?): a IA vai usar o que o painel já tem'
                self._comecar(lid, n, st)
        t = threading.Timer(self.ESPERA_SITE, desistir); t.daemon = True; t.start()
        return dict(st, abrir=f"{site.link_lote(cod, n, l['ref'])}#painel={lid}-{n}-{porta}")

    def pagina_recebida(self, lid, n):
        """a ponte terminou de mandar a página e as fotos: começa a IA (se alguém pediu)."""
        lid, n = int(lid), int(n)
        st = self.pedidos.get((lid, n))
        if not st or st['estado'] != 'buscando': return dict(comecou=False)
        self._comecar(lid, n, st)
        return dict(comecou=True)

    def _comecar(self, lid, n, st):
        st.update(estado='pensando', msg='a IA está olhando as fotos, pesquisando e escrevendo o parecer (2 a 6 min)…', quando=time.time())
        threading.Thread(target=self._rodar, args=(lid, n, st), daemon=True).start()

    def pedir_lista(self, lid, lotes, refazer=False):
        """vários lotes (ex.: os favoritos), UM POR VEZ, na ordem do número do lote — nunca em paralelo (não trava o painel).
        Sem refazer, pula os que já têm parecer salvo."""
        lid = int(lid)
        if not self.ia or not hasattr(self.ia, 'parecer_profundo'): raise ValueError('não há IA configurada')
        f = self.fila.get(lid)
        if f and f['rodando']: return dict(f, ja_rodando=True)      # a tela avisa que não começou outra
        lotes = sorted(int(n) for n in lotes if self.lotes.lote(lid, int(n)))
        pulados = [] if refazer else [n for n in lotes if self.repo.ler(lid, n)]
        lotes = [n for n in lotes if n not in pulados]
        f = self.fila[lid] = {'total': len(lotes), 'feitos': 0, 'erros': 0, 'atual': None, 'rodando': bool(lotes), 'pulados': len(pulados), 'msg': ''}
        for i, n in enumerate(lotes, start=1):
            self.pedidos[(lid, n)] = {'estado': 'na fila', 'msg': f'na fila da análise profunda ({i}º de {len(lotes)})', 'quando': time.time()}
        def rodar():
            for n in lotes:
                f['atual'] = n
                st = self.pedidos[(lid, n)] = {'estado': 'pensando', 'msg': 'a IA está olhando as fotos, pesquisando e escrevendo o parecer (2 a 6 min)…', 'quando': time.time()}
                self._rodar(lid, n, st)
                f['feitos'] += 1
                if st['estado'] == 'erro': f['erros'] += 1; f['msg'] = f'lote {n}: ' + st['msg']
            f['rodando'] = False; f['atual'] = None
        if lotes: threading.Thread(target=rodar, daemon=True).start()
        return f

    def situacao(self, lid):
        """fila dos favoritos + lotes pedidos um a um (botão Refazer da ficha) que estão rodando agora."""
        lid = int(lid)
        f = self.fila.get(lid)
        fila = set() if not f or not f['rodando'] else {f['atual']}
        avulsos = sorted(n for (l, n), p in list(self.pedidos.items())
                         if l == lid and p.get('estado') in ('pensando', 'buscando') and n not in fila)
        if not f and not avulsos: return None
        return dict(f or {'total': 0, 'feitos': 0, 'erros': 0, 'atual': None, 'rodando': False, 'pulados': 0, 'msg': ''}, avulsos=avulsos)

    def ler(self, lid, n):
        lid, n = int(lid), int(n)
        return dict(salvo=self.repo.ler(lid, n), pedido=self.pedidos.get((lid, n)))
