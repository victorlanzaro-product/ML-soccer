import type { Metadata } from "next";
import { Suspense } from "react";
import { ComparisonView } from "../../components/comparison-view";
import { LoadingState } from "../../components/states";

export const metadata: Metadata = { title: "Comparação" };

export default function ComparePage() {
  return (
    <Suspense fallback={<LoadingState label="Preparando a comparação" />}>
      <ComparisonView />
    </Suspense>
  );
}

