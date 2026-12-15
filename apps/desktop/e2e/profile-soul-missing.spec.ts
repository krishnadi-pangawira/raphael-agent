import fs from 'node:fs'
import path from 'node:path'

import { writeMockProviderConfig } from '../../../tests-js/scripts/mock-provider-config'

import { setupMockBackend, waitForAppReady } from './fixtures'
import { expect, test } from './test'

test('both persona editors explain a missing override and save it without changing personality config', async () => {
  test.setTimeout(180_000)
  const fixture = await setupMockBackend()
  const { page, sandbox, mockUrl } = fixture
  const profileName = 'soul-test'
  const profileHome = path.join(sandbox.raphaelHome, 'profiles', profileName)
  fs.mkdirSync(profileHome, { recursive: true })
  writeMockProviderConfig(profileHome, mockUrl, undefined, 'personalities:\n  helper: "Keep answers brief."')
  const configPath = path.join(profileHome, 'config.yaml')
  const config = fs.readFileSync(configPath, 'utf8')
  const personaPath = path.join(profileHome, 'persona.py')
  const missing = /No persona\.py override yet/

  try {
    await waitForAppReady(fixture, 120_000)
    await page.getByRole('button', { name: 'Manage profiles…' }).click()
    await page.locator(`[data-panel-row="${profileName}"] [data-slot="row-button"]`).click()
    await expect(page.locator('.cm-content')).toBeVisible()

    // Raphael never seeds a persona: the editor shows the packaged identity and says it is not
    // this profile's own yet. Opening it must not create a file.
    expect(fs.existsSync(personaPath)).toBe(false)
    await page.locator('[data-panel-row="default"] [data-slot="row-button"]').click()
    await page.locator(`[data-panel-row="${profileName}"] [data-slot="row-button"]`).click()
    await expect(page.locator('.cm-content')).toBeVisible()
    expect(fs.existsSync(personaPath)).toBe(false)
    await expect(page.getByText(missing)).toBeVisible()
    await page.screenshot({ path: test.info().outputPath('missing-persona.png') })

    // Dismiss without saving: the sidebar editor must report the same state,
    // not silently create a file merely because either editor was opened.
    await page.getByRole('button', { name: 'Close profiles' }).click()
    const square = page.locator('[data-slot="profile-rail"]').getByRole('button', { name: profileName, exact: true })
    await square.click({ button: 'right' })
    await page.getByRole('menuitem', { name: 'Edit persona.py…' }).click()
    const dialog = page.getByRole('dialog')
    await expect(dialog.getByText(missing)).toBeVisible()
    expect(fs.existsSync(personaPath)).toBe(false)
    await page.screenshot({ path: test.info().outputPath('missing-persona-dialog.png') })

    const instructions = '# Soul test\n\nGive concise answers.'
    await dialog.locator('.cm-content').fill(instructions)
    await dialog.getByRole('button', { name: 'Save persona' }).click()
    await expect(dialog).toBeHidden()
    // The editor writes the identity block of persona.py, not a SOUL.md.
    const written = fs.readFileSync(personaPath, 'utf8')
    expect(written).toContain('RAPHAEL_IDENTITY =')
    expect(written).toContain('Give concise answers.')
    expect(fs.existsSync(path.join(profileHome, 'SOUL.md'))).toBe(false)
    expect(fs.readFileSync(configPath, 'utf8')).toBe(config)

    await page.getByRole('button', { name: 'Manage profiles…' }).click()
    await page.locator(`[data-panel-row="${profileName}"] [data-slot="row-button"]`).click()
    await expect(page.locator('.cm-content')).toContainText('Give concise answers.')
    await expect(page.getByText(missing)).toHaveCount(0)
  } finally {
    await fixture.cleanup()
  }
})
