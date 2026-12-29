#!/usr/bin/env node
// Carimbo Carrancode, versão 2. Entalha a carranca de um projeto a partir do nome.
// Uso: node carranca.mjs "Nome do projeto" --boca "#1F6FEB" [--claro "#FFFFFF"] [--escuro "#121313"] [--saida pasta]
import { mkdirSync, writeFileSync, realpathSync } from 'node:fs';
import { join } from 'node:path';
import { deflateSync } from 'node:zlib';
import { fileURLToPath } from 'node:url';

export const INICIO = 'https://carrancode.com.br/';
export const VERMELHO = '#E5321B'; // a boca da marca, usada quando o projeto não tem cor própria

// Peças do rosto, numa grade de 160 por 160. Não mude: são elas que garantem o parentesco.
const OLHOS = [ // olho esquerdo; o direito é o espelho
  'M46 44H59L75 60 59 76H46L62 60Z', 'M44 46H58L76 70V78H66Z', 'M44 70 60 50 76 70V76H66L60 66 54 76H44Z',
  'M46 48H74V57H46ZM46 64H74V73H46Z', 'M46 46H74V74H46ZM55 55V65H65V55Z', 'M46 44H70V54H57V67H70V77H46Z', 'M44 56H76V67H44Z'];
const NARIZES = ['M73 80H87L96 94H86V90H74V94H64Z', 'M75 78H85V94H75Z', 'M66 84H76V94H66ZM84 84H94V94H84Z', 'M80 78 94 95H66Z'];
const BOCAS = [ // [boca, dentes]
  ['M42 102H118V134L108 144H52L42 134Z', 'M46 102H60L53 121ZM62 102H71V110H62ZM73 102H87V110H73ZM89 102H98V110H89ZM100 102H114L107 121ZM57 144 63.5 129 70 144ZM72 144V137H79V144ZM81 144V137H88V144ZM90 144 96.5 129 103 144Z'],
  ['M42 106H118V140H42Z', 'M42 106H54.7L48.3 122ZM54.7 106H67.3L61 122ZM67.3 106H80L73.7 122ZM80 106H92.7L86.3 122ZM92.7 106H105.3L99 122ZM105.3 106H118L111.7 122ZM48.3 140 54.7 126 61 140ZM61 140 67.3 126 73.7 140ZM73.7 140 80 126 86.3 140ZM86.3 140 92.7 126 99 140ZM99 140 105.3 126 111.7 140Z'],
  ['M42 102H118V142H42Z', 'M50 142V116H60V142ZM100 142V116H110V142ZM64 102H79V111H64ZM81 102H96V111H81Z'],
  ['M42 108H118V138H42Z', 'M44 110H57V122H44ZM59 110H72V122H59ZM74 110H86V122H74ZM88 110H101V122H88ZM103 110H116V122H103ZM44 124H57V136H44ZM59 124H72V136H59ZM74 124H86V136H74ZM88 124H101V136H88ZM103 124H116V136H103Z'],
  ['M54 102H106V142H54Z', 'M54 102H70L62 126ZM90 102H106L98 126ZM72 142V134H88V142Z']];
const TOPOS = ['', 'M36 30V-10H46V30ZM114 30V-10H124V30Z', 'M24 32V6H36V32ZM124 32V6H136V32Z'];
const JUBA_DA_MARCA = [24, 42, 34, 62, 54, 74, 66, 78, 64, 76, 58, 70];
// Peças da miniatura: menos linhas e traços mais grossos, para rostos com menos de 40 px.
const BOCAS_MINI = [
  ['M40 92H120V146H40Z', 'M44 92H68L56 120ZM92 92H116L104 120ZM66 146 80 122 94 146Z'],
  ['M40 96H120V142H40Z', 'M40 96H66.6L53.3 122ZM66.6 96H93.3L80 122ZM93.3 96H120L106.6 122Z'],
  ['M40 92H120V146H40Z', 'M52 146V114H66V146ZM94 146V114H108V146Z'],
  ['M38 92H122V146H38Z', 'M42 96H64V117H42ZM69 96H91V117H69ZM96 96H118V117H96ZM42 122H64V143H42ZM69 122H91V143H69ZM96 122H118V143H96Z'],
  ['M52 92H108V146H52Z', 'M52 92H74L63 122ZM86 92H108L97 122Z']];
