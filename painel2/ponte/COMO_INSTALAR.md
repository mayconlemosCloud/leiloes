# Ponte da Sodré — como instalar (uma vez só)

O site da Sodré não deixa o painel ler os dados direto. A "ponte" é um pequeno programa que roda **dentro do seu Chrome**,
só na página do telão da Sodré: ela pega o que o telão já está mostrando (lote no ar, fase e maior lance) e repassa
para o painel no seu computador.
Ela **não** dá lance, **não** clica em nada e **não** faz consultas extras ao site. Seu e-mail é apagado antes de sair da página.

## 1. Instalar o Tampermonkey (uma vez)
1. No Chrome, abra a Chrome Web Store e procure **Tampermonkey**.
2. Clique em **Usar no Chrome** → **Adicionar extensão**.
3. Clique no ícone de quebra-cabeça (ao lado da barra de endereço) e fixe o Tampermonkey (alfinete).
4. Ative o modo de desenvolvedor do Chrome (o Tampermonkey precisa dele para rodar scripts):
   abra `chrome://extensions`, ligue **Modo do desenvolvedor** no canto de cima à direita.

## 2. Colocar a ponte no Tampermonkey (uma vez)
1. Clique no ícone do Tampermonkey → **Criar um novo script…**
2. Apague tudo o que aparecer no editor.
3. Abra o arquivo `painel2/ponte/sodre-ponte.user.js` (no Bloco de Notas), copie **tudo** (Ctrl+A, Ctrl+C) e cole no editor (Ctrl+V).
4. Salve com **Ctrl+S**. Pronto: o script aparece como **Ponte Sodré -> Painel do leilão**, ligado.

## 3. Usar no dia do leilão
1. Deixe o painel rodando no PC (ex.: `http://localhost:8767`).
2. No Chrome, entre na Sodré, faça login e abra o **telão** do leilão
   (o endereço é parecido com `https://leilao.sodresantoro.com.br/app/telao/?ref=29314`).
3. Na primeira vez, o Tampermonkey pergunta se o script pode falar com `localhost`: clique em **Sempre permitir**.
4. No painel, clique em **Trocar vídeo** e cole o **endereço do telão**. Abra o painel.
5. Deixe a aba do telão aberta (pode ficar atrás de outras abas). O card do painel acompanha o lote, a fase e o lance.

## Se aparecer "DADOS PARADOS"
O painel ficou mais de ~12 segundos sem receber nada da ponte. Confira:
- a aba do telão da Sodré continua aberta e logada?
- o Tampermonkey está ligado e o script **Ponte Sodré** está ativo (ícone do Tampermonkey mostra "1")?
- o painel está rodando no PC (a página do painel abre)?
- se o painel mudou de porta, troque o número em `const PAINEL = 'http://localhost:8767/...'` no script e salve.

Enquanto estiver parado, o painel **não** mostra o lance como valendo — o card fica cinza.

---

# Ponte da OLX — preço de mercado na ficha do lote

A OLX também não deixa o painel ler os anúncios direto. Com esta ponte, o preço aparece sozinho na ficha:

1. No Tampermonkey: **Criar um novo script…**, apague tudo, cole o conteúdo de `painel2/ponte/olx-ponte.user.js` e salve (**Ctrl+S**).
2. No painel (página **Análises**, clique no lote), use **Buscar preço na OLX** ou **Buscar os de leilão**.
3. A busca abre no Chrome; em alguns segundos aparece no canto da OLX "Enviado ao painel…" e a ficha mostra:
   - **Anúncios comuns**: a mediana dos anúncios do mesmo modelo, motor e ano no RJ;
   - **Anúncios de carro de leilão**: só os que falam em leilão/sinistro/recuperado — e quanto % mais barato eles saem.

O script só age em buscas abertas pelo painel (o endereço termina com `#painel=...`), lê o que já está na tela e não faz consultas extras.
Na primeira vez o Tampermonkey pergunta se pode falar com `localhost`: **Sempre permitir**.

---

# Ponte da página do lote (Sodré) — fotos e dados atuais para a análise profunda

Quando você clica em **Refazer** (ou **Fazer análise profunda**) num lote da Sodré, o painel abre a página desse lote
numa aba nova do Chrome. Esta ponte lê o que a página já mostra (descrição, "Dados" com combustível/km, **fotos**),
manda para o painel e fecha a aba. Só então a IA começa. Não dá lance e não clica em nada.
Sem o `#painel=` no endereço (aberto pelo painel), o script não faz nada.

## Instalar (uma vez)
1. Ícone do Tampermonkey → **Criar um novo script…** → apague tudo.
2. Abra `painel2/ponte/sodre-lote-ponte.user.js` no Bloco de Notas, copie tudo e cole no editor. **Ctrl+S**.
3. Na primeira vez, o Tampermonkey pergunta se o script pode acessar `localhost` e o endereço das fotos: **Sempre permitir** (ou "Permitir sempre este domínio").
4. Se o Chrome bloquear a aba nova (ícone de pop-up na barra de endereço do painel), clique e escolha **Sempre permitir pop-ups de localhost**.

## Se não funcionar
- Esteja **logado** na Sodré no Chrome (as fotos só aparecem logado).
- Em até 2 minutos sem resposta da ponte, a IA roda mesmo assim com o que o painel já tem (e avisa).
