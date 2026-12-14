#!/usr/bin/env node
// src/articles/*.md の `@[html-embed](figures/…/x.html)` の行を、
// その HTML を入れた html-embed コードブロックに置き換えて articles/ に書き出す。
// 使い方: node scripts/embed-figures.mjs [--check] [--watch] [--force] [slug...]
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, readdirSync, watch, writeFileSync } from 'node:fs'
import { join } from 'node:path'

const SRC = 'src'
const OUT = 'articles'
const LIMIT = 50 * 1024 // Zenn の上限（埋め込み 1 つあたり）
const PLACEHOLDER = /^@\[html-embed\]\((.+)\)\s*$/
const MARK = /\n<!-- generated: (\S+) sha256:([0-9a-f]{64})（直接編集しない） -->\n$/

const flags = new Set(process.argv.slice(2).filter((a) => a.startsWith('--')))
const slugs = process.argv.slice(2).filter((a) => !a.startsWith('--'))
const sha = (s) => createHash('sha256').update(s).digest('hex')

function render(srcPath) {
  let fence = null
  const lines = readFileSync(srcPath, 'utf8').split('\n').map((line, i) => {
    const f = line.match(/^(`{3,}|~{3,})/)
    if (f) fence = fence === null ? f[1] : line.trim() === fence ? null : fence
    const m = fence === null && line.match(PLACEHOLDER)
    if (!m) return line
    const figPath = join(SRC, m[1])
    if (!existsSync(figPath)) throw new Error(`${srcPath}:${i + 1}: ${figPath} がありません`)
    const html = readFileSync(figPath, 'utf8').trimEnd()
    if (html.includes('```')) throw new Error(`${figPath}: \`\`\` を含むので埋め込めません`)
    if (Buffer.byteLength(html) > LIMIT) throw new Error(`${figPath}: 50KB を超えています`)
    return '```html-embed\n' + html + '\n```'
  })
  const body = lines.join('\n').trimEnd() + '\n'
  return body + `\n<!-- generated: ${srcPath} sha256:${sha(body)}（直接編集しない） -->\n`
}

function build(slug) {
  const srcPath = join(SRC, 'articles', `${slug}.md`)
  const outPath = join(OUT, `${slug}.md`)
  const next = render(srcPath)
  const prev = existsSync(outPath) ? readFileSync(outPath, 'utf8') : null
  if (prev === next) return true
  if (flags.has('--check')) {
    console.error(`古い: ${outPath}`)
    return false
  }
  if (prev !== null && !flags.has('--force')) {
    const m = prev.match(MARK)
    if (!m || sha(prev.slice(0, m.index)) !== m[2]) {
      console.error(`中止: ${outPath} は手で編集されています。${srcPath} に移してから --force を付けてください`)
      return false
    }
  }
  writeFileSync(outPath, next)
  console.log(`書き出し: ${outPath}`)
  return true
}

function all() {
  const dir = join(SRC, 'articles')
  const list = slugs.length ? slugs : readdirSync(dir).filter((f) => f.endsWith('.md')).map((f) => f.slice(0, -3))
  let ok = true
  for (const s of list) {
    try {
      ok = build(s) && ok
    } catch (e) {
      console.error(e.message)
      ok = false
    }
  }
  return ok
}

const ok = all()
if (flags.has('--watch')) {
  let t
  watch(SRC, { recursive: true }, () => {
    clearTimeout(t)
    t = setTimeout(all, 100)
  })
  console.log(`${SRC}/ を監視中（Ctrl+C で終了）`)
} else process.exit(ok ? 0 : 1)
