import { describe, expect, it } from 'vitest';

import { projectsToSend } from './reportProjects';

describe('projectsToSend', () => {
  const offered = ['p1', 'p2', 'none'];

  it('sends nothing when every project is picked', () => {
    expect(projectsToSend(offered, new Set(offered))).toBeUndefined();
  });

  it('sends the picked ones in the order they were offered', () => {
    expect(projectsToSend(offered, new Set(['none', 'p1']))).toEqual(['p1', 'none']);
  });

  it('ignores a pick that is no longer offered', () => {
    expect(projectsToSend(['p1', 'p2'], new Set(['p2', 'gone']))).toEqual(['p2']);
  });

  it('refuses an empty pick rather than sending every project', () => {
    expect(() => projectsToSend(offered, new Set())).toThrow();
  });
});