const TOPOS_MINI = ['', 'M32 40V-10H46V40ZM114 40V-10H128V40Z', 'M12 40V4H28V40ZM132 40V4H148V40Z'];

/** Nome -> medidas do rosto. O mesmo nome dá sempre o mesmo resultado. */
export function esculpir(nome) {
  const letras = [...new Intl.Segmenter('pt', { granularity: 'grapheme' }).segment(String(nome).normalize('NFC').trim())]
    .map(x => x.segment).filter(c => c.trim()).slice(0, 24);
  const marca = !letras.length || letras.join('').toLowerCase() === 'carrancode';
  let h = 2166136261; // FNV-1a de 32 bits, uma letra por vez
  for (const c of letras) h = Math.imul(h ^ c.codePointAt(0), 16777619) >>> 0;
  const escolhe = (quantos, casa) => marca ? 0 : Math.floor(h / 7 ** casa) % quantos;
  const fonte = letras.length ? letras : [...'Carrancode'];
  const mini = [36, 60, 76, 60, 76, 60].map((largura, i) => {
    if (marca) return largura;
    const n = fonte[i % fonte.length].codePointAt(0);
    return i === 0 ? 24 + n % 16 : i === 1 ? 50 + (n * 3) % 20 : i === 5 ? 56 + n % 20 : 54 + (n * 7 + i * 11) % 26;
  });
  const juba = JUBA_DA_MARCA.map((largura, i) => {
    if (marca) return largura;
    const n = fonte[i % fonte.length].codePointAt(0);
    return i === 0 ? 18 + n % 16 : i === 1 ? 34 + (n * 3) % 20 : i === 11 ? 62 + n % 14 : 48 + (n * 7 + i * 11) % 31;
  });
  return { juba, mini, olho: escolhe(7, 1), nariz: escolhe(4, 2), boca: escolhe(5, 3), topo: escolhe(3, 4) };
}

// Espelha um caminho feito só de M, H, V, L e Z com coordenadas absolutas.
const espelhar = d => d.replace(/([MHVLZ])([^MHVLZ]*)/g, (_, cmd, resto) => {
  const n = (resto.match(/-?[\d.]+/g) || []).map(Number);
  if (cmd === 'H') return 'H' + (160 - n[0]);
  if (cmd === 'M' || cmd === 'L') return cmd + n.map((v, i) => i % 2 ? v : 160 - v).join(' ');
  return cmd + resto.trim();
});

/** Três caminhos. Olhos, nariz e dentes são furos (na boca em grade, os vãos): deixam passar o fundo, qualquer que seja ele. */
export function caminhos(nome) {
  const e = esculpir(nome), [boca, dentes] = BOCAS[e.boca];
  const juba = e.juba.map((w, i) => {
    const y = 2 + i * 13;
    if (i < 2) return `M${80 - w} ${y}H${80 + w}V${y + 10}H${80 - w}Z`;
    const lados = `M${80 - w} ${y}H40V${y + 10}H${80 - w}ZM120 ${y}H${80 + w}V${y + 10}H120Z`;
    return i === 11 ? lados + `M38 145H122V${y + 10}H38Z` : lados;
  }).join('') + TOPOS[e.topo];
  const grade = e.boca === 3; // boca toda de dentes: os dentes levam a cor, e o vão fica furado
  const rosto = 'M36 28H124V146H36Z' + OLHOS[e.olho] + espelhar(OLHOS[e.olho]) + NARIZES[e.nariz] + (grade ? boca : dentes);
  return { juba, rosto, boca: grade ? dentes : boca + dentes };
}

/** Os mesmos três caminhos, simplificados para tamanhos pequenos. */
export function caminhosMini(nome) {
  const e = esculpir(nome), [boca, dentes] = BOCAS_MINI[e.boca], grade = e.boca === 3;
  const juba = e.mini.map((w, i) => i === 0 ? `M${80 - w} 0H${80 + w}V22H${80 - w}Z`
    : `M${80 - w} ${i * 28}H40V${i * 28 + 20}H${80 - w}ZM120 ${i * 28}H${80 + w}V${i * 28 + 20}H120Z`).join('') + 'M32 148H128V160H32Z' + TOPOS_MINI[e.topo];
  // aumenta os olhos em volta do centro do rosto
  const cresce = d => d.replace(/([MHVLZ])([^MHVLZ]*)/g, (_, cmd, resto) => {
    const X = v => +(80 + (v - 80) * 1.12).toFixed(1), Y = v => +(54 + (v - 60) * 1.2).toFixed(1);
    let eixo = 0;
    return cmd + (resto.match(/-?[\d.]+/g) || []).map(Number).map(v => cmd === 'H' ? X(v) : cmd === 'V' ? Y(v) : eixo++ % 2 ? Y(v) : X(v)).join(' ');
  });
  const rosto = 'M32 20H128V150H32Z' + cresce(OLHOS[e.olho]) + cresce(espelhar(OLHOS[e.olho])) + (grade ? boca : dentes);
  return { juba, rosto, boca: grade ? dentes : boca + dentes };
}

