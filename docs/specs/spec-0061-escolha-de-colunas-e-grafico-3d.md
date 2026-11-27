# Spec 0061 — Escolha de colunas e gráfico 3D

## Pedido

Poder escolher quais colunas entram na comparação e ter uma visualização 3D.

## Escolha de colunas

- O painel **Comparar colunas** lista as colunas numéricas com mais de um valor.
- A seleção vale para o boxplot, a correlação, a dispersão e o gráfico 3D.
  Histogramas, valores mais frequentes e tabelas continuam mostrando a base toda.
- Começa com as 12 primeiras marcadas; 12 é o máximo por vez.
- A API envia até 50 colunas numéricas (`MAX_RELATION_COLUMNS`); antes eram 12.
- A escolha não é salva: ao abrir outra base, volta ao padrão.
- Correlação e dispersão pedem 2 colunas marcadas; o 3D pede 3.

## Dispersão 3D

- Três eixos à escolha; escolher uma coluna já usada troca os eixos de lugar.
- Gira arrastando, pelos botões ou pelas setas; `+` e `−` mudam o zoom; `Home`
  volta à posição inicial.
- No toque, o gesto horizontal gira e o vertical rola a página.
- Passar o mouse ou tocar num ponto mostra os três valores; há tabela.
- Usa a mesma amostra de até 500 linhas da dispersão 2D.
- Desenhado em SVG com projeção própria (`lib/projection.ts`), sem dependência nova.
- Em telas estreitas os eixos mostram só as letras X, Y e Z.

## Cor por categoria (3D)

- **Cor por** lista colunas de texto, booleanas e numéricas discretas, com 2 a 50
  valores que se repetem. Identificadores ficam de fora.
- Começa colorido pela primeira coluna com até 4 categorias; dá para tirar a cor.
- As 3 categorias mais frequentes na base têm cor própria; as demais ficam em
  cinza (uma só mantém o nome). Vazios aparecem como círculo vazado.
- Três é o limite em que as cores da paleta seguem distinguíveis entre quaisquer
  pontos, inclusive para daltônicos.
- A legenda mostra a contagem; a dica e a tabela mostram a categoria de cada ponto.
- A API envia as categorias em `scatter.categories`, para até 20 colunas.

## Fora do escopo

- Cor por categoria na dispersão 2D, no boxplot e na correlação.
- Salvar a seleção de colunas por base ou por usuário.
