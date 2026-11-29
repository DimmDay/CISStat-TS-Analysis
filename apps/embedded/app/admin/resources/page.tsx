import { AdminGate } from "@cisstat/ui/components/AdminGate";
import { AdminResources } from "@cisstat/ui/components/AdminResources";
export const dynamic = "force-dynamic";
export const metadata = {
  title: "Ресурсы исследований — CISStat DataTime Lab",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};
export default function Page() {
  return (
    <AdminGate returnTo="/admin/resources">
      <AdminResources />
    </AdminGate>
  );
}
