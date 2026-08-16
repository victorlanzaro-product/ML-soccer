import type {
  ApiEnvelope,
  ComparisonPlayer,
  DataKind,
  MetadataData,
  ProfileData,
  RankingItem,
} from "./types";

export type ProvenanceStatus = "valid" | "unknown" | "inconsistent";

export type ProvenanceResult = {
  dataKind?: DataKind;
  status: ProvenanceStatus;
};

function assess(markers: Array<DataKind | undefined>): ProvenanceResult {
  if (markers.some((marker) => marker == null)) {
    return { status: "unknown" };
  }

  const unique = new Set(markers);
  if (unique.size !== 1) {
    return { status: "inconsistent" };
  }

  return { dataKind: markers[0], status: "valid" };
}

export function rankingProvenance(
  ranking: ApiEnvelope<RankingItem[]>,
  metadata: MetadataData | null,
): ProvenanceResult {
  const markers: Array<DataKind | undefined> = [ranking.meta.data_kind];
  if (metadata) markers.push(metadata.data_kind);
  if (ranking.data.length) markers.push(...ranking.data.map((item) => item.data_kind));
  return assess(markers);
}

export function profileProvenance(
  profile: ApiEnvelope<ProfileData>,
): ProvenanceResult {
  return assess([profile.meta.data_kind, profile.data.data_kind]);
}

export function comparisonProvenance(
  comparison: ApiEnvelope<ComparisonPlayer[]>,
): ProvenanceResult {
  return assess([
    comparison.meta.data_kind,
    ...comparison.data.map((player) => player.data_kind),
  ]);
}
