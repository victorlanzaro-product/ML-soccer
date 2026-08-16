import type { DataKind } from "../lib/types";
import type { ProvenanceStatus } from "../lib/provenance";

export function DataKindBanner({
  dataKind,
  provenanceStatus = dataKind ? "valid" : "unknown",
}: {
  dataKind?: DataKind;
  provenanceStatus?: ProvenanceStatus;
}) {
  if (provenanceStatus !== "valid") {
    return (
      <aside className="data-banner unknown" role="status" aria-label="Aviso sobre os dados">
        <strong>Proveniência não confirmada</strong>
        <span>
          A API não apresentou marcadores de origem consistentes. Nenhum resultado
          será tratado como sintético ou real até a proveniência ser confirmada.
        </span>
      </aside>
    );
  }

  if (dataKind === "synthetic") {
    return (
      <aside className="data-banner synthetic" aria-label="Aviso sobre os dados">
        <strong>Ambiente demonstrativo — dados 100% sintéticos</strong>
        <span>
          Nomes, clubes, valores e desempenho são fixtures fictícias. Não use
          estes resultados para avaliar atletas reais.
        </span>
      </aside>
    );
  }

  if (!dataKind) {
    return (
      <aside className="data-banner unknown" role="status">
        <strong>Tipo de dado não informado</strong>
        <span>A API ainda não confirmou se a resposta é sintética ou real.</span>
      </aside>
    );
  }

  return null;
}