/** SVG do rosto. Sem cores, usa a cor do texto em volta e a variável --carranca-boca. */
export function svg(nome, { tinta = 'currentColor', boca = `var(--carranca-boca, ${VERMELHO})`, atributos = '', mini = false } = {}) {
  const c = mini ? caminhosMini(nome) : caminhos(nome);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -12 160 ${mini ? 174 : 170}" ${atributos}><path fill="${tinta}" d="${c.juba}"/>`
    + `<path fill="${tinta}" fill-rule="evenodd" d="${c.rosto}"/><path class="selo-boca" fill="${boca}" fill-rule="evenodd" d="${c.boca}"/></svg>`;
}

// Cores: a boca precisa de contraste de 3 para 1 com o fundo. Se a cor do projeto não alcança, é escurecida ou clareada.
const rgb = c => {
  const m = /^#?([\da-f]{3}|[\da-f]{6})$/i.exec(String(c).trim());
  if (!m) throw new Error(`Cor inválida: ${c}. Use o formato #RRGGBB.`);
  const x = m[1].length === 3 ? [...m[1]].map(v => v + v).join('') : m[1];
  return [0, 2, 4].map(i => parseInt(x.slice(i, i + 2), 16));
};
const luz = c => rgb(c).map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)
  .reduce((s, v, i) => s + v * [.2126, .7152, .0722][i], 0);
export const contraste = (a, b) => { const [x, y] = [luz(a), luz(b)].sort((p, q) => q - p); return (x + .05) / (y + .05); };
export function corDaBoca(cor, fundo) {
  const alvo = contraste('#000000', fundo) > contraste('#FFFFFF', fundo) ? 0 : 255, base = rgb(cor);
  for (let k = 0; k <= 1.0001; k += .04) {
    const c = '#' + base.map(v => Math.round(v + (alvo - v) * k).toString(16).padStart(2, '0')).join('').toUpperCase();
    if (contraste(c, fundo) >= 3) return c;
  }
}

const crc32 = dados => {
  let c = -1;
  for (const b of dados) { c ^= b; for (let i = 0; i < 8; i++) c = c >>> 1 ^ (c & 1 && 0xEDB88320); }
  return ~c >>> 0;
};

