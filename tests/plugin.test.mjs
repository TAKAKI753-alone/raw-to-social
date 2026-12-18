import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'

import { apply, DESCRIPTION, inject, name, PROVIDER_NAME, RESOURCE_BASE } from '../lib/index.js'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const skillPath = join(root, 'assets', 'raw-to-social', 'SKILL.md')

function frontmatter(text) {
  const match = text.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?/)
  assert.ok(match, 'SKILL.md must have YAML frontmatter')
  return match[1]
}

test('the plugin registers exactly one bundled skill on ctx.skills', async () => {
  let registered
  const ctx = {
    skills: {
      registerProvider(factory) {
        registered = factory()
      },
    },
  }
  apply(ctx)
  assert.ok(registered, 'registerProvider should receive a provider factory')
  assert.equal(registered.name, PROVIDER_NAME)
  assert.equal(PROVIDER_NAME, 'raw-to-social')

  const list = await registered.list()
  assert.equal(list.length, 1)
  const candidate = list[0]
  assert.equal(candidate.name, 'raw-to-social')
  assert.equal(candidate.provider, PROVIDER_NAME)
  assert.equal(candidate.source, 'bundled')
  assert.equal(candidate.rank, 600)
  assert.deepEqual(candidate.invocation, { modelInvocable: true, userInvocable: true })
  assert.equal(candidate.description, DESCRIPTION)
  assert.equal(candidate.resourceBase.path, RESOURCE_BASE.path)
  assert.equal(candidate.resourceBase.kind, 'directory')

  const definition = await registered.get(candidate)
  assert.equal(definition.name, 'raw-to-social')
  assert.equal(definition.description, DESCRIPTION)
  assert.equal(definition.resourceBase.path, RESOURCE_BASE.path, 'get() must carry resourceBase for scripts/references to resolve')
  assert.equal(definition.resourceBase.kind, 'directory')
  assert.ok(DESCRIPTION.length <= 500, 'skill description must fit the 500-char DSH catalog slot')
  assert.match(definition.content, /^---\r?\nname: raw-to-social\r?\n/)
  assert.match(definition.content, /## Workflow/)
  assert.match(definition.content, /select\//)
})

test('plugin metadata and Cordis patch are valid', () => {
  const pkg = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'))
  assert.equal(pkg.name, 'dsh-skill-raw-to-social')
  assert.equal(pkg.type, 'module')
  assert.equal(pkg.dsh.bundle.patch, './cordis.patch.yml')
  assert.equal(name, 'skill-raw-to-social')
  assert.deepEqual(inject, ['skills'])
  assert.ok(existsSync(join(root, pkg.dsh.bundle.patch)))
  const patch = readFileSync(join(root, pkg.dsh.bundle.patch), 'utf8')
  assert.match(patch, /id:\s*skill-raw-to-social/)
  assert.match(patch, /name:\s*['"]dsh-skill-raw-to-social['"]/)
})

test('SKILL.md frontmatter is the single source of truth for the description', () => {
  const text = readFileSync(skillPath, 'utf8')
  const fm = frontmatter(text)
  const nameMatch = fm.match(/^name:\s*(.+)$/m)
  const descMatch = fm.match(/^description:\s*(.+)$/m)
  assert.ok(nameMatch && descMatch, 'name and description are required')
  assert.equal(nameMatch[1].trim(), 'raw-to-social')
  assert.equal(descMatch[1].trim().replace(/^['"]|['"]$/g, ''), DESCRIPTION)
  assert.equal(DESCRIPTION.length > 300, true)
})

test('the skill bundle ships the CLI and references', () => {
  for (const rel of [
    'assets/raw-to-social/scripts/raw_to_social.py',
    'assets/raw-to-social/requirements.txt',
    'assets/raw-to-social/references/pipeline.md',
    'assets/raw-to-social/references/platforms.md',
    '.agents/skills/raw-to-social/SKILL.md',
    '.claude-plugin/plugin.json',
    '.claude-plugin/marketplace.json',
  ]) {
    assert.ok(existsSync(join(root, rel)), `missing ${rel}`)
  }
  const cli = readFileSync(join(root, 'assets/raw-to-social/scripts/raw_to_social.py'), 'utf8')
  assert.match(cli, /def main\(/)
  assert.match(cli, /--aspect/)
})
