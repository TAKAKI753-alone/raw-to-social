#!/usr/bin/env node
/**
 * Repository consistency check (no Python needed). Also runs as `prepack`.
 * Exits non-zero on the first problem.
 */
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs'
import { dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const errors = []
const ok = (condition, message) => {
  if (!condition) errors.push(message)
}
const read = (rel) => readFileSync(join(root, rel), 'utf8')

const pkg = JSON.parse(read('package.json'))
ok(/^[a-z0-9][a-z0-9._-]*$/.test(pkg.name), 'package.json name must be a valid lowercase npm name')
ok(pkg.type === 'module', 'package.json must set "type": "module"')
ok(pkg.dsh?.bundle?.patch, 'package.json must declare dsh.bundle.patch')
ok(existsSync(join(root, pkg.main)), `main entry missing: ${pkg.main}`)

const patchPath = pkg.dsh?.bundle?.patch
if (patchPath) {
  ok(existsSync(join(root, patchPath)), `dsh.bundle.patch missing: ${patchPath}`)
  const patch = read(patchPath)
  const entry = new RegExp(`name:\\s*['"]?${pkg.name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}['"]?`)
  ok(entry.test(patch), `cordis patch must insert an entry whose name equals package name ${pkg.name}`)
}

const skill = read('assets/raw-to-social/SKILL.md')
const fm = skill.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?/)
ok(Boolean(fm), 'SKILL.md is missing YAML frontmatter')
if (fm) {
  const name = fm[1].match(/^name:\s*(.+)$/m)?.[1]?.trim().replace(/^['"]|['"]$/g, '')
  const desc = fm[1].match(/^description:\s*(.+)$/m)?.[1]?.trim().replace(/^['"]|['"]$/g, '')
  ok(name === 'raw-to-social', `SKILL.md name must be raw-to-social (got ${name})`)
  ok(/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(name || ''), 'SKILL.md name must be kebab-case')
  ok(Boolean(desc), 'SKILL.md description is missing')
  const lib = read('lib/index.js')
  const libDesc = lib.match(/const DESCRIPTION =\s*'([^']+)'/)?.[1]
  ok(desc === libDesc, 'lib/index.js DESCRIPTION must equal the SKILL.md frontmatter description')
}

for (const file of [
  'assets/raw-to-social/scripts/raw_to_social.py',
  'assets/raw-to-social/requirements.txt',
  'assets/raw-to-social/references/pipeline.md',
  'assets/raw-to-social/references/platforms.md',
  'README.md',
  'README.zh.md',
  'LICENSE',
  'screenshots.json',
  'assets/social-preview.png',
  'assets/icon-512.png',
]) {
  ok(existsSync(join(root, file)), `required file missing: ${file}`)
}

function walk(dir, base = dir) {
  const out = []
  for (const entry of readdirSync(dir).sort()) {
    if (entry === '__pycache__' || entry.endsWith('.pyc') || entry === '.DS_Store') continue
    const full = join(dir, entry)
    if (statSync(full).isDirectory()) out.push(...walk(full, base))
    else out.push(relative(base, full).replaceAll('\\', '/'))
  }
  return out
}

function hashFiles(dir) {
  const map = new Map()
  for (const rel of walk(dir)) {
    const h = createHash('sha256').update(readFileSync(join(dir, rel))).digest('hex')
    map.set(rel, h)
  }
  return map
}

const srcDir = join(root, 'assets', 'raw-to-social')
const copyDir = join(root, '.agents', 'skills', 'raw-to-social')
ok(existsSync(copyDir), '.agents/skills/raw-to-social is missing; run `npm run sync`')
if (existsSync(copyDir)) {
  const a = hashFiles(srcDir)
  const b = hashFiles(copyDir)
  for (const [rel, h] of a) ok(b.get(rel) === h, `skill mirror differs: .agents/skills/raw-to-social/${rel} (run npm run sync)`)
  for (const rel of b.keys()) ok(a.has(rel), `extra file in mirror: .agents/skills/raw-to-social/${rel} (run npm run sync)`)
}

if (errors.length) {
  console.error('raw-to-social check failed:')
  for (const e of errors) console.error(` - ${e}`)
  process.exit(1)
}
console.log(`raw-to-social check OK — ${pkg.name}@${pkg.version}`)