/** PNG transparente, para e-mail e outros lugares que não aceitam SVG. */
export function png(nome, { tinta, boca, largura = 128, mini = false }) {
  const c = mini ? caminhosMini(nome) : caminhos(nome), alt = mini ? 174 : 170, k = largura / 160, H = Math.round(alt * k), A = 4;
  const poligonos = d => d.split('Z').filter(Boolean).map(t => {
    const p = []; let x = 0, y = 0;
    for (const [, cmd, resto] of t.matchAll(/([MHVL])([^MHVL]*)/g)) {
      const n = (resto.match(/-?[\d.]+/g) || []).map(Number);
      if (cmd === 'H') p.push([x = n[0], y]); else if (cmd === 'V') p.push([x, y = n[0]]);
      else for (let i = 0; i < n.length; i += 2) p.push([x = n[i], y = n[i + 1]]);
    }
    return p;
  });
  const cobre = (d, parImpar) => { // quanto de cada pixel o desenho ocupa
    const lista = poligonos(d), m = new Float32Array(largura * H);
    for (let l = 0; l < H * A; l++) {
      const y = (l + .5) / (k * A) - 12, linha = new Uint8Array(largura * A);
      for (const p of lista) {
        const cruza = [];
        p.forEach(([x1, y1], i) => { const [x2, y2] = p[(i + 1) % p.length]; if (y1 <= y !== y2 <= y) cruza.push(x1 + (y - y1) / (y2 - y1) * (x2 - x1)); });
        cruza.sort((a, b) => a - b);
        for (let i = 0; i + 1 < cruza.length; i += 2)
          for (let q = Math.max(0, Math.ceil(cruza[i] * k * A - .5)); q < Math.min(largura * A, cruza[i + 1] * k * A - .5); q++) linha[q] = parImpar ? linha[q] ^ 1 : 1;
      }
      const base = Math.floor(l / A) * largura;
      linha.forEach((v, q) => { m[base + Math.floor(q / A)] += v / (A * A); });
    }
    return m;
  };
  const a = cobre(c.juba, false), b = cobre(c.rosto, true), g = cobre(c.boca, true), T = rgb(tinta), B = rgb(boca);
  const dados = Buffer.alloc((largura * 4 + 1) * H);
  for (let y = 0; y < H; y++) for (let x = 0; x < largura; x++) {
    const i = y * largura + x, o = y * (largura * 4 + 1) + 1 + x * 4, t = Math.max(a[i], b[i]), total = g[i] + t * (1 - g[i]);
    for (let q = 0; q < 3; q++) dados[o + q] = total ? Math.round((B[q] * g[i] + T[q] * t * (1 - g[i])) / total) : 0;
    dados[o + 3] = Math.round(total * 255);
  }
  const bloco = (tipo, corpo) => {
    const t = Buffer.concat([Buffer.from(tipo), corpo]), n = Buffer.alloc(4), v = Buffer.alloc(4);
    n.writeUInt32BE(corpo.length); v.writeUInt32BE(crc32(t));
    return Buffer.concat([n, t, v]);
  };
  const cab = Buffer.alloc(13); cab.writeUInt32BE(largura, 0); cab.writeUInt32BE(H, 4); cab.set([8, 6, 0, 0, 0], 8);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), bloco('IHDR', cab), bloco('IDAT', deflateSync(dados)), bloco('IEND', Buffer.alloc(0))]);
}

export const FORMATOS = ['linha', 'icone', 'espia', 'mini', 'redondo', 'lateral', 'canto', 'cheio'];

/** HTML do carimbo em qualquer um dos FORMATOS. */
export function selo(nome, formato = 'linha') {
  if (!FORMATOS.includes(formato)) throw new Error(`Formato desconhecido: ${formato}. Use ${FORMATOS.join(', ')}.`);
  const limpo = String(nome).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const rosto = svg(nome, { mini: formato === 'mini' || formato === 'lateral', atributos: 'class="selo-rosto" aria-hidden="true" focusable="false"' });
  const abre = `<a class="selo-carrancode selo-${formato}" href="${INICIO}" referrerpolicy="no-referrer"`;
  if (formato === 'redondo') {
    const id = 'selo-volta-' + esculpir(nome).juba.join('');
    return `${abre} aria-label="Entalhado por Carrancode">${rosto}<svg class="selo-anel" viewBox="0 0 200 200" aria-hidden="true" focusable="false">`
      + `<path id="${id}" fill="none" d="M100 100m-82 0a82 82 0 1 1 164 0a82 82 0 1 1-164 0"/>`
      + `<text><textPath href="#${id}" textLength="505" lengthAdjust="spacing">Entalhado por Carrancode ; ${limpo} ; </textPath></text></svg></a>`;
  }
  const projeto = formato === 'cheio' ? `<span class="selo-projeto">${limpo}</span> ` : '';
  return `${abre}><span class="selo-janela">${rosto}</span><span class="selo-texto"><span class="selo-dentro">${projeto}`
    + `<span class="selo-frase">Entalhado por</span> <span class="selo-nome">Carrancode</span></span></span></a>`;
}

