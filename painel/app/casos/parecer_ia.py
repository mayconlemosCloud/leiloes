"""Caso de uso: PARECER PROFUNDO DA IA de um lote — SÓ quando a pessoa clica no botão da ficha (nunca sozinho; tem custo).
Junta tudo o que o painel já sabe do lote (ficha do site, análise e conta, parecer por regras, mercado) e pede à IA
(a mesma do "Pedir preço à IA") um parecer com pesquisa na internet. Guarda no banco para ver depois e SUBSTITUI os campos da análise pelo que a IA apurou.
O valor FIPE vem sempre da tabela oficial (a IA só escolhe a versão) e os lances saem da regra."""
import json, threading, time
from ..dominio.parecer import parecer as parecer_regras
from ..dominio import ficha as regras_ficha
from ..dominio.analise import PERFIS
from ..dominio.veiculo import ano_modelo, tipo_veiculo

CAMPOS_IA = ('carro', 'tipo', 'km', 'nota', 'opiniao', 'revenda', 'defeitos', 'gravidade', 'documento', 'patio', 'taxa', 'perfil_desconto')


class ParecerIA:
    def __init__(self, servico, lotes, leiloeiros, repo, mercado, ia=None, fotos=None, fipe=None, precos=None):
        self.precos = precos      # caso de uso do preço de mercado: avisa quando a OLX chegou
        self.fipe = fipe          # tabela FIPE oficial: dá o valor da versão que a IA escolher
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
                  'VERSÕES FIPE POSSÍVEIS: ' + (json.dumps(self.versoes(l), ensure_ascii=False) or '[]'),
                  'Mercado (OLX, mediana dos anúncios; "leilao" = anúncios de carro de leilão): ' + (json.dumps(merc, ensure_ascii=False) if merc else 'não buscado'),
                  'Parecer por regras do sistema: ' + (json.dumps(regras, ensure_ascii=False) if regras else 'sem análise ainda'),
                  'Ficha do lote no site (texto bruto):', '<ficha>', str(ficha)[:6000], '</ficha>']
        return '\n'.join(linhas)

    def versoes(self, l):
        """nomes de versões FIPE que a IA pode escolher. Falhou = lista vazia."""
        if not self.fipe: return []
        v = tipo_veiculo(l['titulo'])
        try:
            if v == 'carro': return [o['modelo'] for o in self.fipe.opcoes(l['titulo'], l['ano'], maximo=40)]
            return self.fipe.nomes(l['titulo'], v)
        except Exception: return []

    def aplicar(self, lid, n, p, autor):
        """grava na análise do lote o que a IA apurou. -> lista de avisos."""
        ia = p.get('analise') or {}
        l = self.lotes.lote(lid, n)
        antes = self.servico.ler(lid, n) or {}
        d = {k: ia.get(k) for k in CAMPOS_IA if ia.get(k) not in (None, '', 'null')}
        if d.get('perfil_desconto') not in PERFIS: d.pop('perfil_desconto', None)
        avisos = []
        nome = ia.get('modelo_fipe')
        f = None
        if self.fipe and nome and nome != 'null':
            try: f = self.fipe.detalhe(l['titulo'], l['ano'], nome, veiculo=tipo_veiculo(l['titulo']))
            except Exception: f = None
        if f: d.update(fipe=f['valor'], modelo_fipe=f['modelo'])
        else: avisos.append('a IA não confirmou a versão FIPE: mantida a anterior, confira')
        if d:
            d['desconto_total'] = None
            if 'perfil_desconto' not in d: d.pop('desconto_total')
            exp, caindo, txt = regras_ficha.chineses(d.get('carro') or antes.get('carro') or l['titulo'], d.get('tipo') or antes.get('tipo'), ano_modelo(l['ano']))
            d.update(exposicao_chineses=exp, ja_caindo=caindo, chineses_texto=txt)
            self.servico.gravar(lid, n, d, origem='ia', autor=autor, aviso='; '.join(avisos) or None)
        p['_antes'] = {k: antes.get(k) for k in ('fipe', 'modelo_fipe', 'perfil_desconto', 'lance_maximo')}
        return avisos

    def revisao(self, lid, n, pergunta):
        """pedido de conferência: o parecer anterior + o que a pessoa quer que seja revisto."""
        ant = ((self.repo.ler(lid, n) or {}).get('parecer')) or {}
        ant = {k: ant.get(k) for k in ('riscos', 'pecas', 'custo_reparo_estimado', 'resumo')}
        return chr(10).join(['', '', 'REVISÃO PEDIDA PELO COMPRADOR: ' + pergunta,
            'Confira de novo nas fotos e na ficha, sem confiar no parecer anterior; retire o que não se sustentar e diga no "resumo" o que mudou.',
            'Parecer anterior: ' + json.dumps(ant, ensure_ascii=False)])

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

    MSG_PENSANDO = 'a IA está olhando as fotos, pesquisando e escrevendo o parecer (2 a 6 min)…'
    ESPERA_OLX = 90            # s esperando a ponte da OLX mandar as duas buscas

    def _novo(self, lid, n, estado, msg, olx):
        """estado de um pedido: o mesmo para um lote só e para a fila."""
        st = self.pedidos[(lid, n)] = {'estado': estado, 'msg': msg, 'quando': time.time(), 'olx': olx}
        return st

    def esperar_olx(self, lid, n, st):
        """pede os preços (a tela vê em aguardando_olx e abre as buscas) e espera. -> True se as duas chegaram."""
        desde = st['olx_desde'] = time.time()
        st['msg'] = 'esperando os preços da OLX (comum e de leilão)…'
        try:
            while not self.precos.chegou(lid, n, desde):
                if time.time() >= desde + self.ESPERA_OLX: return False
                time.sleep(0.5)
            return True
        finally:
            st.pop('olx_desde', None)

    def aguardando_olx(self, lid):
        """lotes que precisam das buscas da OLX agora. -> [{'lote', 'desde'}]."""
        lid = int(lid)
        return [dict(lote=n, desde=p['olx_desde']) for (l, n), p in list(self.pedidos.items()) if l == lid and p.get('olx_desde')]

    def _rodar(self, lid, n, st):
        try:
            if st.get('olx') and self.precos:
                chegou = self.esperar_olx(lid, n, st)
                st['msg'] = ('preços da OLX recebidos; ' if chegou else 'a OLX não respondeu inteira (a ponte está instalada?); ') + 'a IA está analisando (2 a 6 min)…'
            self.baixar_fotos(lid, n)
            fotos = self.fotos.caminhos(lid, n) if self.fotos else []
            dados = self.dados(lid, n)
            if st.get('pergunta'): dados += self.revisao(lid, n, st['pergunta'])
            sessao = st.get('pergunta') and (((self.repo.ler(lid, n) or {}).get('parecer')) or {}).get('_sessao')
            p = self.ia.parecer_profundo(dados, fotos=fotos, **({'sessao': sessao} if sessao else {}))
            if st.get('pergunta'): p['_pergunta'] = st['pergunta']
            p['_fotos'] = len(fotos)
            autor = getattr(self.ia, 'nome_profundo', None) or getattr(self.ia, 'nome', 'IA')
            msg = 'parecer da IA pronto'
            try:
                if p.get('analise'): self.aplicar(lid, n, p, autor); msg += ' e análise atualizada'
            except Exception as e:
                msg += f' (a análise NÃO foi atualizada: {str(e)[:100]})'
            self.repo.salvar(lid, n, p, autor)
            st.update(estado='pronto', msg=msg)
        except Exception as e:
            st.update(estado='erro', msg=str(e)[:200])
        st['quando'] = time.time()

    def _checar(self, lid, n):
        if not self.ia or not hasattr(self.ia, 'parecer_profundo'): raise ValueError('não há IA configurada')
        if not self.lotes.lote(lid, n): raise ValueError(f'o lote {n} não existe neste leilão')

    def furar_fila(self, lid, n, olx=False):
        """tira um lote da fila e roda agora, em paralelo; a fila segue com os outros."""
        lid, n = int(lid), int(n)
        self._checar(lid, n)
        st = self.pedidos.get((lid, n))
        if st and st['estado'] == 'na fila': del self.pedidos[(lid, n)]          # a fila vê que saiu e pula
        return self.pedir(lid, n, olx=olx)

    def pedir(self, lid, n, olx=False, pergunta=''):
        lid, n = int(lid), int(n)
        self._checar(lid, n)
        st = self.pedidos.get((lid, n))
        if st and st['estado'] in ('pensando', 'na fila'): return st
        st = self._novo(lid, n, 'pensando', self.MSG_PENSANDO, olx)
        if pergunta: st['pergunta'] = pergunta.strip()[:1000]
        threading.Thread(target=self._rodar, args=(lid, n, st), daemon=True).start()
        return st

    ESPERA_SITE = 120          # s esperando a ponte mandar a página do lote; depois roda com o que já tem

    def pedir_do_site(self, lid, n, porta=8767, olx=False):
        """Refazer de um lote cujo site só se lê pela ponte (Sodré): o painel abre a página do lote no Chrome,
        a ponte manda descrição + fotos atuais e SÓ ENTÃO a IA roda. -> pedido + 'abrir' (endereço para a tela abrir)."""
        lid, n = int(lid), int(n)
        self._checar(lid, n)
        st = self.pedidos.get((lid, n))
        if st and st['estado'] in ('pensando', 'na fila', 'buscando'): return dict(st)
        site, cod = self.leiloeiros.de(lid)
        l = self.lotes.lote(lid, n)
        if not getattr(site, 'pela_ponte', False) or not l.get('ref'): return dict(self.pedir(lid, n, olx=olx))
        st = self._novo(lid, n, 'buscando', 'abrindo a página do lote na Sodré para pegar fotos e dados atuais…', olx)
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
        st.update(estado='pensando', msg=self.MSG_PENSANDO, quando=time.time())
        threading.Thread(target=self._rodar, args=(lid, n, st), daemon=True).start()

    def pedir_lista(self, lid, lotes, refazer=False, olx=False):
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
        na_fila = {}
        for i, n in enumerate(lotes, start=1):
            na_fila[n] = self._novo(lid, n, 'na fila', f'na fila da análise completa ({i}º de {len(lotes)})', olx)
        def rodar():
            for n in lotes:
                if self.pedidos.get((lid, n)) is not na_fila[n]:          # saiu da fila ("analisar agora")
                    f['total'] -= 1; continue
                f['atual'] = n
                st = self._novo(lid, n, 'pensando', self.MSG_PENSANDO, olx)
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
