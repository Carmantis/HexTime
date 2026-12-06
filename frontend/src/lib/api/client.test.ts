import { describe, expect, it } from 'vitest';

import { filenameFrom, query } from './client';

describe('filenameFrom', () => {
  it('reads the name the backend suggested', () => {
    expect(
      filenameFrom('attachment; filename="hextime-2026-10-01-2026-10-31.pdf"', 'x.pdf'),
    ).toBe('hextime-2026-10-01-2026-10-31.pdf');
  });

  it('falls back when there is no header', () => {
    expect(filenameFrom(null, 'hextime.pdf')).toBe('hextime.pdf');
  });

  it('falls back when the header has no file name', () => {
    expect(filenameFrom('inline', 'hextime.pdf')).toBe('hextime.pdf');
  });
});

describe('query', () => {
  it('leaves out what is not given', () => {
    expect(query({ a: '1', b: undefined, c: true })).toBe('?a=1&c=true');
    expect(query({ a: undefined })).toBe('');
  });

  it('repeats the key for each item of a list', () => {
    expect(query({ scope: 'period', project: ['p1', 'none'] })).toBe(
      '?scope=period&project=p1&project=none',
    );
  });

  it('sends an empty list as nothing at all', () => {
    expect(query({ project: [] })).toBe('');
  });
});
