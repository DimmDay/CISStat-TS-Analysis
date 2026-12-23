import { PersonalAccountScreen } from "@cisstat/ui/components/PersonalAccountScreen";
export const dynamic = "force-dynamic";
export const metadata = {
  title: "Аккаунт и команда — CISStat DataTime Lab",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};
export default function Page() {
  return <PersonalAccountScreen />;
}
