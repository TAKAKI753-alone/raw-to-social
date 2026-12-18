#!/usr/bin/env node
/**
 * Replace the OWNER placeholder with a GitHub username or organization.
 * Usage: node scripts/set-owner.mjs <github-owner>
 */
import { readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const owner = process.argv[2]
if (!owner || !/^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$/.test(owner)) {
  console.error('Usage: node scripts/set-owner.mjs <github-owner>')
  console.error('GitHub logins are 1-39 letters, digits or hyphens, with no leading/trailing hyphen.')
  process.exit(1)
}

const skipDirs = new Set(['.git', 'node_modules', 'select', 'qa', '__pycache__', '.venv', 'venv'])
const binaryExt = /\.(png|jpe?g|webp|gif|ico|zip|tgz|gz|pdf|woff2?|ttf|otf|mp4|mov)$/i
const skipFiles = new Set(['scripts/set-owner.mjs'])

function walk(dir, out = []) {
  for (const entry of readdirSync(dir)) {
    if (skipDirs.has(entry)) continue
    const full = join(dir, entry)
    const rel = relative(root, full).replaceAll('\\', '/')
    if (statSync(full).isDirectory()) walk(full, out)
    else if (!binaryExt.test(entry) && !skipFiles.has(rel) && !rel.startsWith('tests/tmp/')) out.push(full)
  }
  return out
}

let changed = 0
for (const file of walk(root)) {
  const before = readFileSync(file, 'utf8')
  if (!before.includes('OWNER')) continue
  const after = before.replaceAll('OWNER', owner)
  if (after !== before) {
    writeFileSync(file, after)
    changed += 1
    console.log('updated', relative(root, file))
  }
}
console.log(`Replaced OWNER with "${owner}" in ${changed} file(s).`)
