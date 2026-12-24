import {expect, test} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test('select by keyboard, follow a source and export evidence', async ({page}) => {
  await page.goto('/');
  await page.getByRole('button', {name: 'List', exact: true}).click();
  const harbor = page.getByRole('button', {name: 'Harbor Store', exact: true});
  await harbor.focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', {name: 'Harbor Store', exact: true})).toBeVisible();
  await expect(harbor).toBeFocused();
  await page.locator('.inspector [data-source]').click();
  await expect(page.getByRole('heading', {name: 'Corpus Registry', exact: true})).toBeFocused();
  await expect(page.locator('mark')).toBeVisible();
  const download = page.waitForEvent('download');
  await page.getByRole('button', {name: 'Export evidence'}).click();
  expect((await download).suggestedFilename()).toBe('nexusgraph-evidence.json');
});

test('zoom, pan, filter and expand the bounded canvas', async ({page}) => {
  await page.goto('/');
  const node = page.getByRole('button', {name: 'Beacon Gateway, Service'});
  await expect(node).toBeVisible();
  const prior = await node.boundingBox();
  await page.getByRole('button', {name:'Zoom in'}).click();
  await expect.poll(async () => (await node.boundingBox()).x).not.toBe(prior.x);
  await page.getByRole('button', {name:'Reset graph view'}).click();
  await expect.poll(async () => Math.round((await node.boundingBox()).x)).toBe(Math.round(prior.x));
  const stage = await page.locator('.graph-stage').boundingBox();
  await page.mouse.move(stage.x + 80, stage.y + stage.height - 35);
  await page.mouse.down();
  await page.mouse.move(stage.x + 148, stage.y + stage.height - 55, {steps: 5});
  await page.mouse.up();
  await expect.poll(async () => Math.round((await node.boundingBox()).x - prior.x)).toBe(68);
  await page.getByRole('combobox', {name:'Relationship filter'}).selectOption('OWNS');
  await expect(page.locator('.graph-overlay')).toContainText('relationships');
  await page.getByRole('button', {name:'Expand network'}).click();
  await expect(page.getByRole('button', {name:'Focus neighborhood'})).toBeVisible();
  await page.getByLabel('Find an entity', {exact:true}).fill('Harbor Store');
  await page.getByRole('button', {name:'Find',exact:true}).click();
  await expect(page.getByRole('heading', {name:'Harbor Store',exact:true})).toBeVisible();
});

test('follow the multi-hop chain and open the frozen conflict case', async ({page}) => {
  await page.goto('/#reasoning');
  await expect(page.getByText('West Basin', {exact:true})).toBeVisible();
  await page.getByRole('button', {name:'View path on graph'}).click();
  await expect(page.locator('.graph-overlay')).toContainText('3 entities · 2 relationships');
  await page.getByRole('link', {name:'Evaluation Bench'}).click();
  await expect(page.getByRole('row', {name:/Graph \+ text/})).toContainText('70.3%');
  await page.getByRole('button', {name:/Who owns Beacon Gateway during the disputed period/}).click();
  await expect(page.getByRole('heading', {name:'Temporal Atlas'})).toBeFocused();
  await expect(page.getByText('conflict', {exact:true})).toHaveCount(2);
  await page.getByLabel('Known on', {exact:true}).fill('2025-08-20');
  await expect(page.getByText('retracted', {exact:true})).toHaveCount(1);
  await expect(page.getByText('conflict', {exact:true})).toHaveCount(0);
});

for (const [width,height] of [[1920,1080],[1440,900],[1280,720],[1024,768],[390,844]]) {
  test('viewport ' + width + '×' + height, async ({page}) => {
    await page.setViewportSize({width,height});
    await page.goto('/');
    await expect(page.getByRole('heading',{name:'Knowledge Explorer'})).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    if (width === 390) {
      await page.getByRole('button',{name:'List',exact:true}).click();
      const results = await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze();
      expect(results.violations).toEqual([]);
    }
  });
}

test('desktop axe scan of all seven workspaces', async ({page}) => {
  for (const path of ['explorer','reasoning','temporal','extraction','corpus','retrieval','evaluation']) {
    await page.goto('/#' + path);
    await expect(page.locator('h1')).toBeVisible();
    const results = await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze();
    expect(results.violations, path).toEqual([]);
  }
});
