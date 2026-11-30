"""O QUE O CARD MOSTRA — regra única para ao vivo e reprise: O VÍDEO MANDA.
Lote / lance / fase vêm da leitura da tela do vídeo naquele ponto. Se a leitura falhar ou ainda não existir,
o card diz "lendo a tela do vídeo…" com o último lote lido e há quantos segundos — nunca outro lote inventado
(nada de estimar pelo horário dos lances do site, que escolhia o lote errado).
No ao vivo o lance do site complementa: ele é mais novo (~15 s à frente do vídeo), então vale se for maior.
"""
import time

FINAIS = ('VENDIDO', 'CONDICIONAL', 'SEM LICITANTE', 'REPASSE', 'RETIRADO')
STATUS_FINAIS = FINAIS + ('BAIXA OFERTA',)          # situação do lote no site que já encerrou

def encerrado(status):
    return any(x in (status or '') for x in STATUS_FINAIS)

def montar(leitura, ultima_ok=None, anteriores=(), agora=None, site=None):
    """
    leitura    : leitura da tela no ponto pedido (dict do banco) ou None se ainda não leu / falhou
    ultima_ok  : última leitura boa COM lote (para o aviso "último lote lido há X s")
    anteriores : leituras boas pouco antes do ponto (mesmo vídeo) — recupera o lance quando o OCR não pegou o valor
    site       : {'valor','ts'} do lance do site para o lote lido (só ao vivo)
    """
    agora = agora or time.time()
    if not leitura or not leitura.get('ok', 1) or leitura.get('erro') or not leitura.get('lote'):
        motivo = (leitura or {}).get('erro') or ('a tela não mostra o nº do lote agora (troca de carro?)' if leitura else 'lendo a tela do vídeo…')
        c = dict(estado='lendo', motivo=motivo, lote=None, ultimo_lote=None, ha=None)
        if ultima_ok:
            c.update(ultimo_lote=ultima_ok['lote'], ha=max(0, round(agora - ultima_ok['quando'])), ultimo_lance=ultima_ok.get('lance'),
                     ultima_fase=ultima_ok.get('fase'))
        return c
    lote, lance, fonte = leitura['lote'], leitura.get('lance'), 'tela'
    if not lance and not leitura.get('inicial'):
        # OCR não pegou o valor neste quadro: usa o último valor lido DESTE MESMO lote logo antes
        for a in sorted(anteriores, key=lambda x: x['t'], reverse=True):
            if a.get('lote') == lote and a.get('lance'): lance = a['lance']; fonte = 'tela (quadro anterior)'; break
    if site and site.get('valor') and (not lance or site['valor'] > lance):
        lance, fonte = site['valor'], 'site'
    fase = leitura.get('fase') or ''
    return dict(estado='ok', lote=lote, lance=lance, tem_lance=bool(lance), inicial=leitura.get('inicial'), fase=fase, final=any(x in fase for x in FINAIS),
                fonte=fonte, titulo=leitura.get('titulo'), t=leitura.get('t'), ha=max(0, round(agora - leitura.get('quando', agora))),
                pelo_titulo=bool(leitura.get('pelo_titulo')))