export const css = (claro, escuro) => `/* Carimbo Carrancode, versão 2. A tinta é a cor do texto em volta; a boca é a cor do projeto. */
:root { --carranca-boca: ${claro}; }
@media (prefers-color-scheme: dark) { :root { --carranca-boca: ${escuro}; } }
/* Se o projeto troca de tema por classe ou atributo, defina --carranca-boca ali e apague a linha acima. */

.selo-carrancode { display: inline-flex; align-items: center; gap: 12px; min-height: 44px; color: inherit; font: inherit; line-height: 1.25; text-align: left; text-decoration: none; vertical-align: middle; }
.selo-carrancode .selo-janela { flex: none; display: block; }
.selo-carrancode .selo-rosto { display: block; width: 45px; height: 48px; transition: transform .2s ease-out; }
.selo-carrancode .selo-dentro > span { display: block; white-space: nowrap; }
.selo-carrancode .selo-frase { font-size: 14px; }
.selo-carrancode .selo-nome { font-size: 17px; font-weight: 600; }
.selo-carrancode:hover .selo-nome { text-decoration: underline; text-underline-offset: 3px; }
.selo-carrancode:focus-visible { outline: 2px solid currentColor; outline-offset: 4px; }
.selo-carrancode:active .selo-rosto { transform: scale(.94); }

/* Ícone e canto: só o rosto. O texto se abre com o mouse ou com o foco. Sem mouse, ele se abre ao entrar na tela. */
.selo-icone, .selo-canto { gap: 0; }
.selo-icone .selo-texto, .selo-canto .selo-texto { display: grid; grid-template-columns: 1fr; }
.selo-icone .selo-dentro, .selo-canto .selo-dentro { min-width: 0; overflow: hidden; }
.selo-icone .selo-dentro > span, .selo-canto .selo-dentro > span { padding-left: 12px; }
/* Encostado à direita, acrescente a classe selo-direita: o rosto fica parado e o texto se abre para a esquerda. */
.selo-direita { flex-direction: row-reverse; text-align: right; }
.selo-direita .selo-dentro > span { padding: 0 12px 0 0; }

/* Espia: o rosto aparece só até os olhos e sobe com o mouse ou com o foco. Fica encostado na borda de baixo. */
.selo-espia { align-items: flex-end; }
.selo-espia .selo-janela { overflow: hidden; }
.selo-espia .selo-texto { padding-bottom: 4px; }

@media (hover: hover) {
  .selo-icone .selo-texto, .selo-canto .selo-texto { grid-template-columns: 0fr; transition: grid-template-columns .25s ease-out; }
  .selo-icone:is(:hover, :focus-visible) .selo-texto, .selo-canto:is(:hover, :focus-visible) .selo-texto { grid-template-columns: 1fr; }
  .selo-espia .selo-rosto { transform: translateY(44%); }
  .selo-espia .selo-texto { opacity: 0; transition: opacity .2s; }
  .selo-espia:is(:hover, :focus-visible) .selo-rosto { transform: none; }
  .selo-espia:is(:hover, :focus-visible) .selo-texto { opacity: 1; }
}
@media (hover: none) and (prefers-reduced-motion: no-preference) {
  @supports (animation-timeline: view()) {
    .selo-icone .selo-texto { animation: selo-abre linear both; animation-timeline: view(); animation-range: entry 20% entry 100%; }
    .selo-espia .selo-rosto { animation: selo-sobe linear both; animation-timeline: view(); animation-range: entry 20% entry 100%; }
  }
}
@keyframes selo-abre { from { grid-template-columns: 0fr; } to { grid-template-columns: 1fr; } }
@keyframes selo-sobe { from { transform: translateY(44%); } to { transform: none; } }

/* Mini: uma linha só, com o rosto simplificado. */
.selo-mini { gap: 8px; }
.selo-mini .selo-rosto { width: 22px; height: 24px; }
.selo-mini .selo-dentro > span { display: inline; font-size: 14px; }

/* Lateral: em pé, na margem da página. */
.selo-lateral { writing-mode: vertical-rl; gap: 10px; min-height: 0; min-width: 44px; justify-content: center; }
.selo-lateral .selo-rosto { width: 30px; height: 33px; }
.selo-lateral .selo-dentro > span { display: inline; font-size: 14px; }

/* Canto: para telas sem rodapé. Defina --selo-fundo com a cor de fundo da tela. */
.selo-canto { position: fixed; z-index: 5; right: max(12px, env(safe-area-inset-right)); bottom: max(12px, env(safe-area-inset-bottom)); flex-direction: row-reverse; text-align: right; padding: 8px; background: var(--selo-fundo, Canvas); }
.selo-canto .selo-rosto { width: 38px; height: 40px; }
.selo-canto .selo-dentro > span { padding: 0 12px 0 4px; }
/* Sem mouse, o texto do canto aparece por alguns segundos ao abrir a tela e se recolhe sozinho. */
@media (hover: none) { .selo-canto .selo-texto { grid-template-columns: 0fr; animation: selo-recolhe 4s ease-in-out; } .selo-canto:focus-visible .selo-texto { grid-template-columns: 1fr; } }
@keyframes selo-recolhe { 0%, 88% { grid-template-columns: 1fr; } 100% { grid-template-columns: 0fr; } }

/* Redondo: o carimbo de verdade, com o texto em volta. */
.selo-redondo { position: relative; width: 168px; height: 168px; justify-content: center; }
.selo-redondo .selo-rosto { width: 72px; height: 77px; }
.selo-redondo .selo-anel { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; transition: transform .9s cubic-bezier(.3, 0, .1, 1); }
.selo-redondo text { fill: currentColor; font-size: 17px; font-weight: 600; }
.selo-redondo:is(:hover, :focus-visible) .selo-anel { transform: rotate(180deg); }

/* Cheio: página Sobre, página de erro, tela de abertura. */
.selo-cheio { gap: 20px; }
.selo-cheio .selo-rosto { width: 113px; height: 120px; }
.selo-cheio .selo-dentro > span { white-space: normal; }
.selo-cheio .selo-projeto { font-size: 24px; font-weight: 600; margin-bottom: 8px; }

@media (prefers-reduced-motion: reduce) { .selo-carrancode, .selo-carrancode * { transition: none !important; } .selo-redondo .selo-anel { transform: none !important; } }
@media print {
  .selo-canto { position: static; }
  .selo-carrancode .selo-texto { display: block !important; opacity: 1 !important; }
  .selo-espia .selo-rosto { transform: none !important; }
  .selo-carrancode .selo-dentro::after { content: "carrancode.com.br"; display: block; font-size: 12px; }
  .selo-icone .selo-dentro::after { padding-left: 12px; }
}
`;

