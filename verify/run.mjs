import { launch } from './chromium.mjs';
import { features } from './checks.mjs';

if (process.env.ORCHESTRA_TEST_VM !== '1') throw Error('Requires a dedicated disposable browser test VM');
const [name, proof] = process.argv.slice(2);
const browser = await launch();
try {
  for (const id of name === 'all' ? Object.keys(features) : [name]) {
    try {
      await features[id].check(browser);
      if (proof) console.log('PNG', id, await browser.screenshot());
      console.log('PASS', id);
    } catch (e) {
      console.log('FAIL', id, e.message.split('\n')[0]);
      process.exitCode = 1;
      const image = await browser.screenshot().catch(() => null);
      if (image) console.log('PNG',id,image);
      break;
    }
  }
} finally {
  await browser.close();
}
