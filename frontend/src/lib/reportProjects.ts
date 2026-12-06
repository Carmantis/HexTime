/** One line of the PDF dialog: a project with time in the period. */
export interface ProjectOption {
  /** A project id, or "none" for the time booked without a project. */
  key: string;
  name: string;
  color: string | null;
  total_seconds: number;
}

/**
 * Which projects a PDF report covers, as the export route wants them.
 *
 * The dialog offers the projects with time in the period ("none" being the
 * time without a project). Picking every one of them is the whole report,
 * so nothing is sent then: the PDF stays exactly the unfiltered one, without
 * a "limited to projects" line in its header.
 */
export function projectsToSend(
  offered: readonly string[],
  picked: ReadonlySet<string>,
): string[] | undefined {
  const chosen = offered.filter((key) => picked.has(key));
  if (chosen.length === offered.length) return undefined;
  // Never an empty list: the query string would drop it, and the report
  // would then cover every project. The dialog does not allow it either.
  if (chosen.length === 0) throw new Error('no project picked');
  return chosen;
}
