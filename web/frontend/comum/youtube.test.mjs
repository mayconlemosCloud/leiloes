import assert from 'node:assert/strict';
import test from 'node:test';

import { idDoYoutube, linkDoPlayer } from './youtube.js';

test('id em todos os formatos de link', () => {
  for (const l of ['https://www.youtube.com/watch?v=2NONFpEFknM', 'https://youtu.be/2NONFpEFknM', 'https://www.youtube.com/live/2NONFpEFknM?si=x',
                   'https://www.youtube.com/embed/2NONFpEFknM', 'https://m.youtube.com/watch?v=2NONFpEFknM&t=3600s', '2NONFpEFknM']) {
    assert.equal(idDoYoutube(l), '2NONFpEFknM', l);
  }
});

test('link que não é do YouTube', () => {
  assert.equal(idDoYoutube('https://exemplo.com/watch?v=2NONFpEFknM'), null);
  assert.equal(idDoYoutube('qualquer coisa'), null);
});

test('player embutido com início', () => {
  assert.equal(linkDoPlayer('https://www.youtube.com/watch?v=2NONFpEFknM&t=3600s'),
    'https://www.youtube.com/embed/2NONFpEFknM?autoplay=1&mute=1&playsinline=1&rel=0&start=3600');
  assert.equal(linkDoPlayer('x'), null);
});
