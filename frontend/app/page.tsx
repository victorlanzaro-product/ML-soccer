import { Suspense } from "react";
import { RankingClient } from "../components/ranking-client";
import { LoadingState } from "../components/states";

export default function RankingPage() {
  return (
    <Suspense fallback={<LoadingState label="Preparando o ranking" />}>
      <RankingClient />
    </Suspense>
  );
}

