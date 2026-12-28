import { AdminGate } from "@cisstat/ui/components/AdminGate";
import { AdminResearchScreen } from "@cisstat/ui/components/AdminResearchScreen";
export const dynamic = "force-dynamic";
export const metadata = {
  title: "Исследования админа — CISStat DataTime Lab",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};
export default function Page() {
  return (
    <AdminGate returnTo="/admin/research">
      <AdminResearchScreen />
    </AdminGate>
  );
}
