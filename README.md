# Mapa dos secretários escolares da rede municipal de Petrolina

Mapa interativo das 252 unidades da rede municipal de ensino de Petrolina (PE), mostrando quais têm secretário(a) escolar lotado e quais não têm, agrupadas por setor (Sede, Irrigados, Bebedouro, Massangano e demais).

**Ver o mapa:** https://simoaweb.github.io/mapa-secretarios-petrolina/

## Fontes (dados públicos)

- **Lotação dos secretários:** folha mensal de servidores do [Portal da Transparência da SEDUCE Petrolina](https://seceducacaopetrolina-pe.portaltp.com.br/), cargo Secretário(a) Escolar. O mês em uso aparece no painel do mapa.
- **Comparação:** aba SECRETÁRIOS da planilha de unidades da SEDUCE Petrolina. Onde a folha e a planilha divergem, a unidade aparece em amarelo e a ficha mostra o que cada fonte diz. Exceção: quem consta como desligado na folha, ou passou para outro cargo, deixa a unidade em vermelho, com vaga em aberto, mesmo que a planilha ainda traga o nome. Quem sai da folha durante uma licença, sem desligamento, conta como afastado. Quem foi para a SEDUCE continua titular do cargo, e a escola aparece como "sem secretário, titular em função na SEDUCE".
- **Unidades escolares:** lista de unidades escolares divulgada pela SEDUCE Petrolina.
- **Alunos, professores e etapas de ensino:** consulta pública de escolas do [SIGEDUC](https://petrolina-pe.portalsigeduc.com.br/app/public/home.jsf), baixada uma vez por mês.
- **Porte da escola:** faixas da [Lei municipal 3.534/2022](https://petrolina.pe.gov.br/wp-content/uploads/2022/06/lei-3.534.pdf), veja abaixo.
- **Localização das unidades:** mapa "Rede Municipal de Petrolina" (Google My Maps).
- **Ruas e estradas:** © colaboradores do [OpenStreetMap](https://www.openstreetmap.org/copyright), licença ODbL, extraídas em 15/12/2026.
- **Limites municipais:** IBGE, via [geodata-br](https://github.com/tbrugz/geodata-br).
- **Rio São Francisco:** [Natural Earth](https://www.naturalearthdata.com/).

## Como as zonas foram desenhadas

As áreas coloridas não são limites oficiais. Cada setor cobre a parte do território mais próxima das suas unidades (diagrama de Voronoi recortado pelo limite do município).

## Como o porte é calculado

| Porte | Alunos |
|---|---|
| 1 | 800 ou mais |
| 2 | 500 a 799 |
| 3 | 200 a 499 |
| 4 | até 199 |

A escola sobe um porte (uma única vez, e o porte 1 é o teto) quando:

- tem EJA. A lei fala em EJA noturno; o SIGEDUC não informa o turno, então todo EJA conta;
- tem educação infantil e fundamental I e II.

Escola de tempo integral não sobe de porte: a Lei 3.534 não prevê isso. O secretário de EMETI tem gratificação própria de dedicação integral, na [Lei 3.971/2026](https://doem.org.br/pe/petrolina/diarios/previsualizar/wjPXp9jQ), e a ficha dessas escolas traz essa nota.

A lei também sobe o porte da unidade nucleada. Essa informação não está no SIGEDUC e não entra na conta.

## Arquivos

- `scripts/atualizar_mapa.py`: baixa a folha mais recente do portal, cruza com as unidades e atualiza o `index.html`. Sem dependências: `python3 scripts/atualizar_mapa.py` (use `--conferir` para ver as mudanças sem gravar).
- `scripts/alunos_sigeduc.py`: baixa os alunos do SIGEDUC e calcula o porte. O script acima o chama na primeira execução de cada mês e reaproveita `dados/alunos_sigeduc.json` nas outras (`--alunos` força baixar de novo).
- `dados/planilha_secretarios.csv`: última cópia da planilha usada na comparação (INEP, unidade e nome).
- `dados/movimentacoes.json`: entradas, saídas e mudanças de cargo ou de unidade, com datas, tiradas da comparação entre as folhas desde janeiro de 2026. É o que define se a vaga abriu e o que aparece em "O que mudou" na ficha de cada unidade. As 10 mais recentes aparecem na janela do mapa. De afastamentos, só ficam os que estão em curso, sem o tipo da licença, e eles não aparecem na janela.
- `index.html`: o mapa completo, em um único arquivo (usa a biblioteca [Leaflet](https://leafletjs.com/)).
- `carimbo-carrancode/`: o carimbo do projeto, em todos os formatos, e o gerador (`carranca.mjs`).

## Carimbo Carrancode

Toda página pública leva um carimbo "Entalhado por Carrancode": a carranca deste projeto, com link para https://carrancode.com.br/. O nome entalhado é "Secretários escolares no mapa".

No mapa, o carimbo é bem discreto: formato `canto` com o rosto simplificado de 22 px, sem moldura, preso à área do mapa; no celular, vira uma linha abaixo das movimentações. Em páginas novas, escolha o formato pelo lugar: linha (rodapé), icone (pouco espaço), espia ou redondo (capa), mini (formulário), lateral (margem), canto (tela cheia), cheio (Sobre e erro 404).

Use os arquivos da pasta `carimbo-carrancode/`. Não redesenhe, não troque a frase e não gere outro rosto. A tinta é a cor do texto em volta, e a boca é a variável `--carranca-boca`.

<a href="https://carrancode.com.br/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="carimbo-carrancode/carranca-mini-escura.svg">
    <img src="carimbo-carrancode/carranca-mini-clara.svg" width="23" height="24" alt="">
  </picture>
  Entalhado por Carrancode
</a>
