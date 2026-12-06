class ErroDeNegocio(Exception):
    """Regra que impede a ação. Sai na API como {"codigo", "mensagem"} com o status dado."""

    def __init__(self, codigo: str, mensagem: str, status: int = 400):
        super().__init__(mensagem)
        self.codigo = codigo
        self.mensagem = mensagem
        self.status = status
