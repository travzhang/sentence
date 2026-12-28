import assert from 'node:assert/strict'
import { once } from 'node:events'
import { createServer } from 'node:http'
import { text as readAll } from 'node:stream/consumers'
import { test } from 'node:test'

import { generateHtml, renderFragment, renderPage, tokenize } from '../src/index.js'

/** 启动一个返回固定响应的假服务。 */
async function fakeService(t, status, body) {
  const requests = []
  const server = createServer(async (req, res) => {
    requests.push({ url: req.url, body: JSON.parse(await readAll(req)) })
    res.writeHead(status).end(typeof body === 'string' ? body : JSON.stringify(body))
  })
  server.listen(0, '127.0.0.1')
  await once(server, 'listening')
  t.after(() => server.close())
  return { baseUrl: `http://127.0.0.1:${server.address().port}`, requests }
}

function token(text, start, pos, rest = {}) {
  return { text, start, end: start + text.length, lemma: text, pos, rawPos: [pos], ...rest }
}

test('按词性加样式，保留空白、标点和 emoji', () => {
  const html = renderFragment({
    lang: 'en',
    text: ' So 😀\nhappy.',
    tokens: [token('So', 1, 'ADV'), token('😀', 4, 'SYM'), token('happy', 7, 'ADJ'), token('.', 12, 'PUNCT')],
  })
  assert.ok(
    html.includes(
      '<div class="sentence-text" lang="en"> <span data-style="leaf" title="副词">So</span> ' +
        '😀\n<span data-style="wavy" title="形容词">happy</span>.</div>',
    ),
    html,
  )
})

test('悬停提示包含原形和读音', () => {
  const html = renderFragment({
    lang: 'ja',
    text: '行き',
    tokens: [token('行き', 0, 'VERB', { lemma: '行く', extra: { reading: 'イキ' } })],
  })
  assert.ok(html.includes('title="动词 · 原形: 行く · 读音: イキ"'))
})

test('图例只列出用到的词性，同一样式合并', () => {
  const html = renderFragment({
    lang: 'zh',
    text: '我猫',
    tokens: [token('我', 0, 'PRON'), token('猫', 1, 'NOUN')],
  })
  assert.match(html, /<ul class="sentence-legend"[^>]*><li><span data-style="pill">名词、代词<\/span><\/li><\/ul>/)
})

test('转义原文里的 HTML', () => {
  const text = '<script>"&\''
  const page = renderPage({
    lang: 'en',
    text,
    tokens: [token(text, 0, 'NOUN', { lemma: '"><img>' })],
  })
  assert.ok(!page.includes('<script>'))
  assert.ok(!page.includes('<img>'))
  assert.ok(page.includes('&lt;script&gt;&quot;&amp;&#39;'))
})

test('generateHtml 发送请求并返回完整页面或片段', async (t) => {
  const { baseUrl, requests } = await fakeService(t, 200, {
    results: [{ tokens: [token('猫', 0, 'NOUN')] }],
  })
  const input = { lang: 'ja', text: '猫', baseUrl: `${baseUrl}/`, options: { mode: 'A' } }
  assert.match(await generateHtml(input), /^<!doctype html>/)
  assert.match(await generateHtml({ ...input, fragment: true }), /^<style>/)
  assert.deepEqual(requests[0], {
    url: '/v1/tokenize',
    body: { lang: 'ja', texts: ['猫'], options: { mode: 'A' } },
  })
})

test('服务返回的错误原样抛出', async (t) => {
  const { baseUrl } = await fakeService(t, 400, { error: '语言未启用: ko' })
  await assert.rejects(tokenize({ lang: 'ko', texts: ['a'], baseUrl }), { message: '语言未启用: ko' })
})

test('响应不是 JSON 或连不上服务时给出明确提示', async (t) => {
  const { baseUrl } = await fakeService(t, 502, '<html>')
  await assert.rejects(tokenize({ lang: 'en', texts: ['a'], baseUrl }), /HTTP 502/)
  await assert.rejects(
    tokenize({ lang: 'en', texts: ['a'], baseUrl: 'http://127.0.0.1:1' }),
    /无法连接分词服务: http:\/\/127\.0\.0\.1:1/,
  )
})
