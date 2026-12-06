# Ponte do Mercado Livre — preço das peças na análise completa

O Mercado Livre bloqueia robôs, então a IA às vezes não consegue ver o preço das peças. A "ponte" é um script que
roda **dentro do seu Chrome**: quando a análise completa encontra uma peça sem preço, o sistema abre a busca dessa
peça numa aba do Chrome. O script lê os anúncios que aparecem na tela (título, preço e link), manda para o sistema
e fecha a aba. Ele não clica em nada e não faz outras consultas. Sem o `#sistema-ml=` no endereço, ou seja, quando a
busca não foi aberta pelo sistema, o script não faz nada.

## Instalar (uma vez)
1. Você já tem o Tampermonkey (é o mesmo da ponte da Sodré/OLX do painel antigo). Se não tiver: Chrome Web Store →
   **Tampermonkey** → **Usar no Chrome**, e ligue o **Modo do desenvolvedor** em `chrome://extensions`.
2. Ícone do Tampermonkey → **Criar um novo script…** → apague tudo.
3. Abra `sistema/ponte/mercado-livre.user.js` no Bloco de Notas, copie tudo (Ctrl+A, Ctrl+C), cole no editor
   (Ctrl+V) e salve (**Ctrl+S**).
4. Na primeira busca, o Tampermonkey pergunta se o script pode falar com `127.0.0.1`: clique em **Sempre permitir**.

## Como funciona na análise
- Deixe o Chrome aberto. Durante a análise, o andamento mostra "Preço no Mercado Livre pelo seu Chrome: <peça>".
- Cada aba abre, mostra "Enviado ao sistema" no canto e fecha sozinha em poucos segundos.
- A peça aparece no relatório com menor e maior preço e o link do anúncio mais barato,
  marcada "conferir compatibilidade".
- O conserto **nunca** entra na conta do lance: é informação para você decidir.

## Se não funcionar
- Se a peça vier com "a ponte do Chrome não respondeu", confira se o script está ligado (o ícone do Tampermonkey
  mostra "1" na página do Mercado Livre) e se você clicou em **Sempre permitir**.
- Se o Chrome não estiver instalado no caminho padrão, a peça vem com "não achei o Chrome neste PC".
