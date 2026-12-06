from django.apps import AppConfig


class PrecosConfig(AppConfig):
    name = 'modulos.precos'
    label = 'precos'
    verbose_name = 'Preços de revenda'

    def ready(self) -> None:
        from nucleo.sinais import mercado_do_painel

        from . import servicos

        def receber(sender, lote_id, mercado, **_):
            for m in mercado:
                if m.get('mediana'):
                    servicos.mercado_guardar(
                        lote_id=lote_id,
                        tipo=m['tipo'],
                        mediana=m['mediana'],
                        anuncios=m.get('n') or 0,
                        exemplo=m.get('exemplo') or '',
                        link=m.get('link') or '',
                        busca=m.get('busca') or '',
                        fonte='OLX (painel atual)',
                    )

        mercado_do_painel.connect(receber, weak=False, dispatch_uid='precos.mercado_do_painel')
