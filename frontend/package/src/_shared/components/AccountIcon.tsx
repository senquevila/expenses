import {
  Baby,
  Banknote,
  Briefcase,
  Bus,
  Car,
  Coffee,
  CreditCard,
  Dog,
  Dumbbell,
  Fuel,
  Gamepad2,
  Gift,
  GraduationCap,
  HeartPulse,
  Home,
  Landmark,
  type LucideIcon,
  Phone,
  PiggyBank,
  Plane,
  Receipt,
  Shirt,
  ShoppingCart,
  Tv,
  Utensils,
  Wallet,
  Wifi,
  Wrench,
  Zap,
} from "lucide-react";

// Add an entry here to make it selectable. Keys are stored in Account.icon.
export const ACCOUNT_ICONS: Record<string, LucideIcon> = {
  wallet: Wallet,
  banknote: Banknote,
  bank: Landmark,
  card: CreditCard,
  savings: PiggyBank,
  salary: Briefcase,
  home: Home,
  power: Zap,
  internet: Wifi,
  phone: Phone,
  tv: Tv,
  groceries: ShoppingCart,
  food: Utensils,
  coffee: Coffee,
  car: Car,
  fuel: Fuel,
  bus: Bus,
  travel: Plane,
  health: HeartPulse,
  gym: Dumbbell,
  education: GraduationCap,
  kids: Baby,
  pets: Dog,
  clothes: Shirt,
  games: Gamepad2,
  gifts: Gift,
  repairs: Wrench,
  bills: Receipt,
};

export function AccountIcon({
  icon,
  className = "size-5",
}: {
  icon?: string | null;
  className?: string;
}) {
  const Icon = (icon && ACCOUNT_ICONS[icon]) || Wallet;
  return <Icon className={className} aria-hidden="true" />;
}
