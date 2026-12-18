/**
 * Bundled `raw-to-social` skill provider for DeepSeek Harness.
 *
 * The plugin ships one skill and registers it on `ctx.skills`; it does not
 * patch the DSH core. Remove the bundle from the profile to uninstall.
 */

import { readFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'

const PROVIDER_NAME = 'raw-to-social'
const SKILL_DIR_URL = new URL('../assets/raw-to-social/', import.meta.url)
const SKILL_BODY_URL = new URL('SKILL.md', SKILL_DIR_URL)
const RESOURCE_BASE = {
  kind: 'directory',
  path: fileURLToPath(SKILL_DIR_URL),
}

// Must stay in sync with the frontmatter of assets/raw-to-social/SKILL.md;
// tests/frontmatter.test.mjs and scripts/check.mjs enforce this.
const DESCRIPTION =
  'Convert, resize and compress large RAW photos to social-media-ready JPEGs. Use when a photographer wants to export selected Sony ARW (or TIFF-based RAW with a full-size embedded JPEG) for WeChat, Weibo, Xiaohongshu, Instagram or X: 2048 px long edge, JPEG q92 4:4:4, embedded sRGB, light sharpening, EXIF/GPS stripped, originals untouched, output in select/. Optional 4:5/3:4 crops. Not a RAW developer; no tone edits or highlight recovery.'
const INVOCATION = { modelInvocable: true, userInvocable: true }
// Matches BUNDLED_SKILL_RANK in @deepseek-ai/dsh-skill. Hard-coded so this
// plugin has no runtime or peer dependencies and installs without a build step.
const BUNDLED_SKILL_RANK = 600

const CANDIDATE = {
  name: PROVIDER_NAME,
  description: DESCRIPTION,
  invocation: INVOCATION,
  provider: PROVIDER_NAME,
  source: 'bundled',
  resourceBase: RESOURCE_BASE,
  rank: BUNDLED_SKILL_RANK,
  locator: SKILL_BODY_URL,
}

const provider = {
  name: PROVIDER_NAME,
  list: () => Promise.resolve([CANDIDATE]),
  async get() {
    return {
      name: CANDIDATE.name,
      description: CANDIDATE.description,
      invocation: CANDIDATE.invocation,
      provider: CANDIDATE.provider,
      source: CANDIDATE.source,
      resourceBase: RESOURCE_BASE,
      content: await readFile(SKILL_BODY_URL, 'utf8'),
    }
  },
}

/** Cordis plugin name. */
export const name = 'skill-raw-to-social'
/** Service required by the bundled skill provider. */
export const inject = ['skills']

/**
 * Register the bundled skill provider on `ctx.skills`.
 * @param {import('@deepseek-ai/cordis').Context & { skills: { registerProvider: Function } }} ctx
 */
export function apply(ctx) {
  ctx.skills.registerProvider(() => provider)
}

export { DESCRIPTION, PROVIDER_NAME, RESOURCE_BASE }