function principal(args) {
  const op = { claro: '#FFFFFF', escuro: '#121313', boca: VERMELHO, saida: 'carimbo-carrancode' }, soltos = [];
  for (let i = 0; i < args.length; i++) {
    const m = /^--(\w+)$/.exec(args[i]);
    if (!m) { soltos.push(args[i]); continue; }
    if (!(m[1] in op) || args[i + 1] === undefined) throw new Error(`Opção desconhecida ou sem valor: ${args[i]}`);
    op[m[1]] = args[++i];
  }
  const nome = soltos.join(' ').trim();
  if (!nome) throw new Error('Diga o nome do projeto: node carranca.mjs "Nome do projeto" --boca "#1F6FEB"');
  const claro = corDaBoca(op.boca, op.claro), escuro = corDaBoca(op.boca, op.escuro);
  const tinta = f => contraste('#121313', f) > contraste('#F3F4F2', f) ? '#121313' : '#F3F4F2';
  const arquivos = {
    ...Object.fromEntries(FORMATOS.map(f => [`selo-${f}.html`, selo(nome, f) + '\n'])), 'selo.css': css(claro, escuro),
    'carranca-clara.svg': svg(nome, { tinta: tinta(op.claro), boca: claro }) + '\n',
    'carranca-escura.svg': svg(nome, { tinta: tinta(op.escuro), boca: escuro }) + '\n',
    'carranca-uma-cor.svg': svg(nome, { tinta: '#000000', boca: '#000000' }) + '\n',
    'carranca-mini-clara.svg': svg(nome, { mini: true, tinta: tinta(op.claro), boca: claro }) + '\n',
    'carranca-mini-escura.svg': svg(nome, { mini: true, tinta: tinta(op.escuro), boca: escuro }) + '\n',
    'carranca-clara.png': png(nome, { tinta: tinta(op.claro), boca: claro, largura: 320 }),
    'carranca-escura.png': png(nome, { tinta: tinta(op.escuro), boca: escuro, largura: 320 }),
    'carranca-email.png': png(nome, { tinta: '#767676', boca: corDaBoca(op.boca, '#FFFFFF'), largura: 96 })
  };
  mkdirSync(op.saida, { recursive: true });
  for (const [a, t] of Object.entries(arquivos)) writeFileSync(join(op.saida, a), t);
  console.log(`Carranca de "${nome}" pronta em ${op.saida}/`);
  console.log(`Boca no fundo claro: ${claro}. Boca no fundo escuro: ${escuro}.`);
  console.log(JSON.stringify(esculpir(nome)));
}
if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try { principal(process.argv.slice(2)); } catch (e) { console.error(e.message); process.exit(1); }
}
