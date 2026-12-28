// 把 sentences/<语言>.txt 生成为 dist/<语言>.html
// 用法：npm run build [-- 语言...]，不写语言时生成全部
import { mkdir, readdir, readFile, writeFile } from 'node:fs/promises'
import { join, parse, relative } from 'node:path'

import { generateHtml } from '../src/index.js'

const root = join(import.meta.dirname, '..')
const inputDir = join(root, 'sentences')
const outputDir = join(root, 'dist')

async function build(lang) {
  const text = (await readFile(join(inputDir, `${lang}.txt`), 'utf8')).trimEnd()
  const output = join(outputDir, `${lang}.html`)
  await writeFile(output, await generateHtml({ lang, text }))
  return relative(process.cwd(), output)
}

const available = (await readdir(inputDir))
  .filter((file) => file.endsWith('.txt'))
  .map((file) => parse(file).name)
const langs = process.argv.length > 2 ? process.argv.slice(2) : available

await mkdir(outputDir, { recursive: true })
for (const lang of langs) {
  // 某个语言失败时继续处理其他语言，例如服务没有启用它
  try {
    if (!available.includes(lang)) throw new Error(`找不到 sentences/${lang}.txt`)
    console.log(`✓ ${await build(lang)}`)
  } catch (error) {
    console.error(`✗ ${lang}: ${error.message}`)
    process.exitCode = 1
  }
}
