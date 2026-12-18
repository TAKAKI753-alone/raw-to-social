#!/usr/bin/env node
/**
 * Mirror the canonical skill (assets/raw-to-social) into .agents/skills/raw-to-social
 * so the repository also works as a plain SKILL.md bundle (`npx skills add`, copy to
 * ~/.dsh/skills, ~/.claude/skills, etc.). The DSH plugin itself reads assets/ directly.
 */
import { cpSync, existsSync, readdirSync, rmSync, statSync } from 'node:fs'
import { dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const src = join(root, 'assets', 'raw-to-social')
const dst = join(root, '.agents', 'skills', 'raw-to-social')

if (!existsSync(join(src, 'SKILL.md'))) {
  console.error(`Source skill not found: ${join(src, 'SKILL.md')}`)
  process.exit(1)
}

rmSync(dst, { recursive: true, force: true })
cpSync(src, dst, {
  recursive: true,
  filter(source) {
    const rel = relative(src, source)
    if (!rel) return true
    if (rel.split(/[\\/]/).some((part) => part === '__pycache__' || part === '.DS_Store')) return false
    if (/\.py[co]$/i.test(source)) return false
    return true
  },
})

function count(dir) {
  let n = 0
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry)
    n += statSync(full).isDirectory() ? count(full) : 1
  }
  return n
}

console.log(`Synced ${relative(root, src)} -> ${relative(root, dst)} (${count(dst)} files)`)
