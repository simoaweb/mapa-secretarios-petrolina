# Mapa dos secretários escolares da rede municipal de Petrolina

Mapa das 252 unidades da rede municipal de ensino de Petrolina (PE). Ele mostra quais escolas têm secretário(a) escolar e quais estão sem, separadas por setor: Sede, Irrigados, Bebedouro, Massangano e demais.

Acesse em https://simoaweb.github.io/mapa-secretarios-petrolina/

## De onde vêm os dados

Todos os dados são públicos. A lotação dos secretários vem da folha mensal de servidores do [Portal da Transparência da SEDUCE Petrolina](https://seceducacaopetrolina-pe.portaltp.com.br/), e o mês em uso aparece no painel do mapa. A folha é comparada com a aba SECRETÁRIOS da planilha de unidades da SEDUCE.

Outras fontes:

- Unidades escolares: lista divulgada pela SEDUCE Petrolina
- Alunos, professores e etapas de ensino: consulta pública do [SIGEDUC](https://petrolina-pe.portalsigeduc.com.br/app/public/home.jsf), atualizada uma vez por mês
- Porte das escolas: [Lei municipal 3.534/2022](https://petrolina.pe.gov.br/wp-content/uploads/2022/06/lei-3.534.pdf)
- Localização das unidades: mapa "Rede Municipal de Petrolina", no Google My Maps
- Ruas e estradas: © colaboradores do [OpenStreetMap](https://www.openstreetmap.org/copyright), licença ODbL, dados de 15/12/2026
- Limites municipais: IBGE, via [geodata-br](https://github.com/tbrugz/geodata-br)
- Rio São Francisco: [Natural Earth](https://www.naturalearthdata.com/)

## Quando a folha e a planilha não batem

A unidade aparece em amarelo, e a ficha mostra o que consta em cada uma.

Se a folha mostra que o secretário foi desligado ou mudou de cargo, a vaga está aberta e a unidade fica em vermelho, mesmo que o nome ainda esteja na planilha. Quem some da folha durante uma licença, sem ter sido desligado, conta como afastado. Quem foi trabalhar na SEDUCE continua titular do cargo, e a escola aparece como "sem secretário, titular em função na SEDUCE".

## Setores

As áreas coloridas não são limites oficiais. Cada setor cobre a parte do município mais próxima das suas unidades (diagrama de Voronoi).

## Porte das escolas

| Porte | Alunos |
|---|---|
| 1 | 800 ou mais |
| 2 | 500 a 799 |
| 3 | 200 a 499 |
| 4 | até 199 |

A escola sobe um porte se tiver EJA ou se oferecer educação infantil e fundamental I e II. Mesmo com as duas condições, sobe só uma vez, e o porte 1 é o máximo.

O cálculo tem duas limitações. A lei fala em EJA noturno, mas o SIGEDUC não informa o turno, então o mapa considera qualquer EJA. A lei também aumenta o porte das unidades nucleadas, informação que o SIGEDUC não traz e que ficou de fora.

O tempo integral não muda o porte. Nas EMETIs, o secretário recebe uma gratificação de dedicação integral, prevista na [Lei 3.971/2026](https://doem.org.br/pe/petrolina/diarios/previsualizar/wjPXp9jQ), e isso está anotado na ficha dessas escolas.

## Como atualizar

Os scripts são em Python 3 e não precisam de nenhuma biblioteca extra.

```
python3 scripts/atualizar_mapa.py --conferir   # mostra as mudanças sem gravar
python3 scripts/atualizar_mapa.py              # atualiza o mapa
```

O script baixa a folha mais recente e atualiza o `index.html`, onde fica o mapa inteiro, feito com [Leaflet](https://leafletjs.com/). Na primeira execução do mês, também baixa os alunos do SIGEDUC. Para baixar de novo antes disso, use `--alunos`.

Na pasta `dados/` ficam a última cópia da planilha, os números do SIGEDUC e o histórico de movimentações desde janeiro de 2026: entradas, saídas e mudanças de cargo ou de unidade. Dos afastamentos, só são guardados os que estão em curso, sem o tipo da licença.

<a href="https://carrancode.com.br/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="carimbo-carrancode/carranca-mini-escura.svg">
    <img src="carimbo-carrancode/carranca-mini-clara.svg" width="23" height="24" alt="">
  </picture>
  Entalhado por Carrancode
</a>
