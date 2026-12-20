// Loads public/data.json, which build/project_data.py writes from validated results only.
export interface Entry {
  issue: number;
  name: string;
  rank: number;
  board_mean: number;
  rank_lo: number;
  rank_hi: number;
  p_rank1: number;
  task_auroc: number[];
}

export interface Gap {
  position: number;
  upper_issue: number;
  lower_issue: number;
  diff: number;
  lo: number;
  hi: number;
  sd: number;
  p_boot: number;
  n_used: number;
  resolved: boolean;
  holm_resolved: boolean;
  practical_tie: boolean;
  gap_class: "separated" | "equivalent" | "indeterminate";
  sim_separated: boolean;
  sim_lo: number;
  sim_hi: number;
  task_point_diff: number[];
}

export interface StudyData {
  schema: number;
  package_version: string;
  data_sha256: string;
  claims: { id: string; text: string; display_values: string[] }[];
  tasks: string[];
  resamples: number;
  seed: number;
  tie_band: number;
  entries: Entry[];
  gaps: Gap[];
  simultaneous: { pairs: number; critical_value: number; pairs_separated: number; adjacent_separated: number };
  [key: string]: unknown;
}

export async function loadData(): Promise<StudyData> {
  const res = await fetch(new URL("data.json", document.baseURI), { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = (await res.json()) as StudyData;
  if (data.schema !== 1 || !Array.isArray(data.claims) || !Array.isArray(data.gaps) || !Array.isArray(data.entries)) throw new Error("unexpected data shape");
  if (data.gaps.length + 1 !== data.entries.length) throw new Error("gaps and entries disagree");
  return data;
}
