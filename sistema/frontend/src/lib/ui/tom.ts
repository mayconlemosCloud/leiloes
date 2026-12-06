// Status universal: toda situação do app (relatório, placar, margem, conexão) vira um destes tons.
// Mesma cor sempre quer dizer a mesma coisa, em qualquer tela.
//   ok     = deu certo / sobra dinheiro
//   aviso  = esperando / atenção
//   ruim   = falhou / não sobra
//   marca  = trabalhando agora (IA analisando)
//   vivo   = acontecendo ao vivo
//   neutro = nada ainda
export type Tom = 'neutro' | 'ok' | 'aviso' | 'ruim' | 'marca' | 'vivo';
