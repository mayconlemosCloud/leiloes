"""Caso de uso: ANALISAR UM LOTE EM ETAPAS (só quando o usuário clica — nada dispara sozinho).

  1. dados do lote no site            -> grava na hora
  2. FIPE oficial (versão que confere com o título; senão procura entre as parecidas) -> os lances já saem calculados
  3. ficha do lote: defeitos, taxa, km, documento, pátio -> perfil de desconto
  4. carros chineses (Alta 5% / Média 2% / Baixa 0, +3% caindo)
  5. nota e opinião pelas regras da planilha (grátis)
  6. IA (opcional, desligada por padrão): revisa nota/opinião/perfil lendo a ficha

Cada etapa grava no banco ASSIM QUE TERMINA; se uma falha, as outras continuam (nunca trava).
O passo a passo fica em `status[(leilao, lote)]['passos']` para a página mostrar.
"""
import threading, time
from ..dominio import ficha as regras_ficha
from ..dominio import versao
from ..dominio.veiculo import ano_modelo, modelo_confere, tipo_veiculo
from ..portas import AnalistaIA, RepoLeiloes, RepoLotes, TabelaFipe
from .leiloeiros import Leiloeiros
from .analise_crud import ServicoAnalise

PAUSA_FILA = 5          # s entre lotes na fila "analisar os que faltam" (no máx. ~12 fichas/min no site)


def linha_da_ia(info, r):
    """resposta da IA + FIPE + carros chineses -> colunas da planilha (o banco calcula os lances). -> (linha, aviso)."""
    f = info['fipe'] or {}
    d = {k: r.get(k) for k in ('carro', 'tipo', 'km', 'nota', 'opiniao', 'revenda', 'defeitos', 'gravidade', 'documento', 'patio', 'taxa', 'perfil_desconto')}
    d['ano'] = info['lote']['ano']
    d['desconto_total'] = None          # a IA segue o perfil + chineses (apaga desconto manual/estimado antigo)
    d['leilao_data'] = info.get('leilao_nome')
    aviso = None
    if f.get('valor') and r.get('fipe_confere', True) and f.get('confere_titulo', True):
        d.update(fipe=f['valor'], modelo_fipe=f['modelo'])
    else:
        aviso = 'sem FIPE confiável para este lote: o sistema não calcula lance' + (f' (FIPE achou "{f["modelo"]}")' if f.get('modelo') else '')
    exp, caindo, txt = regras_ficha.chineses(d['carro'] or info['lote']['titulo'], d['tipo'], ano_modelo(info['lote']['ano']))
    d.update(exposicao_chineses=exp, ja_caindo=caindo, chineses_texto=txt)
    return d, aviso


