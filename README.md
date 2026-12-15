# Mapa dos secretários escolares da rede municipal de Petrolina

Mapa interativo das 252 unidades da rede municipal de ensino de Petrolina (PE), mostrando quais têm secretário(a) escolar lotado e quais não têm, agrupadas por setor (Sede, Irrigados, Bebedouro, Massangano e demais).

**Ver o mapa:** https://simoaweb.github.io/mapa-secretarios-petrolina/

## Fontes (dados públicos)

- **Lotação dos secretários:** lista de secretários(as) escolares da Secretaria Executiva de Recursos Humanos (SERH), atualizada em 12/11/2026, divulgada pela SEDUCE Petrolina.
- **Unidades escolares:** lista de unidades escolares divulgada pela SEDUCE Petrolina.
- **Servidores:** [Portal da Transparência da SEDUCE Petrolina](https://seceducacaopetrolina-pe.portaltp.com.br/).
- **Localização das unidades:** mapa "Rede Municipal de Petrolina" (Google My Maps).
- **Ruas e estradas:** © colaboradores do [OpenStreetMap](https://www.openstreetmap.org/copyright), licença ODbL, extraídas em 15/12/2026.
- **Limites municipais:** IBGE, via [geodata-br](https://github.com/tbrugz/geodata-br).
- **Rio São Francisco:** [Natural Earth](https://www.naturalearthdata.com/).

## Como as zonas foram desenhadas

As áreas coloridas não são limites oficiais. Cada setor cobre a parte do território mais próxima das suas unidades (diagrama de Voronoi recortado pelo limite do município).

## Arquivos

- `index.html`: o mapa completo, em um único arquivo (usa a biblioteca [Leaflet](https://leafletjs.com/)).
