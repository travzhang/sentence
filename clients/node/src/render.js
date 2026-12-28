/** @typedef {import('./client.js').Token} Token */
/** @typedef {{ lang: string, text: string, tokens: Token[] }} RenderInput */

/** 词性名称。标点 PUNCT、符号 SYM 和其他 X 不在表里，保持原样。 */
const LABELS = {
  NOUN: '名词',
  PROPN: '专有名词',
  PRON: '代词',
  NUM: '数词',
  VERB: '动词',
  AUX: '助动词',
  ADJ: '形容词',
  ADV: '副词',
  ADP: '介词/助词',
  PART: '小品词',
  CCONJ: '并列连词',
  SCONJ: '从属连词',
  DET: '限定词',
  INTJ: '感叹词',
}

/** 样式 → 使用它的词性，图例按这里的顺序显示。样式的外观在下面的 STYLE 里。 */
const GROUPS = {
  pill: ['NOUN', 'PROPN', 'PRON'],
  capsule: ['VERB'],
  wavy: ['ADJ'],
  leaf: ['ADV'],
  dashed: ['AUX'],
  dot: ['ADP', 'PART', 'CCONJ', 'SCONJ', 'DET'],
  'pill-green': ['NUM'],
  line: ['INTJ'],
}

const GROUP_BY_POS = Object.fromEntries(
  Object.entries(GROUPS).flatMap(([group, tags]) => tags.map((pos) => [pos, group])),
)

// 选择器都限定在 .sentence 内，嵌入其他页面时不影响原有样式。
// 底色用半透明色，浅色和深色背景下都能看清文字
const STYLE = `<style>
.sentence-text { font-size: 1.5rem; line-height: 2.2; white-space: pre-wrap; overflow-wrap: anywhere }
.sentence-legend { display: flex; flex-wrap: wrap; gap: .75rem 1.25rem; margin: 1.5rem 0 0; padding: 0; list-style: none; font-size: .875rem }
.sentence [data-style] { position: relative; margin: 0 .1em; word-break: keep-all; -webkit-box-decoration-break: clone; box-decoration-break: clone }
.sentence [data-style="pill"] { padding: .1em .25em; border-radius: .25em; background: rgb(250 176 72 / .5) }
.sentence [data-style="pill-green"] { padding: .1em .25em; border-radius: .25em; background: rgb(120 200 110 / .4) }
.sentence [data-style="capsule"] { padding: .05em .35em; border: 2px solid #2f73c4; border-radius: 1em; background: rgb(90 165 240 / .3) }
.sentence [data-style="leaf"] { padding: .05em .3em; border: 2px solid #7c4dc4; border-radius: .5em 0 .5em .5em; background: rgb(165 115 235 / .25) }
.sentence [data-style="leaf"]::after { content: ""; position: absolute; top: -5px; right: -5px; width: 7px; height: 7px; background: #7c4dc4; transform: rotate(45deg) }
.sentence [data-style="wavy"] { text-decoration: underline wavy #d42a55 2px; text-underline-offset: .3em; text-decoration-skip-ink: none }
.sentence [data-style="dashed"] { padding-bottom: .1em; border-bottom: 2px dashed #85888c }
.sentence [data-style="line"] { padding-bottom: .1em; border-bottom: 2px solid #d6409f }
.sentence [data-style="dot"]::after { content: ""; position: absolute; left: calc(50% - 2.5px); bottom: calc(-.1em - 5px); width: 5px; height: 5px; border-radius: 50%; background: #1f8a7d }
</style>`

const ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }

/** @param {string} value */
function escapeHtml(value) {
  return value.replace(/[&<>"']/g, (char) => ESCAPES[char])
}

/** @param {Token} token */
function renderToken(token) {
  const text = escapeHtml(token.text)
  if (!Object.hasOwn(LABELS, token.pos)) return text

  const details = [LABELS[token.pos]]
  if (token.lemma !== token.text) details.push(`原形: ${token.lemma}`)
  if (token.extra?.reading) details.push(`读音: ${token.extra.reading}`)
  return `<span data-style="${GROUP_BY_POS[token.pos]}" title="${escapeHtml(details.join(' · '))}">${text}</span>`
}

/** @param {Token[]} tokens */
function renderLegend(tokens) {
  const used = new Set(tokens.map((token) => token.pos))
  const items = Object.entries(GROUPS).flatMap(([group, tags]) => {
    const labels = tags.filter((pos) => used.has(pos)).map((pos) => LABELS[pos])
    return labels.length ? `<li><span data-style="${group}">${labels.join('、')}</span></li>` : []
  })
  return items.length ? `\n<ul class="sentence-legend" lang="zh-CN">${items.join('')}</ul>` : ''
}

/**
 * 生成可嵌入其他页面的片段，自带样式和图例。
 *
 * @param {RenderInput} input
 */
export function renderFragment({ lang, text, tokens }) {
  let html = ''
  let position = 0
  for (const token of tokens) {
    // token 之间的内容（空白）原样保留
    html += escapeHtml(text.slice(position, token.start)) + renderToken(token)
    position = token.end
  }
  html += escapeHtml(text.slice(position))

  return `${STYLE}
<div class="sentence">
<div class="sentence-text" lang="${escapeHtml(lang)}">${html}</div>${renderLegend(tokens)}
</div>`
}

/**
 * 生成完整的 HTML 页面。
 *
 * @param {RenderInput} input
 */
export function renderPage(input) {
  return `<!doctype html>
<html lang="${escapeHtml(input.lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escapeHtml(input.text.trim().split('\n')[0].slice(0, 60))}</title>
<style>
:root { color-scheme: light dark; background: Canvas; color: CanvasText }
body { max-width: 46rem; margin: 3rem auto; padding: 0 1.25rem; font-family: system-ui, sans-serif }
</style>
</head>
<body>
${renderFragment(input)}
</body>
</html>
`
}