class AnalisarLote:
    def __init__(self, servico: ServicoAnalise, lotes: RepoLotes, leiloes: RepoLeiloes, leiloeiros: Leiloeiros, fipe: TabelaFipe,
                 ia: AnalistaIA = None, ia_ligada=False, pausa=PAUSA_FILA):
        self.servico, self.lotes, self.leiloes, self.leiloeiros, self.fipe, self.ia = servico, lotes, leiloes, leiloeiros, fipe, ia
        self.config = {'ligada': bool(ia_ligada)}      # a etapa de IA é opcional (custo); as regras são grátis
        self.pausa = pausa
        self.status = {}          # (leilao, lote) -> {'estado': 'gerando'|'pronto'|'erro', 'msg', 'passos', 'quando'}
        self._fila = {}           # leilao -> {'total','feitos','erros','rodando','msg'}
        self._trava = threading.Lock()

    # ---------- o que a IA (ou outro programa) pode ver de UM lote ----------
    def coletar(self, lid, n):
        l = self.lotes.lote(lid, n)
        if not l: return {'erro': f'o lote {n} não existe no leilão {lid}'}
        lote = dict(leilao=lid, lote=n, titulo=l['titulo'], ano=l['ano'], status=l['status'], valor=l['valor'])
        veic = tipo_veiculo(l['titulo'])
        try:
            f = self.fipe.buscar(l['titulo'], l['ano'], veic)
            if veic == 'carro':
                e = self.fipe.escolher(l['titulo'], l['ano'])
                if e: f = dict(modelo=e['modelo'], valor=e['valor'], aviso=versao.aviso(e), faixa_versoes=e['faixa'])
            fipe = dict(f, confere_titulo=veic != 'carro' or modelo_confere(l['titulo'], f['modelo'])) if f else None
        except Exception as e:
            fipe = {'erro': str(e)[:120]}
        site, cod = self.leiloeiros.de(lid)
        try: texto = site.ficha_texto(cod, n, l.get('ref'))
        except Exception as e: texto = f'(ficha indisponível agora: {str(e)[:120]})'
        return dict(lote=lote, veiculo=veic, fipe=fipe, ficha=texto, leilao_nome=(self.leiloes.buscar(lid) or {}).get('nome'),
                    link=site.link_lote(cod, n, l.get('ref')))

    # ---------- a análise em etapas ----------
    def analisar(self, lid, n, st=None):
        st = st if st is not None else {'estado': 'gerando', 'passos': [], 'msg': '', 'quando': time.time()}
        l = self.lotes.lote(lid, n)
        if not l: raise RuntimeError(f'o lote {n} não existe no leilão {lid}')
        titulo, ano, situacao = l['titulo'], l['ano'], l['status']
        veic = tipo_veiculo(titulo)
        tipo = {'moto': 'Moto', 'caminhao': 'Caminhão'}.get(veic)
        nome_leilao = (self.leiloes.buscar(lid) or {}).get('nome')
        avisos, falhas = [], []          # avisos se acumulam entre as etapas (uma etapa não apaga o aviso da outra)

        def gravar(d, aviso=None):
            if aviso and aviso not in avisos: avisos.append(aviso)
            return self.servico.gravar(lid, n, d, origem='auto', autor='análise por regras', aviso='; '.join(avisos) or None)

        def etapa(nome, fn):
            p = {'nome': nome, 'estado': 'andando', 'msg': '', 'quando': time.time()}
            st['passos'].append(p); st['msg'] = nome + '…'
            try: p.update(estado='ok', msg=fn() or '')
            except Exception as e: p.update(estado='erro', msg=str(e)[:200]); falhas.append(nome)

        def e1():
            gravar({'ano': ano, 'leilao_data': nome_leilao, 'tipo': tipo, 'desconto_total': None})
            return f'{titulo} · {ano} · {situacao.lower()}'

        def dica_versao():
            """o que a página diz e ajuda a achar a versão (combustível, câmbio, 4x4)."""
            d = [f"Combustível: {l['combustivel']}"] if l.get('combustivel') else []
            try:
                site, cod = self.leiloeiros.de(lid)
                d.append(site.ficha_texto(cod, n, l.get('ref')) or '')
            except Exception: pass
            return ' '.join(d)

        fipe = {}
        def e2():
            aviso = None
            if veic == 'carro':
                # versão do título (siglas + dicas da página); se o título não diz, a MAIS BARATA das possíveis, com aviso
                e = self.fipe.escolher(titulo, ano, dica_versao())
                if e:
                    fipe.update(modelo=e['modelo'], valor=e['valor'])
                    aviso = versao.aviso(e)
            if not fipe:
                f = self.fipe.buscar(titulo, ano, veic)
                if f: fipe.update(f)
            if not fipe: raise RuntimeError('não achei este veículo na tabela FIPE — escolha a versão ou digite a FIPE')
            if veic == 'carro' and not modelo_confere(titulo, fipe['modelo']):
                gravar({'fipe': None, 'modelo_fipe': None}, aviso=f'FIPE achou "{fipe["modelo"]}", que não confere com o título: escolha a versão certa')
                raise RuntimeError(f'FIPE achou "{fipe["modelo"]}", que não confere com o título — escolha a versão certa')
            gravar({'fipe': fipe['valor'], 'modelo_fipe': fipe['modelo'], 'carro': fipe['modelo'].title()}, aviso=aviso)
            return f'{fipe["modelo"]} = R$ {fipe["valor"]:,.0f}'.replace(',', '.') + (' (confira a versão)' if aviso else '')

        fic = {}
        def e3():
            site, cod = self.leiloeiros.de(lid)
            fic.update(site.ficha(cod, n, l.get('ref')))
            cat, perf = regras_ficha.perfil(fic['obs'], situacao, titulo)
            gravar({k: fic.get(k) for k in ('km', 'taxa', 'patio', 'documento', 'defeitos')} | {'gravidade': cat, 'perfil_desconto': perf})
            falta = [x for x in ('km', 'taxa') if fic.get(x) is None]
            return f'{cat.lower()} → {perf.replace("Desconto – ", "").lower()}' + (f' · ficha sem {", ".join(falta)}' if falta else '')

        def e4():
            r = self.servico.ler(lid, n) or {}
            t = tipo or ('SUV' if 'SUV' in (r.get('tipo') or '') else 'Passeio')
            exp, caindo, txt = regras_ficha.chineses(r.get('carro') or titulo, t, ano_modelo(ano))
            gravar({'exposicao_chineses': exp, 'ja_caindo': caindo, 'chineses_texto': txt})
            return 'não se aplica' if txt == 'não se aplica' else f'exposição {exp.lower()}'

        def e5():
            r = self.servico.ler(lid, n) or {}
            nota, txt, liq = regras_ficha.nota_opiniao(fic, r.get('carro') or titulo, ano, r.get('fipe'), r.get('olx_mediana'), r.get('olx_n'))
            gravar({'nota': nota, 'opiniao': txt, 'revenda': liq})
            return f'nota {nota}'

        def e6():
            info = self.coletar(lid, n)
            d, aviso = linha_da_ia(info, self.ia.opinar(info))
            d = {k: v for k, v in d.items() if k in ('nota', 'opiniao', 'revenda', 'gravidade', 'perfil_desconto', 'carro', 'tipo') and v not in (None, '')}
            self.servico.gravar(lid, n, d, origem='ia', autor=self.ia.nome, aviso=aviso)
            return 'opinião revisada pela IA'

        etapa('dados do lote no site', e1)
        etapa('FIPE oficial', e2)
        etapa('ficha do lote (defeitos, taxa, km, documento)', e3)
        etapa('carros chineses', e4)
        etapa('nota e opinião (regras da planilha)', e5)
        if self.config['ligada'] and self.ia: etapa('opinião da IA', e6)
        st['estado'] = 'pronto'
        st['msg'] = 'análise completa' if not falhas else f'pronta, mas faltou: {", ".join(falhas)}'
        return self.servico.ler(lid, n)

    # ---------- em segundo plano ----------
    def _rodar(self, lid, n):
        st = self.status[(lid, n)]
        try: self.analisar(lid, n, st)
        except Exception as e: st.update(estado='erro', msg=str(e)[:250])
        st['quando'] = time.time()

    def pedir(self, lid, n):
        with self._trava:
            s = self.status.get((lid, n))
            if s and s['estado'] == 'gerando': return s
            self.status[(lid, n)] = s = {'estado': 'gerando', 'msg': 'começando…', 'passos': [], 'quando': time.time()}
        threading.Thread(target=self._rodar, args=(lid, n), daemon=True).start()
        return s

    def pedir_todos(self, lid, lotes=None):
        """analisa, um por vez e devagar (a Freitas bloqueia excesso), os lotes deste leilão sem análise (ou só com estimativa)."""
        with self._trava:
            f = self._fila.get(lid)
            if f and f['rodando']: return f
            faltam = lotes if lotes is not None else [l['lote'] for l in self.lotes.lotes(lid) if l['origem'] in ('sem', 'fipe')]
            f = self._fila[lid] = {'total': len(faltam), 'feitos': 0, 'erros': 0, 'rodando': True, 'msg': '', 'atual': None}
            # todos os lotes pedidos já aparecem "na fila" na hora do clique (não só quando chega a vez)
            for i, n in enumerate(faltam, start=1):
                self.status[(lid, n)] = {'estado': 'gerando', 'fila': i, 'msg': f'na fila (posição {i})', 'passos': [], 'quando': time.time()}
        def rodar():
            for n in faltam:
                f['atual'] = n
                self.status[(lid, n)] = {'estado': 'gerando', 'msg': 'começando…', 'passos': [], 'quando': time.time()}
                self._rodar(lid, n)
                f['feitos'] += 1
                s = self.status[(lid, n)]
                if s['estado'] == 'erro' or 'faltou' in s['msg']: f['erros'] += 1; f['msg'] = f'lote {n}: ' + s['msg']
                time.sleep(self.pausa)
            f['rodando'] = False; f['atual'] = None
        threading.Thread(target=rodar, daemon=True).start()
        return f

    def pedir_falhas(self, lid):
        """tenta de novo, na fila, os lotes cuja última análise terminou com erro ou faltando etapa."""
        with self._trava:
            f = self._fila.get(lid)
            if f and f['rodando']: return f
            faltam = {n for (l, n), s in self.status.items() if l == lid and s.get('estado') != 'gerando'
                      and (s.get('estado') == 'erro' or 'faltou' in (s.get('msg') or ''))}
            # também pelo banco (vale depois de reiniciar o servidor): análise por regras sem ficha ou sem FIPE
            faltam |= {r['lote'] for r in self.servico.ler(lid) if r.get('origem') == 'auto' and (not r.get('gravidade') or not r.get('fipe'))}
            faltam = sorted(faltam)
        return self.pedir_todos(lid, faltam)

    def situacao(self, lid):
        """passo a passo de cada lote deste leilão + andamento da fila."""
        return {k[1]: v for k, v in self.status.items() if k[0] == lid}, self._fila.get(lid)
