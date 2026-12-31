# Marketing de Performance Porter

Painel do time de Performance da Porter (site, Comercial e Expansão), publicado via GitHub Pages.

## Arquivos
- `index.html`: a página. Não precisa de build.
- `data.json`: os números. É regravado todo dia pela rodada automática das 9h a partir da planilha "Base - Dashboard Performance".
- `build_data.py`: gera o `data.json` a partir das abas Base, Canais e Ingressos da planilha.
- `ingressos.py`: calcula os ingressos do Porter Summit 2027 (Blueticket + boletos da VENDA INGRESSOS 2027) para a aba Ingressos da planilha. As regras de contagem estão no começo do arquivo.

## Publicar
Settings → Pages → Source: "Deploy from a branch" → branch `main`, pasta `/ (root)`.

## Ano novo (2027)
O painel lê qualquer ano que estiver na planilha. Para 2027, basta incluir na aba Base as linhas de 2027
(mesmas frentes e métricas, com as metas). O seletor de mês e a tendência do ano passam a
mostrar 2027 assim que entrar o primeiro resultado. Os meses de 2026 continuam acessíveis pelo seletor.

## Atalhos
- `P`: modo apresentação (tela cheia)
- `←` `→`: troca de aba
- `Esc`: sai da apresentação
