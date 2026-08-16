import type { Metadata } from "next";
import { ProfileView } from "../../../components/profile-view";

export const metadata: Metadata = {
  title: "Perfil do centroavante",
};

export default async function PlayerSeasonPage({
  params,
}: {
  params: Promise<{ playerSeasonId: string }>;
}) {
  const { playerSeasonId } = await params;
  return <ProfileView playerSeasonId={playerSeasonId} />;
}
