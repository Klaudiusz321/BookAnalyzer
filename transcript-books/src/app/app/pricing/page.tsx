"use client";

import { useRouter } from "next/navigation";
import { Check, BadgePercent, Sparkles, Shield } from "lucide-react";
import { ReactNode } from "react";

type PricingProps = {
  onWeekly?: () => void;
  onMonthly?: () => void;
  currentPlan?: "free" | "weekly" | "monthly";
  className?: string;
};

export default function Pricing({ onWeekly, onMonthly, currentPlan = "free", className = "" }: PricingProps) {
  const router = useRouter();

  return (
    <section className={`w-full py-14 px-6 text-white`}>
      <div className="mx-auto max-w-4xl text-center">
        <h2 className="text-3xl md:text-4xl font-extrabold bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">
          Pay weekly or monthly. No hidden fees. Full access.
        </h2>
        <p className="mt-3 text-white/70">
          Choose a plan that fits your workflow. Cancel anytime.
        </p>
      </div>

      <div className="mx-auto mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-3 max-w-6xl">
        {/* Free */}
        <PlanCard
          title="Free"
          price="0"
          priceNote="/ forever"
          features={[
            "Extract transcript from any video.",
            "Export to Markdown, JSON, CSV.",
          ]}
          footer={
            <GhostButton disabled>
              Current Plan
            </GhostButton>
          }
          active={currentPlan === "free"}
        />

        {/* Weekly */}
        <PlanCard
          title={
            <div className="inline-flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-black" />
              <span>transcribr <span className="font-extrabold">Unlimited</span></span>
            </div>
          }
          price="19.99"
          priceNote="/ week"
          ribbon={<Ribbon>Try it out • Cancel anytime</Ribbon>}
          features={[
            "Full unrestricted access to all features.",
            "Unlimited AI-powered chat & analysis.",
            "Unlimited bulk transcript extractions.",
            "Priority support.",
          ]}
          footer={
            <PrimaryButton onClick={onWeekly ?? (() => router.push("/checkout?plan=weekly"))}>
              Start Weekly Plan
            </PrimaryButton>
          }
          emphasize
          active={currentPlan === "weekly"}
        />

        {/* Monthly */}
        <PlanCard
          title={
            <div className="inline-flex items-center gap-2">
              <Shield className="w-4 h-4 text-black" />
              <span>transcribr <span className="font-extrabold">Unlimited</span></span>
            </div>
          }
          price="49.99"
          priceNote="/ month"
          ribbon={<Badge>38% OFF • Save $30/mo</Badge>}
          features={[
            "Full unrestricted access to all features.",
            "Unlimited AI-powered chat & analysis.",
            "Unlimited bulk transcript extractions.",
            "Priority support.",
          ]}
          footer={
            <PrimaryButton onClick={onMonthly ?? (() => router.push("/checkout?plan=monthly"))}>
              Start Monthly Plan
            </PrimaryButton>
          }
          active={currentPlan === "monthly"}
        />
      </div>
    </section>
  );
}

/* --- building blocks --- */

function PlanCard({
  title,
  price,
  priceNote,
  features,
  footer,
  emphasize,
  ribbon,
  active,
}: {
  title: ReactNode;
  price: string;
  priceNote: string;
  features: string[];
  footer: ReactNode;
  emphasize?: boolean;
  ribbon?: ReactNode;
  active?: boolean;
}) {
  return (
    <div className={`relative rounded-[2.5rem] border-2 border-white/20 bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10 backdrop-blur-xl shadow-2xl shadow-yellow-400/10 p-6 flex flex-col`}>
      {ribbon && (
        <div className="absolute -right-3 -top-3">{ribbon}</div>
      )}

      <div className="mb-5">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-xl bg-gradient-to-br from-yellow-400 to-yellow-500 text-black text-sm font-semibold shadow-lg shadow-yellow-400/40">
          {typeof title === "string" ? <span>{title}</span> : title}
        </div>
      </div>

      <div className="flex items-baseline gap-2">
        <span className={`text-4xl font-extrabold ${emphasize ? "bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent" : ""}`}>
          ${price}
        </span>
        <span className="text-white/70">{priceNote}</span>
      </div>

      <ul className="mt-6 space-y-3 text-sm">
        {features.map((f) => (
          <li key={f} className="flex items-start gap-3">
            <span className="inline-flex items-center justify-center w-6 h-6 rounded-lg bg-white/10 border border-white/15 shrink-0">
              <Check className="w-4 h-4 text-yellow-300" />
            </span>
            <span className="text-white/90">{f}</span>
          </li>
        ))}
      </ul>

      <div className="mt-8">{footer}</div>

      {active && (
        <div className="absolute inset-0 rounded-[2.5rem] ring-2 ring-yellow-300/50 pointer-events-none" />
      )}
    </div>
  );
}

function PrimaryButton({ children, onClick }: { children: ReactNode; onClick?: () => void }) {
  return (
    <button
      onClick={onClick}
      className="w-full inline-flex items-center justify-center gap-2 px-6 py-4 rounded-2xl bg-gradient-to-br from-yellow-400 to-yellow-500 text-black text-base font-semibold shadow-xl shadow-yellow-400/40 transform hover:scale-[1.03] active:scale-[0.99] transition-all"
    >
      {children}
    </button>
  );
}

function GhostButton({ children, disabled }: { children: ReactNode; disabled?: boolean }) {
  return (
    <button
      disabled={disabled}
      className="w-full inline-flex items-center justify-center gap-2 px-6 py-4 rounded-2xl border-2 border-white/15 bg-white/5 text-white/80 font-medium disabled:opacity-60"
    >
      {children}
    </button>
  );
}

function Ribbon({ children }: { children: ReactNode }) {
  return (
    <span className="inline-flex items-center rounded-full bg-gradient-to-r from-purple-400/90 to-purple-500/90 text-white text-xs font-semibold px-3 py-1 shadow-lg">
      {children}
    </span>
  );
}

function Badge({ children }: { children: ReactNode }) {
  return (
    <span className="inline-flex items-center rounded-full bg-gradient-to-r from-purple-500 to-purple-600 px-3 py-1 text-xs font-semibold text-white shadow-lg">
      <BadgePercent className="w-3.5 h-3.5 mr-1.5" />
      {children}
    </span>
  );
}
