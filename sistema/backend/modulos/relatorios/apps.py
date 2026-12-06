from django.apps import AppConfig


class RelatoriosConfig(AppConfig):
    name = 'modulos.relatorios'
    label = 'relatorios'
    verbose_name = 'Relatórios'

    def ready(self) -> None:
        from nucleo.sinais import parecer_do_painel

        from . import api

        def receber(sender, lote_id, parecer, pessoas, **_):
            api.trazer_do_painel(lote_id=lote_id, parecer=parecer, pessoas=pessoas)

        parecer_do_painel.connect(receber, weak=False, dispatch_uid='relatorios.parecer_do_painel')
